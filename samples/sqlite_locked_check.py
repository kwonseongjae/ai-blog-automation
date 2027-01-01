"""sqlite3 'database is locked'를 연결 두 개로 재현하고 해결책별 결과를 잰다. 임시 폴더만 쓴다."""
import sqlite3
import tempfile
import threading
import time
from pathlib import Path


def attempt(action):
    start = time.monotonic()
    try:
        result = action()
        text = "성공" if result is None else f"성공 {result}"
    except sqlite3.OperationalError as error:
        text = f"실패 {error}"
    return f"{text} ({time.monotonic() - start:.1f}초)"


def scenario(folder, name, mode, timeout, hold, write):
    path = Path(folder) / f"{name}.db"
    first = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
    first.execute(f"PRAGMA journal_mode={mode}")
    first.execute("CREATE TABLE t (n INTEGER)")
    first.execute("INSERT INTO t VALUES (1)")
    second = sqlite3.connect(path, isolation_level=None, timeout=timeout)
    first.execute("BEGIN EXCLUSIVE" if mode == "DELETE" else "BEGIN IMMEDIATE")
    first.execute("INSERT INTO t VALUES (2)")
    timer = threading.Timer(hold, lambda: first.execute("COMMIT"))
    timer.start()
    action = (lambda: second.execute("INSERT INTO t VALUES (3)") and None) if write else (
        lambda: second.execute("SELECT count(*) FROM t").fetchone()[0])
    print(f"{name}: {attempt(action)}")
    timer.join()
    first.close()
    second.close()


def upgrade(folder):
    """읽기로 시작한 트랜잭션이 쓰기로 바뀔 때는 기다리지 않고 바로 실패할 수 있다."""
    path = Path(folder) / "upgrade.db"
    a = sqlite3.connect(path, isolation_level=None)
    a.execute("PRAGMA journal_mode=WAL")
    a.execute("CREATE TABLE t (n INTEGER)")
    b = sqlite3.connect(path, isolation_level=None, timeout=5)
    b.execute("BEGIN")
    b.execute("SELECT count(*) FROM t").fetchone()
    a.execute("INSERT INTO t VALUES (1)")
    print("WAL, 읽기로 시작한 뒤 쓰기, timeout 5초:", attempt(lambda: b.execute("INSERT INTO t VALUES (2)") and None))
    b.execute("ROLLBACK")
    b.execute("BEGIN IMMEDIATE")
    print("BEGIN IMMEDIATE로 다시:", attempt(lambda: b.execute("INSERT INTO t VALUES (2)") and None))
    b.execute("COMMIT")


if __name__ == "__main__":
    print("sqlite", sqlite3.sqlite_version)
    with tempfile.TemporaryDirectory() as folder:
        scenario(folder, "기본 저널, timeout 0초, 쓰기", "DELETE", 0, 2, True)
        scenario(folder, "기본 저널, timeout 1초, 상대 2초, 쓰기", "DELETE", 1, 2, True)
        scenario(folder, "기본 저널, timeout 5초, 상대 2초, 쓰기", "DELETE", 5, 2, True)
        scenario(folder, "기본 저널, timeout 0초, 읽기", "DELETE", 0, 1, False)
        scenario(folder, "WAL, timeout 0초, 읽기", "WAL", 0, 1, False)
        scenario(folder, "WAL, timeout 0초, 쓰기", "WAL", 0, 1, True)
        upgrade(folder)
