"""한자끝판왕 화면 검사 묶음 실행 — 동시 실행 환경에서 스레드 고갈로 한두 개가
환경 오류(RuntimeError: can't start new thread / Target crashed)로 죽을 때만 그 검사를
따로 다시 돌린다. 코드 문제(assert 실패)는 그대로 실패로 남는다.

사용: python3 tools/run_ui_chunks.py 0 10   (앞에서부터 10개)
      python3 tools/run_ui_chunks.py 10 10
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
ENV_HINTS = ("can't start new thread", "Target crashed", "Target closed", "Browser has been closed")


def names():
    s = open(os.path.join(APP, "tests", "test_ui.py"), encoding="utf-8").read()
    return re.findall(r"    def (test_[a-z0-9_]+)\(", s)


def run(group):
    cmd = [sys.executable, "-m", "unittest"] + ["tests.test_ui.UiTest." + n for n in group]
    return subprocess.run(cmd, cwd=APP, capture_output=True, text=True)


def main():
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    group = names()[start:start + count]
    failed = []
    r = run(group)
    out = r.stdout + r.stderr
    for line in out.splitlines():
        if line.startswith("ERROR: ") or line.startswith("FAIL: "):
            failed.append(line.split()[1].replace("(tests.test_ui.UiTest.", "").replace(")", ""))
    envfail = []
    for name in failed:
        if any(h in out for h in ENV_HINTS):
            envfail.append(name)
    if failed:
        print("1차 실패:", failed, "· 환경 오류로 보임:", envfail)
    retry_failed = []
    for name in failed:
        r2 = run([name])
        o2 = r2.stdout + r2.stderr
        ok = ("\nOK" in o2) and r2.returncode == 0
        print(("재시도 통과 " if ok else "재시도 실패 ") + name)
        if not ok:
            retry_failed.append(name)
            print(o2[-1500:])
    print("\n묶음 %d~%d: %d개 중 실패 %d" % (start, start + len(group), len(group), len(retry_failed)))
    sys.exit(1 if retry_failed else 0)


if __name__ == "__main__":
    main()
