"""Structured candidate profile. Every value keeps its origin and is never overwritten
by an inferred answer."""

import json
import re
from uuid import uuid4

from ..matching import fold, skills, terms
from ..onepage import CONTACT, YEAR, heading, lines_of
from ..structure import parse, preferences
from . import tenure
from .store import dump, now, seal, unseal

# key, type, English, Portuguese, options. "private" values are stored protected and
# are never derived from a resume.
YESNO = ("yes", "no")
CATEGORIES = (
    ("personal", "Personal details", "Dados pessoais"),
    ("education", "Education", "Formação acadêmica"),
    ("experience", "Work experience", "Experiência profissional"),
    ("projects", "Projects", "Projetos"),
    ("skills", "Skills and time of use", "Competências e tempo de uso"),
    ("languages", "Languages", "Idiomas"),
    ("preferences", "Work preferences", "Preferências profissionais"),
    ("salary", "Compensation", "Remuneração"),
    ("availability", "Availability", "Disponibilidade"),
    ("goals", "Career goals", "Objetivos de carreira"),
    ("open", "Open questions", "Perguntas abertas"),
    ("legal", "Legal and personal statements", "Declarações legais e pessoais"),
)
F = {}


def field(key, category, kind, en, pt, options=(), private=False, hint=("", "")):
    F[key] = dict(
        key=key,
        category=category,
        kind=kind,
        en=en,
        pt=pt,
        options=list(options),
        private=private,
        hint=list(hint),
    )


for key, en, pt in (
    ("fullName", "Full name", "Nome completo"),
    ("preferredName", "Preferred name", "Nome preferencial"),
    ("email", "Email", "E-mail"),
    ("phone", "Phone with country code", "Telefone com código do país"),
    ("country", "Country", "País"),
    ("state", "State or region", "Estado"),
    ("city", "City", "Cidade"),
    ("address", "Street address", "Endereço"),
    ("postalCode", "Postal code", "CEP"),
    ("linkedin", "LinkedIn", "LinkedIn"),
    ("github", "GitHub", "GitHub"),
    ("portfolio", "Portfolio", "Portfólio"),
    ("website", "Personal website", "Site pessoal"),
):
    field(key, "personal", "text", en, pt)
field("nationality", "personal", "text", "Nationality", "Nacionalidade", private=True)
field("birthDate", "personal", "date", "Date of birth", "Data de nascimento", private=True)
field("cpf", "personal", "text", "CPF or national ID", "CPF", private=True)

field(
    "educationLevel",
    "education",
    "choice",
    "Highest level of education",
    "Maior escolaridade",
    (
        "high_school",
        "technical",
        "bachelor_ongoing",
        "bachelor_incomplete",
        "bachelor",
        "postgraduate",
        "master",
        "doctorate",
    ),
)
field("education", "education", "list", "Institutions and courses", "Instituições e cursos")
field("courses", "education", "lines", "Additional courses", "Cursos complementares")
field(
    "certifications", "education", "lines", "Certifications", "Certificações",
    hint=("One per line. Without any, choose \"Not applicable\": many forms ask and none is assumed.", "Uma por linha. Sem nenhuma, escolha \"Não se aplica\": muitos formulários perguntam e nenhuma é presumida."),
)
field("coursework", "education", "lines", "Relevant coursework", "Disciplinas relevantes")

field("experiences", "experience", "list", "Positions", "Cargos e empresas")
field(
    "professionalYears",
    "experience",
    "number",
    "Total professional experience in years",
    "Experiência profissional total em anos",
    hint=("Leave blank to calculate from dates.", "Deixe vazio para calcular pelas datas."),
)
field("leadershipYears", "experience", "number", "Years leading people", "Anos liderando pessoas")
field("teamExperience", "experience", "area", "Experience working in teams", "Experiência com equipes")
field("currentCompany", "experience", "text", "Current company", "Empresa atual")
field("currentRole", "experience", "text", "Current role", "Cargo atual")

field("projects", "projects", "list", "Projects", "Projetos")
field("skills", "skills", "list", "Skills", "Competências")
field(
    "softSkills",
    "skills",
    "lines",
    "Professional strengths",
    "Competências profissionais",
    hint=(
        "Communication, organization, leadership…",
        "Comunicação, organização, liderança…",
    ),
)
field("languages", "languages", "list", "Languages", "Idiomas")

