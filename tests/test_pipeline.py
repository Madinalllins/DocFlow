from contextlib import contextmanager
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase, mock
from zipfile import ZipFile
from io import BytesIO
import json, time, unittest
from lxml import etree as E
from fastapi.testclient import TestClient
from docflow.word import Word, Item, NS, w, q, WP, PIC, R, MAIN, dump, xml, paragraph, relfile, resolve, text
from docflow.ai import Service, plain, reviewed
from docflow.pipeline import build, batches, plan
from docflow.server import app_factory, Storage

EX = Path(__file__).resolve().parents[1] / 'examples'
SRC = 'Регламент.docx'
PARAMETERS = 'Параметры.docx'
TEMPLATE = 'Руководство.docx'
def doc(name):
    return Word((EX / name).read_bytes())
def link(head=0,target=0,source='s',**kw):
    return dict(source=source, head=head, target=target, **dict(rule='direct', instruction='', tables=True, figures=True) | kw)
def remake(base,nodes,styles=None):
    d = doc(base)
    body = d.body
    for e in list(body):
        body.remove(e)
    for e in nodes:
        body.append(e)
    body.append(E.Element(w('sectPr')))
    if styles is not None:
        d.parts['word/styles.xml'] = dump(styles)
    return Word(d.bytes())
def heading(t,style='Heading1'):
    p = paragraph(t)
    p[0].insert(0, E.Element(w('pStyle'), {w('val'): style}))
    return p

