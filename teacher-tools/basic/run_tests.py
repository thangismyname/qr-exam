"""Chạy mọi bài kiểm tra: ../../qr-exam-basic/.venv/bin/python run_tests.py"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1] / "qr-exam-basic"
env = {**os.environ, "PYTHONPATH": f"{APP}{os.pathsep}{HERE}"}  # dùng code của app + make_test_data

failed = []
for test in sorted((HERE / "tests").glob("test_*.py")):
    r = subprocess.run([sys.executable, str(test)], env=env, capture_output=True, text=True)  # mỗi test 1 tiến trình: dữ liệu riêng
    ok = r.returncode == 0
    print(("✅ " if ok else "❌ ") + test.name)
    if not ok:
        failed.append(test.name)
        print(r.stdout[-2000:], r.stderr[-2000:])
sys.exit(1 if failed else 0)
