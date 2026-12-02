"""Small local HTTP load test of direct synthetic DOCX jobs, no AI requests."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile
from io import BytesIO

import httpx
import numpy as np


def main():
    from scripts.browser_smoke import free_port, wait_ready
    with TemporaryDirectory(prefix='docflow-load-') as temp:
        port = free_port()
        proc = subprocess.Popen([sys.executable, 'run.py', '--port', str(port), '--data', temp], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            base = f'http://127.0.0.1:{port}'
            wait_ready(base)
            def exercise(index):
                start = time.perf_counter()
                with httpx.Client(base_url=base, trust_env=False) as client:
                    demo = client.post('/api/demo').json()
                    source = demo['sources'][0]['id']
                    response = client.post('/api/jobs', json={'sources': [source], 'template': demo['target']['id'],
                        'links': [{'source': source, 'head': 0, 'target': 0}]})
                    response.raise_for_status()
                    ident = response.json()['id']
                    for _ in range(500):
                        job = next(j for j in client.get('/api/jobs').json() if j['id'] == ident)
                        if job['status'] in ('done', 'error'):
                            break
                        time.sleep(.01)
                    assert job['status'] == 'done', job['error']
                    output = client.get(f'/api/jobs/{ident}/file')
                    output.raise_for_status()
                    with ZipFile(BytesIO(output.content)) as z:
                        assert z.testzip() is None
                    # A different browser session must not read this output.
                    with httpx.Client(base_url=base, trust_env=False) as outsider:
                        assert outsider.get(f'/api/jobs/{ident}/file').status_code == 404
                return time.perf_counter() - start
            start = time.perf_counter()
            with ThreadPoolExecutor(max_workers=4) as pool:
                times = list(pool.map(exercise, range(16)))
            elapsed = time.perf_counter() - start
            result = {'jobs': 16, 'concurrent_clients': 4, 'assembly_workers': 2,
                      'seconds': elapsed, 'throughput_jobs_per_second': 16 / elapsed,
                      'end_to_end_p50_seconds': float(np.percentile(times, 50)),
                      'end_to_end_p95_seconds': float(np.percentile(times, 95)),
                      'scope': 'HTTP demo ingestion, direct assembly, polling, ZIP integrity and session isolation; no LLM'}
            Path('evaluation/results/load.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
            print(json.dumps(result, indent=2))
        finally:
            proc.terminate()
            proc.wait(timeout=20)


if __name__ == '__main__':
    main()
