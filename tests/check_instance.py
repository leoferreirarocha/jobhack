"""Windows lock and second-launch smoke test, without opening a browser or using live data."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
from threading import Thread
from queue import Queue
from urllib.request import Request, urlopen

if os.name != "nt":
    raise SystemExit("Windows check")
script = (
    "import os; os.startfile=lambda url:print(url,flush=True);import app;app.main()"
)
with TemporaryDirectory() as folder:
    kwargs = dict(
        cwd=Path(__file__).resolve().parents[1],
        env=dict(os.environ, LOCALAPPDATA=folder),
        stdout=subprocess.PIPE,
        text=True,
    )
    origin = None
    python = os.getenv("JOBHACK_PYTHON", sys.executable)
    first = subprocess.Popen([python, "-c", script], **kwargs)
    try:
        events = Queue()

        def reader():
            for line in first.stdout:
                events.put(line)

        Thread(target=reader, daemon=True).start()
        origin = events.get(timeout=15)
        assert origin.startswith("http://localhost:")
        second = subprocess.run([python, "-c", script], timeout=10, **kwargs)
        assert second.returncode == 0 and not second.stdout
        assert events.get(timeout=10) == origin
        assert (Path(folder) / "JobHackPreview021" / "jobpilot.sqlite3").is_file()
        assert len(list(Path(folder).glob("*/jobpilot.sqlite3"))) == 1
        print("Two launches shared one local server and one isolated preview database.")
    finally:
        if origin and first.poll() is None:
            address, token = origin.strip().split("#")
            request = Request(
                address + "api/exit", data=b"{}", headers={"X-JobHack": token}
            )
            with urlopen(request, timeout=5) as response:
                assert response.status == 200
        else:
            first.terminate()
        first.wait(timeout=10)
