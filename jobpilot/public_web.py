"""Bounded, cookie-free public HTTPS reads. No browser credentials or JS."""

import http.client
import ipaddress
import re
import socket
import time
from threading import BoundedSemaphore
from urllib.parse import quote, urljoin, urlsplit, urlunsplit

SLOTS = BoundedSemaphore(4)
MAX_BYTES = 3_000_000


def address(url):
    if (
        not isinstance(url, str)
        or not url
        or len(url) > 4096
        or re.search(r'[\x00-\x20\\<>"\x7f]', url)
    ):
        raise ValueError("invalid-link")
    try:
        p = urlsplit(url)
        host = (p.hostname or "").rstrip(".").encode("idna").decode().lower()
        if (
            p.scheme != "https"
            or p.username is not None
            or p.port not in (None, 443)
            or not re.fullmatch(r"[\w.-]+", host, re.ASCII)
            or "." not in host
            or host.endswith((".internal", ".localhost", ".local", ".home.arpa"))
        ):
            raise ValueError
        return urlunsplit(
            (
                "https",
                host,
                quote(p.path or "/", safe="/:@-._~!$&'()*+,;=%"),
                quote(p.query, safe="/?:@-._~!$&'()*+,;=%"),
                "",
            )
        )
    except (ValueError, UnicodeError):
        raise ValueError("invalid-link") from None


def resolve(host):
    ips = list(
        dict.fromkeys(
            row[4][0] for row in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        )
    )
    for raw in ips:
        ip = ipaddress.ip_address(raw)
        if (
            not ip.is_global
            or ip.is_multicast
            or ip.is_reserved
            or (
                ip.version == 6
                and (
                    ip.ipv4_mapped
                    or ip.sixtofour
                    or ip.teredo
                    or ip in ipaddress.ip_network("64:ff9b::/96")
                )
            )
        ):
            raise ValueError("invalid-link")
    if not ips:
        raise ValueError("unreachable")
    return sorted(ips, key=lambda ip: ":" in ip)


def read(url):
    if not SLOTS.acquire(timeout=0.2):
        raise ValueError("queue-busy")
    try:
        deadline = time.monotonic() + 20
        for _ in range(5):
            url = address(url)
            p = urlsplit(url)
            ips = resolve(p.hostname)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            # Connect to the verified IP only. Retain the hostname for TLS and Host.
            conn = http.client.HTTPSConnection(p.hostname, timeout=min(9, remaining))

            def dial(addr, *args, **kw):
                for ip in ips[:3]:
                    timeout = min(6, deadline - time.monotonic())
                    if timeout <= 0:
                        break
                    try:
                        return socket.create_connection((ip, 443), timeout=timeout)
                    except OSError:
                        continue
                raise TimeoutError("unreachable")

            conn._create_connection = dial
            try:
                conn.request(
                    "GET",
                    urlunsplit(("", "", p.path, p.query, "")),
                    headers={
                        "User-Agent": "JobHack/0.21.0",
                        "Accept": "text/html, application/ld+json, application/json, application/rss+xml, application/atom+xml, application/xml",
                    },
                )
                r = conn.getresponse()
                if r.status in (301, 302, 303, 307, 308) and r.getheader("Location"):
                    url = urljoin(url, r.getheader("Location"))
                    continue
                if r.status in (401, 403, 999):
                    raise ValueError("login-required")
                if r.status == 429:
                    raise ValueError("rate-limited")
                if r.status in (404, 410):
                    raise ValueError("listing-gone")
                if r.status != 200:
                    raise ValueError("unreachable")
                if r.headers.get_content_type() not in {
                    "text/html",
                    "application/xhtml+xml",
                    "application/json",
                    "application/ld+json",
                    "application/rss+xml",
                    "application/atom+xml",
                    "application/xml",
                    "text/xml",
                }:
                    raise ValueError("unreadable")
                body = bytearray()
                while block := r.read1(65536):
                    body.extend(block)
                    if len(body) > MAX_BYTES or time.monotonic() > deadline:
                        raise ValueError("page-limit")
                return url, body.decode(
                    r.headers.get_content_charset() or "utf-8", "replace"
                )
            finally:
                conn.close()
        raise ValueError("page-limit")
    except (OSError, LookupError, http.client.HTTPException, UnicodeError):
        raise ValueError("unreachable") from None
    finally:
        SLOTS.release()
