"""Intelligent Application Response Engine.

Order of sources: approved answer or typed profile, resume and dates, authorized
inference, contextual composition, review. Each answer records the rule and the facts
behind it, and an answer produced by a policy is labelled as such."""

import re
from dataclasses import asdict, dataclass, field, replace
from datetime import date, timedelta

from ..matching import fold, skills
from . import bank, families, options, policy, salary, tenure
from .composer import Composer
from .evidence import Evidence
from .questions import (
    country_key, interpret, minimum_of, subjects_of, yes_no,
)

RULES = {
    # rule: (nature, English, Portuguese) shown next to each answer
    "bank": ("fact", "Reused from an answer you approved", "Recuperada de uma resposta aprovada por você"),
    "profile": ("fact", "Taken directly from your profile", "Obtida diretamente do perfil"),
    "resume": ("fact", "Documented in your resume", "Documentada no currículo"),
    "declared": ("fact", "Duration you entered for this skill", "Duração informada por você para esta competência"),
    "calculated": ("inference", "Calculated from the dates in your history", "Calculada pelas datas do histórico"),
    "listed": ("inference", "The skill appears in your profile or resume", "A competência aparece no perfil ou currículo"),
    "fallback-listed": ("inference", "Authorized default for a listed skill without a duration", "Padrão autorizado para competência listada sem duração"),
    "minimum-policy": ("assumption", "Minimum requested by the employer, stated by your authorized rule and not by your history", "Mínimo pedido pela empresa, declarado pela regra que você autorizou e não pelo seu histórico"),
    "absent-zero": ("inference", "Skill not found in your profile, by your authorized rule", "Competência não encontrada no perfil, pela regra autorizada"),
    "preference": ("preference", "Based on a saved preference", "Baseada em preferência configurada"),
    "salary-profile": ("preference", "Your compensation settings", "Sua configuração de remuneração"),
    "salary-rule": ("preference", "Your compensation rule for this kind of job", "Sua regra de remuneração para este tipo de vaga"),
    "salary-market": ("preference", "Average offered for similar jobs", "Média oferecida em vagas semelhantes"),
    "statement": ("statement", "Statement you provided", "Declaração fornecida por você"),
    "decline": ("statement", "Declined, as you configured", "Não declarada, como você configurou"),
    "composed": ("composed", "Written from your experience and this posting", "Escrita com base na sua experiência e nesta vaga"),
    "job-source": ("fact", "Where JobHack found the posting", "Onde o JobHack encontrou a vaga"),
    "portal": ("fact", "Already on the portal, from your account", "Já preenchida no portal, com os dados da sua conta"),
    "optional": ("skipped", "Optional field left blank", "Campo opcional deixado em branco"),
    "document": ("document", "Attached document", "Documento anexado"),
}
REASONS = {
    "not-authorized": ("Authorize the answer rules first.", "Autorize as regras de resposta primeiro."),
    "review-category": ("This category is set to review.", "Esta categoria está configurada para revisão."),
    "statement-missing": ("Only you can provide this statement.", "Só você pode fornecer esta declaração."),
    "profile-missing": ("Not in your profile yet.", "Ainda não está no seu perfil."),
    "duration-missing": ("No documented duration and no authorized default.", "Sem duração documentada e sem padrão autorizado."),
    "absent": ("Skill not found and no rule authorized for it.", "Competência não encontrada e sem regra autorizada."),
    "no-option": ("No offered option matches the answer.", "Nenhuma opção oferecida corresponde à resposta."),
    "no-material": ("Your profile has no material for this answer.", "Seu perfil não tem material para esta resposta."),
    "salary-missing": ("Set your compensation.", "Configure sua remuneração."),
    "salary-currency": ("Enter an exchange rate or a rule for this currency.", "Informe a cotação ou uma regra para esta moeda."),
    "format": ("The answer does not fit the format of the field.", "A resposta não cabe no formato do campo."),
    "unknown": ("New question.", "Pergunta nova."),
    "document-missing": ("The requested document is not available.", "O documento pedido não está disponível."),
    "consent-required": ("Requires your consent.", "Exige o seu consentimento."),
}


@dataclass
class Answer:
    value: object
    text: str
    rule: str
    category: str
    intent: str
    confidence: float = 0.9
    facts: list = field(default_factory=list)
    indexes: tuple = ()
    nature: str = ""
    applied: str = ""

    def record(self):
        return asdict(self)


@dataclass
class Pending:
    reason: str
    question: object
    draft: str = ""


@dataclass
class Skip:
    question: object
    rule: str = "optional"


class Refused(Exception):
    def __init__(self, reason, draft=""):
        self.reason, self.draft = reason, draft


LEVEL = dict(theory=1, familiar=1, academic=1, practical=2, professional=3, proven=3, specialist=4)
SPEAK = ("none", "basic", "intermediate", "advanced", "fluent", "native")
NAMES = {
    "high_school": ("High school", "Ensino médio"),
    "technical": ("Technical course", "Curso técnico"),
    "bachelor_ongoing": ("Bachelor's degree in progress", "Superior em andamento"),
    "bachelor_incomplete": ("Bachelor's degree, not completed", "Superior incompleto"),
    "bachelor": ("Bachelor's degree", "Superior completo"),
    "postgraduate": ("Postgraduate certificate", "Pós-graduação"),
    "master": ("Master's degree", "Mestrado"),
    "doctorate": ("Doctorate", "Doutorado"),
    "remote": ("Remote", "Remoto"), "hybrid": ("Hybrid", "Híbrido"), "onsite": ("On site", "Presencial"),
    "none": ("None", "Nenhum"), "basic": ("Basic", "Básico"), "intermediate": ("Intermediate", "Intermediário"),
    "advanced": ("Advanced", "Avançado"), "fluent": ("Fluent", "Fluente"), "native": ("Native", "Nativo"),
    "specialist": ("Expert", "Especialista"),
}
OBLIGATORY = ("race", "gender", "orientation", "veteran", "disability", "pronouns")


