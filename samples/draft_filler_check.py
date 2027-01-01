"""확장을 연습 페이지에서 실행해 확인한다. 사용: python3 draft_filler_check.py <크롬 경로>"""
import functools
import http.server
import json
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

EXT = Path(__file__).resolve().parent / "draft_filler_extension"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def main(chrome):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(EXT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as p, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        context = p.chromium.launch_persistent_context(profile, executable_path=chrome, headless=False, args=[
            "--headless=new", "--no-sandbox", f"--disable-extensions-except={EXT}", f"--load-extension={EXT}"])
        page = context.pages[0]
        page.goto(f"http://127.0.0.1:{server.server_port}/page.html")
        workers = context.service_workers
        if not workers:
            try:
                workers = [context.wait_for_event("serviceworker", timeout=6000)]
            except Exception:
                print("확장이 로드되지 않았습니다")
                context.close()
                return
        call = """async () => { const [tab] = await chrome.tabs.query({active: true, lastFocusedWindow: true});
            try { return await fillTab(tab.id); } catch (e) { return '오류: ' + e.message; } }"""
        print("activeTab만:", workers[0].evaluate(call))
        print("manifest:", json.dumps(workers[0].evaluate("chrome.runtime.getManifest().permissions")))
        print("화면:", page.locator("#title").input_value(), "/", page.locator("#editor p").all_inner_texts(), "/", page.locator("#state").inner_text())
        context.close()


if __name__ == "__main__":
    main(sys.argv[1])
