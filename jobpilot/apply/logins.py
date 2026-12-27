"""Optional accounts of job portals, saved by the candidate so that a portal that signs
out does not stop the queue.

An account is protected with the Windows account, never leaves this computer except to
the portal it belongs to, and is never written to a log, a report or a backup. It is
typed only on a page of the same site, over HTTPS. A refused password is not tried
again until the candidate changes it: portals lock accounts after a few errors."""

import re
from urllib.parse import urljoin, urlsplit

from . import browser, forms, store

KEY = "applyLogins"
# Portals where every employer shares one account.
SHARED = dict(gupy="gupy.io")
# An address under one of these belongs to anybody.
PUBLIC = {"com.br", "org.br", "net.br", "gov.br", "co.uk", "com.au", "co.jp", "com.mx", "com.ar", "github.io", "vercel.app", "netlify.app", "herokuapp.com", "myworkdayjobs.com", "icims.com"}
LOCAL = ("127.0.0.1", "localhost")
USER = "input[type=email],input[autocomplete~=username],input[autocomplete~=email],input[name*=user i],input[name*=email i],input[name*=login i],input[name*=cpf i],input[id*=user i],input[id*=email i],input[id*=login i]"
SEND = re.compile(r"^(?:sign in|log ?in|entrar|acessar|access (?:my |your )?account|fazer login|continue|continuar|next|proxim[oa]|avancar|submit|enviar)\b")
OTHER = re.compile(r"\b(?:without|sem|google|linkedin|apple|facebook|microsoft|indeed|sso|code|codigo|link|qr)\b")


def host_of(url):
    return (urlsplit(url).hostname or "").lower()


def site(text):
    """Site typed or suggested: an address or a host name."""
    text = str(text or "").strip().lower()
    host = host_of(text if "://" in text else "https://" + text)
    host = host.removeprefix("www.")
    if not re.fullmatch(r"(?:[a-z0-9-]{1,63}\.)+[a-z]{2,24}", host) or host in PUBLIC:
        raise ValueError("Enter the address of the portal.")
    return next((d for d in SHARED.values() if belongs(host, d)), host)


def belongs(host, domain):
    return host == domain or host.endswith("." + domain)


def saved(service, db):
    return service.get(db, KEY, {})


def view(service, db):
    """What the screen shows. The password never goes back to it."""
    return [dict(site=k, user=v["user"], refused=bool(v.get("refused")), at=v["at"]) for k, v in sorted(saved(service, db).items())]


def save(service, db, data):
    name = site(data.get("site"))
    user, password = str(data.get("user") or "").strip(), data.get("password")
    if not 0 < len(user) <= 200 or not isinstance(password, str) or not 0 < len(password) <= 300:
        raise ValueError("Enter the account and the password.")
    service.put(db, KEY, saved(service, db) | {name: dict(user=user, secret=store.seal(password), at=store.now())})
    return name


def remove(service, db, name):
    service.put(db, KEY, {k: v for k, v in saved(service, db).items() if k != name})


def refuse(service, db, name):
    rows = saved(service, db)
    if name in rows:
        rows[name]["refused"] = True
        service.put(db, KEY, rows)


def find(service, db, url):
    """Account for a page, or None. Never one the portal has refused."""
    parts = urlsplit(url)
    host = host_of(url)
    if parts.scheme != "https" and host not in LOCAL:
        return None
    for name, row in saved(service, db).items():
        if belongs(host, name) and not row.get("refused"):
            try:
                return dict(site=name, user=row["user"], password=store.unseal(row["secret"]))
            except ValueError:
                return None  # Copied from another Windows account.
    return None


def safe(frame, box, account):
    """The form has to answer to the same site."""
    if not belongs(host_of(frame.url), account["site"]) and host_of(frame.url) not in LOCAL:
        return False
    action = box.evaluate("el => el.form ? el.form.getAttribute('action') || '' : ''")
    host = host_of(urljoin(frame.url, action))
    return belongs(host, account["site"]) or host in LOCAL


def shown(frame, selector):
    rows = frame.locator(selector)
    for i in range(min(rows.count(), 6)):
        if rows.nth(i).is_visible() and rows.nth(i).is_enabled():
            return rows.nth(i)
    return None


def locate(page):
    for frame in forms.frames(page):
        secret, user = shown(frame, "input[type=password]"), shown(frame, USER)
        if secret or user:
            return frame, user, secret
    return None, None, None


def enter(page, account, settle):
    """Fill the sign-in form once, also when it asks for the password on a second page.
    "in", "refused", or "unknown" when it is not a form this account may be typed on."""
    asked = []
    note = lambda request: asked.append(1) if request.method != "GET" else None
    page.on("request", note)
    try:
        return attempt(page, account, settle, asked)
    finally:
        page.remove_listener("request", note)


def attempt(page, account, settle, asked):
    for turn in range(3):
        frame, user, secret = locate(page)
        if not frame:
            return "in" if turn else "unknown"
        if not safe(frame, secret or user, account):
            return "unknown"
        if user:
            user.fill(account["user"])
        if secret:
            secret.fill(account["password"])
        asked.clear()
        press(frame, secret or user)
        settle()
        if secret:
            # Portals such as Gupy run a check of their own before they answer.
            for turn in range(60):
                if not still(page):
                    return "in"
                if turn > 24 and (asked or browser.widget(page)):
                    break
                page.wait_for_timeout(300)
            # Without a request the portal never saw the account: the button is another one.
            return "refused" if asked else "unknown"
    return "unknown"


def still(page):
    try:
        return any(shown(f, "input[type=password]") for f in forms.frames(page))
    except Exception:
        return True  # Changing page.


def press(frame, box):
    from ..matching import fold

    ref = box.evaluate(
        """el => { const root = el.form || el.closest("section,[role=dialog],main") || document;
        return [...root.querySelectorAll("button,input[type=submit],[role=button]")].filter(x => x.getClientRects().length && !x.disabled)
        .map(x => { if (!x.dataset.jh) { window.__jh = (window.__jh || 0) + 1; x.dataset.jh = String(window.__jh); } return [x.dataset.jh, (x.innerText || x.value || "").trim(), x.type === "submit"]; }); }"""
    )
    rows = [r for r in ref if SEND.search(fold(r[1])) and not OTHER.search(fold(r[1])) and not forms.NEVER.search(fold(r[1]))]
    rows.sort(key=lambda r: not r[2])
    if rows:
        forms.at(frame, rows[0][0]).click(timeout=5000)
    else:
        box.press("Enter")