for key, en, pt in (
    ("remote", "Can work remotely", "Aceita trabalho remoto"),
    ("hybrid", "Can work in a hybrid model", "Aceita trabalho híbrido"),
    ("onsite", "Can work on site", "Aceita trabalho presencial"),
    ("relocateCity", "Can move to another city", "Aceita mudar de cidade"),
    ("relocateCountry", "Can move to another country", "Aceita mudar de país"),
    ("travel", "Can travel for work", "Aceita viagens a trabalho"),
    ("shifts", "Can work shifts, nights or weekends", "Aceita turnos, noites ou fins de semana"),
    ("flexibleHours", "Accepts flexible hours", "Aceita horários flexíveis"),
    ("fullTime", "Full time", "Jornada integral"),
    ("partTime", "Part time", "Jornada parcial"),
    ("temporary", "Temporary contracts", "Contratos temporários"),
    ("contractor", "Contractor or PJ", "Prestação de serviços ou PJ"),
    ("clt", "Employee or CLT", "Contratação CLT"),
    ("internship", "Internships", "Estágios"),
    ("overtime", "Can work overtime", "Aceita horas extras"),
    ("talentPool", "Keep my resume for other roles", "Manter meu currículo para outras vagas"),
    ("marketing", "Receive news from employers", "Receber novidades das empresas"),
):
    field(key, "preferences", "yesno", en, pt, YESNO)
field("travelPercent", "preferences", "number", "Maximum travel (%)", "Máximo de viagens (%)")
field("workModel", "preferences", "choice", "Preferred work model", "Modelo de trabalho preferido", ("remote", "hybrid", "onsite"))
field("areas", "preferences", "lines", "Areas of interest", "Áreas de interesse")
field("desiredRoles", "preferences", "lines", "Desired roles", "Cargos desejados")
field("heardFrom", "preferences", "text", "How you heard about jobs", "Como conheceu as vagas")

field("salary", "salary", "salary", "Compensation rules", "Regras de remuneração")
field("currentSalary", "salary", "text", "Current compensation", "Remuneração atual", private=True)

field("startMode", "availability", "choice", "When you can start", "Quando pode começar", ("immediate", "notice", "date"))
field("noticeDays", "availability", "number", "Notice period in days", "Aviso prévio em dias")
field("startDate", "availability", "date", "Start date", "Data de início")
field("weeklyHours", "availability", "number", "Weekly hours available", "Horas semanais disponíveis")
field("timezone", "availability", "text", "Your time zone", "Seu fuso horário")
field("timezoneOverlap", "availability", "text", "Meeting hours in other time zones", "Horários de reunião em outros fusos")

for key, category, en, pt in (
    ("goalShort", "goals", "Goals for the next two years", "Objetivos para os próximos dois anos"),
    ("goalLong", "goals", "Long-term goals", "Objetivos de longo prazo"),
    ("motivation", "open", "What motivates you in a job", "O que motiva você em um trabalho"),
    ("strengths", "open", "What sets you apart", "Seus diferenciais"),
    ("contribution", "open", "How you usually contribute to a team", "Como você costuma contribuir para uma equipe"),
    ("about", "open", "About you", "Sobre você"),
    ("achievement", "open", "An achievement you are proud of", "Uma realização da qual se orgulha"),
    ("challenge", "open", "A difficult problem you solved", "Um problema difícil que você resolveu"),
    ("weakness", "open", "Something you are improving", "Um ponto que você está melhorando"),
    ("leaving", "open", "Why you are looking for a new job", "Por que busca um novo trabalho"),
):
    field(key, category, "area", en, pt)

for key, en, pt in (
    ("workAuthorization", "Countries where you may legally work", "Países onde pode trabalhar legalmente"),
    ("sponsorship", "Countries where you need visa sponsorship", "Países onde precisa de patrocínio de visto"),
):
    field(
        key,
        "legal",
        "lines",
        en,
        pt,
        private=True,
        hint=(
            "One country per line. Write * for every other country.",
            "Um país por linha. Escreva * para todos os outros países.",
        ),
    )