class WordCases(TestCase):
    def test_headings_and_object_counts(self):
        a = doc(SRC)
        b = doc(PARAMETERS)
        self.assertEqual([h['text'] for h in a.headers], ['Подготовка источников', 'Последовательность сборки'])
        self.assertEqual(a.headers[1]['figures'], 1)
        self.assertEqual(b.headers[0]['tables'], 1)
    def test_style_inheritance_flat_boundaries_and_empty(self):
        styles = doc(SRC).styles
        s = E.SubElement(styles, w('style'), {w('type'): 'paragraph', w('styleId'): 'Derived'})
        E.SubElement(s, w('basedOn'), {w('val'): 'Heading2'})
        direct = paragraph('Похож на заголовок')
        E.SubElement(direct[0], w('outlineLvl'), {w('val'): '0'})
        a = remake(SRC, [paragraph('Титульный лист'), heading('Раздел'), heading('Подраздел', 'Derived'), direct, heading(''), paragraph('Текст')], styles)
        self.assertEqual([h['level'] for h in a.headers], [1, 2])
        self.assertTrue(a.headers[0]['empty'])
        self.assertEqual([i.value for i in a.groups[1]], ['Похож на заголовок', 'Текст'])
    def test_toc_number_priority(self):
        d = doc(SRC)
        styles = d.styles
        s = E.SubElement(styles, w('style'), {w('styleId'): 'tocExample', w('type'): 'paragraph'})
        E.SubElement(s, w('name'), {w('val'): 'TOC 1'})
        p = heading('7.2 Раздел', 'tocExample')
        E.SubElement(p[-1], w('tab'))
        E.SubElement(p[-1], w('t')).text = '9'
        self.assertEqual(remake(SRC, [p, heading('Раздел')], styles).headers[0]['number'], '7.2')
    def test_signatures(self):
        t = doc(PARAMETERS).groups[0][1].value[-1]
        st = deepcopy(t)
        next(st.iter(w('t'))).text = 'Согласовано руководителем'
        a = remake(PARAMETERS, [heading('Раздел'), paragraph('Составили'), deepcopy(t), st, paragraph('Составили перечень документов.')])
        self.assertEqual([i.value for i in a.groups[0]], ['Составили перечень документов.'])
    def test_disabled_objects_merge_fragments(self):
        a = doc(SRC)
        l = link(rule='shorten', figures=False)
        items = plan(a.groups[1], l)
        self.assertEqual([i.kind for i in items], ['rewrite'])
        self.assertIn('После обработки', items[0].value)
        self.assertNotIn('Рисунок 1 –', items[0].value)
    def test_kept_objects_split_fragments(self):
        self.assertEqual([i.kind for i in plan(doc(SRC).groups[1], link(rule='shorten'))], ['rewrite', 'figure', 'rewrite'])
    def test_format_and_dash(self):
        p = paragraph('Период — один день')
        self.assertEqual(text(p), 'Период – один день')
        self.assertEqual(p.find('w:pPr/w:spacing', NS).get(w('line')), '360')
        self.assertEqual(p.find('w:pPr/w:ind', NS).get(w('firstLine')), '709')
        self.assertEqual(p.find('w:r/w:rPr/w:rFonts', NS).get(w('ascii')), 'Times New Roman')
    def test_append_order_and_template_parts(self):
        t = doc(TEMPLATE)
        before = t.parts.copy()
        result, _, _ = build({'s': doc(SRC), 'b': doc(PARAMETERS)}, t, [link(1, 0, 'b'), link(1), link(0)], Service())
        after = Word(result)
        self.assertEqual([h['text'] for h in after.headers], [h['text'] for h in t.headers])
        alltext = text(after.body)
        self.assertLess(alltext.index('В этом разделе'), alltext.index('Редактор загружает'))
        self.assertLess(alltext.index('Редактор загружает'), alltext.index('Этапы работы'))
        self.assertLess(alltext.index('Этапы работы'), alltext.index('Редактор открывает'))
        for k in before:
            if k not in (MAIN, relfile(MAIN), '[Content_Types].xml', 'word/styles.xml'):
                self.assertEqual(before[k], after.parts[k], k)
    def test_trailing_breaks(self):
        blank = E.Element(w('p'))
        r = E.SubElement(blank, w('r'))
        E.SubElement(r, w('br'), {w('type'): 'page'})
        t = remake(TEMPLATE, [heading('Цель'), paragraph('Существующий абзац'), blank, heading('Далее')])
        result, _, _ = build({'s': doc(SRC)}, t, [link()], Service())
        d = Word(result)
        self.assertIsNotNone(d.nodes[d.headers[1]['pos'] - 1].find('w:r/w:br', NS))
    def test_repeated_graphs_ids_images_and_captions(self):
        source = doc(SRC)
        result, _, _ = build({'s': source}, doc(TEMPLATE), [link(1, 0), link(1, 1)], Service())
        d = Word(result)
        ids = [e.get('id') for e in d.root.iter(q(WP, 'docPr'), q(PIC, 'cNvPr'))]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), 4)
        rels = {r.get('Id'): r for r in xml(d.parts[relfile(MAIN)])}
        for el in d.root.xpath('//*[@r:embed]',namespaces=NS):
            name = resolve(MAIN, rels[el.get(q(R, 'embed'))].get('Target'))
            self.assertTrue(d.parts[name].startswith(b'\x89PNG'))
        self.assertEqual(text(d.body).count('Рисунок 1 – Порядок сборки'), 2)
    def test_conflicting_style_ids(self):
        s = doc(PARAMETERS)
        table = s.groups[0][1].value[-1]
        cell = next(table.iter(w('p')))
        pr = cell.find(w('pPr'))
        pr.insert(0, E.Element(w('pStyle'), {w('val'): 'Heading1'}))
        s.sid['Heading1'].find(w('name')).set(w('val'), 'Текст внутри ячейки')
        raw, _, _ = build({'s': s}, doc(TEMPLATE), [link()], Service())
        d = Word(raw)
        st = next(next(d.body.iter(w('tbl'))).iter(w('pStyle'))).get(w('val'))
        self.assertNotEqual(st, 'Heading1')
        self.assertEqual(d.sid[st].find(w('name')).get(w('val')), 'Текст внутри ячейки')
    def test_empty_warning(self):
        a = remake(SRC, [heading('Пусто')])
        _, warnings, audit = build({'s': a}, doc(TEMPLATE), [link()], Service())
        self.assertEqual(len(warnings), 1)
        self.assertFalse(audit)
    def test_list_numbering(self):
        p = paragraph('Загрузить шаблон')
        pr = E.SubElement(p[0], w('numPr'))
        E.SubElement(pr, w('numId'), {w('val'): '1'})
        a = remake(SRC, [heading('Этапы'), p])
        self.assertEqual(a.groups[0][0].value, '– Загрузить шаблон')
    def test_chunk_limit(self):
        for chars in [5999,6000,6001,14200]:
            parts = list(batches(['а' * chars, 'Следующий абзац']))
            self.assertTrue(all((len(p) <= 6000 for p in parts)))
            self.assertEqual(''.join(parts).replace('\n', ''), 'а' * chars + 'Следующий абзац')
    def test_corrupt_docx(self):
        with self.assertRaisesRegex(ValueError, 'DOCX'):
            Word(b'wrong')

