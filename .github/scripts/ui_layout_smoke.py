from __future__ import annotations

import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from html.parser import HTMLParser
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = Path(os.environ.get("UI_ARTIFACT_DIR", ROOT / "ui-artifacts"))
ARTIFACTS.mkdir(parents=True, exist_ok=True)


class MarkupAudit(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.labels_for = set()
        self.controls = []
        self.buttons_without_type = []
        self.images_without_alt = []
        self.label_depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        if tag == "label":
            self.label_depth += 1
            if attrs.get("for"):
                self.labels_for.add(attrs["for"])
        if tag in {"input", "select", "textarea"}:
            self.controls.append({
                "id": attrs.get("id"),
                "type": attrs.get("type", ""),
                "aria": bool(attrs.get("aria-label") or attrs.get("aria-labelledby")),
                "nested": self.label_depth > 0,
            })
        if tag == "button" and attrs.get("type") not in {"button", "submit", "reset"}:
            self.buttons_without_type.append(attrs.get("id", "(unnamed button)"))
        if tag == "img" and "alt" not in attrs:
            self.images_without_alt.append(attrs.get("src", "(image without src)"))

    def handle_endtag(self, tag):
        if tag == "label" and self.label_depth:
            self.label_depth -= 1


def audit_markup():
    source = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    parser = MarkupAudit()
    parser.feed(source)
    duplicates = sorted({item for item in parser.ids if parser.ids.count(item) > 1})
    unlabeled = [
        item for item in parser.controls
        if item["type"] != "hidden"
        and not (item["aria"] or item["nested"] or item["id"] in parser.labels_for)
    ]
    problems = []
    if duplicates:
        problems.append("Duplicate HTML ids: " + ", ".join(duplicates))
    if parser.buttons_without_type:
        problems.append("Buttons missing an explicit type: " + ", ".join(parser.buttons_without_type))
    if parser.images_without_alt:
        problems.append("Images missing alt text: " + ", ".join(parser.images_without_alt))
    if unlabeled:
        problems.append("Form controls without an accessible label: " + json.dumps(unlabeled))
    if problems:
        raise AssertionError("\n".join(problems))
    scripts = __import__("re").findall(r"<script\b[^>]*>([\s\S]*?)</script\s*>", source, flags=__import__("re").I)
    if not scripts:
        raise AssertionError("No inline JavaScript was found in static/index.html")
    node = __import__("shutil").which("node")
    if node:
        for index, content in enumerate(scripts):
            path = ARTIFACTS / f"inline-script-{index}.js"
            path.write_text(content, encoding="utf-8")
            checked = subprocess.run([node, "--check", str(path)], text=True, capture_output=True)
            if checked.returncode:
                raise AssertionError("Inline JavaScript syntax check failed:\n" + checked.stderr)
    print(
        "Markup audit passed: "
        f"{len(parser.ids)} ids, {len(parser.controls)} form controls, "
        f"{len(parser.images_without_alt)} missing image alt labels, "
        f"{len(scripts)} inline script block(s)."
    )


def choose_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_for_server(url, process, timeout=60):
    deadline = time.time() + timeout
    last_error = None
    while time.time() < deadline:
        if process.poll() is not None:
            output = process.stdout.read() if process.stdout else ""
            raise RuntimeError("Goks server exited before becoming ready:\n" + output)
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return
        except Exception as exc:
            last_error = exc
        time.sleep(0.5)
    raise RuntimeError(f"Goks server did not become ready: {last_error}")


def as_list(value, label):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        for key in ("items", "components", "templates", "presets", "patterns", "references"):
            if isinstance(value.get(key), list):
                return value[key]
    raise AssertionError(f"{label} endpoint did not return a list")


def check_page_geometry(page, label):
    result = page.evaluate("""() => {
      const width = document.documentElement.clientWidth;
      const docWidth = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
      const rect = (selector) => {
        const node = document.querySelector(selector);
        if (!node || !node.getBoundingClientRect().width) return null;
        const r = node.getBoundingClientRect();
        return {left:r.left, right:r.right, top:r.top, bottom:r.bottom, width:r.width, height:r.height};
      };
      const boxes = ['.lib-head', '.lib-body', '#lib-list', '#lib-detail', '.lib-h', '.template-notice', '.pv-wrap']
        .map(selector => ({selector, box:rect(selector)})).filter(x => x.box);
      const outside = boxes.filter(x => x.box.left < -1 || x.box.right > width + 1);
      const siblings = [];
      const list = rect('#lib-list'), detail = rect('#lib-detail');
      if (list && detail) {
        const xOverlap = Math.min(list.right, detail.right) - Math.max(list.left, detail.left);
        const yOverlap = Math.min(list.bottom, detail.bottom) - Math.max(list.top, detail.top);
        if (xOverlap > 1 && yOverlap > 1) siblings.push('Design library list and detail panels overlap.');
      }
      const textOverflow = [...document.querySelectorAll('#lib-detail h2, #lib-detail h3, #lib-detail p, #lib-detail .template-notice')]
        .filter(node => {
          const s = getComputedStyle(node);
          return node.getBoundingClientRect().width > 0 &&
            node.scrollWidth > node.clientWidth + 3 &&
            !['hidden','clip','auto','scroll'].includes(s.overflowX) &&
            s.whiteSpace !== 'nowrap';
        }).slice(0, 12).map(node => (node.tagName.toLowerCase()+': '+node.textContent.trim().slice(0,90)));
      return {width, docWidth, boxes, outside, siblings, textOverflow};
    }""")
    problems = []
    if result["docWidth"] > result["width"] + 1:
        problems.append(f"document overflows horizontally ({result['docWidth']}px > {result['width']}px)")
    if result["outside"]:
        problems.append("library elements extend beyond the viewport: " + json.dumps(result["outside"]))
    if result["siblings"]:
        problems.extend(result["siblings"])
    if result["textOverflow"]:
        problems.append("text clips without a scrolling container: " + json.dumps(result["textOverflow"]))
    if problems:
        raise AssertionError(f"{label}: " + "; ".join(problems))
    print(f"{label}: {result['width']}px viewport, no page-level horizontal overflow or panel collision.")


def check_template_layout(preview_page, name, html, width):
    preview_page.set_viewport_size({"width": width, "height": 900})
    preview_page.set_content(html, wait_until="load")
    preview_page.wait_for_timeout(80)
    metrics = preview_page.evaluate("""() => {
      const width = document.documentElement.clientWidth;
      const docWidth = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
      const clipped = [...document.querySelectorAll('h1,h2,h3,p,label,button,a,th,td')]
        .filter(node => {
          const s = getComputedStyle(node);
          return node.getBoundingClientRect().width > 0 &&
            node.scrollWidth > node.clientWidth + 3 &&
            !['hidden','clip','auto','scroll'].includes(s.overflowX) &&
            s.whiteSpace !== 'nowrap';
        }).slice(0, 8).map(node => node.tagName.toLowerCase()+': '+node.textContent.trim().slice(0,70));
      const overflowElements = [...document.body.querySelectorAll('*')]
        .map(node => ({node, rect:node.getBoundingClientRect()}))
        .filter(item => item.rect.width > 0 && item.rect.right > width + 1)
        .sort((a,b) => b.rect.right - a.rect.right)
        .slice(0, 10)
        .map(({node,rect}) => {
          const style=getComputedStyle(node);
          return {
            tag:node.tagName.toLowerCase(), id:node.id, className:typeof node.className==='string'?node.className:'',
            text:(node.textContent||'').trim().slice(0,65),
            left:Math.round(rect.left), right:Math.round(rect.right), width:Math.round(rect.width),
            cssWidth:style.width, minWidth:style.minWidth, margin:style.margin, padding:style.padding,
            display:style.display, position:style.position, transform:style.transform
          };
        });
      return {width, docWidth, clipped, overflowElements};
    }""")
    if metrics["docWidth"] > metrics["width"] + 2:
        raise AssertionError(
            f"Template {name} overflows at {width}px: "
            f"document width {metrics['docWidth']}px; overflowing elements: {metrics['overflowElements']}."
        )
    if metrics["clipped"]:
        raise AssertionError(
            f"Template {name} has clipped text at {width}px: {metrics['clipped']}"
        )


def check_studio_geometry(page, label):
    result = page.evaluate("""() => {
      const width = document.documentElement.clientWidth;
      const docWidth = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
      const rect = (selector) => {
        const node = document.querySelector(selector);
        if (!node || !node.getBoundingClientRect().width) return null;
        const r = node.getBoundingClientRect();
        return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height};
      };
      const panels = ['.studio-head','.studio-side:not(.right)','.studio-workspace','.studio-side.right','.studio-code']
        .map(selector => ({selector,box:rect(selector)})).filter(item => item.box);
      const outside = panels.filter(item => item.box.left < -1 || item.box.right > width + 1);
      const collisions = [];
      const left=rect('.studio-side:not(.right)'), work=rect('.studio-workspace'), right=rect('.studio-side.right');
      const toolbar=rect('.studio-toolbar');
      const overlap=(a,b)=>a && b && Math.min(a.right,b.right)-Math.max(a.left,b.left)>1 && Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>1;
      if (overlap(left,work) || overlap(left,right) || overlap(work,right)) collisions.push('Studio panels overlap.');
      if (width <= 820 && overlap(left,toolbar)) collisions.push('Mobile Visual Studio toolbar overlaps the design tools panel.');
      if (width <= 820 && left && left.height < 150) collisions.push('Mobile Visual Studio design tools panel is collapsed instead of flowing above the canvas.');
      const wrap=document.querySelector('#studio-frame-wrap');
      const stage=document.querySelector('#studio-frame-stage');
      const frame=document.querySelector('#studio-frame');
      const wrapRect=wrap?.getBoundingClientRect(), stageRect=stage?.getBoundingClientRect();
      const preview={
        wrapWidth:wrap?.clientWidth||0, stageWidth:stageRect?.width||0,
        stageLeft:stageRect?.left||0, stageRight:stageRect?.right||0,
        wrapLeft:wrapRect?.left||0, wrapRight:wrapRect?.right||0,
        scale:Number(stage?.dataset.scale||0),
        viewportWidth:frame?.contentWindow?.innerWidth||0
      };
      const previewOutside=!!(wrapRect&&stageRect&&(
        stageRect.left<wrapRect.left-1 || stageRect.right>wrapRect.right+1 ||
        stageRect.width>wrap.clientWidth+1));
      return {width,docWidth,panels,outside,collisions,preview,previewOutside};
    }""")
    problems = []
    if result["docWidth"] > result["width"] + 2:
        problems.append(f"document overflows horizontally ({result['docWidth']}px > {result['width']}px)")
    if result["outside"]:
        problems.append("studio panels extend beyond the viewport: " + json.dumps(result["outside"]))
    if result["collisions"]:
        problems.extend(result["collisions"])
    preview = result["preview"]
    if result["previewOutside"]:
        problems.append("scaled canvas preview extends beyond its frame: " + json.dumps(preview))
    if preview["viewportWidth"] and preview["viewportWidth"] not in (375, 768, 1280):
        problems.append("canvas iframe has an unexpected viewport width: " + json.dumps(preview))
    if not (0 < preview["scale"] <= 1):
        problems.append("canvas preview scale is outside (0, 1]: " + json.dumps(preview))
    if problems:
        raise AssertionError(f"{label}: " + "; ".join(problems))
    print(f"{label}: {result['width']}px viewport, no page-level horizontal overflow or panel collision.")


def main():
    audit_markup()
    temp_root = Path(tempfile.mkdtemp(prefix="goks-ui-qa-"))
    port = choose_port()
    base_url = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env["GOKS_HOME"] = str(temp_root / "data")
    env["WORKSPACE"] = str(temp_root / "workspace")
    env["OLLAMA_URL"] = "http://127.0.0.1:9"
    env["PORT"] = str(port)
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "server:app", "--host", "127.0.0.1",
         "--port", str(port), "--log-level", "warning"],
        cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    try:
        wait_for_server(base_url + "/api/status", process)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=os.getenv("CHROMIUM_PATH"), headless=True, args=["--no-sandbox"]
            )
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            page_errors = []
            console_errors = []
            request_failures = []
            page.on("pageerror", lambda error: page_errors.append(str(error)))
            page.on("console", lambda message: console_errors.append(message.text) if message.type == "error" else None)
            page.on("requestfailed", lambda request: request_failures.append({
                "url": request.url, "failure": request.failure
            }))
            saved_chat_id = "123e4567-e89b-12d3-a456-426614174000"
            second_chat_id = "123e4567-e89b-12d3-a456-426614174001"
            saved_messages = [
                {"role":"user","content":"Persisted user message"},
                {"role":"assistant","content":"","tool_calls":[
                    {"id":"call_seed_1","type":"function",
                     "function":{"name":"read_file","arguments":{"path":"README.md"}}}
                ]},
                {"role":"tool","tool_name":"read_file","tool_call_id":"call_seed_1",
                 "content":"Important tool output included in saved history"},
                {"role":"assistant","content":"Persisted assistant answer"},
            ]
            page.add_init_script(
                "try { localStorage.setItem('goks-current-chat', " + json.dumps(saved_chat_id) + "); } catch (_) {}"
                "window.__goksClipboard='';window.__goksShared='';"
                "window.GoksNativeClipboard={"
                "copyText:(value)=>{window.__goksClipboard=String(value);return true;},"
                "readText:()=>window.__goksClipboard||'',"
                "shareText:(value)=>{window.__goksShared=String(value);return true;}"
                "};"
            )
            def mock_chat_history(route):
                request = route.request
                path = request.url.split("?",1)[0].rstrip("/")
                query = request.url.split("?",1)[1] if "?" in request.url else ""
                if request.method == "GET" and path.endswith("/api/chats"):
                    offset = 40 if "offset=40" in query else 0
                    rows = (
                        [{"id":saved_chat_id,"title":"Saved history regression","updated":2}] +
                        [{"id":f"mock-chat-{index:04d}","title":f"Older history {index}","updated":1}
                         for index in range(39)]
                        if offset == 0 else
                        [{"id":second_chat_id,"title":"Second history page","updated":0}]
                    )
                    route.fulfill(status=200,content_type="application/json",
                                  body=json.dumps({"items":rows,"has_more":offset==0,
                                                   "limit":40,"offset":offset}))
                elif request.method == "GET" and path.endswith("/api/chats/"+saved_chat_id):
                    route.fulfill(status=200,content_type="application/json",body=json.dumps(saved_messages))
                elif request.method == "GET" and path.endswith("/api/chats/"+second_chat_id):
                    route.fulfill(status=200,content_type="application/json",body=json.dumps([
                        {"role":"user","content":"Second saved conversation"}
                    ]))
                elif request.method == "DELETE":
                    route.fulfill(status=200,content_type="application/json",body="{}")
                else:
                    route.fulfill(status=404,content_type="application/json",body=json.dumps({"error":"Mock chat not found"}))
            page.route("**/api/chats**",mock_chat_history)

            page.goto(base_url, wait_until="domcontentloaded", timeout=60000)
            page.get_by_text("Persisted user message").wait_for(timeout=10000)
            if not page.locator("#chats .chat-load-more").is_visible():
                raise AssertionError("Saved conversation history did not expose its next page.")
            page.locator("#chats .chat-load-more").click()
            page.get_by_role("button",name="Second history page").wait_for(timeout=10000)
            page.locator(".msg.user .msg-actions button").first.click()
            if page.evaluate("window.__goksClipboard").find("Persisted user message") < 0:
                raise AssertionError("Copy message did not use the clipboard bridge.")
            page.locator("#copy-chat").click()
            copied_chat = page.evaluate("window.__goksClipboard")
            if not all(value in copied_chat for value in (
                "Persisted user message","Persisted assistant answer","Important tool output included in saved history"
            )):
                raise AssertionError("Copy chat omitted messages or tool output.")
            page.locator(".msg.user .msg-actions .share-message").first.click()
            if page.evaluate("window.__goksShared").find("Persisted user message") < 0:
                raise AssertionError("Share message did not use the native sharing bridge.")
            page.locator("#share-chat").click()
            shared_chat = page.evaluate("window.__goksShared")
            if not all(value in shared_chat for value in (
                "Persisted user message","Persisted assistant answer","Important tool output included in saved history"
            )):
                raise AssertionError("Share chat omitted messages or tool output.")
            page.evaluate("window.__goksClipboard='Pasted clipboard regression text';")
            page.locator("#paste").click()
            if "Pasted clipboard regression text" not in page.locator("#input").input_value():
                raise AssertionError("Paste did not read text through the clipboard bridge.")
            page.reload(wait_until="domcontentloaded")
            page.get_by_text("Persisted assistant answer").wait_for(timeout=10000)
            if page.locator("#chats .chatrow.on").count() != 1:
                raise AssertionError("The selected conversation did not survive a page reload.")
            page.evaluate("localStorage.setItem('goks-theme','light');document.documentElement.dataset.theme='light';")
            page.locator("#theme-toggle").click()
            if page.locator("html").get_attribute("data-theme") != "dark":
                raise AssertionError("The theme control did not switch the app to dark mode.")
            if page.locator("#theme-toggle").get_attribute("aria-pressed") != "true":
                raise AssertionError("The dark theme control did not announce its state.")
            page.reload(wait_until="domcontentloaded")
            page.get_by_text("Persisted assistant answer").wait_for(timeout=10000)
            if page.locator("html").get_attribute("data-theme") != "dark":
                raise AssertionError("The selected dark theme did not survive a page reload.")
            page.locator("#theme-toggle").click()
            if page.locator("html").get_attribute("data-theme") != "light":
                raise AssertionError("The theme control did not switch back to light mode.")
            page.screenshot(path=str(ARTIFACTS / "main-chat-desktop.png"), full_page=True)
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(260)
            page.screenshot(path=str(ARTIFACTS / "main-chat-phone.png"), full_page=True)
            menu = page.locator("#mobile-menu-toggle")
            menu.wait_for(state="visible", timeout=10000)
            menu.click()
            page.wait_for_function("() => document.querySelector('#app-rail')?.classList.contains('mobile-open')")
            page.wait_for_timeout(260)
            if menu.get_attribute("aria-expanded") != "true":
                raise AssertionError("Mobile navigation did not announce its expanded state.")
            page.screenshot(path=str(ARTIFACTS / "mobile-navigation-open.png"), full_page=True)
            page.keyboard.press("Escape")
            page.wait_for_function("() => !document.querySelector('#app-rail')?.classList.contains('mobile-open')")
            page.wait_for_timeout(260)
            if menu.get_attribute("aria-expanded") != "false":
                raise AssertionError("Escape did not close the mobile navigation accessibly.")
            menu.click()
            page.locator("#new").click()
            page.wait_for_function("() => !document.querySelector('#app-rail')?.classList.contains('mobile-open')")
            page.wait_for_timeout(260)
            page.set_viewport_size({"width": 1440, "height": 1000})

            endpoints = {
                "components": ("/api/design/components", 47),
                "templates": ("/api/design/templates", 24),
                "presets": ("/api/design/presets", 5),
                "patterns": ("/api/design/patterns", 12),
                "references": ("/api/design/references", 9),
            }
            data = {}
            for key, (route, minimum) in endpoints.items():
                response = page.request.get(base_url + route)
                if response.status != 200:
                    raise AssertionError(f"{route} returned HTTP {response.status}")
                rows = as_list(response.json(), key)
                if len(rows) < minimum:
                    raise AssertionError(f"{route} returned {len(rows)} items; expected at least {minimum}")
                data[key] = rows
                print(f"{route}: {len(rows)} records.")

            templates = data["templates"]
            expected_new_templates = {
                "wallet-card-management", "saas-project-workspace",
                "commerce-checkout-review", "mobile-onboarding-flow",
                "developer-console-dashboard", "desktop-app-settings",
                "api-status-monitor", "analytics-reporting-dashboard",
            }
            present_templates = {item.get("name") for item in templates}
            if not expected_new_templates.issubset(present_templates):
                raise AssertionError("The responsive software, dashboard, checkout and onboarding templates were not all registered.")
            preview_page = browser.new_page(viewport={"width": 375, "height": 900})
            for template in templates:
                name = template.get("name")
                if not name:
                    raise AssertionError("A template record is missing its name.")
                response = page.request.get(
                    base_url + f"/api/design/templates/{name}/preview?theme=light"
                )
                if response.status != 200:
                    raise AssertionError(f"Template preview {name} returned HTTP {response.status}")
                rendered = response.text()
                if len(rendered) < 300 or "<html" not in rendered.lower():
                    raise AssertionError(f"Template preview {name} returned incomplete HTML.")
                for width in (375, 768, 1440):
                    check_template_layout(preview_page, name, rendered, width)
            preview_page.close()
            print(f"All {len(templates)} templates rendered at phone, tablet and desktop widths.")

            page.locator("#libBtn").click()
            page.locator("#lib-list button").first.wait_for(timeout=30000)
            page.wait_for_function(
                "() => document.querySelector('#lib-detail')?.textContent.trim().length > 0",
                timeout=30000,
            )
            check_page_geometry(page, "Design library desktop")
            page.screenshot(path=str(ARTIFACTS / "design-library-desktop.png"), full_page=True)

            for button_id in ("lib-components", "lib-templates", "lib-themes", "lib-patterns", "lib-references", "lib-images"):
                page.locator("#" + button_id).click()
                page.wait_for_timeout(180)
                if not page.locator("#lib-list button").count():
                    raise AssertionError(f"Design library tab {button_id} did not populate its list.")

            if "Image library" not in page.locator("#lib-detail").inner_text():
                raise AssertionError("Design Library image tab did not render its image discovery panel.")
            page.set_viewport_size({"width": 375, "height": 900})
            check_page_geometry(page, "Design library Images phone")
            page.set_viewport_size({"width": 1440, "height": 1000})
            mock_image = {
                "provider": "openverse", "query": "mock product photo", "configured": True, "total": 1,
                "results": [{
                    "id": "mock-photo-1", "provider": "openverse", "title": "Mock product photograph",
                    "creator": "Goks QA", "creator_url": "https://example.org/creator",
                    "source_url": "https://openverse.org/image/mock-photo-1",
                    "src": "https://images.example/mock-product.jpg",
                    "thumbnail": "https://images.example/mock-product-thumb.jpg",
                    "license": "BY 4.0", "license_url": "https://creativecommons.org/licenses/by/4.0/",
                    "attribution": "Mock product photograph by Goks QA"
                }]
            }
            page.route("**/api/design/assets/search?*", lambda route: route.fulfill(
                status=200, content_type="application/json", body=json.dumps(mock_image)))
            page.locator("#lib-search").fill("mock product photo")
            page.locator("#lib-detail").get_by_role("button", name="Search images").click()
            page.locator("#lib-detail").get_by_role("button", name="Use in Visual Studio").wait_for(timeout=10000)
            page.evaluate("""() => {
              window.__goksImageInsertEvents = [];
              document.addEventListener("goks-insert-image", event => {
                window.__goksImageInsertEvents.push({
                  src: event.detail?.src || "",
                  provider: event.detail?.provider || ""
                });
              });
            }""")
            page.locator("#lib-detail").get_by_role("button", name="Use in Visual Studio").click()
            page.wait_for_timeout(500)
            image_debug = page.evaluate("""() => ({
              events: window.__goksImageInsertEvents || [],
              studioHidden: document.querySelector("#studio")?.hidden,
              selectedImageInCanvas: document.querySelector("#studio-frame")?.srcdoc.includes("https://images.example/mock-product.jpg"),
              generatedHtml: document.querySelector("#studio-html-code")?.value || "",
              sourceStatus: document.querySelector("#studio-source-preview-status")?.textContent || ""
            })""")
            if "https://images.example/mock-product.jpg" not in image_debug["generatedHtml"]:
                raise AssertionError("Design-library image did not reach generated HTML: " + json.dumps({
                    "events": image_debug["events"],
                    "studioHidden": image_debug["studioHidden"],
                    "selectedImageInCanvas": image_debug["selectedImageInCanvas"],
                    "codeLength": len(image_debug["generatedHtml"]),
                    "sourceStatus": image_debug["sourceStatus"],
                    "pageErrors": page_errors,
                    "consoleErrors": console_errors[-15:],
                    "requestFailures": request_failures[-15:],
                    "scriptSources": page.locator("script[src]").evaluate_all("(nodes) => nodes.map(node => node.src)"),
                }))
            page.locator("#libBtn").click()
            page.locator("#lib-references").click()
            page.locator("#lib-search").fill("mit")
            if not page.locator("#lib-list button").count():
                raise AssertionError("Open-source reference search for 'mit' returned no matches.")
            page.locator("#lib-search").fill("")

            page.locator("#lib-templates").click()
            page.locator("#lib-list button").first.click()
            frame = page.frame_locator("#lib-detail iframe")
            frame.locator("body").wait_for(timeout=30000)
            page.set_viewport_size({"width": 375, "height": 900})
            page.wait_for_timeout(150)
            check_page_geometry(page, "Design library phone")

            for size, expected in (("phone", 360), ("tablet", 768)):
                page.locator(f'.seg[aria-label="Preview size"] button[data-v="{size}"]').click()
                page.wait_for_timeout(150)
                actual = frame.locator("body").evaluate("() => window.innerWidth")
                if actual != expected:
                    raise AssertionError(
                        f"{size.title()} preview reports {actual}px; expected {expected}px."
                    )
                check_page_geometry(page, f"{size.title()} preview panel")
            page.screenshot(path=str(ARTIFACTS / "design-library-phone-tablet-preview.png"), full_page=True)

            page.locator('.seg[aria-label="Preview theme"] button[data-v="dark"]').click()
            page.wait_for_timeout(120)
            page.locator('.seg[aria-label="Preview theme"] button[data-v="light"]').click()
            page.set_viewport_size({"width": 768, "height": 900})
            check_page_geometry(page, "Design library tablet")
            page.set_viewport_size({"width": 1440, "height": 1000})
            page.locator('.seg[aria-label="Preview size"] button[data-v="desktop"]').click()
            page.wait_for_timeout(150)
            check_page_geometry(page, "Design library desktop after theme and size switching")
            page.screenshot(path=str(ARTIFACTS / "design-library-desktop-preview.png"), full_page=True)
            page.locator("#lib-detail").get_by_role("button", name="Continue with AI").wait_for(timeout=10000)
            page.locator("#lib-detail").get_by_role("button", name="Continue with AI").click()
            if "template:" not in page.locator("#input").input_value():
                raise AssertionError("Page template did not hand off its template reference to the AI chat.")
            page.locator("#libBtn").click()

            mock_agents = {
                "status": "completed", "roles_requested": ["planner", "tester"],
                "parallel_limit": 2, "elapsed_seconds": 0.8, "completed": 2, "failed": 0,
                "results": [
                    {"role": "planner", "title": "Product and technical planner", "model": "qa-model",
                     "status": "completed", "elapsed_seconds": 0.4, "result": "Findings\\nRecommended actions\\nRisks and validation"},
                    {"role": "tester", "title": "QA and test engineer", "model": "qa-model",
                     "status": "completed", "elapsed_seconds": 0.4, "result": "Findings\\nAdd browser regression coverage."},
                ],
                "execution_boundary": "Advisory outputs only. No file or shell access."
            }
            def mock_task_route(route):
                method = route.request.method
                url = route.request.url.rstrip("/")
                if method == "POST":
                    queued = {
                        "id": "mock-browser-task", "task": "Review the responsive storefront editor and its QA coverage.",
                        "status": "queued", "roles_requested": ["planner", "tester"],
                        "progress": {"finished": 0, "total": 2}, "message": "Queued for browser regression.",
                    }
                    route.fulfill(status=202, content_type="application/json", body=json.dumps(queued))
                elif url.endswith("/api/subagents/tasks"):
                    listing = [{
                        "id": "mock-browser-task", "task": "Review the responsive storefront editor and its QA coverage.",
                        "status": "completed", "roles_requested": ["planner", "tester"],
                        "progress": {"finished": 2, "total": 2}, "completed": 2, "failed": 0,
                        "message": "Browser mock task completed.",
                    }]
                    route.fulfill(status=200, content_type="application/json", body=json.dumps(listing))
                else:
                    route.fulfill(status=200, content_type="application/json", body=json.dumps({
                        **mock_agents, "id": "mock-browser-task",
                        "task": "Review the responsive storefront editor and its QA coverage.",
                        "progress": {"finished": 2, "total": 2},
                    }))
            page.route("**/api/subagents/tasks**", mock_task_route)
            help_settings = page.locator("details.rail-help")
            if not help_settings.evaluate("(node) => node.open"):
                help_settings.locator("summary").click()
            page.locator("#brainBtn").click()
            page.locator("#tab-subagents").click()
            page.locator("#agents-task").fill("Review the responsive storefront editor and its QA coverage.")
            page.locator("#agents-run").click()
            page.wait_for_function(
                "() => document.querySelectorAll('#agents-results .subagent-card').length === 2",
                timeout=10000,
            )
            mock_model_test = {
                "status": "ready", "ready": 2, "failed": 0, "models_checked": 1,
                "elapsed_seconds": 0.15, "message": "Live model smoke-test response.",
                "results": [
                    {"role": "planner", "title": "Product and technical planner", "model": "qa-model",
                     "status": "ready", "response": "READY", "elapsed_seconds": 0.1,
                     "shared_model_probe": True},
                    {"role": "tester", "title": "QA and test engineer", "model": "qa-model",
                     "status": "ready", "response": "READY", "elapsed_seconds": 0.1,
                     "shared_model_probe": True},
                ],
            }
            page.route("**/api/subagents/test", lambda route: route.fulfill(
                status=200, content_type="application/json", body=json.dumps(mock_model_test)))
            page.locator("#agents-test-models").click()
            page.wait_for_function(
                "() => document.querySelectorAll('#agents-results .subagent-card').length === 2 && document.querySelector('#agents-results .subagent-summary')?.textContent.includes('LIVE MODEL TEST')",
                timeout=10000,
            )
            if "READY" not in page.locator("#agents-results").inner_text():
                raise AssertionError("Live model diagnostics did not display specialist generation results.")
            if not page.locator("#agents-send").is_visible():
                raise AssertionError("A completed specialist report lost its chat handoff after model diagnostics.")
            page.locator("#agents-send").click()
            if "SPECIALIST OUTPUTS" not in page.locator("#input").input_value():
                raise AssertionError("Sub-agent findings were not placed in the main chat composer.")

            if page.locator("#studio").is_hidden():
                page.locator("#studioBtn").click()
            page.locator("#studio-new").click()
            page.locator("#studio-start").wait_for(state="visible", timeout=15000)
            page.locator("#studio-add-heading").click()
            page.locator("#studio-frame").wait_for(state="visible", timeout=15000)
            page.locator("#studio-add-section").click()
            page.locator("#studio-add-copy").click()
            canvas_body = page.frame_locator('#studio-frame').locator('body')
            canvas_body.locator('[data-studio-type="paragraph"]').wait_for()
            if r"\n" in canvas_body.inner_text():
                raise AssertionError("Canvas contains literal newline escapes between layers")
            zoom_options = page.locator("details.studio-advanced")
            if not zoom_options.evaluate("(node) => node.open"):
                zoom_options.locator("summary").click()
            zoom_slider = page.locator("#studio-zoom")
            zoom_slider.focus()
            zoom_slider.press("ArrowRight")
            zoom_slider.press("ArrowRight")
            if page.locator("#studio-zoom-value").inner_text() != "120%":
                raise AssertionError("Canvas zoom control did not update its percentage indicator.")
            page.locator("#studio-zoom-fit").click()
            if page.locator("#studio-zoom-value").inner_text() != "100%":
                raise AssertionError("Fit canvas did not reset the zoom to 100%.")
            page.locator("[data-studio-align=right]").click()
            page.wait_for_function("() => document.querySelector('#studio-html-code')?.value.includes('text-align:right')")
            page.locator("[data-studio-align=center]").click()
            page.locator("#studio-toggle-grid").click()
            if page.locator("#studio-toggle-grid").get_attribute("aria-pressed") != "false":
                raise AssertionError("Canvas grid visibility control did not toggle off.")
            page.locator("#studio-toggle-grid").click()
            templates = page.request.get(base_url + "/api/design/templates").json()
            approved_template = next((item for item in templates if item.get("status") == "approved"), None)
            if not approved_template:
                raise AssertionError("No approved page template was available for Studio insertion.")
            template_detail = page.request.get(base_url + "/api/design/templates/" + approved_template["name"]).json()
            library_panel = page.locator("details.studio-library-panel")
            if not library_panel.evaluate("(node) => node.open"):
                library_panel.locator("summary").click()
            page.locator("#studio-template-select").select_option(approved_template["name"])
            page.locator("#studio-insert-template").click()
            page.wait_for_function(
                "() => document.querySelector('#studio-html-code')?.value.includes('studio-library-template')",
                timeout=10000,
            )
            if template_detail.get("html", "")[:40] not in page.locator("#studio-html-code").input_value():
                raise AssertionError("The approved template HTML was not inserted into the canvas export.")
            components = page.request.get(base_url + "/api/design/components").json()
            approved_component = next((item for item in components if item.get("status") == "approved"), None)
            if not approved_component:
                raise AssertionError("No approved design-system component was available for Studio insertion.")
            component_detail = page.request.get(base_url + "/api/design/components/" + approved_component["name"]).json()
            page.locator("#studio-library-component-select").select_option(approved_component["name"])
            page.locator("#studio-insert-library-component").click()
            page.wait_for_function(
                "() => document.querySelector('#studio-html-code')?.value.includes('studio-library-component')",
                timeout=10000,
            )
            if component_detail.get("html", "")[:40] not in page.locator("#studio-html-code").input_value():
                raise AssertionError("The approved design-system component HTML was not inserted into the canvas export.")
            export_menu = page.locator("details.studio-export-menu")
            if not export_menu.evaluate("(node) => node.open"):
                export_menu.locator("summary").click()
            if not page.locator("#studio-export-react").is_visible():
                raise AssertionError("React/Vite export control is missing.")
            if page.locator("#studio-layers .studio-layer-row").count() != 5:
                raise AssertionError("The Studio layer panel did not show the three native layers and two approved library blocks.")
            canvas = page.frame_locator("#studio-frame")
            canvas_heading = canvas.locator('[data-studio-type="heading"]')
            canvas_section = canvas.locator('[data-studio-type="section"]')
            canvas_heading.evaluate("""source => {
              const target = source.ownerDocument.querySelector('[data-studio-type="section"]');
              if (!target) throw new Error("The section drop target is missing from the preview.");
              const transfer = new DataTransfer();
              source.dispatchEvent(new DragEvent("dragstart", {
                bubbles: true, cancelable: true, dataTransfer: transfer
              }));
              target.dispatchEvent(new DragEvent("dragover", {
                bubbles: true, cancelable: true, dataTransfer: transfer
              }));
              target.dispatchEvent(new DragEvent("drop", {
                bubbles: true, cancelable: true, dataTransfer: transfer
              }));
              source.dispatchEvent(new DragEvent("dragend", {
                bubbles: true, cancelable: true, dataTransfer: transfer
              }));
            }""")
            page.wait_for_function(
                "() => document.querySelectorAll('#studio-layers .studio-layer-children .studio-layer-row').length >= 2",
                timeout=10000,
            )
            section_layer = page.locator("#studio-layers .studio-layer-name").filter(
                has_text="Add a section headline or supporting copy"
            )
            section_layer.click()
            page.locator("#studio-component-name").fill("QA Hero Component")
            page.locator("#studio-save-component").click()
            page.wait_for_function(
                "() => document.querySelector('#studio-component-list')?.innerText.includes('QA Hero Component')",
                timeout=10000,
            )
            page.locator("#studio-component-list").get_by_role("button", name="Insert").click()
            if "QA Hero Component" not in page.locator("#studio-notice").inner_text():
                raise AssertionError("The reusable component was not inserted into the active design.")
            if "<section" not in page.locator("#studio-html-code").input_value() or "Your next headline" not in page.locator("#studio-html-code").input_value():
                raise AssertionError("Nested layer HTML was not generated correctly.")

            code_details = page.locator(".studio-code details").first
            if not code_details.get_attribute("open"):
                code_details.locator("summary").click()
            if not page.locator("#studio-html-code").is_visible():
                raise AssertionError("The default HTML source tab is not visible.")
            page.locator('[data-code-file="studio-js-code"]').click()
            if not page.locator("#studio-js-code").is_visible():
                raise AssertionError("The JavaScript source tab did not open.")
            if page.locator('[data-code-file="studio-js-code"]').get_attribute("aria-selected") != "true":
                raise AssertionError("The selected source tab did not expose its active state.")
            page.locator('[data-code-file="studio-html-code"]').click()
            if page.locator("#studio-html-code").evaluate("(node)=>node.closest('.studio-editor-shell')?.querySelector('.goks-syntax-tag')?.textContent") is None:
                raise AssertionError("The HTML editor did not render offline syntax highlighting.")
            if page.locator("#studio-html-code").evaluate("(node)=>node.closest('.studio-editor-shell')?.querySelector('.studio-line-numbers')?.textContent") is None:
                raise AssertionError("The code editor is missing line numbers.")
            source_html = page.locator("#studio-html-code").input_value()
            original_size = page.viewport_size
            page.set_viewport_size({"width": 390, "height": 844})
            for width in (375, 768, 1280):
                page.locator(f'[data-source-preview-width="{width}"]').click()
                frame = page.locator('#studio-source-frame')
                if frame.evaluate('(el) => el.clientWidth') != width:
                    raise AssertionError(f"Incorrect breakpoint: {width}")
                if not frame.evaluate('''el => {
                    const panel = el.closest('.studio-source-preview');
                    const rect = el.getBoundingClientRect();
                    return rect.width > 0 && rect.width <= panel.clientWidth + 1 &&
                           panel.scrollWidth <= panel.clientWidth + 1;
                }'''):
                    raise AssertionError(f"Source preview overflows at {width}px")
            page.set_viewport_size(original_size)
            if "data-goks-node-id" not in source_html or "Your next headline" not in source_html:
                raise AssertionError("Generated source is missing stable visual element IDs.")
            page.locator("#studio-html-code").fill(source_html.replace("Your next headline", "QA source heading", 1))
            source_frame = page.frame_locator("#studio-source-frame")
            source_frame.get_by_text("QA source heading").wait_for(timeout=10000)
            page.locator('[data-code-file="studio-css-code"]').click()
            page.locator("#studio-css-code").fill("body{color:#17232b;background:#ffffff;}")
            page.locator("#studio-format-css").click()
            if "body {" not in page.locator("#studio-css-code").input_value():
                raise AssertionError("The CSS formatter did not format the edited stylesheet.")
            page.locator("#studio-source-preview-reload").click()
            if "Live preview updated" not in page.locator("#studio-source-preview-status").inner_text():
                raise AssertionError("The live preview refresh control did not update its status.")
            page.locator('[data-code-file="studio-js-code"]').click()
            page.locator("#studio-js-code").fill(
                "document.body.insertAdjacentHTML('beforeend', \"<p id='goks-live-js-proof'>JavaScript preview executed</p>\");"
            )
            source_frame.locator("#goks-live-js-proof").wait_for(timeout=10000)
            if source_frame.locator("#goks-live-js-proof").inner_text() != "JavaScript preview executed":
                raise AssertionError("Edited JavaScript did not execute inside the isolated live preview.")
            page.locator("#studio-apply-source").click()
            canvas = page.frame_locator("#studio-frame")
            canvas.get_by_text("QA source heading").wait_for(timeout=10000)
            synced_heading = page.locator("#studio-layers .studio-layer-name").filter(has_text="QA source heading")
            synced_heading.click()
            content_field = page.locator("#studio-properties textarea, #studio-properties input[type=text]").first
            content_field.fill("QA visual synced back")
            page.locator("#studio-sync-visual-source").click()
            page.locator('[data-code-file="studio-html-code"]').click()
            synced_html = page.locator("#studio-html-code").input_value()
            if "QA visual synced back" not in synced_html:
                note_text = page.locator("#studio-note").inner_text() if page.locator("#studio-note").count() else "(no note)"
                property_value = page.locator("#studio-properties input[type=text]").first.input_value()
                raise AssertionError(
                    "Visual edits were not synchronised back into the source. "
                    f"note={note_text!r}, property={property_value!r}, "
                    f"source_contains_old={'QA source heading' in synced_html}, "
                    f"source_length={len(synced_html)}, source_start={synced_html[:700]!r}"
                )
            page.locator('[data-code-file="studio-js-code"]').click()
            if "JavaScript preview executed" not in page.locator("#studio-js-code").input_value() and "goks-live-js-proof" not in page.locator("#studio-js-code").input_value():
                raise AssertionError("Visual-to-source sync unexpectedly removed the user's JavaScript.")
            page.locator("#studio-layer-up").click()
            page.locator("#studio-layer-down").click()

            # Exercise the multi-page website model, page navigation and per-device editing.
            page.locator("#studio-page-add").click()
            page.wait_for_function("() => document.querySelectorAll('#studio-page-tabs .studio-page-tab').length === 2")
            if page.locator("#studio-page-tabs .studio-page-tab").nth(1).inner_text() != "Page 2":
                raise AssertionError("A newly added Studio page did not receive its own page tab.")
            page.locator("#studio-add-shape").click()
            page.locator("#studio-add-divider").click()
            page.wait_for_function("() => document.querySelectorAll('#studio-layers .studio-layer-row').length >= 2")
            layer_names = page.locator("#studio-layers .studio-layer-name").all_inner_texts()
            if "Shape" not in layer_names or "Divider" not in layer_names:
                raise AssertionError("The new shape and divider blocks were not added to the page layers.")
            page.locator('[data-studio-width="375"]').click()
            if page.locator(".studio-breakpoint-select").input_value() != "mobile":
                raise AssertionError("Phone preview did not switch Properties to phone-specific styles.")
            page.locator('[data-studio-width="768"]').click()
            if page.locator(".studio-breakpoint-select").input_value() != "tablet":
                raise AssertionError("Tablet preview did not switch Properties to tablet-specific styles.")
            page.get_by_role("tab", name="Home").click()
            page.get_by_role("tab", name="Page 2").click()
            layer_names = page.locator("#studio-layers .studio-layer-name").all_inner_texts()
            if "Shape" not in layer_names or "Divider" not in layer_names:
                raise AssertionError("Switching pages discarded the previous page's visual layers.")
            reopened_page_source = page.locator("#studio-html-code").input_value()
            if "studio-shape" not in reopened_page_source or "studio-divider" not in reopened_page_source:
                raise AssertionError("Switching pages did not restore that page's saved HTML source.")
            page.locator("#studio-page-duplicate").click()
            page.wait_for_function("() => document.querySelectorAll('#studio-page-tabs .studio-page-tab').length === 3")
            page.once("dialog", lambda dialog: dialog.accept())
            page.locator("#studio-page-delete").click()
            page.wait_for_function("() => document.querySelectorAll('#studio-page-tabs .studio-page-tab').length === 2")
            page.locator('[data-studio-width="1280"]').click()
            check_studio_geometry(page, "Visual studio multi-page desktop")
            page.set_viewport_size({"width": 375, "height": 900})
            check_studio_geometry(page, "Visual studio multi-page phone")
            page.screenshot(path=str(ARTIFACTS / "visual-studio-multipage-phone.png"), full_page=True)
            page.set_viewport_size({"width": 1440, "height": 1000})
            page.locator('[data-studio-width="1280"]').click()

            react_design = {
                "id": "qa-react-design-0001",
                "title": "QA React storefront",
                "nodes": [
                    {"id": "qa-section-0001", "type": "section", "text": "Featured collection"},
                    {"id": "qa-heading-0001", "type": "heading", "text": "Designed to be used",
                     "parent_id": "qa-section-0001"},
                    {"id": "qa-product-0001", "type": "product", "text": "Product preview",
                     "alt": "Leather bag", "src": "https://images.example/leather-bag.jpg",
                     "provider": "openverse", "creator": "Goks QA",
                     "source_url": "https://openverse.org/image/qa",
                     "license": "BY 4.0",
                     "license_url": "https://creativecommons.org/licenses/by/4.0/",
                     "parent_id": "qa-section-0001"},
                ],
            }
            response = page.request.post(base_url + "/api/design/studio/export/react", data=react_design)
            if response.status != 200:
                raise AssertionError(f"React/Vite export returned HTTP {response.status}: {response.text()[:500]}")
            with tempfile.TemporaryDirectory(prefix="goks-react-vite-") as react_dir:
                with zipfile.ZipFile(io.BytesIO(response.body())) as generated:
                    required = {"package.json", "vite.config.js", "src/App.jsx",
                                "src/components/DesignBlocks.jsx", "src/styles.css"}
                    if not required.issubset(set(generated.namelist())):
                        raise AssertionError("React/Vite export is missing required project files.")
                    generated.extractall(react_dir)
                npm = shutil.which("npm")
                if not npm:
                    raise AssertionError("npm was not available to validate the generated React/Vite project.")
                install = subprocess.run(
                    [npm, "install", "--no-audit", "--no-fund"],
                    cwd=react_dir, capture_output=True, text=True, timeout=300,
                )
                if install.returncode:
                    raise AssertionError("Generated React/Vite npm install failed:\n" + install.stdout[-3000:] + install.stderr[-3000:])
                build = subprocess.run(
                    [npm, "run", "build"],
                    cwd=react_dir, capture_output=True, text=True, timeout=180,
                )
                if build.returncode:
                    raise AssertionError("Generated React/Vite production build failed:\n" + build.stdout[-3000:] + build.stderr[-3000:])
                if not (Path(react_dir) / "dist" / "index.html").is_file():
                    raise AssertionError("React/Vite build did not create dist/index.html.")
                print("React/Vite export: npm install and production build passed.")
            vue_design = {**react_design, "id": "qa-vue-design-0001", "title": "QA Vue storefront"}
            response = page.request.post(base_url + "/api/design/studio/export/vue", data=vue_design)
            if response.status != 200:
                raise AssertionError(f"Vue/Vite export returned HTTP {response.status}: {response.text()[:500]}")
            with tempfile.TemporaryDirectory(prefix="goks-vue-vite-") as vue_dir:
                with zipfile.ZipFile(io.BytesIO(response.body())) as generated:
                    names = set(generated.namelist())
                    required = {"package.json", "vite.config.js", "index.html",
                                "src/main.js", "src/App.vue", "src/styles.css"}
                    if not required.issubset(names):
                        raise AssertionError("Vue/Vite export is missing required project files.")
                    generated.extractall(vue_dir)
                npm = shutil.which("npm")
                if not npm:
                    raise AssertionError("npm was not available to validate the generated Vue/Vite project.")
                install = subprocess.run(
                    [npm, "install", "--no-audit", "--no-fund"],
                    cwd=vue_dir, capture_output=True, text=True, timeout=300,
                )
                if install.returncode:
                    raise AssertionError("Generated Vue/Vite npm install failed:\\n" + install.stdout[-3000:] + install.stderr[-3000:])
                build = subprocess.run(
                    [npm, "run", "build"],
                    cwd=vue_dir, capture_output=True, text=True, timeout=180,
                )
                if build.returncode:
                    raise AssertionError("Generated Vue/Vite production build failed:\\n" + build.stdout[-3000:] + build.stderr[-3000:])
                if not (Path(vue_dir) / "dist" / "index.html").is_file():
                    raise AssertionError("Vue/Vite build did not create dist/index.html.")
                print("Vue/Vite export: npm install and production build passed.")

            for width in (375, 768, 1440):
                page.set_viewport_size({"width": width, "height": 1000})
                page.wait_for_timeout(120)
                check_studio_geometry(page, f"Visual studio {width}px")
            page.set_viewport_size({"width": 1440, "height": 1000})
            page.screenshot(path=str(ARTIFACTS / "visual-studio-desktop.png"), full_page=True)
            page.locator("#studio-focus").click()
            page.wait_for_timeout(180)
            check_studio_geometry(page, "Visual studio focus canvas")
            page.screenshot(path=str(ARTIFACTS / "visual-studio-focus-preview.png"), full_page=True)
            page.locator("#studio-focus").click()
            page.wait_for_timeout(180)
            check_studio_geometry(page, "Visual studio panels restored")


            page.set_viewport_size({"width": 375, "height": 844})
            page.wait_for_timeout(180)
            check_studio_geometry(page, "Visual studio phone")
            page.screenshot(path=str(ARTIFACTS / "visual-studio-phone.png"), full_page=True)
            page.set_viewport_size({"width": 768, "height": 900})
            page.wait_for_timeout(180)
            check_studio_geometry(page, "Visual studio tablet")
            page.screenshot(path=str(ARTIFACTS / "visual-studio-tablet.png"), full_page=True)

            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(260)
            page.set_viewport_size({"width": 1440, "height": 1000})
            page.wait_for_timeout(180)
            page.locator("#govBtn").click()
            page.locator("#gov").wait_for(state="visible", timeout=10000)
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(260)
            page.screenshot(path=str(ARTIFACTS / "project-safety-phone.png"), full_page=True)
            geometry = page.evaluate("""() => ({
              width: document.documentElement.clientWidth,
              documentWidth: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth)
            })""")
            if geometry["documentWidth"] > geometry["width"] + 2:
                raise AssertionError("Project safety page overflows on phone: " + json.dumps(geometry))

            page.set_viewport_size({"width": 1440, "height": 1000})
            page.wait_for_timeout(180)
            page.locator("#brainBtn").click()
            page.locator("#pane-personality").wait_for(state="visible", timeout=10000)
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(260)
            page.screenshot(path=str(ARTIFACTS / "settings-personality-phone.png"), full_page=True)
            for tab in ("skills", "knowledge", "connections", "models", "tools", "subagents"):
                page.locator("#tab-" + tab).click()
                pane = page.locator("#pane-" + tab)
                pane.wait_for(state="visible", timeout=10000)
                geometry = page.evaluate("""() => ({
                  width: document.documentElement.clientWidth,
                  documentWidth: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
                  visiblePanes: [...document.querySelectorAll('.pane')].filter(node => getComputedStyle(node).display !== 'none').length
                })""")
                if geometry["documentWidth"] > geometry["width"] + 2:
                    raise AssertionError("Settings " + tab + " page overflows on phone: " + json.dumps(geometry))
                if geometry["visiblePanes"] != 1:
                    raise AssertionError("Settings tab " + tab + " did not isolate a single visible pane: " + json.dumps(geometry))
                page.screenshot(path=str(ARTIFACTS / ("settings-" + tab + "-phone.png")), full_page=True)
                if tab == "models":
                    details = page.locator("#resource-manager-details")
                    details.locator("summary").click()
                    if details.get_attribute("open") is None:
                        raise AssertionError("Resource manager did not expand from its summary row.")
                    page.screenshot(path=str(ARTIFACTS / "settings-models-resource-manager-expanded.png"), full_page=True)
                if tab == "subagents":
                    if pane.locator("#agents-model").count() != 1:
                        raise AssertionError("Specialist local/online model selector is missing.")
                if tab == "connections":
                    for selector in ("#online-api-title", "#online-preset", "#online-api-mode", "#online-id", "#online-name",
                                     "#online-base", "#online-key", "#online-models", "#online-fetch-models", "#online-save", "#online-test"):
                        if pane.locator(selector).count() != 1:
                            raise AssertionError("Online provider control missing: " + selector)
                    if pane.locator("#online-preset option[value='xingchi']").count() != 1:
                        raise AssertionError("Xingchi provider preset is missing.")
                    for provider in ("gemini", "groq", "openrouter", "cerebras", "nvidia", "sambanova"):
                        if pane.locator("#online-preset option[value='" + provider + "']").count() != 1:
                            raise AssertionError("Free-tier provider preset is missing: " + provider)
                    if pane.locator("#online-api-mode option[value='responses']").count() != 1:
                        raise AssertionError("Responses API protocol option is missing.")

            page.set_viewport_size({"width": 1440, "height": 1000})
            page.locator("#tab-models").click()
            page.screenshot(path=str(ARTIFACTS / "settings-models-desktop.png"), full_page=True)

            model_store = page.locator("#pane-models")
            for selector in (
                "#resource-manager-details", "#resource-summary", "#store-hardware",
                "#store-recommended", "#store-installed", "#store-downloads",
                "#store-downloaded-models", "#resource-unload", "#resource-clean",
            ):
                if model_store.locator(selector).count() != 1:
                    raise AssertionError("Model store control missing: " + selector)
            page.locator("#resource-manager-details").evaluate("(node) => { node.open = true; }")
            page.screenshot(path=str(ARTIFACTS / "model-store-desktop.png"), full_page=True)
            page.locator("#store-downloaded-models").scroll_into_view_if_needed()
            page.screenshot(path=str(ARTIFACTS / "model-store-downloads-desktop.png"), full_page=True)

            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(180)
            model_geometry = page.evaluate("""() => ({
              width: document.documentElement.clientWidth,
              documentWidth: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth)
            })""")
            if model_geometry["documentWidth"] > model_geometry["width"] + 2:
                raise AssertionError("Model store overflows on phone: " + json.dumps(model_geometry))
            page.screenshot(path=str(ARTIFACTS / "model-store-phone.png"), full_page=True)
            page.locator("#store-downloaded-models").scroll_into_view_if_needed()
            page.screenshot(path=str(ARTIFACTS / "model-store-downloads-phone.png"), full_page=True)

            page.set_viewport_size({"width": 1440, "height": 1000})
            page.locator("#tab-connections").click()
            page.screenshot(path=str(ARTIFACTS / "settings-connections-desktop.png"), full_page=True)
            page.locator("#dclose").click()
            page.locator("#new").click()
            page.screenshot(path=str(ARTIFACTS / "main-chat-desktop-final.png"), full_page=True)

            browser.close()
            if page_errors:
                raise AssertionError("Browser JavaScript errors:\n" + "\n".join(page_errors))
        print("Browser smoke test passed: all tabs, template previews, theme switching and responsive widths.")
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
        if process.stdout:
            log = process.stdout.read()
            if process.returncode not in (0, -15, 143) and log.strip():
                print("Goks server output:\n" + log, file=sys.stderr)


if __name__ == "__main__":
    main()
