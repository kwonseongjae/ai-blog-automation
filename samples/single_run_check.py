"""예약 작업 중복 실행 방지: 잠금 방식 세 가지가 정상 종료와 강제 종료에서 어떻게 다른지 확인한다."""
import fcntl
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def exists_lock(path):
    if path.exists():
        return False
    path.write_text(str(os.getpid()))
    return True


def flock_lock(path):
    handle = open(path, "a")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    globals()["_keep"] = handle  # 파일을 닫으면 잠금도 풀린다
    return True


def pid_lock(path, max_hold=420):
    """이미 있으면 주인이 살아 있는지, 너무 오래 잡고 있는지 본다."""
    for _ in range(2):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            info = json.loads(path.read_text())
            alive = Path(f"/proc/{info['pid']}").exists()
            if alive and time.time() - info["ts"] <= max_hold:
                return False
            path.unlink()
            continue
        os.write(fd, json.dumps({"pid": os.getpid(), "ts": time.time()}).encode())
        os.close(fd)
        return True
    return False


LOCKS = {"파일 있는지 확인": exists_lock, "flock": flock_lock, "PID와 시각 기록": pid_lock}


def child(name, path):
    ok = LOCKS[name](Path(path))
    print("시작" if ok else "이미 실행 중", flush=True)
    if ok:
        time.sleep(30)


def start(name, path):
    process = subprocess.Popen([sys.executable, __file__, name, str(path)], stdout=subprocess.PIPE, text=True)
    return process, process.stdout.readline().strip()


def main():
    with tempfile.TemporaryDirectory() as folder:
        for index, name in enumerate(LOCKS):
            path = Path(folder) / f"{index}.lock"
            first, a = start(name, path)
            second, b = start(name, path)
            first.send_signal(signal.SIGKILL)
            first.wait()
            third, c = start(name, path)
            print(f"{name}: 첫 실행={a} / 겹친 실행={b} / 강제 종료 뒤 다시={c}")
            for process in (second, third):
                process.kill()
                process.wait()
        path = Path(folder) / "stop.lock"
        first, _ = start("flock", path)
        first.send_signal(signal.SIGSTOP)
        second, b = start("flock", path)
        print(f"flock: 첫 실행이 죽지 않고 멈췄을 때={b}")
        for process in (first, second):
            process.kill()
            process.wait()


if __name__ == "__main__":
    child(*sys.argv[1:]) if len(sys.argv) == 3 else main()
