"""UTF-8 JSON을 latin-1로 읽고 다시 쓰면 켤 때마다 커지는 과정을 재현한다. 임시 폴더만 쓴다."""
import json
import tempfile
from pathlib import Path

START = {"voice": "한국어 Español", "count": 1}


def wrong_rewrite(path):
    """어떤 도구가 encoding='latin1'로 읽고, 다른 프로그램이 UTF-8로 다시 저장하는 상황."""
    data = json.loads(path.read_text(encoding="latin1"))
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def right_rewrite(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def ascii_then_wrong(path):
    """잘못 읽는 도구를 고칠 수 없을 때: 먼저 ASCII 이스케이프로 바꿔 둔다."""
    data = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps(data), encoding="ascii")
    wrong_rewrite(path)


def run(rewrite, times=10):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "settings.json"
        path.write_text(json.dumps(START, ensure_ascii=False), encoding="utf-8")
        sizes = [path.stat().st_size]
        for _ in range(times):
            rewrite(path)
            sizes.append(path.stat().st_size)
        same = json.loads(path.read_text(encoding="utf-8")) == START
        return {"sizes": sizes, "same_text": same}


if __name__ == "__main__":
    for name in (wrong_rewrite, right_rewrite, ascii_then_wrong):
        print(name.__name__, json.dumps(run(name), ensure_ascii=False))
    print("한 번 잘못 읽으면:", json.loads(json.dumps(START, ensure_ascii=False).encode().decode("latin1"))["voice"][:12])
    print("ensure_ascii 기본값:", json.dumps({"이름": "성재"}))
    print("ensure_ascii=False:", json.dumps({"이름": "성재"}, ensure_ascii=False))