def posting_minimums(text, extra=()):
    """Minimum periods stated by the posting: {skill: years, "": total}."""
    out = {}
    for line in re.split(r"[\n;•]|(?<=[a-z0-9)])\.\s", text[:20000]):
        norm = fold(line)
        if len(norm) > 400:
            continue
        years, _ = minimum_of(norm)
        if years is None or not 0 < years <= 20:
            continue
        for name in subjects_of(norm, extra) or ("",):
            out[name] = max(out.get(name, 0), years)
    return out


class Responder:
    def __init__(self, db, profile, rules, job, *, resume="", platform="", campaign="", extra=(), today=None, documents=(), letters=False):
        self.db = db
        self.profile = profile
        self.rules = rules
        self.job = job
        self.today = today or date.today()
        self.extra = tuple(extra)
        self.evidence = Evidence(profile, resume, self.extra, self.today)
        self.families = families.classify(job["title"], job.get("text", ""))
        self.platform = platform
        self.campaign = str(campaign)
        self.documents = set(documents)
        self.letters = letters
        self.minimums = {}
        self.stated = posting_minimums(job.get("text", ""), self.extra)
        self.lang = "en"
        self.composers = {}

    # --------------------------------------------------------- form context

    def read(self, fields, lang="", hints=None):
        """Interpret a whole form first: a minimum asked in one question sets the base
        for the others, so the same form never receives two different periods."""
        self.lang = lang or self.lang
        rows = [interpret(f, lang=self.lang, extra=self.extra, hints=hints) for f in fields]
        intents = {q.intent for q in rows}
        out = []
        for q in rows:
            if q.intent == "fullName" and "lastName" in intents and len(q.norm.split()) < 2:
                q = replace(q, intent="firstName", key="firstName")
            for part in q.parts or (q,):
                if part.minimum and part.intent in ("skillMinimum", "skillYears"):
                    for name in part.subjects:
                        name = self.evidence.lookup(name)
                        self.minimums[name] = max(self.minimums.get(name, 0), part.minimum)
                elif part.minimum and part.intent in ("totalMinimum", "areaMinimum", "totalYears", "areaYears"):
                    key = "#" + part.intent[:4]
                    self.minimums[key] = max(self.minimums.get(key, 0), part.minimum)
            out.append(q)
        return out

    def context(self, question):
        return dict(
            category=question.category, language=question.lang, family=self.families,
            platform=self.platform, company=self.job.get("company", ""), campaign=self.campaign,
            intent=question.intent, job=self.job,
        )

    def composer(self, lang):
        if lang not in self.composers:
            self.composers[lang] = Composer(self.evidence, self.job, lang, self.families)
        composer = self.composers[lang]
        composer.facts, composer.structure, composer.said = [], [], ()
        return composer

    # ------------------------------------------------------------- pipeline

    def answer(self, question, required=True):
        context = self.context(question)
        p = policy.resolve(self.rules, context)
        if not p["authorized"]:
            return Pending("not-authorized", question)
        draft = ""
        try:
            found = self.approved(question, context) or self.resolve(question, p)
            if found.category in "BCDEF" and p["action"] != "auto" and found.rule not in ("bank", "optional"):
                if isinstance(found.value, str):
                    draft = found.value
                raise Refused("review-category", draft)
            found = self.check(question, found)
            found.nature = found.nature or RULES[found.rule][0]
            found.applied = p["applied"]
            return found
        except Refused as stop:
            optional = not required and p["optionalBlank"]
            if optional and (stop.reason != "review-category" or question.category in "FE"):
                return Skip(question)
            return Pending(stop.reason, question, stop.draft or draft)

    def approved(self, q, context):
        hit = bank.find(self.db, q, context, self.today)
        if not hit:
            return None
        # A later edit of the profile replaces an older answer about the same fact.
        row = self.profile.rows.get(q.key)
        if row and row["origin"] == "user" and hit["confidence"] < 1:
            return None
        value = hit["value"]
        out = self.shape(q, value, "bank", dict(facts=[dict(kind="bank", name=str(hit["id"]), origin="user")]))
        out.confidence = hit["confidence"]
        return out

    def resolve(self, q, p):
        name = "on_" + q.intent
        if q.category == "E" and q.intent != "compound":
            return self.statement(q)
        if hasattr(self, name):
            return getattr(self, name)(q, p)
        if q.category == "A":
            return self.fact(q)
        if q.category == "D":
            return self.preference(q)
        if q.category == "C" or q.intent == "open":
            return self.compose(q, p)
        raise Refused("unknown")

    # -------------------------------------------------------- answer shapes

    def shape(self, q, value, rule, more=None, *, scale=""):
        """Turn a bool, number, key or text into what the field accepts."""
        more = more or {}
        pt = q.lang == "pt"
        base = dict(rule=rule, category=q.category, intent=q.intent, **more)
        if isinstance(value, dict):
            # A stored choice travels by label, not by position.
            value = value.get("labels", value.get("text"))
        if q.kind == "multi":
            labels = value if isinstance(value, list) else [value]
            hits = [options.pick_text(v, q.options) for v in labels if not isinstance(v, bool)]
            hits = tuple(sorted({i for i in hits if i is not None}))
            if not hits:
                raise Refused("no-option")
            return Answer([q.options[i] for i in hits], ", ".join(q.options[i] for i in hits), indexes=hits, **base)
        if isinstance(value, list):
            value = value[0] if len(value) == 1 else ", ".join(map(str, value))
        if q.kind in ("yesno", "choice"):
            index = None
            if isinstance(value, bool):
                index = options.pick_yes_no(value, q.options)
            elif isinstance(value, (int, float)):
                index = options.pick_number(value, q.options)
            else:
                index = options.pick_text(value, q.options)
                if index is None and value in options.EQUIVALENT:
                    index = options.pick_key(value, q.options, scale)
                if index is None and yes_no(str(value)):
                    index = options.pick_yes_no(yes_no(str(value)) == "yes", q.options)
            if index is None:
                raise Refused("no-option")
            return Answer(q.options[index], q.options[index], indexes=(index,), **base)
        if q.kind == "check":
            if not isinstance(value, bool):
                value = yes_no(str(value)) == "yes"
            return Answer(value, ("Sim" if value else "Não") if pt else ("Yes" if value else "No"), **base)
        if isinstance(value, bool):
            text = ("Sim" if value else "Não") if pt else ("Yes" if value else "No")
            return Answer(text, text, **base)
        if isinstance(value, (int, float)):
            text = str(int(value)) if float(value).is_integer() else str(round(value, 1))
            return Answer(text, text, **base)
        if value in NAMES:
            value = NAMES[value][pt]
        return Answer(str(value), str(value), **base)

    def check(self, q, found):
        """The answer has to match what the field accepts before it reaches a page."""
        if found.rule == "optional":
            return found
        text = found.value
        if q.kind == "number":
            if not re.fullmatch(r"-?\d+(?:[.,]\d+)?", str(text)):
                hit = re.search(r"\d+(?:[.,]\d+)?", str(text)) if q.category == "D" else None
                if not hit:
                    raise Refused("format", str(text))
                found.value = hit[0].replace(",", ".")
            number = float(str(found.value).replace(",", "."))
            low, high = q.limits.get("low"), q.limits.get("high")
            if low not in (None, "") and number < float(low) or high not in (None, "") and number > float(high):
                raise Refused("format", str(text))
        elif q.kind == "date" and not re.fullmatch(r"\d{4}-\d\d-\d\d", str(text)):
            raise Refused("format", str(text))
        elif q.kind in ("text", "area"):
            if not str(text).strip():
                raise Refused("no-material")
            size = int(q.limits.get("max") or 0)
            if size and len(str(text)) > size:
                raise Refused("format", str(text))
            pattern = q.limits.get("pattern")
            if pattern and len(pattern) < 200:
                try:
                    if not re.fullmatch(pattern, str(text)):
                        raise Refused("format", str(text))
                except re.error:
                    pass
        return found

    # --------------------------------------------------------- A: profile

    def fact(self, q, key=None):
        key = key or q.key
        p = self.profile
        value = p.value(key)
        if key == "firstName":
            value = p.name().split()[0] if p.name() else None
            key = "fullName"
        elif key == "lastName":
            parts = p.name().split()
            value = " ".join(parts[1:]) if len(parts) > 1 else None
            key = "fullName"
        elif key == "preferredName" and not value:
            value = p.name().split()[0] if p.name() else None
            key = "fullName"
        elif key == "website" and not value:
            key = "portfolio"
            value = p.value(key)
        if value in (None, "", []):
            raise Refused("profile-missing")
        rule = "profile" if p.origin(key) == "user" else "resume"
        facts = [dict(kind="profile", name=key, origin=p.origin(key))]
        if isinstance(value, list):
            value = "\n".join(value) if q.kind == "area" else ", ".join(value)
        return self.shape(q, value, rule, dict(facts=facts))

    def on_location(self, q, p):
        parts = [self.profile.value(k) for k in ("city", "state", "country")]
        parts = [x for x in parts if x]
        if not parts:
            raise Refused("profile-missing")
        facts = [dict(kind="profile", name="city", origin=self.profile.origin("city"))]
        if q.kind in ("choice", "yesno"):
            for value in parts:
                index = options.pick_text(value, q.options)
                if index is not None:
                    return Answer(q.options[index], q.options[index], "profile", "A", q.intent, facts=facts, indexes=(index,))
            raise Refused("no-option")
        return self.shape(q, ", ".join(parts), "profile", dict(facts=facts))

    def on_country(self, q, p):
        # "Are you based in Brazil?"
        if q.kind in ("yesno", "check") and q.country:
            home = country_key(self.profile.value("country"))
            if not home:
                raise Refused("profile-missing")
            return self.shape(q, home == q.country, "profile", dict(facts=[dict(kind="profile", name="country", origin=self.profile.origin("country"))]))
        return self.fact(q)

    def schooling(self):
        rows = self.profile.items("education")
        if not rows:
            raise Refused("profile-missing")
        return max(rows, key=lambda r: (options.ORDER["education"].index(r["degree"]) if r["degree"] in options.ORDER["education"] else -1, r.get("end") or r.get("start") or ""))

    def on_institution(self, q, p):
        return self.school(q, "institution")

    def on_course(self, q, p):
        return self.school(q, "course")

    def on_degree(self, q, p):
        row = self.schooling()
        if not row["degree"]:
            raise Refused("profile-missing")
        return self.shape(q, row["degree"], self.source(row), dict(facts=[self.trace("education", row)]), scale="education")

    def school(self, q, name):
        row = self.schooling()
        if not row[name]:
            raise Refused("profile-missing")
        return self.shape(q, row[name], self.source(row), dict(facts=[self.trace("education", row)]))

    def on_graduationDate(self, q, p):
        row = self.schooling()
        value = row.get("end", "")
        if not value:
            raise Refused("profile-missing")
        if q.kind == "date":
            if len(value) == 4:
                raise Refused("format", value)
            value += "-01"
        elif q.kind == "number":
            value = value[:4]
        elif q.kind in ("text", "area") and len(value) == 7:
            value = value[5:] + "/" + value[:4]
        elif q.kind in ("choice", "yesno"):
            value = value[:4]
        return self.shape(q, value, self.source(row), dict(facts=[self.trace("education", row)]))

    def on_educationLevel(self, q, p):
        value = self.profile.value("educationLevel")
        if not value:
            raise Refused("profile-missing")
        facts = [dict(kind="profile", name="educationLevel", origin=self.profile.origin("educationLevel"))]
        return self.shape(q, value, "profile" if self.profile.origin("educationLevel") == "user" else "resume", dict(facts=facts), scale="education")

    def on_hasDegree(self, q, p):
        have = self.profile.value("educationLevel")
        if not have:
            raise Refused("profile-missing")
        if q.kind == "choice":
            return self.on_educationLevel(q, p)
        order = options.ORDER["education"]
        wanted = next((k for k in ("doctorate", "master", "postgraduate", "bachelor", "technical", "high_school") if options.match(k, q.norm)), "bachelor")
        have = "technical" if have == "bachelor_incomplete" else have
        result = order.index(have) >= order.index(wanted)
        field_ = re.search(r"\b(?:in|em)\s+(?!progress|andamento)([a-z][\w ]{3,60})", q.norm)
        if result and field_ and not re.search(r"\b(?:related|equivalent|similar|afins|correlat\w+|any|qualquer|areas?)\b", q.norm):
            courses = fold(" ".join(r["course"] for r in self.profile.items("education")))
            words = [w for w in re.findall(r"\w{5,}", field_[1])]
            if words and not any(w[:6] in courses for w in words):
                raise Refused("profile-missing")
        rule = "profile" if self.profile.origin("educationLevel") == "user" else "resume"
        return self.shape(q, result, rule, dict(facts=[dict(kind="profile", name="educationLevel", origin=self.profile.origin("educationLevel"))]))

    def on_certification(self, q, p):
        rows = self.profile.items("certifications")
        state = self.profile.state("certifications")
        if q.kind in ("yesno", "check"):
            if not rows and state != "na":
                # A required certificate is a statement: never deduced.
                raise Refused("statement-missing")
            wanted = [w for w in re.findall(r"[\w+#]{3,}", re.sub(r"\b(?:voce|possui|tem|do|you|have|any|the|alguma|certific\w*|certified|licensed|in|em|de|of|hold|current|valid)\b", " ", q.norm))]
            hit = [r for r in rows if not wanted or any(w in fold(r) for w in wanted)]
            return self.shape(q, bool(hit), "profile", dict(facts=[dict(kind="certification", name=r, origin=self.profile.origin("certifications")) for r in hit[:3]]))
        if not rows and state == "na" and q.kind in ("text", "area"):
            return self.shape(q, "Não possuo certificações." if q.lang == "pt" else "I do not have certifications.", "profile")
        return self.fact(q, "certifications")

    def on_languageLevel(self, q, p):
        row = self.tongue(q)
        level = row["level"] if row else "none"
        aspect = "writing" if re.search(r"\b(?:writ\w+|escrit\w+)\b", q.norm) else "reading" if re.search(r"\b(?:read\w*|leitura)\b", q.norm) else "speaking" if re.search(r"\b(?:speak\w*|spoken|conversa\w*|fala)\b", q.norm) else ""
        level = row and row.get(aspect or "level") or level
        if not level:
            raise Refused("profile-missing")
        rule = self.source(row) if row else "absent-zero"
        facts = dict(facts=[self.trace("language", row)] if row else [])
        if q.kind == "choice":
            index = options.pick_key(level, q.options, "level")
            if index is None:
                digits = [o for o in q.options if re.match(r"\d", o.strip())]
                if len(digits) < 3:
                    raise Refused("no-option")
                index = options.pick_level(min(4, SPEAK.index(level)), q.options)
            return Answer(q.options[index], q.options[index], rule, q.category, q.intent, indexes=(index,), **facts)
        if q.kind == "number":
            top = float(q.limits.get("high") or 5)
            return self.shape(q, round(top * SPEAK.index(level) / 5), rule, facts)
        return self.shape(q, level, rule, facts)

    def tongue(self, q):
        rows = self.profile.items("languages")
        row = next((r for r in rows if r["name"] == q.subjects[0]), None)
        if not row and not rows:
            raise Refused("profile-missing")
        return row

    def on_languageHas(self, q, p):
        row = self.tongue(q)
        wanted = next((k for k in ("native", "fluent", "advanced", "intermediate", "basic") if options.match(k, q.norm)), "intermediate")
        if not row:
            if not p["absentZero"]:
                raise Refused("absent")
            return self.shape(q, False, "absent-zero")
        if not row["level"]:
            raise Refused("profile-missing")
        return self.shape(q, SPEAK.index(row["level"]) >= SPEAK.index(wanted), self.source(row), dict(facts=[self.trace("language", row)]))

    def on_currentCompany(self, q, p):
        return self.current(q, "currentCompany", "company")

    def on_currentRole(self, q, p):
        return self.current(q, "currentRole", "title")

    def current(self, q, key, column):
        if self.profile.value(key):
            return self.fact(q)
        if self.profile.state(key) == "na":
            raise Refused("profile-missing")
        rows = [r for r in self.profile.items("experiences") if r[column]]
        if not rows:
            raise Refused("profile-missing")
        row = next((r for r in rows if r.get("current")), max(rows, key=lambda r: r.get("end") or r.get("start") or ""))
        return self.shape(q, row[column], self.source(row), dict(facts=[self.trace("work", row)]))

    @staticmethod
    def source(row):
        return "profile" if row["origin"] == "user" else "resume"

    @staticmethod
    def trace(kind, row):
        return dict(kind=kind, name=str(row.get("company") or row.get("name") or row.get("institution") or row.get("title") or ""), origin=row["origin"])

    # ------------------------------------------------------- B: experience

    def needed(self, name):
        """Minimum for a skill: asked by this form first, then stated by the posting."""
        form = self.minimums.get(name, 0)
        posting = max((v for k, v in self.stated.items() if k and self.evidence.lookup(k) == name), default=0)
        return form, posting

    def years_of(self, record, scope, p):
        """(years, rule) for a quantity, following the authorized order."""
        form, posting = self.needed(record.name)
        need = max(form, posting)
        months = record.months(scope)
        if record.listed and (months or record.explicit(scope)):
            years = tenure.years(months)
            if need > years and p["minimum"] != "evidence":
                return need, "minimum-policy"
            return years, "declared" if record.explicit(scope) else "calculated"
        if record.listed:
            if need and p["minimum"] != "evidence":
                return need, "minimum-policy"
            if not p["fallback"]:
                raise Refused("duration-missing")
            return p["years"].get(scope, p["years"]["any"]), "fallback-listed"
        if form and p["minimum"] == "always":
            return form, "minimum-policy"
        if not p["absentZero"]:
            raise Refused("absent")
        return 0, "absent-zero"

    def on_skillYears(self, q, p):
        results = []
        facts = []
        for name in q.subjects:
            record = self.evidence.skill(name)
            results.append(self.years_of(record, q.scope, p))
            facts += record.sources[:4]
        years, rule = (max if q.join == "any" else min)(results, key=lambda r: r[0])
        value = round(years * 12) if q.unit == "months" else years
        if q.kind in ("yesno", "check"):
            return self.shape(q, years > 0, rule, dict(facts=facts))
        return self.shape(q, value, rule, dict(facts=facts, confidence=0.7 if rule == "minimum-policy" else 0.9))

    def meets(self, record, q, p):
        """(True/False, rule) for "at least N years"."""
        months = record.months(q.scope)
        enough = months / 12 + 0.04 >= q.minimum if not q.strict else months / 12 > q.minimum
        if record.listed and (months or record.explicit(q.scope)):
            if enough:
                return True, "declared" if record.explicit(q.scope) else "calculated"
            if p["minimum"] != "evidence":
                return True, "minimum-policy"
            return False, "calculated"
        if record.listed:
            if p["minimum"] != "evidence":
                return True, "minimum-policy"
            if not p["fallback"]:
                raise Refused("duration-missing")
            return p["years"].get(q.scope, p["years"]["any"]) >= q.minimum, "fallback-listed"
        if p["minimum"] == "always":
            return True, "minimum-policy"
        if not p["absentZero"]:
            raise Refused("absent")
        return False, "absent-zero"

    def many(self, q, judge):
        rows, facts = [], []
        for name in q.subjects:
            record = self.evidence.skill(name)
            rows.append(judge(record))
            facts += record.sources[:3]
        wanted = q.join == "any"
        # The deciding part explains the answer.
        decisive = next((r for r in rows if r[0] == wanted), rows[0])
        assumed = next((r for r in rows if r[1] == "minimum-policy"), None)
        rule = assumed[1] if assumed and decisive[0] else decisive[1]
        return decisive[0], rule, facts

    def on_skillMinimum(self, q, p):
        value, rule, facts = self.many(q, lambda r: self.meets(r, q, p))
        if q.kind == "number" or q.kind == "choice" and options.pick_yes_no(True, q.options) is None:
            return self.on_skillYears(q, p)
        return self.shape(q, value, rule, dict(facts=facts, confidence=0.7 if rule == "minimum-policy" else 0.92))

    def on_skillHas(self, q, p):
        def judge(record):
            if not record.listed:
                if not p["absentZero"]:
                    raise Refused("absent")
                return False, "absent-zero"
            if q.scope == "professional" and not record.professional and not record.explicit("professional"):
                if any(s["kind"] == "work" for s in record.sources) or record.level in ("professional", "proven", "specialist"):
                    return True, "listed"
                if record.used or not p["fallback"]:
                    # Documented, but only in personal or academic projects.
                    return False, "listed"
                return True, "fallback-listed"
            return True, "calculated" if record.months(q.scope) else "listed"

        value, rule, facts = self.many(q, judge)
        out = self.shape(q, value, rule, dict(facts=facts))
        if q.kind == "area" or q.kind == "text" and not q.limits.get("max"):
            detail = self.composer(q.lang)
            more = detail.compose(replace(q, intent="skillDescribe"))
            if value and more:
                out.value = out.text = f"{out.text}. {more}"
                out.facts = out.facts + detail.facts
        return out

    def on_skillLevel(self, q, p):
        levels = []
        facts = []
        for name in q.subjects:
            record = self.evidence.skill(name)
            if not record.listed and not p["absentZero"]:
                raise Refused("absent")
            level = LEVEL.get(record.kind(), 0)
            if record.practical >= 36:
                level = max(level, 3)
            if q.scope == "knowledge" and level in (1, 2):
                # Familiarity questions use the most favorable supported reading.
                level += 1
            levels.append(level)
            facts += record.sources[:3]
        level = (max if q.join == "any" else min)(levels)
        rule = "listed" if level else "absent-zero"
        if q.kind in ("choice", "yesno"):
            index = options.pick_level(level, q.options)
            if index is None:
                numbers = [options.bounds(q.options[i]) for i in options.real(q.options)]
                if numbers and all(numbers):
                    return self.on_skillYears(q, p)
                raise Refused("no-option")
            return Answer(q.options[index], q.options[index], rule, "B", q.intent, facts=facts, indexes=(index,))
        if q.kind == "number":
            scale = re.search(r"\b(?:to|a|ate|-)\s*(5|10)\b", q.norm)
            top = float(q.limits.get("high") or (scale and scale[1]) or 5)
            return self.shape(q, max(1, round(top * level / 4)) if level else float(q.limits.get("low") or 0), rule, dict(facts=facts))
        return self.shape(q, ("none", "basic", "intermediate", "advanced", "specialist")[level], rule, dict(facts=facts))

    def on_skillsSelect(self, q, p):
        hits, facts = [], []
        for i in options.real(q.options):
            text = fold(q.options[i])
            names = skills(text, self.extra) or ({q.options[i]} if len(text) > 1 else set())
            records = [self.evidence.skill(n) for n in names]
            if records and any(r.listed for r in records):
                hits.append(i)
                facts += [s for r in records for s in r.sources[:1]]
        if not hits:
            none = next((i for i in options.real(q.options) if options.match("none", q.options[i])), None)
            if none is None or not p["absentZero"]:
                raise Refused("no-option")
            return Answer([q.options[none]], q.options[none], "absent-zero", "B", q.intent, indexes=(none,))
        return Answer([q.options[i] for i in hits], ", ".join(q.options[i] for i in hits), "listed", "B", q.intent, facts=facts, indexes=tuple(hits))

    def career(self, q, p, area):
        """(months, rule, facts) of all work, or of work in the family of the posting."""
        typed = self.profile.value("professionalYears")
        if not area and typed:
            return round(float(typed) * 12), "declared", [dict(kind="profile", name="professionalYears", origin="user")]
        months, sources = self.evidence.area(self.families) if area else self.evidence.work()
        if not months and not self.profile.items("experiences"):
            raise Refused("profile-missing" if self.profile.state("experiences") != "na" else "absent")
        return months, "calculated", sources[:5]

    def period(self, q, p, area):
        months, rule, facts = self.career(q, p, area)
        years = tenure.years(months)
        need = max(self.minimums.get("#area" if area else "#tota", 0), self.stated.get("", 0))
        allowed = p["minimum"] == "always" or p["minimum"] == "listed" and months
        if need > years and allowed:
            years, rule = need, "minimum-policy"
        return years, rule, facts

    def on_totalYears(self, q, p, area=False):
        years, rule, facts = self.period(q, p, area)
        return self.shape(q, years * 12 if q.unit == "months" else years, rule, dict(facts=facts, confidence=0.7 if rule == "minimum-policy" else 0.88))

    def on_areaYears(self, q, p):
        return self.on_totalYears(q, p, True)

    def on_totalMinimum(self, q, p, area=False):
        if q.kind == "number":
            return self.on_totalYears(q, p, area)
        months, rule, facts = self.career(q, p, area)
        value = months / 12 + 0.04 >= q.minimum if not q.strict else months / 12 > q.minimum
        if not value and (p["minimum"] == "always" or p["minimum"] == "listed" and months):
            value, rule = True, "minimum-policy"
        return self.shape(q, value, rule, dict(facts=facts))

    def on_areaMinimum(self, q, p):
        return self.on_totalMinimum(q, p, True)

    def on_areaHas(self, q, p):
        months, rule, facts = self.career(q, p, True)
        related = [r for r in self.composer(q.lang).rows if r[3] >= 4]
        if not months and related and q.scope != "professional":
            return self.shape(q, True, "listed", dict(facts=[self.trace(r[0], r[1]) for r in related[:2]]))
        return self.shape(q, months > 0, rule, dict(facts=facts))

    def on_totalHas(self, q, p):
        months, rule, facts = self.career(q, p, False)
        return self.shape(q, months > 0, rule, dict(facts=facts))

    def leading(self, p):
        typed = self.profile.value("leadershipYears")
        if typed not in (None, ""):
            return float(typed), "declared", [dict(kind="profile", name="leadershipYears", origin="user")]
        months, sources = self.evidence.leadership()
        if months:
            return tenure.years(months), "calculated", sources
        if not self.profile.items("experiences") or not p["absentZero"]:
            raise Refused("profile-missing")
        return 0, "absent-zero", []

    def on_leadershipYears(self, q, p):
        years, rule, facts = self.leading(p)
        return self.shape(q, years, rule, dict(facts=facts))

    def on_leadershipHas(self, q, p):
        years, rule, facts = self.leading(p)
        return self.shape(q, years > 0 or rule == "calculated", rule, dict(facts=facts))

    def on_leadershipMinimum(self, q, p):
        years, rule, facts = self.leading(p)
        value = years >= q.minimum
        if not value and (p["minimum"] == "always" or p["minimum"] == "listed" and years):
            value, rule = True, "minimum-policy"
        return self.shape(q, value, rule, dict(facts=facts))

    def on_teams(self, q, p):
        text = self.profile.value("teamExperience")
        rows = self.evidence.teams()
        if q.kind in ("yesno", "check"):
            if not text and not rows:
                raise Refused("profile-missing")
            return self.shape(q, True, "profile" if text else "listed", dict(facts=[self.trace("work", r) for r in rows[:2]]))
        if text:
            return self.fact(q, "teamExperience")
        return self.compose(replace(q, intent="relevantExperience"), p)

    # ------------------------------------------------------ D: preferences

    def preference(self, q):
        value = self.profile.value(q.key) if q.key else None
        if value in (None, "", []):
            if q.kind == "check" and q.intent in ("talentPool", "marketing"):
                return Answer(False, "", "optional", "D", q.intent)
            raise Refused("profile-missing")
        facts = [dict(kind="preference", name=q.key, origin=self.profile.origin(q.key))]
        if value in ("yes", "no"):
            return self.shape(q, value == "yes", "preference", dict(facts=facts))
        if re.fullmatch(r"\d+(?:\.\d+)?", str(value)):
            value = float(value)
        return self.shape(q, value, "preference", dict(facts=facts))

    def on_travel(self, q, p):
        percent = re.search(r"(\d{1,3}) ?%", q.norm)
        most = self.profile.value("travelPercent")
        facts = [dict(kind="preference", name="travel", origin=self.profile.origin("travel"))]
        if percent and most and self.profile.yes("travel"):
            return self.shape(q, float(most) >= float(percent[1]), "preference", dict(facts=facts))
        if q.kind in ("number", "choice") and most:
            return self.shape(q, float(most), "preference", dict(facts=facts))
        return self.preference(q)

    def on_workModel(self, q, p):
        chosen = self.profile.value("workModel")
        accepted = [k for k in ("remote", "hybrid", "onsite") if self.profile.yes(k)]
        if chosen and chosen not in accepted:
            accepted.insert(0, chosen)
        if not accepted:
            raise Refused("profile-missing")
        facts = [dict(kind="preference", name="workModel", origin="user")]
        if q.kind == "multi":
            hits = tuple(i for i in options.real(q.options) if any(options.match(k, q.options[i]) for k in accepted))
            if not hits:
                raise Refused("no-option")
            return Answer([q.options[i] for i in hits], ", ".join(q.options[i] for i in hits), "preference", "D", q.intent, facts=facts, indexes=hits)
        if q.kind in ("yesno", "check"):
            named = [k for k in ("remote", "hybrid", "onsite") if options.match(k, q.norm)]
            if not named:
                raise Refused("unknown")
            return self.shape(q, all(k in accepted for k in named), "preference", dict(facts=facts))
        for key in [chosen, *accepted] if chosen else accepted:
            try:
                return self.shape(q, key, "preference", dict(facts=facts))
            except Refused:
                continue
        raise Refused("no-option")

    def on_contractType(self, q, p):
        names = dict(clt=r"\bclt\b|employee|efetiv\w+|permanent|full.?time", contractor=r"\bpj\b|contractor|freelance|autonom\w+", temporary=r"tempor\w+|fixed", internship=r"intern\w*|estagio", partTime=r"part.?time|meio periodo")
        accepted = [k for k in names if self.profile.yes(k)]
        facts = [dict(kind="preference", name=k, origin="user") for k in accepted]
        if not accepted:
            raise Refused("profile-missing")
        if q.options:
            hits = tuple(i for i in options.real(q.options) if any(re.search(names[k], fold(q.options[i])) for k in accepted))
            if not hits:
                raise Refused("no-option")
            hits = hits if q.kind == "multi" else hits[:1]
            text = ", ".join(q.options[i] for i in hits)
            return Answer([q.options[i] for i in hits] if q.kind == "multi" else text, text, "preference", "D", q.intent, facts=facts, indexes=hits)
        words = dict(clt="CLT", contractor="PJ", temporary="Temporário", internship="Estágio", partTime="Meio período") if q.lang == "pt" else dict(clt="Employee", contractor="Contractor", temporary="Temporary", internship="Internship", partTime="Part time")
        return self.shape(q, ", ".join(words[k] for k in accepted), "preference", dict(facts=facts))

    def on_start(self, q, p):
        mode = self.profile.value("startMode")
        notice = self.profile.value("noticeDays")
        day = self.profile.value("startDate")
        if not mode:
            mode = "date" if day else "notice" if notice else ""
        if not mode or mode == "notice" and not notice or mode == "date" and not day:
            raise Refused("profile-missing")
        today = self.today
        days = 0 if mode == "immediate" else int(float(notice)) if mode == "notice" else max(0, (date.fromisoformat(day) - today).days)
        facts = dict(facts=[dict(kind="preference", name="startMode", origin="user")])
        when = today + timedelta(days=days)
        pt = q.lang == "pt"
        if q.kind == "date":
            if when.weekday() > 4 and not day:
                when += timedelta(days=7 - when.weekday())
            return self.shape(q, when.isoformat(), "preference", facts)
        if q.kind in ("yesno", "check"):
            limit = re.search(r"(\d{1,3}) ?(?:days|dias)|(\d) ?(?:weeks|semanas)", q.norm)
            most = (int(limit[1]) if limit[1] else int(limit[2]) * 7) if limit else 0
            return self.shape(q, days <= most, "preference", facts)
        if q.kind == "number":
            return self.shape(q, days, "preference", facts)
        if q.options:
            if not days:
                index = options.pick_key("immediate", q.options)
                if index is not None:
                    return Answer(q.options[index], q.options[index], "preference", "D", q.intent, indexes=(index,), **facts)
            texts = [re.sub(r"(\d+)\s*(?:weeks?|semanas?)", lambda m: str(int(m[1]) * 7) + " days", re.sub(r"(\d+)\s*(?:months?|mes(?:es)?)\b", lambda m: str(int(m[1]) * 30) + " days", fold(o))) for o in q.options]
            index = options.pick_number(days, texts)
            if index is None:
                raise Refused("no-option")
            return Answer(q.options[index], q.options[index], "preference", "D", q.intent, indexes=(index,), **facts)
        if not days:
            text = "Imediatamente" if pt else "Immediately"
        elif mode == "notice":
            text = f"{days} dias após a proposta" if pt else f"{days} days after an offer"
        else:
            text = when.strftime("%d/%m/%Y") if pt else when.isoformat()
        return self.shape(q, text, "preference", facts)

    def on_notice(self, q, p):
        days = self.profile.value("noticeDays")
        if days in (None, "") and self.profile.value("startMode") == "immediate":
            days = 0
        if days in (None, ""):
            raise Refused("profile-missing")
        days = int(float(days))
        facts = dict(facts=[dict(kind="preference", name="noticeDays", origin="user")])
        if q.kind in ("text", "area"):
            return self.shape(q, (f"{days} dias" if days else "Sem aviso prévio") if q.lang == "pt" else (f"{days} days" if days else "No notice period"), "preference", facts)
        if q.kind == "choice":
            return self.on_start(replace(q, intent="start"), p)
        return self.shape(q, days, "preference", facts)

    def on_salary(self, q, p):
        config = self.profile.value("salary")
        if not config:
            raise Refused("salary-missing")
        found = salary.answer(self.db, config, self.job, self.families, q)
        if isinstance(found, str):
            if config.get("negotiable") and q.kind in ("text", "area"):
                return self.shape(q, "A combinar, conforme o pacote oferecido." if q.lang == "pt" else "Negotiable, depending on the full package.", "salary-profile")
            raise Refused(found)
        more = dict(facts=found["facts"] or [dict(kind="preference", name="salary", origin="user")])
        if q.kind == "number":
            return self.shape(q, found["value"], found["rule"], more)
        if q.kind == "choice":
            return self.shape(q, float(found["value"]), found["rule"], more)
        if q.kind in ("yesno", "check"):
            # "Does R$ 5.000 meet your expectation?"
            offered = options.bounds(re.sub(r"[^\d.,kr$ ]", " ", q.norm))
            if not offered or offered[1] < 100:
                raise Refused("unknown")
            top = offered[1] if offered[1] != float("inf") else offered[0]
            return self.shape(q, top >= found["low"], found["rule"], more)
        exact = re.search(r"\b(?:only numbers|numbers only|apenas numeros|somente numeros|numeric)\b", q.norm) or q.limits.get("numeric")
        text = str(int(found["value"])) if exact or 0 < int(q.limits.get("max") or 0) < 24 else salary.phrase(found, q.lang == "pt", config.get("negotiable"))
        return self.shape(q, text, found["rule"], more)

    def on_heardFrom(self, q, p):
        if self.profile.value("heardFrom"):
            try:
                return self.preference(q)
            except Refused:
                pass
        gupy = self.platform == "gupy"
        if q.options:
            wanted = r"gupy" if gupy else r"(?:company|our|career\w*|corporate).{0,20}(?:web ?site|page|site)|careers page|website|site (?:da|de) (?:empresa|carreiras|vagas)|pagina de carreiras"
            rows = options.real(q.options)
            hit = [i for i in rows if re.search(wanted, fold(q.options[i]))] or [i for i in rows if re.match(r"(?:other|outr[oa]s?)\b", fold(q.options[i]))]
            if not hit:
                raise Refused("no-option")
            text = q.options[hit[0]]
            return Answer([text] if q.kind == "multi" else text, text, "job-source", "D", q.intent, indexes=(hit[0],))
        text = "Gupy" if gupy else "Página de carreiras da empresa" if q.lang == "pt" else "Company careers page"
        return self.shape(q, text, "job-source")

    # ------------------------------------------------------- E: statements

    def statement(self, q):
        p = self.profile
        value = p.value(q.key)
        facts = [dict(kind="statement", name=q.key, origin=p.origin(q.key))]
        if q.intent in ("authorization", "sponsorship"):
            if q.intent == "sponsorship" and p.state(q.key) == "na":
                value = []  # "Not applicable": no country requires it.
            if value is None:
                raise Refused("statement-missing")
            place = q.country or country_key(self.job.get("location", "")) or country_key(self.job.get("text", "")[:1500] if self.job.get("location") in ("", "A confirmar") else "")
            if not place:
                raise Refused("statement-missing")
            named = {"*" if v.strip() == "*" else country_key(v) or fold(v) for v in value}
            result = place in named
            if not result and "*" in named:
                other = p.value("workAuthorization" if q.intent == "sponsorship" else "sponsorship") or []
                result = place not in {country_key(v) or fold(v) for v in other}
            if q.intent == "authorization" and re.search(r"\bwithout\b.{0,30}\bsponsor|\bsem\b.{0,30}\bpatrocinio", q.norm):
                result = result and place not in {country_key(v) or fold(v) for v in p.value("sponsorship") or []}
            return self.shape(q, result, "statement", dict(facts=facts))
        if q.intent == "workedHere":
            past = [r for r in p.items("experiences") if r["company"] and fold(r["company"]) == fold(self.job.get("company", ""))]
            if past:
                return self.shape(q, True, "profile", dict(facts=[self.trace("work", past[0])]))
        if value in (None, "", []):
            if q.intent in OBLIGATORY and p.value("demographics") == "decline":
                index = options.decline(q.options)
                if index is not None:
                    text = q.options[index]
                    return Answer([text] if q.kind == "multi" else text, text, "decline", "E", q.intent, facts=[dict(kind="statement", name="demographics", origin="user")], indexes=(index,))
            raise Refused("consent-required" if q.intent.startswith("consent") else "statement-missing")
        if value in ("yes", "no"):
            agreed = value == "yes"
            if q.intent.startswith("consent"):
                if not agreed:
                    raise Refused("consent-required")
                if q.kind in ("choice", "yesno", "multi"):
                    # "I agree" / "Li e aceito" as the only affirmative choice.
                    rows = [i for i in options.real(q.options) if re.search(r"\b(?:agree|accept|yes|sim|aceito|concordo|consent|acknowledge|confirm|declaro|certify)\b", fold(q.options[i])) and not re.search(r"\b(?:not|nao|don'?t|decline)\b", fold(q.options[i]))]
                    if len(rows) != 1:
                        raise Refused("no-option")
                    text = q.options[rows[0]]
                    return Answer([text] if q.kind == "multi" else text, text, "statement", "E", q.intent, facts=facts, indexes=(rows[0],))
            return self.shape(q, agreed, "statement", dict(facts=facts))
        if isinstance(value, list):
            value = ", ".join(value)
        if q.kind in ("yesno", "check"):
            raise Refused("statement-missing")
        return self.shape(q, value, "statement", dict(facts=facts))

    # ------------------------------------------------- C, F and documents

    def compose(self, q, p):
        if q.intent == "open" and not p["openQuestions"]:
            raise Refused("unknown")
        if q.intent == "coverLetter" and not self.letters:
            raise Refused("review-category")
        if q.kind not in ("text", "area"):
            raise Refused("unknown")
        composer = self.composer(q.lang)
        text = composer.compose(q)
        if not text:
            raise Refused("no-material")
        return Answer(text, text, "composed", q.category, q.intent, 0.5 if q.intent == "open" else 0.8, facts=list(composer.facts))

    def on_compound(self, q, p):
        """Each condition is interpreted on its own, then combined."""
        rows = []
        for part in q.parts:
            part = replace(part, kind=q.kind, options=q.options)
            sub = policy.resolve(self.rules, self.context(part))
            if sub["action"] != "auto":
                raise Refused("review-category")
            found = self.resolve(part, sub)
            rows.append((found, found.value is True or yes_no(str(found.value)) == "yes"))
        value = any(v for _, v in rows) if q.join == "any" else all(v for _, v in rows)
        decisive = next((f for f, v in rows if v == value and f.rule == "minimum-policy"), None) or next(f for f, v in rows if v == value)
        return self.shape(q, value, decisive.rule, dict(facts=[x for f, _ in rows for x in f.facts][:8]))


def display(answer, lang):
    return RULES[answer.rule][2 if lang == "pt" else 1]


def contradictions(rows):
    """Pairs of answers in one application that state different things."""
    seen, out = {}, []
    for question, answer in rows:
        if question.intent == "skillYears" and question.subjects and str(answer.value).isdigit():
            seen.setdefault(question.subjects[0], []).append(("years", float(answer.value), question))
        if question.intent == "skillMinimum" and len(question.subjects) == 1:
            seen.setdefault(question.subjects[0], []).append(("least", question.minimum if yes_no(answer.text) == "yes" else None, question))
        if question.intent == "skillHas" and len(question.subjects) == 1 and yes_no(answer.text) == "no" and question.scope != "professional":
            seen.setdefault(question.subjects[0], []).append(("none", 0, question))
    for name, facts in seen.items():
        years = [v for k, v, _ in facts if k == "years"]
        least = [v for k, v, _ in facts if k == "least" and v]
        none = any(k == "none" for k, _, _ in facts)
        if years and least and min(years) < max(least) or none and (least or years and max(years) > 0):
            out.append(name)
    return out