class LlmCases(TestCase):
    def test_clean(self):
        self.assertEqual(plain('<think>План</think>\n# **Этапы**\n* Загрузка\n2. Проверка'),'Этапы\n– Загрузка\n– Проверка')
    def test_rewrites_in_three_modes(self):
        variants=[('shorten','Сборка DOCX занимает 10 мс. Сборка выполняется за 10 мс.','Сборка DOCX занимает 10 мс.',''),
                  ('expand','Редактор загрузил DOCX.','Редактор выполнил загрузку документа. Загруженный документ имеет формат DOCX.',''),
                  ('custom','Редактор загрузил DOCX.','Редактор загрузит DOCX.','Изложи в будущем времени.')]
        for rule,src,out,instruction in variants:
            with self.subTest(rule=rule):
                svc = mock.Mock()
                svc.chat.side_effect = [out, '{"ok":true,"issues":[]}']
                self.assertEqual(reviewed(src, rule, instruction, svc), out)
                self.assertEqual(svc.chat.call_count, 2)
    def test_protected_values(self):
        for source,candidate in [('Задержка 10 мс.','Задержка 100 мс.'),('См. таблицу 2.','См. таблицу 3.'),('Модуль «Контур».','Модуль «Сигма».'),('Файл DOCX.','Файл PDF.'),('Дата 15.04.2026.','Дата 16.04.2026.'),('См. таблицу 2.','См. рисунок 2.'),('Порог -10.','Порог +10.')]:
            with self.subTest(source=source):
                svc = mock.Mock()
                svc.chat.return_value = candidate
                with self.assertRaisesRegex(ValueError, 'Контроль фактов'):
                    reviewed(source, 'shorten', '', svc)
                svc.chat.assert_called_once()
    def test_unsupported_semantics(self):
        svc = mock.Mock()
        svc.chat.side_effect = ['Редактор удаляет исходники.', '{"ok":false,"issues":["Удаление отсутствует в источнике"]}']
        with self.assertRaisesRegex(ValueError, 'Смысловая проверка'):
            reviewed('Редактор хранит исходники.', 'expand', '', svc)
    def test_bad_verdict(self):
        for obj in ['{}','да','{"ok":true,"issues":["ошибка"]}']:
            svc = mock.Mock()
            svc.chat.side_effect = ['Текст.', obj]
            with self.assertRaises(ValueError):
                reviewed('Текст.', 'expand', '', svc)
    def test_missing_list_item(self):
        svc = mock.Mock()
        svc.chat.return_value = '– Загрузить.'
        with self.assertRaisesRegex(ValueError, 'число пунктов'):
            reviewed('– Загрузить.\n– Проверить.', 'custom', 'Упростить.', svc)

@contextmanager
def endpoint(replies):
    seen = []
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass
        def do_GET(self):
            seen.append((self.path, None))
            self.answer()
        def do_POST(self):
            data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            seen.append((self.path, data))
            self.answer()
        def answer(self):
            status, body = replies.pop(0)
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())
    http = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    t = Thread(target=http.serve_forever, daemon=True)
    t.start()
    try:yield 'http://127.0.0.1:'+str(http.server_port)+'/v1',seen
    finally:http.shutdown();http.server_close();t.join()
def completion(s):
    return (200, {'choices': [{'message': {'content': s}, 'finish_reason': 'stop'}]})
class TransportCases(TestCase):
    def test_location_restriction_has_a_specific_hint(self):
        hint = Service('https://service.invalid/v1')._provider_hint(400, 'User location is not supported for the API use.')
        self.assertIn('геолокации', hint)
        self.assertNotIn('модель', hint.casefold())
    def test_provider_error_detail_is_safe_and_actionable(self):
        class Response:
            def json(self):
                return {'error': {'message': 'model test-model does not support system messages'}}
        detail = Service('https://service.invalid/v1', 'test-model', token='secret')._error_detail(Response())
        self.assertEqual(detail, 'model test-model does not support system messages')
    def test_provider_plain_error_detail_is_safe(self):
        class Response:
            text = 'invalid request: secret'
            def json(self):
                raise ValueError()
        detail = Service('https://service.invalid/v1', 'test-model', token='secret')._error_detail(Response())
        self.assertEqual(detail, 'invalid request: [скрыто]')
    def test_retries_and_models(self):
        with endpoint([(503,{}),(503,{}),(200,{'data':[{'id':'test-model'}]})]) as (url,seen),mock.patch('docflow.ai.time.sleep'):
            self.assertEqual(Service(url, 'test-model').models(), ['test-model'])
            self.assertEqual(len(seen), 3)
    def test_auth_and_wrong_path_no_retry(self):
        for status in [401,403,404]:
            with endpoint([(status,{})]) as (url,seen):
                with self.assertRaisesRegex(ValueError, str(status)):
                    Service(url, 'test-model').models()
                self.assertEqual(len(seen), 1)
    def test_http_rewrite_and_verdict(self):
        with endpoint([completion('Редактор загрузит DOCX.'),completion('{"ok":true,"issues":[]}')]) as (url,seen):
            svc = Service(url, 'test-model')
            self.assertEqual(reviewed('Редактор загрузил DOCX.', 'custom', 'В будущем времени.', svc), 'Редактор загрузит DOCX.')
            self.assertEqual([x[0] for x in seen], ['/v1/chat/completions'] * 2)
            self.assertIn('candidate', json.loads(seen[1][1]['messages'][1]['content']))
    def test_chat_uses_only_standard_openai_fields(self):
        svc = Service('https://service.invalid/v1', 'test-model', no_think=True)
        response = {'choices': [{'message': {'content': 'Готов.'}, 'finish_reason': 'stop'}]}
        with mock.patch.object(svc, 'request', return_value=response) as request:
            self.assertEqual(svc.chat('Система', 'Запрос'), 'Готов.')
        self.assertEqual(request.call_args.args[:2], ('POST', 'chat/completions'))
        self.assertEqual(request.call_args.args[2], {
            'model': 'test-model',
            'messages': [{'role': 'system', 'content': 'Система'}, {'role': 'user', 'content': 'Запрос'}]
        })
    def test_server_allowlist(self):
        with self.assertRaisesRegex(ValueError, 'разрешённых'):
            Service('https://other.invalid/v1', allowed=('https://one.invalid/v1',)).models()

