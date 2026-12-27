"""One-click: install, check the sandbox (saved to result.txt), start the app."""
import os, subprocess, sys, threading, webbrowser
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def sh(*a): return subprocess.run([sys.executable, *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
print("Installing... wait")
r = sh("-m", "pip", "install", "-r", "requirements.txt")
log = r.stdout[-1500:] + r.stderr[-1500:]
if r.returncode == 0:
    print("Checking sandbox... 1-2 minutes")
    s = sh("smoke.py"); log = s.stdout + s.stderr[-3000:]
    r = s
open("result.txt", "w", encoding="utf-8").write(log)
print(log)
if r.returncode:
    sys.exit("Problem. Send the file result.txt")
import requests, tms
d = requests.post(tms.BASE + "/v1/sandbox/tenants", json={"name": "local"}, timeout=30).json()
os.environ.update(TMS_API_KEY=next(v for k, v in d.items() if "key" in k), OPS_TOKEN="test123", EVAL_HOOKS="1", AUTO_POLL="1")
threading.Timer(4, webbrowser.open, ["http://localhost:8000"]).start()
print("App running. Token: test123. Keep this window open.")
subprocess.run([sys.executable, "-m", "uvicorn", "app:app"])
