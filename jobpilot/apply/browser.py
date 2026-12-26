"""Local browser with a JobHack-only persistent profile. The candidate signs in and
solves any check; nothing here hides the automation or answers a CAPTCHA."""

import os
import re
import sys
from pathlib import Path

from ..matching import fold

CHANNELS = ("chrome", "msedge")
ANALYTICS = re.compile(r"google-analytics|googletagmanager|analytics|doubleclick|segment\.(?:io|com)|sentry|datadog|newrelic|nr-data|hotjar|fullstory|mixpanel|amplitude|facebook|linkedin\.com/(?:px|li)|recaptcha|hcaptcha|cloudflare|bugsnag|clarity\.ms|intercom|telemetry|/(?:track|beacon|collect|events?|metrics|logs?)(?:[/?]|$)", re.I)
MFA = re.compile(r"\b(?:verification code|one.time (?:code|password)|two.factor|2.step|authenticator app|codigo de (?:verificacao|seguranca|confirmacao)|autenticacao em (?:duas|dois))\b")
IDENTITY = re.compile(r"\b(?:verify your identity|identity verification|verificacao de identidade|validacao facial|selfie with)\b")
WALL = re.compile(r"\b(?:just a moment|verify(?:ing)? (?:that )?you are (?:a )?human|are you a robot|unusual traffic|checking your browser|confirme que voce (?:e humano|nao e um robo)|access denied|attention required)\b")
CLOSED = re.compile(r"\b(?:(?:job|position|posting|role|vacancy|opportunity)\b.{0,40}\b(?:no longer (?:available|open|active|accepting)|has been (?:filled|closed|removed)|is (?:closed|not available|unavailable))|no longer accepting applications|this (?:job|posting) (?:has )?(?:closed|expired)|(?:vaga|oportunidade|processo seletivo|inscric\w+)\b.{0,40}\b(?:encerrad\w+|finalizad\w+|expirad\w+|nao (?:esta|se encontra) (?:mais )?(?:disponivel|aberta)|indisponivel|preenchida|fechad\w+)|job not found|page not found|couldn'?t find (?:that|this|the) (?:job|page)|vaga nao encontrada|pagina nao encontrada)\b")
APPLIED = re.compile(r"\b(?:you(?:'ve| have)? already applied|already submitted an application|already received your application|voce ja (?:se candidatou|esta inscrit\w+|participa)|candidatura ja (?:realizada|enviada)|ja se inscreveu)\b")
SUCCESS = re.compile(r"\b(?:thank(?:s| you) for (?:applying|your application|submitting|your interest)|(?:your )?application (?:has been |was |is )?(?:successfully )?(?:submitted|received|sent|complete)|we(?:'ve| have) received your application|successfully (?:applied|submitted)|candidatura (?:foi )?(?:enviada|realizada|recebida|concluida|registrada|confirmada)|inscricao (?:foi )?(?:enviada|realizada|recebida|concluida|confirmada)|recebemos (?:a )?sua (?:candidatura|inscricao)|obrigad\w+ (?:por se candidatar|pela (?:sua )?candidatura|por se inscrever))\b")
REFERENCE = re.compile(r"\b(?:(?:application|confirmation|reference|candidate) ?(?:id|number|no\.?|code|#)|protocolo|(?:numero|codigo) (?:da|de) (?:candidatura|inscricao|confirmacao)|candidatura n[ºo.]*)\s*[:#]?\s*([A-Z0-9][A-Z0-9-]{3,39})\b", re.I)


class Stop(Exception):
    """Ends the current attempt with a state the queue understands."""

    state = "failed"

    def __init__(self, reason, **more):
        super().__init__(reason)
        self.reason = reason
        self.more = more


class Closed(Stop):
    state = "ineligible"


class Human(Stop):
    """captcha, login, mfa or identity."""

    state = "auth"


class Review(Stop):
    state = "review"


class Limited(Stop):
    state = "retry"


class Temporary(Stop):
    state = "retry"


class Layout(Stop):
    """The page is not what the adapter knows."""

    state = "blocked"


class Refused(Stop):
    state = "blocked"


class Already(Stop):
    state = "duplicate"


class Uncertain(Stop):
    """Sent, but the result is unknown. Never repeated without checking."""

    state = "uncertain"


class Missing(RuntimeError):
    """No usable browser on this computer."""