for key, en, pt in (
    ("ownVehicle", "Has a vehicle to use at work", "Tem veículo próprio para usar no trabalho"),
    ("driverLicense", "Holds a driver's license", "Possui carteira de habilitação"),
    ("adult", "Is 18 or older", "Tem 18 anos ou mais"),
    ("criminalRecord", "Has a criminal record", "Possui antecedentes criminais"),
    ("backgroundCheck", "Accepts a background check", "Aceita verificação de antecedentes"),
    ("nonCompete", "Is bound by a non-compete agreement", "Está sujeito a acordo de não concorrência"),
    ("workedHere", "Has worked for the companies being applied to", "Já trabalhou nas empresas em que se candidata"),
    ("relatives", "Has relatives in the companies being applied to", "Tem parentes nas empresas em que se candidata"),
    ("conflictInterest", "Has a conflict of interest with the companies being applied to", "Tem conflito de interesses com as empresas em que se candidata"),
    ("publicOfficial", "Is, was or is related to a government official or politically exposed person", "É, foi ou tem parentesco com agente público ou pessoa politicamente exposta"),
    ("neurodivergent", "Identifies as neurodivergent", "Se identifica como pessoa neurodivergente"),
    ("disability", "Has a disability", "É pessoa com deficiência"),
    ("veteran", "Is a military veteran", "É veterano militar"),
    ("consentPrivacy", "Accepts the privacy terms of each application", "Aceita os termos de privacidade de cada candidatura"),
    ("consentTruth", "Declares that the information in each application is true", "Declara que as informações de cada candidatura são verdadeiras"),
    ("consentTerms", "Accepts the terms of use of each application", "Aceita os termos de uso de cada candidatura"),
):
    field(key, "legal", "yesno", en, pt, YESNO, private=True)
field(
    "disabilityType", "legal", "choice", "Type of disability", "Tipo de deficiência",
    ("physical", "hearing", "visual", "intellectual", "psychosocial", "autism", "neurodivergence", "chronic", "multiple", "rehabilitated", "other"),
    private=True,
    hint=("Used only when a form asks which one.", "Usado só quando o formulário pergunta qual."),
)
field(
    "disabilityNearest", "legal", "choice", "When a form does not offer your type, choose", "Quando o formulário não oferecer o seu tipo, marcar",
    ("physical", "hearing", "visual", "intellectual", "psychosocial", "multiple", "rehabilitated", "decline"),
    private=True,
    hint=("Many forms list only the categories of the law. Without this, JobHack stops and asks you.", "Muitos formulários listam só as categorias da lei. Sem isto, o JobHack para e pergunta a você."),
)
field(
    "disabilityDescription", "legal", "text", "Your disability, in your words", "Sua deficiência, com suas palavras", private=True,
    hint=("For forms with a text field. It is sent exactly as written.", "Para formulários com campo de texto. É enviada exatamente como escrita."),
)
field("disabilityCode", "legal", "text", "ICD code of the medical report", "CID do laudo", private=True)
field("disabilityReport", "legal", "yesno", "Has a medical report of the disability", "Possui laudo médico da deficiência", YESNO, private=True)
field(
    "accommodationNeeded", "legal", "yesno", "Needs accommodations in interviews or at work", "Precisa de adaptações nas entrevistas ou no trabalho", YESNO, private=True,
)
field("hispanic", "legal", "yesno", "Is Hispanic or Latino, as asked by US forms", "É hispânico ou latino, como perguntam formulários dos EUA", YESNO, private=True)
for key, en, pt in (
    ("licenseClass", "Driver's license class", "Categoria da habilitação"),
    ("gender", "Gender", "Gênero"),
    ("pronouns", "Pronouns", "Pronomes"),
    ("race", "Race or ethnicity", "Raça ou etnia"),
    ("orientation", "Sexual orientation", "Orientação sexual"),
    ("disabilityDetail", "Which accommodations, if you need any", "Quais adaptações, se precisar de alguma"),
):
    field(key, "legal", "text", en, pt, private=True)
field(
    "demographics",
    "legal",
    "choice",
    "Demographic questions left blank above",
    "Perguntas demográficas não respondidas acima",
    ("review", "decline"),
    private=True,
)

STATES = ("known", "unknown", "na")
ROWS = {
    "education": ("institution", "course", "degree", "status", "start", "end", "detail"),
    "experiences": (
        "company", "title", "start", "end", "kind", "mode", "contract",
        "text", "tools", "results",
    ),
    "projects": ("name", "text", "start", "end", "kind", "tools", "url"),
    "skills": ("name", "years", "professionalYears", "practicalYears", "academicYears", "level", "detail"),
    "languages": ("name", "level", "reading", "writing", "speaking", "certificate", "since"),
}
KINDS = ("professional", "internship", "freelance", "independent", "academic", "volunteer")
LEVELS = ("theory", "familiar", "academic", "practical", "professional", "proven", "specialist")
FLUENCY = ("basic", "intermediate", "advanced", "fluent", "native")


