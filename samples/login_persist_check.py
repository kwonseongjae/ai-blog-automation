"""Selenium에서 로그인 쿠키가 다음 실행까지 남는 조건을 로컬 서버로 확인한다. 실제 계정은 쓰지 않는다.

사용: python3 login_persist_check.py <크롬> [드라이버] [조건 일부]
"""
import http.server
import json
import subprocess
import sys
import tempfile
import threading
import time

from selenium import webdriver
from selenium.webdriver.chrome.service import Service

SETS = {"session": "session_login=yes; Path=/", "keep": "keep_login=yes; Path=/; Max-Age=2592000"}


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        if self.path == "/login":
            for value in SETS.values():
                self.send_header("Set-Cookie", value)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write((self.headers.get("Cookie") or "none").encode())

    def log_message(self, *_):
        pass


DRIVER = sys.argv[2] if len(sys.argv) > 2 else None  # 없으면 Selenium이 고른다


def browser(chrome, profile):
    options = webdriver.ChromeOptions()
    options.binary_location = chrome
    for arg in ("--headless=new", "--no-sandbox", "--disable-gpu"):
        options.add_argument(arg)
    if profile:
        options.add_argument(f"--user-data-dir={profile}")
    return webdriver.Chrome(options=options, service=Service(DRIVER))


def names(driver):
    return sorted(c["name"] for c in driver.get_cookies())


def trial(chrome, base, use_profile, close, wait=0):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        profile = folder if use_profile else None
        driver = browser(chrome, profile)
        driver.get(base + "/login")
        time.sleep(wait)
        if close == "강제 종료":
            subprocess.run(["pkill", "-9", "-f", f"user-data-dir={folder}"])
        try:
            driver.quit()
        except Exception:
            pass  # 이미 죽은 브라우저
        driver = browser(chrome, profile)
        driver.get(base + "/")
        left = names(driver)
        driver.quit()
        return left


def restore(chrome, base):
    """저장한 쿠키를 파일로 옮겨 새 브라우저에 넣는다."""
    driver = browser(chrome, None)
    driver.get(base + "/login")
    saved = json.dumps(driver.get_cookies())
    driver.quit()
    driver = browser(chrome, None)
    try:
        driver.add_cookie(json.loads(saved)[0])
        early = "성공"
    except Exception as error:
        early = type(error).__name__
    driver.get(base + "/")
    for cookie in json.loads(saved):
        driver.add_cookie(cookie)
    driver.get(base + "/")
    left = names(driver)
    driver.quit()
    return early, left


def main(chrome):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    cases = {
        "프로필 없음 + quit": (False, "quit"),
        "프로필 있음 + quit": (True, "quit"),
        "프로필 있음 + 바로 강제 종료": (True, "강제 종료"),
        "프로필 있음 + 40초 뒤 강제 종료": (True, "강제 종료", 40),
    }
    chosen = sys.argv[3] if len(sys.argv) > 3 else ""
    for label, args in cases.items():
        if chosen in label:
            print(label, "→", [trial(chrome, base, *args) for _ in range(1 if len(args) == 3 else 3)], flush=True)
    if chosen:
        return
    print("쿠키 옮기기 (페이지 열기 전, 연 뒤) →", restore(chrome, base))


if __name__ == "__main__":
    main(sys.argv[1])