def text_of(page):
    out = []
    for frame in page.frames[:8]:
        if re.search(r"recaptcha|hcaptcha|cloudflare", frame.url):
            continue
        try:
            out.append(frame.evaluate("()=>document.body?document.body.innerText.slice(0,60000):''"))
        except Exception:
            continue
    return "\n".join(out)


def challenge(page):
    """Kind of check a person has to solve, or "". Invisible badges do not count."""
    for frame in page.frames[1:]:
        url = frame.url
        if not re.search(r"recaptcha/(?:api2|enterprise)/(?:anchor|bframe)|hcaptcha\.com|challenges\.cloudflare\.com|captcha", url):
            continue
        if "size=invisible" in url and "bframe" not in url:
            continue
        try:
            box = frame.frame_element().bounding_box()
            solved = page.evaluate(
                "()=>[...document.querySelectorAll('[name=g-recaptcha-response],[name=h-captcha-response],[name=cf-turnstile-response]')].some(x=>x.value)"
            )
        except Exception:
            continue
        if box and box["width"] > 100 and box["height"] > 50 and box["y"] > -1000 and not solved:
            return "captcha"
    text = fold(text_of(page)[:6000])
    if WALL.search(text) and len(text) < 2500:
        return "captcha"
    if IDENTITY.search(text):
        return "identity"
    if MFA.search(text) and page.locator("input[autocomplete=one-time-code],input[inputmode=numeric],input[name*=code i],input[name*=codigo i]").count():
        return "mfa"
    return ""


def redact(text, private=()):
    """Evidence keeps the message of the portal, not the personal data in it."""
    text = " ".join(text.split())
    text = re.sub(r"[\w.+-]+@[\w.-]+\.\w{2,}", "[email]", text)
    text = re.sub(r"\+?\d[\d ()-]{7,}\d", "[number]", text)
    for value in private:
        for part in sorted({value, *value.split()}, key=len, reverse=True):
            if len(part) > 2:
                text = re.sub(r"(?<!\w)" + re.escape(part) + r"(?!\w)", "[name]", text, flags=re.I)
    return text[:300]


class Browser:
    """One context, one working page. Every other tab is closed between tasks."""

    def __init__(self, folder, visible=True, hook=None):
        self.folder = Path(folder) / "browser"
        self.visible = visible
        self.hook = hook
        self.play = None
        self.context = None
        self.args = []

    def start(self, visible=None):
        if visible is not None and visible != self.visible:
            self.close()
            self.visible = visible
        if self.context:
            return self
        try:
            from playwright.sync_api import Error, sync_playwright
        except ImportError:
            raise Missing("browser-missing") from None
        if self.play is None:
            self.play = sync_playwright().start()
        self.folder.mkdir(parents=True, exist_ok=True)
        custom = os.environ.get("JOBHACK_CHROMIUM", "")
        shared = dict(
            headless=not self.visible, args=self.args, accept_downloads=False,
            viewport=dict(width=1280, height=900) if not self.visible else None,
            no_viewport=True if self.visible else None,
        )
        shared = {k: v for k, v in shared.items() if v is not None}
        attempts = [dict(executable_path=custom)] if custom else [dict(channel=c) for c in CHANNELS] + [{}]
        if custom and sys.platform != "win32" and hasattr(os, "geteuid") and os.geteuid() == 0:
            shared["chromium_sandbox"] = False
        for extra in attempts:
            try:
                self.context = self.play.chromium.launch_persistent_context(str(self.folder), **shared, **extra)
                break
            except Error as err:
                last = str(err)
                if re.search(r"ProcessSingleton|already in use|user data dir", last, re.I):
                    raise Missing("browser-in-use") from None
        if not self.context:
            raise Missing("browser-missing")
        self.context.set_default_timeout(12000)
        self.context.set_default_navigation_timeout(45000)
        if self.hook:
            self.hook(self.context)
        return self

    def page(self):
        """A fresh page. Older tabs are closed first so they cannot accumulate."""
        old = list(self.context.pages)
        page = self.context.new_page()
        for other in old:
            try:
                other.close()
            except Exception:
                pass
        page.on("dialog", lambda d: d.accept() if d.type == "beforeunload" else d.dismiss())
        return page

    def alive(self):
        try:
            return bool(self.context) and self.context.pages is not None and self.context.browser is not None or bool(self.context and self.context.pages)
        except Exception:
            return False

    def close(self):
        if self.context:
            try:
                self.context.close()
            except Exception:
                pass
            self.context = None

    def stop(self):
        self.close()
        if self.play:
            try:
                self.play.stop()
            except Exception:
                pass
            self.play = None
