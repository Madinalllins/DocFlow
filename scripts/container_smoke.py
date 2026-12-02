"""Validate a running container over HTTP without importing application modules."""
from io import BytesIO
import os
import time
from zipfile import ZipFile
import httpx


def main():
    with httpx.Client(base_url=os.environ.get('DOCFLOW_SMOKE_URL', 'http://127.0.0.1:18765'), trust_env=False) as c:
        for _ in range(100):
            try:
                if c.get('/readyz').status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(.1)
        c.get('/readyz').raise_for_status()
        d = c.post('/api/demo')
        d.raise_for_status()
        d = d.json()
        source = d['sources'][0]['id']
        response = c.post('/api/jobs', json={'sources': [source], 'template': d['target']['id'],
            'links': [{'source': source, 'head': 0, 'target': 0}]})
        response.raise_for_status()
        ident = response.json()['id']
        for _ in range(100):
            state = next(j for j in c.get('/api/jobs').json() if j['id'] == ident)
            if state['status'] in ('done', 'error'):
                break
            time.sleep(.1)
        assert state['status'] == 'done', state
        result = c.get(f'/api/jobs/{ident}/file')
        result.raise_for_status()
        with ZipFile(BytesIO(result.content)) as z:
            assert z.testzip() is None
            assert 'word/document.xml' in z.namelist()
    print('Container readiness, demo assembly and DOCX integrity passed.')


if __name__ == '__main__':
    main()
