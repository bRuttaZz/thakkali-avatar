"""Run every curl example in docs/curl.md against a running service and check the HTTP codes."""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs" / "curl.md"
URL = "http://localhost:5055"
SECRET = os.environ.get("THAKKALI_SECRET", "")
AUTH = {"Authorization": f"Bearer {SECRET}"} if SECRET else {}
# the doc's examples leave out the token; add it to every curl
CURL = 'curl() { command curl -H "Authorization: Bearer $THAKKALI_SECRET" "$@"; }; ' if SECRET else ""


def status():
    time.sleep(0.2)  # let the animator apply queued commands (one frame)
    return json.load(urllib.request.urlopen(urllib.request.Request(f"{URL}/status", headers=AUTH)))


def sh(cmd):
    return subprocess.run(["sh", "-c", CURL + cmd], capture_output=True, text=True)


def main():
    failures = 0
    sections = re.split(r"^## ", DOC.read_text(), flags=re.M)
    for section in sections[1:]:
        title = section.splitlines()[0]
        expect = "400" if title == "Errors" else "202"
        for block in re.findall(r"```sh\n(.*?)```", section, re.S):
            if "make " in block:
                continue
            if block.lstrip().startswith("P="):
                r = sh(block)
                ok = r.returncode == 0
                failures += not ok
                print(f"{'ok ' if ok else 'FAIL'} [{title}] scenario -> {status()['state']}")
                continue
            for line in block.strip().splitlines():
                line = line.split("  #")[0].strip()
                if line.startswith("sleep"):
                    sh(line)
                elif line.startswith("curl"):
                    code = sh(line.replace("curl -s", "curl -s -o /dev/null -w %{http_code}", 1)).stdout
                    want = "200" if " -X " not in line else expect
                    ok = code == want
                    failures += not ok
                    print(f"{'ok ' if ok else 'FAIL'} [{title}] {code} {line[:100]}")
    print(f"final state: {status()}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
