"""Real browser smoke test against a fresh local server and synthetic demo.

No request interception or mocked AI success. Captures current UI and a download.
Set DOCFLOW_BROWSER_EXE to an installed Edge/Chrome executable, otherwise use
Playwright's installed Chromium. Model loading uses only local cached files.
"""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

import httpx


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def wait_ready(base):
    for _ in range(100):
        try:
            if httpx.get(base + '/readyz', timeout=1, trust_env=False).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(.1)
    raise RuntimeError('Smoke server not ready')


def main():
    from playwright.sync_api import sync_playwright
    out = Path('docs/demo/current')
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='docflow-browser-') as temp:
        port = free_port()
        base = f'http://127.0.0.1:{port}'
        proc = subprocess.Popen([sys.executable, 'run.py', '--port', str(port), '--data', temp], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            wait_ready(base)
            with sync_playwright() as p:
                executable = os.environ.get('DOCFLOW_BROWSER_EXE')
                browser = p.chromium.launch(headless=True, executable_path=executable)
                context = browser.new_context(viewport={'width': 1440, 'height': 1000}, accept_downloads=True,
                                              record_video_dir=temp, record_video_size={'width': 1440, 'height': 1000})
                page = context.new_page()
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(base)
                page.locator('#demo').click()
                page.locator('#run').wait_for(state='visible')
                page.wait_for_function("document.querySelector('#run').disabled === false")
                page.wait_for_timeout(1500)  # readable demo pacing, not a synchronization condition
                page.screenshot(path=str(out / 'mapping.png'), full_page=True)
                page.locator('g[role="button"]').first.press('Enter')
                page.locator('#ruleDlg').wait_for(state='visible')
                page.locator('#ruleType').select_option('shorten')
                page.wait_for_timeout(800)
                page.locator('#ruleType').select_option('direct')
                page.screenshot(path=str(out / 'rule.png'), full_page=True)
                page.wait_for_timeout(1200)
                page.locator('#ruleForm button[value="save"]').click()
                page.locator('#run').click()
                download_link = page.get_by_role('link', name='Скачать DOCX').first
                download_link.wait_for(state='visible', timeout=30000)
                page.screenshot(path=str(out / 'completed.png'), full_page=True)
                page.wait_for_timeout(2000)
                with page.expect_download() as item:
                    download_link.click()
                result = item.value
                dest = Path(temp) / 'result.docx'
                result.save_as(str(dest))
                from docflow.word import Word
                assert Word(dest.read_bytes()).headers
                # A real service failure displayed by the UI; no fake LLM success.
                page.locator('#config').click()
                page.locator('#base').fill('http://127.0.0.1:1/v1')
                page.locator('#model').fill('unavailable-local-service')
                page.locator('#test').click()
                page.wait_for_function("document.querySelector('#checkResult').textContent.includes('недоступен')", timeout=45000)
                page.screenshot(path=str(out / 'provider-error.png'), full_page=True)
                page.wait_for_timeout(1500)
                page.locator('[data-close="configDlg"]').first.click()
                assert not errors, errors
                # Expected error on the real API: malformed DOCX, no fake AI responses.
                response = context.request.post(base + '/api/docs', multipart={'file': {'name': 'broken.docx', 'mimeType': 'application/octet-stream', 'buffer': b'broken'}})
                assert response.status == 400
                video = page.video
                context.close()
                video.save_as(str(out / 'interface-current.webm'))
                browser.close()
            result = {'status': 'passed', 'scenario': 'real browser, synthetic demo, rule selection, direct transfer, DOCX download, unavailable-provider UI error, invalid-DOCX API rejection',
                      'ai_generation': 'not invoked', 'page_errors': errors}
            (out / 'smoke.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
            print(json.dumps(result))
        finally:
            proc.terminate()
            proc.wait(timeout=20)


if __name__ == '__main__':
    main()