def clean_row(key, row, origin):
    if not isinstance(row, dict):
        raise ValueError("Invalid profile entry.")
    out = {}
    for name in ROWS[key]:
        value = row.get(name, "")
        if isinstance(value, list):
            value = ", ".join(str(v) for v in value)
        value = str(value if value is not None else "").strip()[:3000]
        if name in ("start", "end") and value:
            if not re.fullmatch(r"(?:19|20)\d\d(?:-(?:0[1-9]|1[0-2]))?", value):
                raise ValueError("Use dates as YYYY or YYYY-MM.")
        if (name.endswith("Years") or name == "years") and value:
            value = value.replace(",", ".")
            if not re.fullmatch(r"\d{1,2}(?:\.\d{1,2})?", value) or float(value) > 60:
                raise ValueError("Enter years between 0 and 60.")
        out[name] = value
    if row.get("current") is True:
        out["current"] = True
        out["end"] = ""
    if out.get("kind") and out["kind"] not in KINDS:
        raise ValueError("Invalid profile entry.")
    if key == "skills" and out["level"] and out["level"] not in LEVELS:
        raise ValueError("Invalid profile entry.")
    main = {"education": "institution", "experiences": "title"}.get(key, "name")
    if not out[main] and not out.get("company") and not out.get("course"):
        return None
    out["id"] = str(row.get("id") or uuid4().hex)[:40]
    out["origin"] = row.get("origin") if row.get("origin") in ORIGINS else origin
    return out


ORIGINS = ("user", "resume", "version", "workbench", "settings", "review")
SALARY = ("min", "ideal", "max", "currency", "period", "contract")


def clean_salary(value):
    """Base rule plus overrides. Each override has a scope and its own amounts."""

    def amounts(row):
        out = {}
        for name in ("min", "ideal", "max"):
            raw = str(row.get(name) or "").replace(" ", "")
            if raw:
                if not re.fullmatch(r"\d{1,9}(?:\.\d{1,2})?", raw):
                    raise ValueError("Enter compensation as plain numbers.")
                out[name] = float(raw)
        out["currency"] = str(row.get("currency") or "BRL").upper()[:3]
        if not re.fullmatch("[A-Z]{3}", out["currency"]):
            raise ValueError("Use a three-letter currency.")
        out["period"] = row.get("period") if row.get("period") in ("month", "year", "hour") else "month"
        out["contract"] = str(row.get("contract") or "")[:10].upper()
        return out

    result = amounts(value)
    result["negotiable"] = value.get("negotiable") is not False
    result["strategy"] = "market" if value.get("strategy") == "market" else "profile"
    result["hours"] = min(max(float(value.get("hours") or 160), 1), 300)
    result["salaries"] = min(max(float(value.get("salaries") or 12), 12), 16)
    rates = value.get("rates") or {}
    if not isinstance(rates, dict) or len(rates) > 30:
        raise ValueError("Invalid exchange rates.")
    # One unit of the foreign currency in BRL, typed by the candidate.
    result["rates"] = {
        k.upper(): float(v)
        for k, v in rates.items()
        if re.fullmatch("[A-Za-z]{3}", k) and v and float(v) > 0
    }
    rules = value.get("rules") or []
    if not isinstance(rules, list) or len(rules) > 60:
        raise ValueError("Invalid compensation rules.")
    result["rules"] = []
    for rule in rules:
        row = amounts(rule)
        for name in ("family", "level", "country", "mode"):
            row[name] = str(rule.get(name) or "")[:60]
        row["strategy"] = "market" if rule.get("strategy") == "market" else "profile"
        if any(row[n] for n in ("family", "level", "country", "mode", "contract")):
            result["rules"].append(row)
    return result


