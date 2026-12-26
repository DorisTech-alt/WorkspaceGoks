"""Real browser, Goks server and disk history; only the Ollama endpoint is simulated."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ui_layout_smoke import ROOT, choose_port, sync_playwright, wait_for_server


class Provider(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"models":[{"name":"studio-test","model":"studio-test"}]}')

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.send_response(200)
        self.end_headers()
        if self.path == '/api/chat':
            assert 'Harbour Studio' in body['messages'][-1]['content']
            self.wfile.write(b'{"message":{"role":"assistant","content":"Site brief received"},"done":true}\n')
        else:
            self.wfile.write(b'{}')


def check(page, url, root):
    page.set_default_timeout(20000)
    page.goto(url)
    page.select_option('#model', 'studio-test')
    page.fill('#input', 'Keep my draft')
    page.click('#studioBtn')
    page.fill('#studio-doc-title', 'Harbour Studio')
    page.locator('details.studio-export-menu summary').click()
    page.click('#studio-ai')
    brief = page.input_value('#input')
    assert 'Keep my draft' in brief and 'Harbour Studio' in brief, 'Studio lost chat draft or title'
    page.click('#send')
    page.locator('#thread').get_by_text('Site brief received', exact=True).first.wait_for()
    page.reload()
    page.locator('#thread').get_by_text('Site brief received', exact=True).first.wait_for()
    print('Studio to chat, reply and restored history passed')
    page.click('#studioBtn')
    page.click('#studio-new')
    page.fill('#studio-brand', 'Harbour Studio')
    page.fill('#studio-email', 'hello@example.org')
    page.click('#studio-create-site')
    page.locator('.studio-side.right .studio-field input').first.fill('Interior design in Lagos')
    with page.expect_response(lambda r: r.url.endswith('/api/design/studio/documents') and r.request.method == 'POST') as save:
        page.click('#studio-save')
    assert save.value.ok and len(save.value.json()['pages']) == 3
    page.locator('details.studio-export-menu summary').click()
    with page.expect_download() as download:
        page.click('#studio-export')
    with zipfile.ZipFile(download.value.path()) as archive:
        archive.extractall(root / 'site')
    page.goto((root / 'site/index.html').as_uri())
    assert page.inner_text('h1') == 'Interior design in Lagos'
    for width, size in ((375, '34px'), (768, '48px'), (1440, '64px')):
        page.set_viewport_size({'width': width, 'height': 840})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert page.locator('h1').evaluate('el=>getComputedStyle(el).fontSize') == size
        assert page.locator('section').first.evaluate('el=>getComputedStyle(el).backgroundColor') == 'rgb(18, 60, 66)'
    page.get_by_text('Explore services', exact=True).click()
    page.get_by_text('Discuss a project', exact=True).click()
    assert page.locator('a[href="mailto:hello@example.org"]').count() == 1
    print('Website edit, ZIP, responsive layout, navigation and email passed')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory, ThreadingHTTPServer(('127.0.0.1', 0), Provider) as provider:
        threading.Thread(target=provider.serve_forever, daemon=True).start()
        port = choose_port()
        url = f'http://127.0.0.1:{port}'
        env = dict(os.environ, WORKBENCH_HOME=directory, WORKSPACE=directory+'/workspace', PORT=str(port),
                   OLLAMA_URL=f'http://127.0.0.1:{provider.server_port}')
        proc = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'server:app', '--port', str(port),
                                 '--log-level', 'warning'], cwd=ROOT, env=env, stdout=subprocess.PIPE, text=True)
        try:
            wait_for_server(url+'/api/status', proc)
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
                check(browser.new_page(), url, Path(directory))
        finally:
            proc.terminate()
            proc.wait(timeout=10)
            provider.shutdown()
