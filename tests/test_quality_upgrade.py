import json
import math
import sqlite3
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZIP_DEFLATED

import httpx
from fastapi.testclient import TestClient

from docflow.ai import Service, semantic_verdict, validate_candidate
from docflow.server import app_factory
from docflow.word import Word, resolve, xml
from evaluation.metrics import aggregate, query_metrics
from evaluation.reliability import confusion, evaluate
from evaluation.retrieval import Lexical, choose_threshold


class MetricTests(unittest.TestCase):
    def test_hand_computed_ranking(self):
        r = query_metrics(['wrong', 'a', 'b'], {'a', 'b'})
        self.assertEqual(r['precision@3'], 2 / 3)
        self.assertEqual(r['recall@1'], 0)
        self.assertEqual(r['recall@3'], 1)
        self.assertEqual(r['mrr'], .5)
        self.assertAlmostEqual(r['map'], (.5 + 2 / 3) / 2)
        self.assertAlmostEqual(r['ndcg@3'], (1 / math.log2(3) + .5) / (1 + 1 / math.log2(3)))

    def test_unanswerable_and_empty(self):
        r = query_metrics([], set())
        self.assertIsNone(r['recall@3'])
        self.assertEqual(aggregate([r])['unanswerable_abstention'], 1)
        self.assertIsNone(aggregate([])['map'])
        with self.assertRaises(ValueError):
            query_metrics(['x', 'x'], {'x'})

    def test_family_split_and_unique_queries(self):
        data = json.loads(Path('evaluation/data/retrieval.json').read_text(encoding='utf-8'))
        q = data['queries']
        self.assertGreaterEqual(len(q), 200)
        self.assertEqual(len({r['text'].casefold() for r in q}), len(q))
        dev = {r['family'] for r in q if r['split'] == 'dev'}
        test = {r['family'] for r in q if r['split'] == 'test'}
        self.assertFalse(dev & test)
        ids = {d['id'] for d in data['documents']}
        self.assertTrue(all(set(r['relevant']) <= ids for r in q))

    def test_lexical_and_threshold(self):
        for method in ('tfidf', 'bm25'):
            ranker = Lexical(['disk backup', 'fire alarm'], method)
            self.assertGreater(ranker.scores('backup')[0], ranker.scores('backup')[1])
            self.assertEqual(list(ranker.scores('unknown')), [0, 0])
        t = choose_threshold([{'scores': [.9], 'relevant': ['a']}, {'scores': [.1], 'relevant': []}])
        self.assertGreater(t, .1)
        self.assertLessEqual(t, .9)

    def test_reliability_reports_actual_labelled_confusion(self):
        self.assertEqual(confusion([True, True, False, False], [True, False, True, False]),
                         {'true_accept': 1, 'false_accept': 1, 'false_reject': 1, 'true_reject': 1})
        data = json.loads(Path('evaluation/data/reliability.json').read_text(encoding='utf-8'))
        results, decisions = evaluate(data)
        self.assertEqual(len(decisions), len(data) * 4)
        self.assertTrue(all(r['real_llm_calls'] == 0 for r in results))
        self.assertGreater(results[-1]['false_accept'], 0)  # correlated errors remain visible


