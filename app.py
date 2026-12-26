"""JobHack Desktop. Only listen on the loopback interface."""

import json
import mimetypes
import os
import secrets
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import unquote, urlsplit

from jobpilot.archive import preview, preview_pages
from jobpilot import daily, vault, launcher, fill_link, updates
from jobpilot.apply import center
from jobpilot.documents import MAX_FILE, export_pdf, extract
from jobpilot.service import Service, encode
from jobpilot.runtime import running_bundle

PUBLIC = Path(__file__).resolve().parent / "public"
TOKEN = secrets.token_urlsafe(32)


class Page(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30
    disable_nagle_algorithm = True

    def handle(self):
        # Browsers cancel superseded previews and close idle keep-alive sockets.
        try:
            super().handle()
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            self.close_connection = True

    def log_message(self, *args):
        pass

    def respond(self, data, mime="application/json", code=200):
        if not isinstance(data, bytes):
            data = encode(data).encode()
        if code >= 400:
            self.close_connection = True
        self.send_response(code)
        if (
            mime == "application/json"
            and len(data) > 4096
            and "gzip" in self.headers.get("Accept-Encoding", "").split(", ")
        ):
            import gzip

            data = gzip.compress(data, compresslevel=2)
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header(
            "Cache-Control",
            "no-store"
            if mime
            in (
                "application/json",
                "application/pdf",
                "image/png",
                "text/html",
                "application/octet-stream",
            )
            else "private, max-age=3600",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'self'",
        )
        self.end_headers()
        self.wfile.write(data)

    def valid_host(self):
        return self.headers.get("Host", "").lower() in {
            f"{host}:{self.server.server_port}" for host in ("localhost", "127.0.0.1")
        }

    def do_GET(self):
        if not self.valid_host():
            return self.respond({}, code=403)
        path = urlsplit(self.path).path
        target = (PUBLIC / (path.strip("/") or "index.html")).resolve()
        if not target.is_relative_to(PUBLIC) or not target.is_file():
            return self.respond({}, code=404)
        self.respond(
            target.read_bytes(),
            mimetypes.guess_type(target.name)[0] or "application/octet-stream",
        )

    def do_POST(self):
        host = self.headers.get("Host", "")
        if (
            not self.valid_host()
            or self.headers.get("Origin", "http://" + host) != "http://" + host
            or not secrets.compare_digest(self.headers.get("X-JobHack", ""), TOKEN)
        ):
            return self.respond(
                {"error": "Sessão encerrada. Reabra o aplicativo."}, code=403
            )
        self.server.last = time.monotonic()
        cmd = self.path.removeprefix("/api/")
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if (
                not 0
                <= length
                <= (vault.LIMIT + 4097 if cmd == "restoreVault" else MAX_FILE)
            ):
                raise ValueError("Use um arquivo de até 6 MB.")
            body = self.rfile.read(length)
            if cmd == "backupVault":
                return self.respond(
                    vault.export(
                        self.server.service,
                        json.loads(body)["password"],
                        json.loads(body).get("workspace") is True,
                    ),
                    "application/octet-stream",
                )
            if cmd == "restoreVault":
                packet, blob = vault.unpack(body)
                return self.respond(
                    vault.import_file(
                        self.server.service,
                        blob,
                        packet["password"],
                        packet.get("confirm", ""),
                    )
                )
            if cmd == "ping":
                return self.respond({})
            if cmd == "exit":
                Thread(target=self.server.shutdown, daemon=True).start()
                return self.respond({})
            if not self.server.bundle_current():
                return self.respond({"error": "restart-required"}, code=409)
            if cmd == "upload":
                try:
                    text = extract(unquote(self.headers.get("X-Name", "")), body)
                except Exception:
                    raise ValueError(
                        "Não foi possível extrair o texto. Confira se o arquivo tem texto selecionável, até 20 páginas e está sem senha. Você também pode colar o conteúdo."
                    ) from None
                return self.respond({"text": text})
            payload = json.loads(body)
            if cmd == "fillLink":
                return self.respond(fill_link.link(self.server.service.folder, payload))
            if cmd == "update":
                return self.respond(
                    updates.action(self.server.service, payload, self.server.replace)
                )
            if cmd == "watch":
                return self.respond(daily.action(self.server.service, payload))
            if cmd == "launcher":
                return self.respond(
                    {"state": launcher.configure(payload["enable"] is True)}
                )
            if cmd == "pages":
                return self.respond(
                    preview_pages(
                        payload["text"], payload.get("style"), payload.get("start", 0)
                    )
                )
            if cmd == "raster":
                return self.respond(
                    preview(payload["text"], payload.get("style")), "image/png"
                )
            if cmd == "archivePdf":
                return self.respond(
                    self.server.service.action(cmd, payload), "application/pdf"
                )
            if cmd == "pdf":
                if not 0 < len(payload["text"].strip()) <= 65000:
                    raise ValueError("Confira o tamanho do currículo.")
                return self.respond(
                    export_pdf(payload["text"], payload.get("style")), "application/pdf"
                )
            self.respond(self.server.service.action(cmd, payload))
        except ConnectionError:
            # A newer editor input cancels the previous preview request.
            return
        except ValueError as err:
            self.respond({"error": str(err)}, code=400)
        except Exception:
            self.respond(
                {
                    "error": "Operação interrompida. Confira os dados e o relatório antes de tentar novamente."
                },
                code=500,
            )


def inherit(folder, old):
    """First run after the previous edition: start from a copy of its data. The old
    folder is only read. Sending and schedules stay off until they are saved again."""
    import sqlite3
    from contextlib import closing

    source, target = old / "jobpilot.sqlite3", folder / "jobpilot.sqlite3"
    if target.exists() or not source.is_file():
        return False
    folder.mkdir(parents=True, exist_ok=True)
    copy = folder / "inherit.tmp"
    copy.unlink(missing_ok=True)
    try:
        with (
            closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as a,
            closing(sqlite3.connect(copy)) as b,
        ):
            a.backup(b)
            row = b.execute("SELECT value FROM kv WHERE k='plan'").fetchone()
            if row:
                plan = json.loads(row[0]) | dict(send=False, cadence="off")
                b.execute("UPDATE kv SET value=? WHERE k='plan'", (json.dumps(plan, ensure_ascii=False),))
                b.commit()
    except (sqlite3.Error, OSError, ValueError):
        # Never stop the app because of the older data. It can still be imported by backup.
        copy.unlink(missing_ok=True)
        return False
    os.replace(copy, target)
    return True


def main():
    folder = (
        Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "JobHackPreview021"
    )
    if "--test" in sys.argv and not getattr(sys, "frozen", False):
        folder = Path(sys.argv[sys.argv.index("--test") + 1])
    if sys.argv[1:] == ["--enable-fill-launcher"] and getattr(sys, "frozen", False):
        if launcher.configure(True) != "on":
            raise SystemExit(1)
        return
    if sys.argv[1:] == ["--remove"]:
        return launcher.remove()
    preview_test = "--test" in sys.argv and not getattr(sys, "frozen", False)
    desktop = not preview_test and sys.argv[1:] not in (["--cycle"], ["--daily"])
    if desktop and os.name == "nt":
        # A second launcher wakes the existing process. No session token on disk.
        import msvcrt

        folder.mkdir(parents=True, exist_ok=True)
        lock = (folder / "desktop.lock").open("a+b")
        lock.seek(0)
        wake = folder / "open.request"
        # After an update the previous copy may still be closing.
        patience = time.monotonic() + (120 if sys.argv[1:] == ["--updated"] else 0)
        while True:
            try:
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if time.monotonic() >= patience:
                    wake.touch()
                    return
                time.sleep(0.5)
    mimetypes.add_type("text/javascript", ".js")
    mimetypes.add_type("image/svg+xml", ".svg")
    mimetypes.add_type("font/woff2", ".woff2")
    if not preview_test:
        inherit(folder, folder.with_name("JobPilotLocal"))
    service = Service(folder)
    if sys.argv[1:] == ["--cycle"]:
        try:
            service.cycle("scheduled")
        finally:
            # The application queue continues even when a refresh fails.
            center.scheduled(service)
        return
    if sys.argv[1:] == ["--daily"]:
        daily.run(service)
        return
    background = sys.argv[1:] == ["--background"]
    if not preview_test:
        launcher.relocate(service)
        center.resume(service)
    with (
        running_bundle() as bundle_current,
        ThreadingHTTPServer(("127.0.0.1", 0), Page) as server,
    ):
        server.bundle_current = bundle_current
        server.service = service

        def replace(start):
            # The application in progress ends first: a submission is never cut in half.
            center.stop(service, timeout=300)
            start()
            server.shutdown()

        server.replace = replace
        server.last = time.monotonic()
        server.timeout = 5
        url = f"http://localhost:{server.server_port}/#{TOKEN}"
        if "--test" in sys.argv and not getattr(sys, "frozen", False):
            print(url, flush=True)
        else:
            if not background:
                os.startfile(url)
            if os.name == "nt" and desktop:

                def reopen():
                    while True:
                        time.sleep(1.5)
                        if wake.exists():
                            try:
                                wake.unlink()
                                os.startfile(url)
                            except OSError:
                                pass

                Thread(target=reopen, daemon=True).start()

        def expire():
            # A running campaign keeps the app alive after its window is closed.
            while time.monotonic() - server.last < 900 or center.busy(service):
                time.sleep(30)
            server.shutdown()

        Thread(target=expire, daemon=True).start()
        try:
            server.serve_forever()
        finally:
            center.stop(service)


if __name__ == "__main__":
    main()