class JobCases(TestCase):
    def test_round_trip_and_separate_sessions(self):
        with TemporaryDirectory() as tmp,TestClient(app_factory(tmp)) as c:
            c.get('/api/config')
            d = c.post('/api/demo').json()
            src, target = (d['sources'], d['target'])
            self.assertEqual(len(src), 2)
            links = [link(0, 0, src[0]['id']), link(1, 0, src[0]['id']), link(0, 1, src[1]['id']), link(1, 2, src[1]['id'])]
            j = c.post('/api/jobs', json={'sources': [s['id'] for s in src], 'template': target['id'], 'links': links})
            self.assertEqual(j.status_code, 202)
            ident = j.json()['id']
            for _ in range(200):
                state = c.get('/api/jobs').json()[0]
                if state['status'] in ('done', 'error'):
                    break
                time.sleep(0.02)
            self.assertEqual(state['status'], 'done', state)
            self.assertEqual(state['done'], state['total'])
            data = c.get(f'/api/jobs/{ident}/file').content
            self.assertEqual(text(Word(data).body), text(doc('Руководство_итог.docx').body))
            self.assertEqual(len(c.get(f'/api/jobs/{ident}/audit').json()['fragments']), 7)
            cookie = c.cookies.get('docflow_session')
            c.cookies.clear()
            self.assertFalse(c.get('/api/jobs').json())
            self.assertEqual(c.get(f'/api/jobs/{ident}/file').status_code, 404)
            c.cookies.clear()
            c.cookies.set('docflow_session', cookie)
            self.assertEqual(c.delete('/api/jobs/' + ident).status_code, 200)
            self.assertFalse(c.get('/api/jobs').json())
    def test_upload_and_validation(self):
        with TemporaryDirectory() as tmp,TestClient(app_factory(tmp)) as c:
            c.get('/api/config')
            self.assertEqual(c.post('/api/docs', files={'file': ('wrong.txt', b'hello')}).status_code, 400)
            self.assertEqual(c.post('/api/docs', files={'file': ('file.docx', b'broken')}).status_code, 400)
            response = c.post('/api/docs', files={'file': (TEMPLATE, (EX / TEMPLATE).read_bytes())})
            self.assertEqual(len(response.json()['headers']), 3)
            d = response.json()['id']
            l = link(source=d, rule='custom')
            j = c.post('/api/jobs', json={'sources': [d], 'template': d, 'links': [l]})
            self.assertEqual(j.status_code, 400)
            self.assertIn('текст правила', j.json()['detail'])
    def test_restart_and_retention(self):
        with TemporaryDirectory() as tmp:
            st = Storage(tmp, 1, 1)
            doc1 = st.add('x', 'test.docx', (EX / SRC).read_bytes())
            with st.db() as db:
                db.execute("INSERT INTO jobs(id,owner,status,inputs) VALUES('interrupted','x','running','[]')")
            st.close()
            st = Storage(tmp, 1, 1)
            try:
                with st.db() as db:
                    self.assertEqual(st.job(db, 'x', 'interrupted')['status'], 'error')
                    self.assertEqual(st.doc(db, 'x', doc1['id'])['name'], 'test.docx')
                    db.execute('UPDATE docs SET created=0')
                st.clean()
                self.assertFalse((Path(tmp) / (doc1['id'] + '.docx')).exists())
            finally:st.close()
if __name__ == '__main__':
    unittest.main()