class SecurityTests(unittest.TestCase):
    def test_model_version_invalidates_and_cached_index_reuses(self):
        import time
        from docflow.server import Storage
        fixture = next(Path('examples').glob('*.docx')).read_bytes()
        with TemporaryDirectory() as tmp, patch('docflow.embeddings.embed_document', return_value=[(0, [1., 0.])]) as encode:
            st = Storage(tmp, 1, 1)
            try:
                ident = st.add('owner', 'synthetic.docx', fixture)['id']
                for _ in range(200):
                    with st.db() as db:
                        status = db.execute('SELECT status FROM document_index WHERE doc_id=?', (ident,)).fetchone()[0]
                    if status == 'done':
                        break
                    time.sleep(.01)
                self.assertEqual(status, 'done')
                st.queue_index('owner', ident)
                self.assertEqual(encode.call_count, 1)
                with st.db() as db:
                    db.execute("UPDATE document_index SET model='old-preprocessing' WHERE doc_id=?", (ident,))
                st.queue_index('owner', ident)
                for _ in range(200):
                    if encode.call_count == 2:
                        break
                    time.sleep(.01)
                self.assertEqual(encode.call_count, 2)
            finally:
                st.close()

    def test_xml_entities_and_relationship_traversal(self):
        with self.assertRaises(ValueError):
            xml(b'<!DOCTYPE x [<!ENTITY e SYSTEM "file:///secret">]><x>&e;</x>')
        with self.assertRaises(ValueError):
            xml('<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE x><x/>'.encode('utf-16'))
        for target in ('../../escape', 'file:///x', '\\server\\file'):
            with self.assertRaises(ValueError):
                resolve('word/document.xml', target)
        self.assertEqual(resolve('word/document.xml', 'media/a.png'), 'word/media/a.png')

    def test_archive_traversal_and_external_objects(self):
        fixture = next(Path('examples').glob('*.docx')).read_bytes()
        for name, value in [('../escape', b'x'), ('word/_rels/evil.xml.rels',
                b'<Relationships><Relationship Type="image" TargetMode="External" Target="http://169.254.169.254/"/></Relationships>')]:
            out = BytesIO()
            with ZipFile(BytesIO(fixture)) as src, ZipFile(out, 'w', ZIP_DEFLATED) as dest:
                for part in src.infolist():
                    dest.writestr(part, src.read(part))
                dest.writestr(name, value)
            with self.assertRaises(ValueError):
                Word(out.getvalue())

    def test_destination_and_safe_errors(self):
        s = Service('http://example.invalid', token='fixture-credential')
        self.assertNotIn('fixture-credential', repr(s))
        with patch('docflow.ai.socket.getaddrinfo', return_value=[(0, 0, 0, '', ('169.254.169.254', 80))]):
            with self.assertRaises(ValueError):
                s.check_destination()
        self.assertEqual(s.retry_delay(0, httpx.Response(429, headers={'Retry-After': '600'})), 30)
        self.assertEqual(s.retry_delay(0, httpx.Response(429, headers={'Retry-After': '2'})), 2)
        with self.assertRaisesRegex(ValueError, 'Смысловая'):
            semantic_verdict('{"ok":false,"issues":["private text"]}')

    def test_semantic_context_failure_not_hidden(self):
        # The current anchor set cannot detect value/actor swaps; review is necessary.
        validate_candidate('A1: 10 мс. B2: 20 мс.', 'A1: 20 мс. B2: 10 мс.')

    def test_global_document_and_index_backpressure(self):
        import time
        fixture = next(Path('examples').glob('*.docx')).read_bytes()
        with TemporaryDirectory() as tmp, TestClient(app_factory(tmp)) as client:
            st = client.app.state.store
            with st.db() as db:
                db.executemany('INSERT INTO docs VALUES(?,?,?,?,?)',
                    [(str(i), 'fixture-owner', 'synthetic.docx', time.time(), '[]') for i in range(2048)])
            self.assertEqual(client.post('/api/docs', files={'file': ('synthetic.docx', fixture)}).status_code, 429)
            with st.db() as db:
                db.execute('DELETE FROM docs')
                db.executemany("INSERT INTO document_index VALUES(?,?,'queued','')",
                               [(str(i), 'fixture-model') for i in range(128)])
            self.assertEqual(client.post('/api/docs', files={'file': ('synthetic.docx', fixture)}).status_code, 429)

    def test_health_origin_limits_and_private_results(self):
        with TemporaryDirectory() as tmp, TestClient(app_factory(tmp)) as client:
            self.assertEqual(client.get('/healthz').json()['status'], 'ok')
            self.assertEqual(client.get('/readyz').status_code, 200)
            self.assertEqual(len(client.get('/api/config').headers['X-Request-ID']), 32)
            self.assertEqual(client.post('/api/demo', headers={'Origin': 'https://evil.invalid'}).status_code, 403)
            self.assertEqual(client.post('/api/docs', headers={'Content-Length': str(52 * 1024 ** 2)}).status_code, 413)
            with patch('docflow.embeddings.embed_document', return_value=[]):
                d = client.post('/api/demo').json()
            client.app.state.store.max_pending = 1
            entered, release = threading.Event(), threading.Event()
            from docflow.pipeline import build
            def paused(*args):
                entered.set()
                release.wait(5)
                return build(*args)
            source = d['sources'][0]['id']
            form = {'sources': [source], 'template': d['target']['id'], 'links': [{'source': source, 'head': 0, 'target': 0}]}
            with patch('docflow.server.build', side_effect=paused):
                try:
                    self.assertEqual(client.post('/api/jobs', json=form).status_code, 202)
                    self.assertTrue(entered.wait(2))
                    self.assertEqual(client.post('/api/jobs', json=form).status_code, 429)
                finally:
                    release.set()
            client.cookies.clear()
            self.assertEqual(client.get('/api/jobs').json(), [])
            with patch.object(client.app.state.store, 'db', side_effect=sqlite3.OperationalError):
                self.assertEqual(client.get('/readyz').status_code, 503)
            with self.assertLogs('docflow', level='INFO') as logs:
                client.post('/api/check', json={'base': '', 'token': 'nonproduction-sensitive-fixture'})
            self.assertNotIn('nonproduction-sensitive-fixture', '\n'.join(logs.output))