def clean(key, value):
    spec = F[key]
    kind = spec["kind"]
    if kind == "list":
        if not isinstance(value, list) or len(value) > 200:
            raise ValueError("Invalid profile entry.")
        return [r for r in (clean_row(key, row, "user") for row in value) if r]
    if kind == "salary":
        if not isinstance(value, dict):
            raise ValueError("Invalid compensation rules.")
        return clean_salary(value)
    if kind == "lines":
        rows = value if isinstance(value, list) else str(value or "").splitlines()
        return [str(r).strip()[:300] for r in rows if str(r).strip()][:100]
    value = str(value if value is not None else "").strip()
    if kind == "number" and value:
        value = value.replace(",", ".")
        if not re.fullmatch(r"\d{1,4}(?:\.\d{1,2})?", value):
            raise ValueError("Enter a valid number.")
    if kind == "date" and value and not re.fullmatch(r"(?:19|20)\d\d-\d\d-\d\d", value):
        raise ValueError("Enter a valid date.")
    if kind in ("yesno", "choice") and value and value not in spec["options"]:
        raise ValueError("Choose one of the available options.")
    return value[: 4000 if kind == "area" else 400]


class Profile:
    """Read-only view used by the answer engine."""

    def __init__(self, rows=None):
        self.rows = rows or {}

    def value(self, key):
        row = self.rows.get(key)
        return row["value"] if row and row["state"] == "known" else None

    def state(self, key):
        row = self.rows.get(key)
        return row["state"] if row else ""

    def origin(self, key):
        row = self.rows.get(key)
        return row["origin"] if row else ""

    def items(self, key):
        return self.value(key) or []

    def yes(self, key):
        return {"yes": True, "no": False}.get(self.value(key))

    def name(self):
        return self.value("fullName") or ""


def load(db, private=True):
    rows = {}
    for row in db.execute("SELECT key,value,state,origin,sealed,at FROM apply_fact"):
        if row["key"] not in F:
            continue
        value = row["value"]
        if row["sealed"]:
            if not private:
                continue
            value = unseal(value)
        else:
            value = json.loads(value)
        rows[row["key"]] = dict(
            value=value, state=row["state"], origin=row["origin"], at=row["at"]
        )
    return Profile(rows)


def put(db, key, value, state, origin):
    private = F[key]["private"]
    db.execute(
        "INSERT OR REPLACE INTO apply_fact VALUES(?,?,?,?,?,?)",
        (key, seal(value) if private else dump(value), state, origin, int(private), now()),
    )


def save(db, fields):
    """Partial save from the setup form. Clearing a value removes it."""
    if not isinstance(fields, dict) or not set(fields) <= set(F):
        raise ValueError("Unknown profile field.")
    for key, row in fields.items():
        state = row.get("state", "known")
        if state not in STATES:
            raise ValueError("Invalid profile entry.")
        value = clean(key, row.get("value")) if state == "known" else ""
        if state == "known" and value in ("", []):
            db.execute("DELETE FROM apply_fact WHERE key=?", (key,))
        else:
            put(db, key, value, state, "user")


# ---------------------------------------------------------------- resume import

LINKS = {
    "linkedin": re.compile(r"(?:https?://)?(?:[\w-]+\.)?linkedin\.com/in/[\w%-]+", re.I),
    "github": re.compile(r"(?:https?://)?(?:www\.)?github\.com/[\w-]+", re.I),
}
MAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}")
PHONE = re.compile(r"(?:\+\d{1,3}[\s.-]?)?(?:\(\d{2,3}\)|\d{2,3})[\s.-]?\d{3,5}[\s.-]?\d{4}\b")
URL = re.compile(r"(?:https?://|www\.)[^\s|,;]+|\b[\w-]+\.(?:com|dev|io|me|net|org|art)(?:\.br)?(?:/[^\s|,;]*)?", re.I)
INTERN = re.compile(r"\b(?:estagi\w*|intern|internship|trainee|aprendiz)\b")
FREELANCE = re.compile(r"\b(?:freelanc\w*|autonom[oa]|self.employed|consultant)\b")
INDEPENDENT = re.compile(r"\b(?:indie|independent\w*|independente|personal|pessoal|hobby|game jam|open source)\b")
ACADEMIC = re.compile(r"\b(?:academic\w*|universit\w*|universidade|faculdade|tcc|monitor\w*|bolsista|iniciacao cientifica|coursework|curso|disciplina)\b")
VOLUNTEER = re.compile(r"\b(?:volunt\w+)\b")
LANGUAGES = {
    "english": ("ingles", "english"),
    "portuguese": ("portugues", "portuguese"),
    "spanish": ("espanhol", "spanish", "espanol"),
    "french": ("frances", "french"),
    "german": ("alemao", "german"),
    "italian": ("italiano", "italian"),
    "japanese": ("japones", "japanese"),
    "chinese": ("mandarim", "chines", "chinese", "mandarin"),
    "korean": ("coreano", "korean"),
    "russian": ("russo", "russian"),
}
FLUENT = (
    ("native", r"nativ\w*|mother tongue|materna|bilingual|bilingue"),
    ("fluent", r"fluen\w*|c2|c1"),
    ("advanced", r"avancad\w*|advanced|proficien\w*|b2"),
    ("intermediate", r"intermedi\w*|b1|conversation\w*"),
    ("basic", r"basic\w*|beginner|iniciante|a1|a2|elementary"),
)
DEGREES = (
    ("doctorate", r"doutorado|doctora\w*|phd|ph\.d"),
    ("master", r"mestrado|master\w*|msc|m\.sc|mba"),
    ("postgraduate", r"pos.graduacao|especializacao|postgraduate|lato sensu"),
    ("bachelor", r"bacharel\w*|bachelor\w*|graduacao|licenciatura|tecnologo|bsc|b\.sc|ba in|ba|superior|undergraduate|degree"),
    ("technical", r"tecnico|technical|vocational"),
    ("high_school", r"ensino medio|high school"),
)


