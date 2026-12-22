"""A frozen app must not read modules using an old index after an update."""

from contextlib import closing
import http.client
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase
from unittest.mock import Mock

import app
from jobpilot.runtime import running_bundle


class BundleTests(TestCase):
    def test_archive_is_pinned_or_replacement_detected(self):
        with TemporaryDirectory() as tmp:
            binary = Path(tmp) / "Sample.exe"
            binary.write_bytes(b"first")
            old = binary.with_suffix(".old")
            with running_bundle(binary) as current:
                self.assertTrue(current())
                if os.name == "nt":
                    with self.assertRaises(PermissionError):
                        binary.rename(old)
                    self.assertTrue(current())
                else:
                    binary.rename(old)
                    self.assertFalse(current())
                    binary.write_bytes(b"other")
                    self.assertFalse(current())
            if binary.exists() and not old.exists():
                binary.rename(old)
            self.assertTrue(old.exists())

    def test_stale_server_blocks_writes_but_allows_quit(self):
        with app.ThreadingHTTPServer(("127.0.0.1", 0), app.Page) as server:
            server.bundle_current = lambda: False
            server.service = Mock()
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for route in ["draft", "extensionDraft", "pages", "exit"]:
                    with closing(http.client.HTTPConnection(*server.server_address, timeout=4)) as client:
                        client.request("POST", "/api/" + route, b"{}", {"X-JobHack": app.TOKEN})
                        r = client.getresponse()
                        if route == "exit":
                            self.assertEqual(r.status, 200)
                        else:
                            self.assertEqual(r.status, 409)
                            self.assertEqual(json.loads(r.read()), {"error": "restart-required"})
                server.service.action.assert_not_called()
            finally:
                server.shutdown()
                thread.join(timeout=3)
