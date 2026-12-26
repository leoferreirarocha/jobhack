"""What is specific to each applicant tracking system. The engine never names one:
a new portal is one more row in ADAPTERS. The markup below reflects the public
pages of each provider and is checked only against local fixtures."""

import re
from dataclasses import dataclass, field
from urllib.parse import parse_qs, urlsplit, urlunsplit


@dataclass(frozen=True)
class Adapter:
    key: str
    name: str
    # Named groups: org and id.
    links: tuple = ()
    # Appended to the posting to reach its form, "" when a button leads to it.
    form: str = ""
    # Query parameter used when an employer embeds the form in its own site.
    embed: str = ""
    # Frame that holds an embedded form.
    frame: str = ""
    scope: tuple = ()
    success_url: str = ""
    success: tuple = ()
    login: str = ""
    # Exact field names: {name or id: intent}
    hints: dict = field(default_factory=dict)

    def parse(self, url):
        parts = urlsplit(url)
        target = (parts.hostname or "") + parts.path.rstrip("/")
        for rule in self.links:
            hit = re.search(rule, target, re.I)
            if hit:
                groups = hit.groupdict()
                return dict(platform=self.key, org=groups.get("org") or "", id=groups.get("id") or "")
        if self.embed:
            ident = parse_qs(parts.query).get(self.embed)
            if ident and re.fullmatch(r"[\w-]{4,64}", ident[0]):
                return dict(platform=self.key, org=parts.hostname or "", id=ident[0])
        return None

    def target(self, url):
        """Address of the form itself, when it can be known in advance."""
        parts = urlsplit(url)
        found = self.parse(url)
        if not self.form or not found or not found["id"] or self.embed and self.embed in parse_qs(parts.query):
            return url
        path = parts.path.rstrip("/")
        end = self.form.strip("/")
        if path.endswith("/" + end):
            return url
        return urlunsplit((parts.scheme, parts.netloc, path + self.form, parts.query, ""))


GREENHOUSE = Adapter(
    "greenhouse", "Greenhouse",
    links=(
        r"^(?:job-)?boards(?:\.eu)?\.greenhouse\.io/(?!embed)(?P<org>[^/]+)/jobs/(?P<id>\d+)",
        r"^(?:job-)?boards(?:\.eu)?\.greenhouse\.io/embed/job_app",
    ),
    embed="gh_jid",
    frame=r"boards(?:\.eu)?\.greenhouse\.io/embed/job_app",
    scope=("#application_form", "#application-form", "form.application--form"),
    success_url=r"greenhouse\.io/.+/confirmation|/embed/job_app/confirmation",
    success=("#application_confirmation",),
    hints={
        "first_name": "firstName", "last_name": "lastName", "preferred_name": "preferredName", "email": "email", "phone": "phone",
        "job_application[first_name]": "firstName", "job_application[last_name]": "lastName",
        "job_application[email]": "email", "job_application[phone]": "phone",
    },
)
LEVER = Adapter(
    "lever", "Lever",
    links=(r"^jobs(?:\.eu)?\.lever\.co/(?P<org>[^/]+)/(?P<id>[0-9a-f-]{30,40})",),
    form="/apply",
    scope=("#application-form", "form.application-form"),
    success_url=r"lever\.co/[^/]+/[^/]+/thanks",
    hints={
        "name": "fullName", "email": "email", "phone": "phone", "org": "currentCompany",
        "location": "location", "urls[LinkedIn]": "linkedin", "urls[GitHub]": "github",
        "urls[Portfolio]": "portfolio", "comments": "coverLetter",
    },
)
ASHBY = Adapter(
    "ashby", "Ashby",
    links=(r"^jobs\.ashbyhq\.com/(?P<org>[^/]+)/(?P<id>[0-9a-f-]{30,40})",),
    form="/application",
    embed="ashby_jid",
    frame=r"jobs\.ashbyhq\.com/",
    scope=(".ashby-application-form-container",),
    success=(".ashby-application-form-success-container",),
    hints={"_systemfield_name": "fullName", "_systemfield_email": "email"},
)
WORKABLE = Adapter(
    "workable", "Workable",
    links=(
        r"^apply\.workable\.com/(?P<org>[^/]+)/j/(?P<id>[A-Z0-9]{6,14})",
        r"^(?P<org>[\w-]+)\.workable\.com/j(?:obs)?/(?P<id>[A-Z0-9]{6,14})",
    ),
    form="/apply/",
    scope=("form[data-ui=application-form]",),
    success=("[data-ui=success-message]",),
    hints={"firstname": "firstName", "lastname": "lastName", "email": "email", "phone": "phone", "cover_letter": "coverLetter"},
)
GUPY = Adapter(
    "gupy", "Gupy",
    links=(
        r"^(?!portal\.|login\.|www\.)(?P<org>[\w-]+)\.gupy\.io/(?:candidates/)?jobs?/(?P<id>\d+)",
        r"^portal\.gupy\.io/(?:job|vagas?)/(?P<id>\d+)",
        r"^(?P<org>[\w-]+)\.gupy\.io",
    ),
    login=r"^https://login\.gupy\.io|gupy\.io/candidates/signin",
)
GENERIC = Adapter("generic", "Generic form")
ADAPTERS = {a.key: a for a in (GREENHOUSE, LEVER, ASHBY, WORKABLE, GUPY)}


def identify(url):
    """Platform and original ID from an address."""
    for adapter in ADAPTERS.values():
        found = adapter.parse(url)
        if found:
            return found
    return dict(platform="generic", org="", id="")


def get(key):
    return ADAPTERS.get(key, GENERIC)


MARKUP = """() => {
  const has = s => !!document.querySelector(s);
  if (has("#grnhse_app,#grnhse_iframe,form#application_form[action*=greenhouse],form.application--form")) return "greenhouse";
  if (has("form#application-form [name='urls[LinkedIn]'],.lever-application-form")) return "lever";
  if (has(".ashby-application-form-container,#ashby_embed,#ashby_embed_iframe")) return "ashby";
  if (has("[data-ui=application-form],[data-ui=apply-button]")) return "workable";
  if (has("[data-testid^=gupy],meta[content*='gupy.io']")) return "gupy";
  return "";
}"""


def recognize(page, current=GENERIC):
    """By address, then by an embedded frame, then by the structure of the page."""
    found = identify(page.url)["platform"]
    if found != "generic":
        return ADAPTERS[found]
    for adapter in ADAPTERS.values():
        if adapter.frame and any(re.search(adapter.frame, f.url) for f in page.frames[1:]):
            return adapter
    try:
        return ADAPTERS.get(page.evaluate(MARKUP), current)
    except Exception:
        return current