def language_key(text):
    text = fold(text)
    for key, names in LANGUAGES.items():
        if any(re.search(r"\b" + n + r"\b", text) for n in names):
            return key
    return ""


def fluency(text):
    text = fold(text)
    for key, rule in FLUENT:
        if re.search(r"\b(?:" + rule + r")\b", text):
            return key
    return ""


def degree(text):
    text = fold(text)
    for key, rule in DEGREES:
        if re.search(r"(?<!\w)(?:" + rule + r")(?!\w)", text):
            return key
    return ""


def kind_of(text, default="professional"):
    text = fold(text)
    for key, rule in (
        ("volunteer", VOLUNTEER),
        ("internship", INTERN),
        ("freelance", FREELANCE),
        ("independent", INDEPENDENT),
        ("academic", ACADEMIC),
    ):
        if rule.search(text):
            return key
    return default


def month_text(value):
    return "%04d-%02d" % (value // 12, value % 12 + 1)


def interval(row, today=None):
    """Dates typed by the candidate, else the ones recognized in a heading."""
    if row.get("start"):
        return tenure.dates(row["start"], row.get("end", ""), row.get("current") is True, today)
    return None


def blocks(body):
    """Heading and bullets. A role on its own line belongs to the dated employer below."""
    from ..rewrite import paragraphs

    out = []
    for head, bullets in paragraphs(body):
        if (
            out
            and not out[-1][1]
            and not YEAR.search(" ".join(out[-1][0]))
            and YEAR.search(" ".join(head))
        ):
            out[-1] = (out[-1][0] + head, bullets)
        elif head or bullets:
            out.append((head, bullets))
    return out


def period(text):
    """Period fields for the form. A year-only date stays year-only."""
    folded = fold(text.replace("–", "-").replace("—", "-"))
    hit = tenure.RANGE.search(folded) or tenure.SINCE.search(folded) or tenure.SINGLE.search(folded)
    if not hit:
        return {}

    def show(prefix):
        year, month = tenure.point(hit, prefix)
        return "%04d-%02d" % (year, month) if month else str(year)

    named = hit.re.groupindex
    out = dict(start=show("a"))
    if hit.re is tenure.SINCE or ("open" in named and hit["open"]):
        out["current"] = True
    elif hit.re is tenure.RANGE:
        out["end"] = show("b")
    return out


def extract(text, origin="resume", extra=()):
    """Facts written in a resume. Nothing here is estimated."""
    lines = lines_of(text)
    if not lines:
        return {}
    pt, header, sections = parse(lines, "pt", preferences({}), heading, CONTACT, YEAR)
    top = "\n".join(lines[:12])
    out = {}
    name = re.split(r"\s[|·•–—]\s| - ", lines[0])[0].strip()
    if 2 <= len(name.split()) <= 7 and not re.search(r"[\d@/:]", name) and not heading(name):
        out["fullName"] = name
    mail = MAIL.search(top)
    if mail:
        out["email"] = mail[0]
    phone = PHONE.search(re.sub(r"https?://\S+", " ", top))
    if phone:
        out["phone"] = phone[0]
    for key, rule in LINKS.items():
        hit = rule.search(text)
        if hit:
            out[key] = hit[0] if hit[0].startswith("http") else "https://" + hit[0]
    for hit in URL.finditer(MAIL.sub(" ", top)):
        url = hit[0].rstrip(".")
        if not re.search(r"linkedin\.com|github\.com|gmail|hotmail|outlook", url, re.I):
            out["portfolio"] = url if url.startswith("http") else "https://" + url
            break
    for line in header[1:5]:
        place = re.search(
            r"(?:^|[|·•]\s*)([A-ZÀ-Ý][\w'’À-ÿ. ]{2,40}?)\s*(?:,|-|/|–)\s*([A-Z]{2})\b(?:\s*,?\s*(Brasil|Brazil))?",
            line,
        )
        if place:
            out["city"], out["state"] = place[1].strip(), place[2]
            if place[3]:
                out["country"] = "Brasil" if pt else "Brazil"
            break
    experiences, projects, education, languages, listed = [], [], [], [], []
    for label, kind, body in sections:
        if kind in ("experience", "projects"):
            for head, bullets in blocks(body):
                joined = " | ".join(head)
                parts = tenure.strip(joined)
                if not parts and not bullets:
                    continue
                detail = "\n".join(bullets)
                row = dict(
                    period(joined),
                    text=detail,
                    tools=", ".join(
                        # An employer called "Lua" is not evidence of the language.
                        sorted(skills(fold((parts[0] if parts else "") + " \n " + detail), extra))
                    ),
                    kind=kind_of(joined, "professional" if kind == "experience" else "independent"),
                )
                if kind == "experience":
                    row.update(
                        title=parts[0] if parts else "",
                        company=parts[1] if len(parts) > 1 else "",
                    )
                    experiences.append(clean_row("experiences", row, origin))
                else:
                    row["name"] = parts[0] if parts else ""
                    projects.append(clean_row("projects", row, origin))
        elif kind == "education":
            for line in body:
                if line.startswith("- ") or len(line) > 180:
                    continue
                parts = tenure.strip(line)
                if not parts:
                    continue
                level = degree(line)
                status = ""
                if re.search(r"\b(?:cursando|em andamento|in progress|expected|previsao|previsto|ongoing)\b", fold(line)):
                    status = "ongoing"
                elif re.search(r"\b(?:incomplet\w*|trancad\w*|interrupted)\b", fold(line)):
                    status = "incomplete"
                elif level and YEAR.search(line):
                    status = "complete"
                schooled = [p for p in parts if ACADEMIC.search(fold(p)) or re.search(r"\b(?:school|college|instituto|institute|senai|senac|puc|usp|uf\w+)\b", fold(p))]
                school = schooled[0] if schooled else parts[1] if len(parts) > 1 else ""
                course = next((p for p in parts if p != school), "")
                education.append(
                    clean_row(
                        "education",
                        dict(period(line), institution=school, course=course, degree=level, status=status),
                        origin,
                    )
                )
        elif kind == "languages":
            for part in re.split(r"[\n;|·]|,(?!\s*(?:c1|c2|b1|b2|a1|a2))", "\n".join(body), flags=re.I):
                key = language_key(part)
                if key and key not in {r["name"] for r in languages}:
                    languages.append(clean_row("languages", dict(name=key, level=fluency(part)), origin))
        elif kind == "skills":
            listed += body
        elif kind == "other" and re.search(r"certific|licen", fold(label)):
            out["certifications"] = [r.removeprefix("- ")[:300] for r in body][:60]
        elif kind == "other" and re.search(r"curso|course", fold(label)):
            out["courses"] = [r.removeprefix("- ")[:300] for r in body][:60]
    names = {}
    for row in listed:
        for part in re.split(r"[,;|·•]|\s/\s", re.sub(r"^[^:]{2,40}:\s*", "", row.removeprefix("- "))):
            part = part.strip(" .")
            if not 1 < len(part) <= 48 or re.match(r"(?i)(?:no|sem|without)\b", part):
                continue
            level = {"basic": "familiar", "advanced": "practical"}.get(fluency(part), "")
            label = re.sub(r"\s*\([^)]*\)\s*$", "", part)
            if language_key(label) and len(label.split()) < 3:
                continue
            names.setdefault(fold(label), dict(name=label, level=level))
    # A stated duration is a fact: "5 years of Unity", "Unity (5 anos)".
    for row in lines:
        for hit in re.finditer(
            r"(\d{1,2})\+?\s*(?:years?|anos?)\s*(?:of |de |com |with |in |em )?(?:experience |experiencia )?(?:with |in |com |em |de )?([\w+#. ]{1,28})|([\w+#. ]{1,28}?)\s*\((\d{1,2})\+?\s*(?:years?|anos?)\)",
            fold(row),
        ):
            for key in skills(hit[2] or hit[3] or "", extra):
                names.setdefault(fold(key), dict(name=key))["years"] = hit[1] or hit[4]
    out.update(
        experiences=[r for r in experiences if r],
        projects=[r for r in projects if r],
        education=[r for r in education if r],
        languages=[r for r in languages if r],
        skills=[r for r in (clean_row("skills", n, origin) for n in names.values()) if r],
    )
    if education:
        order = [k for k, _ in DEGREES]
        best = min(
            (r for r in out["education"] if r["degree"]),
            key=lambda r: order.index(r["degree"]),
            default=None,
        )
        if best:
            level = best["degree"]
            if level == "bachelor":
                level = {"ongoing": "bachelor_ongoing", "incomplete": "bachelor_incomplete"}.get(best["status"], level)
            out["educationLevel"] = level
    current = next((r for r in out["experiences"] if r.get("current")), None)
    if current:
        out["currentCompany"], out["currentRole"] = current["company"], current["title"]
    return {k: v for k, v in out.items() if v}


def identity(key, row):
    if key == "experiences":
        return fold(row["company"] + "|" + row["title"])
    if key == "education":
        return fold(row["institution"] + "|" + row["course"])
    return fold(row["name"])


def merge(db, found, origin="resume"):
    """Fill gaps only. Values typed, skipped or marked not applicable are kept."""
    current = load(db)
    changed = []
    for key, value in found.items():
        if key not in F or F[key]["private"]:
            continue
        row = current.rows.get(key)
        if F[key]["kind"] == "list":
            if row and row["state"] != "known":
                continue
            kept = [
                r for r in (row["value"] if row else [])
                if r["origin"] == "user" or r["origin"] != origin
            ]
            known = {identity(key, r) for r in kept}
            rows = kept + [r for r in value if identity(key, r) not in known]
            if rows != (row["value"] if row else []):
                put(db, key, rows, "known", row["origin"] if row else origin)
                changed.append(key)
        elif not row or (row["origin"] != "user" and row["value"] != value):
            put(db, key, clean(key, value), "known", origin)
            changed.append(key)
    return changed


def sync(service, db):
    """Import saved resume, portfolio cards, kit and declared skills."""
    from .. import knowledge, workkit

    resume = service.get(db, "resume", "")
    extra = terms(service.get(db, "profile", {}).get("extra", ""))
    changed = []
    if resume:
        changed += merge(db, extract(resume, "resume", extra), "resume")
    cards = {
        fold(x["name"]): x
        for x in knowledge.portfolio(service, db)
        + [i for i in workkit.records(service, db) if i.get("kind") == "project"]
    }
    if cards:
        rows = [
            clean_row(
                "projects",
                dict(
                    period(c["detail"]),
                    name=c["name"],
                    text=c["detail"],
                    kind=kind_of(c["name"] + " " + c["detail"], "independent"),
                    tools=", ".join(sorted(skills(fold(c["name"] + " " + c["detail"]), extra))),
                ),
                "workbench",
            )
            for c in cards.values()
        ]
        changed += merge(db, dict(projects=[r for r in rows if r]), "workbench")
    declared = knowledge.profile(service, db)
    if declared:
        changed += merge(
            db, dict(skills=[clean_row("skills", dict(name=n), "settings") for n in declared]), "settings"
        )
    name = service.get(db, "displayName", "")
    if name:
        changed += merge(db, dict(preferredName=name.split()[0]), "settings")
    return sorted(set(changed))


def view(db):
    rows = load(db).rows
    filled = {}
    for key, spec in F.items():
        done, total = filled.get(spec["category"], (0, 0))
        filled[spec["category"]] = (done + (key in rows), total + 1)
    return dict(
        categories=[
            dict(id=i, en=en, pt=pt, done=filled[i][0], total=filled[i][1])
            for i, en, pt in CATEGORIES
        ],
        fields=list(F.values()),
        values=rows,
        rows={k: list(v) for k, v in ROWS.items()},
        kinds=KINDS,
        levels=LEVELS,
        fluency=FLUENCY,
    )
