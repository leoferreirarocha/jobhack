"""Updates without a network and without Windows. No installer runs here."""

import hashlib
import io
import json
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from jobpilot import updates
from jobpilot.service import Service
from jobpilot.version import VERSION, parts

FILE = b"MZ installer" * 5000


def answer(version="99.1.0", body=FILE, **more):
    asset = dict(
        name=updates.ASSET, size=len(body), digest="sha256:" + hashlib.sha256(body).hexdigest(),
        browser_download_url="https://github.com/leoferreirarocha/jobhack/releases/download/v1/JobHack-Setup.exe",
    )
    return dict(tag_name="v" + version, html_url="https://github.com/leoferreirarocha/jobhack/releases/tag/v1", body="New", published_at="2027-01-02T03:04:05Z", assets=[asset | more])


class Updates(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.s = Service(temp.name)
        self.sent = []
        self.release, self.file = answer(), FILE
        self.place = "installed"
        for name, fake in dict(request=self.request, location=lambda: self.place, signer=lambda path: self.signers.get(Path(path).suffix == ".exe", "")).items():
            p = patch.object(updates, name, side_effect=fake)
            p.start()
            self.addCleanup(p.stop)
        self.signers = {}
        updates.PROGRESS.clear()

    def request(self, url, timeout=20):
        updates.allowed(url)
        self.sent.append(url)
        if isinstance(self.release, Exception):
            raise self.release
        return io.BytesIO(json.dumps(self.release).encode() if url == updates.LATEST else self.file)

    def act(self, op, **data):
        return updates.action(self.s, dict(op=op, **data), self.done)

    def done(self, start):
        self.started = start

    def install(self):
        self.started = None
        self.act("install")
        for _ in range(200):
            if updates.BUSY.acquire(blocking=False):
                updates.BUSY.release()
                break
            time.sleep(0.01)
        return updates.PROGRESS[str(self.s.folder)]

    def test_one_version_everywhere(self):
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(json.loads((root / "extension" / "manifest.json").read_text())["version"], VERSION)
        self.assertTrue(parts(VERSION))
        for bad in ("", "1.2", "1.2.x", "v1.2.3.4", "1.2.-3", "٣.1.1"):
            self.assertIsNone(parts(bad), bad)
        self.assertEqual(self.s.state()["app"]["version"], VERSION)

    def test_checks_once_a_day_and_only_when_allowed(self):
        found = self.act("check")["found"]
        self.assertEqual((found["version"], found["ready"]), ("99.1.0", True))
        self.act("check")
        self.assertEqual(self.sent, [updates.LATEST])
        self.act("auto", on=False)
        updates.save(self.s, checked=0)
        self.act("check")
        self.assertEqual(len(self.sent), 1)
        self.act("check", force=True)
        self.assertEqual(len(self.sent), 2)
        self.assertFalse(self.act("state")["hidden"])
        self.assertTrue(self.act("hide", version="99.1.0")["hidden"])
        self.release = answer("99.2.0")
        self.assertFalse(self.act("check", force=True)["hidden"])

    def test_an_older_or_equal_version_is_never_offered(self):
        for version in (VERSION, "0.1.0"):
            self.release = answer(version)
            self.assertIsNone(self.act("check", force=True)["found"])
            with self.assertRaises(ValueError):
                self.act("install")

    def test_offline_keeps_the_app_working(self):
        self.release = OSError("no network")
        view = self.act("check")
        self.assertEqual((view["error"], view["found"]), ("offline", None))

    def test_a_release_that_cannot_be_verified_is_only_announced(self):
        for change in (dict(digest=None), dict(digest="md5:1"), dict(size=0), dict(name="other.exe")):
            self.release = answer(**change)
            self.assertFalse(self.act("check", force=True)["found"]["ready"], change)
            with self.assertRaises(ValueError):
                self.act("install")
        self.release = answer(browser_download_url="https://example.org/JobHack-Setup.exe")
        self.assertTrue(self.act("check", force=True)["error"])
        for url in ("http://github.com/a", "https://github.com.example.org/a", "https://github.com:8443/a", "file:///a"):
            with self.assertRaises(ValueError):
                updates.allowed(url)

    def test_install_verifies_backs_up_and_hands_over(self):
        self.act("check")
        state = self.install()
        self.assertEqual((state["state"], state["error"]), ("installing", ""))
        folder = self.s.folder / "updates"
        target = folder / "JobHack-Setup-99.1.0.exe"
        self.assertEqual(target.read_bytes(), FILE)
        self.assertTrue((folder / "before-update.sqlite3").is_file())
        with patch.object(updates.subprocess, "Popen") as run, patch.dict("os.environ", {"_PYI_X": "1"}):
            self.started()
        self.assertEqual(run.call_args.args[0][0], str(target))
        self.assertIn("/RELAUNCH=1", run.call_args.args[0])
        self.assertNotIn("_PYI_X", run.call_args.kwargs["env"])
        # The same file is not downloaded again.
        before = len(self.sent)
        self.install()
        self.assertEqual(len(self.sent), before)

    def test_a_changed_file_never_runs(self):
        self.act("check")
        for body in (FILE[:-1] + b"X", FILE + b"more", FILE[:100]):
            self.file = body
            state = self.install()
            self.assertEqual(state["state"], "failed")
            self.assertTrue(state["error"])
            self.assertIsNone(self.started)
            self.assertFalse(list((self.s.folder / "updates").glob("*.exe")))
        self.file = FILE
        self.assertEqual(self.install()["state"], "installing")

    def test_the_file_details_follow_the_version(self):
        import binary_info

        self.assertEqual(binary_info.text().count(f'"{updates.VERSION}"'), 2)
        self.assertIn(f"filevers={(*updates.parts(updates.VERSION), 0)}", binary_info.text())

    def test_a_signed_copy_requires_the_same_publisher(self):
        with patch.object(updates, "signer", side_effect=lambda p: "CN=Us" if p == "app" else self.theirs):
            for self.theirs in ("", "CN=Them", "invalid"):
                with self.assertRaises(ValueError):
                    updates.publisher("new", "app")
            self.theirs = "CN=Us"
            updates.publisher("new", "app")
        with patch.object(updates, "signer", side_effect=lambda p: "" if p == "app" else self.theirs):
            self.theirs = "CN=Us"  # From an unsigned copy to the first signed one.
            updates.publisher("new", "app")
            self.theirs = "invalid"
            with self.assertRaises(ValueError):
                updates.publisher("new", "app")

    def test_the_source_copy_does_not_install(self):
        self.act("check")
        self.place = "source"
        with self.assertRaises(ValueError):
            self.act("install")
        with self.assertRaises(ValueError):
            self.act("other")
