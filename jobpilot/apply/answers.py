"""Intelligent Application Response Engine.

Order of sources: approved answer or typed profile, resume and dates, authorized
inference, contextual composition, review. Each answer records the rule and the facts
behind it, and an answer produced by a policy is labelled as such."""

import re
from dataclasses import asdict, dataclass, field, replace
from datetime import date, timedelta

from ..matching import fold, skills
from . import bank, countries, families, options, policy, salary, tenure
from .composer import Composer, approach
from .evidence import Evidence
from .profile import clean_salary, language_key
from .questions import (
    BASED, COUNTRIES, MOVING, STAYING, city_country, country_key, interpret, minimum_of, normalize, subjects_of, yes_no,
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
    "statement-derived": ("statement", "Follows from a statement you provided", "Decorre de uma declaração fornecida por você"),
    "not-applicable": ("inference", "Does not apply, given the previous answer", "Não se aplica, pela resposta anterior"),
    "typed": ("fact", "Filled in by you on the page", "Preenchida por você na página"),
    "history": ("inference", "From your application history in JobHack", "Pelo seu histórico de candidaturas no JobHack"),
    "estimated": ("inference", "Estimated from your profile, by your autonomous mode", "Estimada com base no seu perfil, pelo seu modo autônomo"),
    "posting": ("inference", "You chose this job, so its conditions are accepted, by your autonomous mode", "Você escolheu esta vaga, então as condições dela são aceitas, pelo seu modo autônomo"),
    "favorable": ("assumption", "Favorable answer about working conditions, by your autonomous mode", "Resposta favorável sobre condições de trabalho, pelo seu modo autônomo"),
    "salary-estimated": ("preference", "Your compensation, converted with an approximate rate", "Sua remuneração, convertida por uma cotação aproximada"),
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
OBLIGATORY = ("neurodivergent", "race", "hispanic", "gender", "orientation", "veteran", "disability", "disabilityType", "pronouns")
DISABILITIES = {
    "physical": ("Physical", "Física"), "hearing": ("Hearing", "Auditiva"), "visual": ("Visual", "Visual"),
    "intellectual": ("Intellectual", "Intelectual"), "psychosocial": ("Psychosocial", "Psicossocial"),
    "autism": ("Autism spectrum", "Transtorno do Espectro Autista"), "neurodivergence": ("Neurodivergence", "Neurodivergência"),
    "chronic": ("Long-term condition", "Condição crônica"), "multiple": ("Multiple", "Múltipla"),
    "rehabilitated": ("Rehabilitated worker", "Reabilitado do INSS"), "other": ("Other", "Outra"),
}
# Rules that state something the person did not say, allowed only by the autonomous mode.
GUESSED = ("estimated", "posting", "favorable")
FAVORABLE = re.compile(r"\b(?:comfortable|confortavel|willing|able to|capable|open to|happy to|ready to|available|availability|disponibilidade|disponivel|dispost\w+|aceita\w*|concorda|consegue|conseguiria|pode|poderia|can you|could you|would you|will you|are you ok\w*|interest\w*|interesse|gostaria|access to|acesso a|reliable|stable|estavel|equipamento|internet|computador|computer|notebook|laptop|quiet|commit|compromet\w+|topa|estaria|enjoy|gosta|conhece|familiar with (?:our|us)|heard of|read (?:the|our)|leu)\b")
ADVERSE = re.compile(r"\b(?:need|require\w*|precis\w+|necessit\w+|unable|cannot|can'?t|not|nao|other offers|outras propostas|unpaid|without pay|nao remunerad\w+|voluntari\w+|fees?|taxa|pagar|pay for|lower|reducao|relocat\w+|mudar|mudanca|weapons?|armas?|only|apenas|somente)\b")
# A question about work can be answered with work. "What is your favorite color" cannot.
WORKISH = re.compile(r"\b(?:work\w*|trabalh\w+|experien\w+|projects?|projetos?|teams?|equipes?|times?|role|vaga|cargo|skills?|competenc\w+|habilidad\w+|process\w*|tools?|ferramentas?|clients?|clientes?|customers?|users?|usuarios?|stakeholders?|products?|produtos?|deliver\w*|entreg\w+|deadlines?|prazos?|results?|resultados?|carreira|career|profession\w+|profissiona\w+|responsib\w+|atividades?|rotina|problems?|problemas?|solutions?|solu\w+|strateg\w*|estrateg\w*|quality|qualidade|decisions?|decis\w+|data|dados|metrics?|metricas?|design|code|codigo|software|system\w*|sistema\w*|company|empresa|industry|setor|situation|situacao)\b")
# A yes to these states a fact nobody told JobHack, so the estimate is "no".
SOFT = re.compile(r"\b(?:analytic\w*|analitic\w*|communicat\w+|comunicac\w+|organi[sz]a\w+|organizac\w+|problem.solving|resolucao de problemas|teamwork|trabalho em equipe|time management|gestao de tempo|attention to detail|atencao a detalhes|adaptab\w+|proativ\w+|proactiv\w+|creativ\w+|criativ\w+|interpersonal|interpesso\w+|writing|escrita|aprend\w+|learn\w*)\b")
UNSAID = re.compile(r"\b(?:refer(?:red|ral)|indicad[oa]|indicacao|know (?:any|some)(?:one|body)|conhece (?:alg|uma pessoa)|been rejected|members?|contributors?|submit(?:ted)?|enviou|contact your (?:current|present)|business entity|used\b.{0,40}\bbefore|before\b.{0,20}\bused|other offers|outras? (?:propostas|ofertas)|second job|side business\w*)\b")
CLAIMED = re.compile(r"\b(?:experien\w+|knowledge|conheciment\w+|understanding|proficien\w+|expertise|demonstrated|proven|do you (?:currently |regularly )?use|voce (?:usa|utiliza)|track record|vivencia\w*|habilidad\w+|atuou|atuacao|trabalhou|have you (?:built|led|managed|worked|operated|used|shipped|designed|delivered|owned)|ja (?:liderou|usou|geriu|desenvolveu|participou))\b")
RATING = re.compile(r"\b(?:rate|level|nivel|scale|escala|avali\w+|how (?:proficient|comfortable|familiar|skilled|strong|confident)|quao)\b")
STOP = {"with", "para", "como", "mais", "from", "that", "this", "have", "years", "anos", "experience", "experiencia", "work", "trabalho", "other", "outro", "outra"}
# Abbreviations shared with states of the USA are left out.
STATES = re.compile(r"(?:^|[,/ (-])(?:SP|RJ|MG|RS|PR|BA|CE|PE|DF|GO|ES|RN|PB|PI|SE|AM)(?=$|[,/ )-])")
BRAZIL = re.compile(r"(?<!\w)(?:sao paulo|rio de janeiro|belo horizonte|curitiba|porto alegre|recife|fortaleza|salvador|florianopolis|brasilia|campinas|goiania|manaus|vitoria)(?!\w)")
LATIN = ("brazil", "argentina", "mexico", "chile", "colombia", "peru", "uruguay", "paraguay", "bolivia", "ecuador", "venezuela", "costa rica", "panama")
# Words of a location that name no place.
NOWHERE = re.compile(r"\b(?:fully|100%|remot\w+|anywhere|worldwide|global\w*|qualquer lugar|home.?office|work from home|any location|flexible|hybrid|hibrid\w+|only|first|or|and|ou|e|in|the|world|a confirmar|multiple locations?|distributed)\b|100%")
def countries_in(text):
    return [k for k, rule in COUNTRIES.items() if rule.search(text)]


RATES = dict(USD=5.4, EUR=6.2, GBP=7.2, CAD=3.9)  # Approximate, used only when none was typed.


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
        self.known, self.told = {}, {}
        self.section = "work"

    # --------------------------------------------------------- form context

    def read(self, fields, lang="", hints=None):
        """Interpret a whole form first: a minimum asked in one question sets the base
        for the others, so the same form never receives two different periods."""
        self.lang = lang or self.lang
        rows, last = [], None
        for f in fields:
            parent = self.known.get(normalize(f["after"])) if f.get("after") else last
            last = interpret(f, lang=self.lang, extra=self.extra, hints=hints, parent=parent)
            self.known[last.norm] = last
            # Months and years belong to the job or to the course listed just before them.
            if last.intent in ("currentCompany", "currentRole", "institution", "degree"):
                self.section = "work" if last.intent.startswith("current") else "education"
            rows.append(replace(last, scope=self.section) if last.intent in ("periodDate", "ongoing") else last)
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
            found = self.approved(question, context) or self.solve(question, p, required)
            if found.category in "BCDEF" and p["action"] != "auto" and found.rule not in ("bank", "optional"):
                if isinstance(found.value, str):
                    draft = found.value
                raise Refused("review-category", draft)
            found = self.check(question, found)
            found.nature = found.nature or RULES[found.rule][0]
            found.applied = p["applied"]
            self.told[question.norm] = found.text
            return found
        except Refused as stop:
            optional = not required and p["optionalBlank"]
            if optional and (stop.reason != "review-category" or question.category in "FE" or question.intent == "coverLetter"):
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
        try:
            out = self.shape(q, value, "bank", dict(facts=[dict(kind="bank", name=str(hit["id"]), origin="user")]))
            self.check(q, out)
        except Refused:
            return None  # Saved for a field of another shape: the profile may still answer.
        out.confidence = hit["confidence"]
        return out

    def solve(self, q, p, required=True):
        """The documented answer first. The autonomous mode then estimates, except for
        personal statements."""
        company = fold(self.job.get("company", "")).strip()
        if q.category != "E" and q.kind in ("yesno", "choice") and len(company) > 1 and re.search(r"\b(?:trabalhou|trabalha|worked|work|employed|employee|funcionari[oa])\b.{0,40}\b" + re.escape(company) + r"\b", q.norm) and re.search(r"^(?:voce |have |do |are |did |ja |previously |ever )", q.norm):
            q = replace(q, intent="workedHere", category="E", key="workedHere", nature="statement", subjects=())
        mine = q.intent.startswith("disability") and self.profile.value("disability") == "yes"
        if q.depends and not mine and (yes_no(self.told.get(q.parent, "")) == "no" or options.PASS.search(fold(self.told.get(q.parent, "")).strip(" ."))):
            if not required:
                raise Refused("statement-missing")
            return self.void(q)
        before = fold(self.told.get(q.parent, ""))
        if before and re.match(r"(?:if|se|caso|when|quando)\b.{0,40}\b(?:other|outr[oa])\b", q.norm) and not re.search(r"\b(?:other|outr[oa]s?)\b", before):
            # "If other, which one?" after a choice that was in the list.
            if not required:
                raise Refused("statement-missing")
            return self.void(q)
        try:
            return self.check(q, self.resolve(q, p))
        except Refused as stop:
            if q.category == "E" or not p["openQuestions"] or not required or stop.reason in ("review-category", "statement-missing", "consent-required"):
                raise
            found = self.estimate(q, p)
            if not found:
                raise
            return found

    def void(self, q):
        """"If yes, which one?" after a "No"."""
        pt = q.lang == "pt"
        base = dict(rule="not-applicable", category=q.category, intent=q.intent)
        if q.options:
            index = options.not_applicable(q.options)
            if index is None:
                index = options.pick_yes_no(False, q.options)
            if index is None:
                raise Refused("no-option")
            text = q.options[index]
            return Answer([text] if q.kind == "multi" else text, text, indexes=(index,), **base)
        if q.kind == "check":
            return Answer(False, "Não" if pt else "No", **base)
        if q.kind == "date":
            raise Refused("format")
        text = "0" if q.kind == "number" else "Não se aplica" if pt else "Not applicable"
        return Answer(text, text, **base)

    def estimate(self, q, p):
        """Best supported answer to something the profile does not say. Labelled as an
        estimate in the receipt. None when nothing sustains it."""
        try:
            if q.category == "D":
                found = self.accept(q, p)
                if found:
                    return self.check(q, found)
            if q.kind in ("yesno", "check"):
                if q.category in "BF" and CLAIMED.search(q.norm):
                    if self.supported(q.norm) > 0.6:
                        return self.shape(q, True, "estimated", dict(confidence=0.5))
                    return self.shape(q, False, "absent-zero") if p["absentZero"] else None
                if q.category in "BCF" and UNSAID.search(q.norm):
                    return self.shape(q, False, "estimated", dict(confidence=0.5))
                if q.category in "BDF" and FAVORABLE.search(q.norm) and not ADVERSE.search(q.norm):
                    return self.shape(q, True, "favorable", dict(confidence=0.5))
                return None
            if q.kind in ("choice", "multi"):
                return self.estimate_choice(q, p)
            if q.kind in ("text", "area") and q.category in "BF" and UNSAID.search(q.norm):
                return self.shape(q, False, "estimated", dict(confidence=0.5))
            if q.kind in ("text", "area") and q.category in "BCF":
                return self.check(q, self.compose(replace(q, intent="open", category=q.category), p))
        except Refused:
            pass
        return None

    def supported(self, text):
        """Share of the words of a sentence that appear in the history of the person."""
        body = self.evidence.body + " " + " ".join(t for _, _, t in self.evidence.texts)
        words = {w for w in re.findall(r"\w{4,}", fold(text)) if w not in STOP and not CLAIMED.search(w)}
        return sum(w[:7] in body for w in words) / len(words) if words else 0

    def estimate_choice(self, q, p):
        rows = options.real(q.options)
        done = self.graduated(q)
        if done:
            return done
        if q.category == "A":
            # A fact that is not in the list. A similar one would be another fact.
            for index in (options.other(q.options), options.not_applicable(q.options)):
                if index is not None:
                    return self.pick(q, index, "estimated")
            return None
        if UNSAID.search(q.norm):
            index = options.not_applicable(q.options)
            index = options.pick_yes_no(False, q.options) if index is None else index
            if index is not None:
                return self.pick(q, index, "estimated")
        if options.durations(q.options):
            if q.category == "B" and not self.supported(q.norm) > 0.6:
                return self.shape(q, 0.0, "absent-zero") if p["absentZero"] else None
            months = self.career(q, p, True)[0] or self.career(q, p, False)[0]
            return self.shape(q, float(tenure.years(months)), "estimated", dict(confidence=0.6))
        texts = {i: fold(q.options[i]) for i in rows}
        body = self.evidence.body + " \n " + " \n ".join(t for _, _, t in self.evidence.texts)
        plain = {i for i in rows if not options.match("decline", texts[i]) and not options.PASS.search(texts[i]) and i != options.other(q.options)}
        own = [i for i in plain if any(self.evidence.skill(n).listed for n in skills(texts[i], self.extra))]
        if not own:
            words = {i: [w for w in re.findall(r"\w{4,}", texts[i]) if w not in STOP] for i in plain}
            own = [i for i in plain if words[i] and sum(w[:7] in body for w in words[i]) / len(words[i]) > 0.6]
        if len(own) > 1 and q.kind != "multi" and re.search(r"\b(?:area|departamento|department|field|setor)\b", q.norm):
            wanted = fold(" ".join((str(self.job.get("title", "")), self.profile.value("headline") or "")))
            own = [i for i in own if any(w[:6] in wanted for w in re.findall(r"\w{4,}", texts[i]))][:1]
        if own and (q.kind == "multi" or len(own) == 1):
            text = ", ".join(q.options[i] for i in sorted(own))
            return Answer([q.options[i] for i in sorted(own)] if q.kind == "multi" else text, text, "estimated", q.category, q.intent, 0.6, indexes=tuple(sorted(own)))
        if q.category in "BF" and (RATING.search(q.norm) or CLAIMED.search(q.norm) or q.category == "B" or re.search(r"\b(?:ai|ia|inteligencia artificial)\b", q.norm)):
            # The level follows the history. Without a trace of the subject, the lowest one.
            share = self.supported(q.norm)
            level = 2 if re.search(r"\b(?:ai|ia|inteligencia artificial)\b", q.norm) else 3 if share > 0.6 or SOFT.search(q.norm) else 2 if share > 0.4 else 0
            index = options.pick_level(level, q.options)
            if index is None and not level:
                index = options.pick_yes_no(False, q.options)
            if index is None and not level:
                index = next((i for i in rows if options.match("basic", q.options[i])), None)
            if index is not None:
                return self.pick(q, index, "estimated")
        for index in (options.other(q.options), options.not_applicable(q.options)):
            if index is not None:
                return self.pick(q, index, "estimated")
        return None

    @staticmethod
    def pick(q, index, rule, **more):
        text = q.options[index]
        return Answer([text] if q.kind == "multi" else text, text, rule, q.category, q.intent, indexes=(index,), **more)

    def accept(self, q, p):
        """A preference that was not set. The person chose the posting, so what it asks
        for is accepted. Moving house is the exception: it is never assumed."""
        if q.intent in ("relocateCity", "relocateCountry"):
            if fold(self.job.get("mode", "")).startswith("remot") and q.kind in ("yesno", "check"):
                return self.shape(q, True, "posting", dict(confidence=0.5))
            return None
        if q.kind in ("yesno", "check"):
            return None if ADVERSE.search(q.norm) and q.intent not in ("timezone", "start") else self.shape(q, True, "posting", dict(confidence=0.5))
        if q.intent == "workModel":
            mode = fold(self.job.get("mode", ""))
            key = "hybrid" if mode.startswith(("hibr", "hybr")) else "onsite" if mode.startswith(("pres", "on")) else "remote"
            return self.shape(q, key, "posting", dict(confidence=0.6))
        if q.intent in ("start", "notice"):
            employed = any(r.get("current") for r in self.profile.items("experiences"))
            assumed = ("notice", 30) if employed else ("immediate", 0)
            found = self.on_start(q, p, assumed) if q.intent == "start" else self.on_notice(q, p, assumed)
            found.rule = "estimated"
            return found
        if q.intent == "weeklyHours":
            return self.shape(q, 40, "posting")
        if q.intent == "timezone" and country_key(self.profile.value("country")) == "brazil":
            return self.shape(q, "GMT-3 (Brasília)", "estimated")
        return None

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
        if q.kind == "multi" and isinstance(value, bool):
            index = options.pick_yes_no(value, q.options)
            if index is None and not value:
                index = options.not_applicable(q.options)
            if index is None:
                raise Refused("no-option")
            return Answer([q.options[index]], q.options[index], indexes=(index,), **base)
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
        if q.kind in ("yesno", "check") and key in ("github", "linkedin", "portfolio", "website", "courses", "certifications"):
            # "Do you have a portfolio?"
            return self.shape(q, value not in (None, "", []), "profile", dict(facts=[dict(kind="profile", name=key, origin=p.origin(key))]))
        if value in (None, "", []):
            raise Refused("profile-missing")
        rule = "profile" if p.origin(key) == "user" else "resume"
        facts = [dict(kind="profile", name=key, origin=p.origin(key))]
        if q.kind == "number" and isinstance(value, str) and key in ("phone", "postalCode"):
            value = re.sub(r"\D", "", value)
        if isinstance(value, list):
            value = "\n".join(value) if q.kind == "area" else ", ".join(value)
        return self.shape(q, value, rule, dict(facts=facts))

    def on_location(self, q, p):
        parts = [self.profile.value(k) for k in ("city", "state", "country")]
        parts = [x for x in parts if x]
        if not parts:
            raise Refused("profile-missing")
        facts = [dict(kind="profile", name="city", origin=self.profile.origin("city"))]
        if q.kind in ("yesno", "check"):
            home = country_key(self.profile.value("country"))
            if any(re.search(r"(?<!\w)" + re.escape(fold(x)) + r"(?!\w)", q.norm) for x in parts):
                return self.shape(q, True, "profile", dict(facts=facts))
            if q.country and home:
                return self.shape(q, q.country == home, "profile", dict(facts=facts))
            city = re.split(r"[,/()-]", fold(self.job.get("location", "")))[0].strip()
            if city and city in q.norm:
                return self.shape(q, False, "profile", dict(facts=facts))
            if home in LATIN and re.search(r"\b(?:latam|latin america|america latina|south america|america do sul|americas)\b", q.norm):
                return self.shape(q, True, "profile", dict(facts=facts))
            if home and re.search(r"\b(?:this|the|same|listed|above|nesta|desta|mesma|onde)\b.{0,30}\b(?:countr\w+|location|city|area|region|pais|cidade|regiao|vaga)\b", q.norm):
                place = self.place()
                if place and place != home:
                    return self.shape(q, False, "profile", dict(facts=facts))
                raise Refused("unknown")
            named = city_country(q.norm)
            if home and (named and named != home or re.search(r"\b(?:based|located|live|living|reside|mora|resido|reside)\b.{0,12}\b(?:in|em|no|na)\b", q.norm)):
                return self.shape(q, False, "profile", dict(facts=facts))
            raise Refused("unknown")
        if q.kind in ("choice", "multi"):
            for value in (*parts, *(("latin america",) if country_key(self.profile.value("country")) in ("brazil", "argentina", "mexico") else ())):
                index = options.pick_text(value, q.options)
                if index is not None:
                    return self.pick(q, index, "profile", facts=facts)
            raise Refused("no-option")
        return self.shape(q, ", ".join(parts), "profile", dict(facts=facts))

    def on_basedOrMove(self, q, p):
        """"I live there", "I would move there" or "neither"."""
        home, place = country_key(self.profile.value("country")), country_key(" ".join(q.options)) or q.country or self.place()
        rows = [(i, fold(q.options[i])) for i in options.real(q.options)]
        no = [i for i, o in rows if STAYING.search(o) and not BASED.search(o) or re.search(r"\bnot (?:available|willing|able|open)|\bnao (?:tenho|posso|aceito|estou)", o)]
        move = [i for i, o in rows if i not in no and MOVING.search(o)]
        here = [i for i, o in rows if i not in no and i not in move and BASED.search(o)]
        if not home or not place:
            raise Refused("profile-missing")
        lives = home == place
        mine = [i for i in here if fold(self.profile.value("city") or "-") in fold(q.options[i])]
        if len(here) > 1 and mine:
            here = mine[:1]
        city = fold(self.profile.value("city") or "")
        towns = city_country(" ".join(q.options)) or BRAZIL.search(fold(" ".join(q.options)))
        if lives and towns and city not in fold(" ".join(q.options)):
            lives = False
        if lives:
            hit, name = here, "country"
        else:
            name = "relocateCity" if home == place else "relocateCountry"
            willing = self.profile.yes(name)
            if willing is None:
                raise Refused("profile-missing")
            hit = move if willing else no
        if len(hit) != 1:
            raise Refused("no-option")
        return self.pick(q, hit[0], "preference" if name != "country" else "profile", facts=[dict(kind="preference", name=name, origin=self.profile.origin(name))])

    def on_state(self, q, p):
        """Name or abbreviation, whichever the list uses."""
        state = self.profile.value("state")
        if state and q.options:
            code = next((k for k, v in countries.UF.items() if fold(state).strip() in (v, k.lower())), "")
            for i in options.real(q.options):
                text = q.options[i].strip()
                if code and (text.upper() == code or fold(text) == countries.UF[code] or re.search(r"\b" + code + r"\b", text)):
                    return self.pick(q, i, "profile", facts=[dict(kind="profile", name="state", origin=self.profile.origin("state"))])
        return self.fact(q)

    def on_city(self, q, p):
        city, state = self.profile.value("city"), self.profile.value("state")
        if city and state and q.options:
            words = lambda text: " ".join(re.findall(r"[a-z]+", fold(text)))
            code = next((k.lower() for k, v in countries.UF.items() if fold(state).strip() in (v, k.lower())), "")
            wanted = {words(f"{city} {state}"), words(f"{city} {code}"), words(f"{city} {countries.UF.get(code.upper(), '')}")}
            index = next((i for i in options.real(q.options) if words(q.options[i]) in wanted), None)
            if index is not None:
                return self.pick(q, index, "profile", facts=[dict(kind="profile", name="city", origin=self.profile.origin("city"))])
        return self.fact(q)

    def on_timezone(self, q, p):
        """The offset is what lists share: "UTC-3: Brasilia", "GMT-03:00", "(-3) BRT"."""
        value = str(self.profile.value("timezone") or ("GMT-3" if country_key(self.profile.value("country")) == "brazil" else ""))
        offset = re.search(r"([+-]) ?0?(\d{1,2})", value)
        if q.options and offset and q.kind not in ("yesno", "check"):
            index = next((i for i in options.real(q.options) if re.search(rf"(?<!\d){re.escape(offset[1])} ?0?{offset[2]}(?!\d)", q.options[i].replace("−", "-").replace("–", "-"))), None)
            if index is not None:
                return self.pick(q, index, "preference" if self.profile.value("timezone") else "estimated")
        return self.preference(q)

    def on_currency(self, q, p):
        rule = self.profile.value("salary") or {}
        if not rule.get("currency"):
            raise Refused("profile-missing")
        return self.shape(q, rule["currency"], "salary-profile")

    def on_contactMethod(self, q, p):
        if q.options:
            index = next((i for i in options.real(q.options) if re.search(r"\be.?mail\b", fold(q.options[i]))), None)
            if index is None:
                raise Refused("no-option")
            return self.pick(q, index, "profile")
        return self.shape(q, "E-mail", "profile")

    def on_languagesSelect(self, q, p):
        """Every language spoken well enough for what is asked."""
        least = SPEAK.index("fluent" if re.search(r"\bfluen\w+", q.norm) else "intermediate")
        rows = [r for r in self.profile.items("languages") if SPEAK.index(r.get("level") or "none") >= least]
        hits = tuple(i for i in options.real(q.options) for r in rows if language_key(q.options[i]) == r["name"])
        if not hits:
            raise Refused("no-option" if rows else "profile-missing")
        labels = [q.options[i] for i in hits]
        return Answer(labels, ", ".join(labels), self.source(rows[0]), "A", q.intent, indexes=hits, facts=[self.trace("language", r) for r in rows])

    def on_country(self, q, p):
        # "Are you based in Brazil?"
        if q.kind in ("yesno", "check") and q.country:
            home = country_key(self.profile.value("country"))
            if not home:
                raise Refused("profile-missing")
            return self.shape(q, home == q.country, "profile", dict(facts=[dict(kind="profile", name="country", origin=self.profile.origin("country"))]))
        code = countries.CODES.get(country_key(self.profile.value("country")))
        if code and q.options and re.search(r"\bcode\b|\bcodigo\b|\bddi\b", q.norm):
            index = next((i for i in options.real(q.options) if re.search(rf"\+?\b{code[1]}\b", q.options[i])), None)
            if index is not None:
                return self.pick(q, index, "profile")
        return self.fact(q)

    def schooling(self):
        rows = self.profile.items("education")
        if not rows:
            raise Refused("profile-missing")
        return max(rows, key=lambda r: (options.ORDER["education"].index(r["degree"]) if r["degree"] in options.ORDER["education"] else -1, r.get("end") or r.get("start") or ""))

    def on_employment(self, q, p):
        rows = self.profile.items("experiences")
        if not rows and not self.profile.value("currentCompany"):
            raise Refused("profile-missing")
        row = next((r for r in rows if r.get("current")), None)
        working = bool(row or self.profile.value("currentCompany"))
        facts = dict(facts=[self.trace("work", row)] if row else [])
        if q.options and q.kind != "yesno":
            idle = [i for i in options.real(q.options) if options.match("unemployed", q.options[i])]
            busy = [i for i in options.real(q.options) if options.match("employed", q.options[i]) and i not in idle]
            hits = busy if working else idle
            if not hits:
                raise Refused("no-option")
            return self.pick(q, hits[0], "calculated", **facts)
        if q.kind in ("yesno", "check"):
            return self.shape(q, working, "calculated", facts)
        words = (("Employed", "Empregado(a)"), ("Not employed at the moment", "Sem emprego no momento"))[not working]
        return self.shape(q, words[q.lang == "pt"], "calculated", facts)

    def on_seniority(self, q, p):
        """From the current title, else from the years of work."""
        row = next((r for r in self.profile.items("experiences") if r.get("current")), None) or next(iter(self.profile.items("experiences")), None)
        title = fold(self.profile.value("currentRole") or (row or {}).get("title", ""))
        months = self.career(q, p, False)[0]
        level = next((k for k in ("senior", "mid", "junior") if options.match(k, title)), "")
        rule = "resume" if level else "calculated"
        level = level or ("junior" if months < 24 else "mid" if months < 72 else "senior")
        if q.options:
            index = options.pick_key(level, q.options, "seniority")
            if index is None:
                raise Refused("no-option")
            return self.pick(q, index, rule)
        return self.shape(q, dict(junior=("Junior", "Júnior"), mid=("Mid-level", "Pleno"), senior=("Senior", "Sênior"))[level][q.lang == "pt"], rule)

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
        done = self.graduated(q)
        if done:
            return done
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

    def graduated(self, q):
        """"I have already graduated" among the dates or periods of a course in progress."""
        index = next((i for i in options.real(q.options) if re.search(r"\b(?:ja (?:sou |estou )?(?:formad\w+|graduad\w+|conclui\w*)|already graduated|have graduated)\b", fold(q.options[i]))), None)
        if index is None or self.profile.value("educationLevel") not in ("bachelor", "postgraduate", "master", "doctorate"):
            return None
        return self.pick(q, index, "profile", facts=[dict(kind="profile", name="educationLevel", origin=self.profile.origin("educationLevel"))])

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
        if q.options:
            wanted = {w for r in rows for w in re.findall(r"[a-z]+.?\d+|[a-z]{3,}", fold(r))} - STOP
            hits = tuple(i for i in options.real(q.options) if set(re.findall(r"[a-z]+.?\d+|[a-z]{3,}", fold(q.options[i]))) & wanted)
            if hits:
                hits = hits if q.kind == "multi" else hits[:1]
                labels = [q.options[i] for i in hits]
                return Answer(labels if q.kind == "multi" else labels[0], ", ".join(labels), "profile", "A", q.intent, indexes=hits)
            index = options.not_applicable(q.options)
            if not rows and state != "na":
                raise Refused("statement-missing")
            if index is None:
                raise Refused("no-option")
            return self.pick(q, index, "profile")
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
            if index is None and level == "none":
                # No way to say "I do not speak it": the lowest one offered.
                index = next((i for i in options.real(q.options) if options.match("basic", q.options[i])), None)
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

    def job_row(self, column="company"):
        """The current job, or the last one."""
        rows = [r for r in self.profile.items("experiences") if r[column]]
        if not rows:
            raise Refused("profile-missing")
        return next((r for r in rows if r.get("current")), max(rows, key=lambda r: r.get("end") or r.get("start") or ""))

    def on_ongoing(self, q, p):
        row = self.job_row()
        return self.shape(q, bool(row.get("current")), self.source(row), dict(facts=[self.trace("work", row)]))

    def on_periodDate(self, q, p):
        """Month or year, in separate fields, of the job or course being listed."""
        study = q.scope == "education"
        row = self.schooling() if study else self.job_row()
        last = bool(re.search(r"\b(?:end|termino|conclusao|fim)\b", q.norm))
        value = str(row.get("end" if last else "start") or "")
        if not value and last and row.get("current"):
            value = self.today.isoformat()[:7]  # Still there, and the form asks for a date.
        month = bool(re.search(r"\b(?:month|mes)\b", q.norm))
        facts = dict(facts=[self.trace("education" if study else "work", row)])
        if not value or month and len(value) < 7 and not p["openQuestions"]:
            raise Refused("profile-missing")
        if not month:
            return self.shape(q, value[:4], self.source(row), facts)
        # Only the year is known: courses end in December and start in January or February.
        number = int(value[5:7]) if len(value) >= 7 else 12 if last else 1
        rule = self.source(row) if len(value) >= 7 else "estimated"
        rows = options.real(q.options)
        if len(rows) == 12:
            return self.pick(q, rows[number - 1], rule, **facts)
        return self.shape(q, f"{number:02d}", rule, facts)

    def current(self, q, key, column):
        if self.profile.value(key):
            return self.fact(q)
        if self.profile.state(key) == "na":
            raise Refused("profile-missing")
        row = self.job_row(column)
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
        if options.durations(q.options):
            return self.on_skillYears(q, p)

        def judge(record):
            if not record.listed:
                if p["minimum"] == "always" and self.minimums.get(record.name):
                    # Another question of this form asks for years of it: one answer for both.
                    return True, "minimum-policy"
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
        if q.kind == "choice" and options.pick_yes_no(value, q.options) is None:
            return self.on_skillLevel(q, p)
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
            if options.durations(q.options):
                return self.on_skillYears(q, p)
            index = options.pick_level(level, q.options)
            if index is None or rule == "absent-zero" and p["openQuestions"] and re.search(r"\b(?:ai|ia|inteligencia artificial)\b", q.norm):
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

    def on_teamSize(self, q, p):
        years, rule, facts = self.leading(p)
        if years:
            raise Refused("unknown")  # That somebody led is documented, how many people is not.
        return self.shape(q, 0, rule, dict(facts=facts))

    def on_appliedBefore(self, q, p):
        """Only what JobHack itself recorded about this employer."""
        company = fold(self.job.get("company", ""))
        if not company or not (p["openQuestions"] or q.kind in ("yesno", "check")):
            raise Refused("unknown")
        rows = self.db.execute("SELECT company FROM apply_task WHERE state IN ('confirmed','smtp','uncertain') AND job!=?", (self.job.get("id", ""),)).fetchall()
        found = any(fold(r[0]) == company for r in rows)
        if not found and not p["openQuestions"]:
            raise Refused("unknown")
        return self.shape(q, found, "history")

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

    def on_referral(self, q, p):
        """Nobody told JobHack about a referral."""
        if not p["openQuestions"]:
            raise Refused("unknown")
        return self.shape(q, False, "estimated", dict(confidence=0.6))

    def on_canPerform(self, q, p):
        """Whoever applies says they can do the job. It tells nothing about their health."""
        return self.shape(q, True, "posting", dict(confidence=0.6))

    def on_contactConsent(self, q, p):
        """A message about the selection itself. Newsletters are another question."""
        if self.profile.value("consentPrivacy") == "yes":
            return self.shape(q, True, "statement-derived")
        if not p["openQuestions"]:
            raise Refused("consent-required")
        return self.shape(q, True, "posting")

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
        rows = options.real(q.options)
        refused = [i for i in rows if re.match(r"(?:no\b|nao\b|not\b|i am not\b|i'm not\b)", fold(q.options[i]))]
        if q.kind in ("multi", "choice") and len(refused) == 1 and len(rows) > 2:
            # Which offices: the one of the city where the person lives, or none of them.
            city = fold(self.profile.value("city") or "")
            near = [i for i in rows if city and city in fold(q.options[i]) and i not in refused]
            willing = self.profile.yes("onsite") or self.profile.yes("hybrid") and not re.search(r"\b(?:presencial|on.?site)\b", q.norm)
            if near and willing:
                return self.pick(q, near[0], "preference", facts=facts)
            if self.profile.yes("onsite") is False or not self.profile.yes("relocateCity"):
                return self.pick(q, refused[0], "preference", facts=facts)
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

    def on_start(self, q, p, assumed=None):
        mode, notice = assumed or (self.profile.value("startMode"), self.profile.value("noticeDays"))
        day = None if assumed else self.profile.value("startDate")
        if not mode:
            mode = "date" if day else "notice" if notice else ""
        if not mode or mode == "notice" and notice in (None, "") or mode == "date" and not day:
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
                index = options.nearest(days, texts)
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

    def on_notice(self, q, p, assumed=None):
        days = assumed[1] if assumed else self.profile.value("noticeDays")
        if days in (None, "") and self.profile.value("startMode") == "immediate":
            days = 0
        if days in (None, ""):
            raise Refused("profile-missing")
        days = int(float(days))
        facts = dict(facts=[dict(kind="preference", name="noticeDays", origin="user")])
        if q.kind in ("text", "area"):
            return self.shape(q, (f"{days} dias" if days else "Sem aviso prévio") if q.lang == "pt" else (f"{days} days" if days else "No notice period"), "preference", facts)
        if q.kind == "choice":
            return self.on_start(replace(q, intent="start"), p, assumed or ("notice", days) if days else ("immediate", 0))
        return self.shape(q, days, "preference", facts)

    def on_salary(self, q, p):
        config = self.profile.value("salary")
        if not config:
            if not p["openQuestions"]:
                raise Refused("salary-missing")
            config = clean_salary(dict(strategy="market"))
        # The currency may be stated only in the ranges offered.
        asked = replace(q, text=" ".join((q.text, *q.options[:3]))) if q.kind == "choice" else q
        found = salary.answer(self.db, config, self.job, self.families, asked)
        if found == "salary-currency" and p["openQuestions"]:
            found = salary.answer(self.db, config | dict(rates=RATES | config["rates"]), self.job, self.families, asked)
            if isinstance(found, dict):
                found["rule"] = "salary-estimated"
        if isinstance(found, str):
            if config.get("negotiable") and q.kind in ("text", "area"):
                return self.shape(q, "A combinar, conforme o pacote oferecido." if q.lang == "pt" else "Negotiable, depending on the full package.", "salary-profile")
            raise Refused(found)
        more = dict(facts=found["facts"] or [dict(kind="preference", name="salary", origin="user")])
        if q.kind == "number":
            return self.shape(q, found["value"], found["rule"], more)
        if q.kind == "choice":
            index = options.pick_number(float(found["value"]), q.options)
            if index is None:
                index = options.nearest(float(found["value"]), q.options)
            if index is None:
                raise Refused("no-option")
            return self.pick(q, index, found["rule"], **more)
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
            place = q.country or self.place()
            if not place:
                raise Refused("statement-missing")
            named = {"*" if v.strip() == "*" else country_key(v) or fold(v) for v in value}
            result = place in named
            if not result and "*" in named:
                other = p.value("workAuthorization" if q.intent == "sponsorship" else "sponsorship") or []
                result = place not in {country_key(v) or fold(v) for v in other}
            if q.intent == "authorization" and re.search(r"\bwithout\b.{0,30}\bsponsor|\bsem\b.{0,30}\bpatrocinio", q.norm):
                result = result and place not in {country_key(v) or fold(v) for v in p.value("sponsorship") or []}
            if q.intent == "authorization" and q.options and options.pick_yes_no(result, q.options) is None:
                return self.pick(q, self.permission(q, result), "statement", facts=facts)
            return self.shape(q, result, "statement", dict(facts=facts))
        if q.intent in ("sanctions", "citizen"):
            return self.citizenship(q, facts)
        if q.intent == "neurodivergent":
            return self.neurodivergent(q, value, facts)
        if q.intent == "gender" and q.kind == "yesno" and value and re.search(r"\btrans", q.norm):
            if re.search(r"\b(?:cis\w*|trans\w*)\b", fold(value)):
                return self.shape(q, bool(re.search(r"\btrans", fold(value))), "statement-derived", dict(facts=facts))
        if q.intent == "detail" and self.native() and re.search(r"\b(?:estrangeir\w+|foreign\w*|visa|visto)\b", q.norm) and q.kind in ("text", "area"):
            return self.shape(q, "N/A", "not-applicable", dict(facts=facts))
        if q.intent == "workedHere":
            past = [r for r in p.items("experiences") if r["company"] and fold(r["company"]) == fold(self.job.get("company", ""))]
            if past:
                return self.shape(q, True, "profile", dict(facts=[self.trace("work", past[0])]))
        found = self.disability(q) if q.intent in ("disability", "disabilityType", "disabilityCode", "disabilityReport", "accommodation") else None
        if found:
            return found
        if value in (None, "", []):
            found = self.decline(q)
            if found:
                return found
            raise Refused("consent-required" if q.intent.startswith("consent") else "statement-missing")
        if value in ("yes", "no"):
            agreed = value == "yes"
            if q.intent == "consentPrivacy" and re.match(r"(?:demographic|diversity|informacoes demog|dados demog|questionario)", q.norm) and p.value("demographics") == "decline":
                index = next((i for i in options.real(q.options) if re.search(r"\b(?:disagree|decline|discordo|nao)\b", fold(q.options[i]))), None)
                if index is not None:
                    return self.pick(q, index, "statement", facts=facts)
            if q.intent.startswith("consent"):
                if not agreed:
                    raise Refused("consent-required")
                if q.kind in ("choice", "yesno", "multi"):
                    # "I agree" / "Li e aceito" as the only affirmative choice.
                    rows = [i for i in options.real(q.options) if re.search(r"\b(?:agree|accept|yes|sim|aceito|concordo|consent|acknowledge|confirm|declaro|certify)\b", fold(q.options[i])) and not re.search(r"\b(?:not|nao|don'?t|decline)\b", fold(q.options[i]))]
                    if len(options.real(q.options)) == 1:
                        rows = options.real(q.options)
                    if len(rows) != 1:
                        raise Refused("no-option")
                    text = q.options[rows[0]]
                    return Answer([text] if q.kind == "multi" else text, text, "statement", "E", q.intent, facts=facts, indexes=(rows[0],))
            return self.shape(q, agreed, "statement", dict(facts=facts))
        if isinstance(value, list):
            value = ", ".join(value)
        if q.intent == "currentSalary" and q.kind in ("yesno", "check"):
            raise Refused("statement-missing")
        if q.kind in ("yesno", "check"):
            if q.intent == "orientation" and re.search(r"lgbt", q.norm):
                straight = bool(re.search(r"hetero|straight", fold(value)))
                if not straight or not re.search(r"\btrans|nao.?binari|non.?binary", fold(p.value("gender") or "")):
                    return self.shape(q, not straight, "statement-derived", dict(facts=facts))
            raise Refused("statement-missing")
        try:
            return self.shape(q, value, "statement", dict(facts=facts))
        except Refused:
            # The wording of the person has no equivalent here: decline instead of choosing for them.
            found = self.decline(q)
            if not found:
                raise
            return found

    def place(self):
        """Country of the posting. A remote job that names none is worked from home."""
        where, home = self.job.get("location", ""), country_key(self.profile.value("country"))
        found = country_key(where)
        if found:
            return found
        text = fold(where)
        if BRAZIL.search(text) or STATES.search(where):
            return "brazil"
        if city_country(where):
            return city_country(where)
        if home and any(x and fold(x) in text for x in (self.profile.value("city"), self.profile.value("state"))):
            return home
        if where in ("", "A confirmar"):
            found = country_key(self.job.get("text", "")[:1500])
        if not found and home:
            # Working from home only counts when the posting names no other place.
            near = home in LATIN and re.search(r"\b(?:latam|latin america|america latina|south america|america do sul|americas)\b", text)
            named = re.sub(r"[^a-z]+", " ", NOWHERE.sub(" ", text)).strip()
            if near or not named and (text and text != "a confirmar" or fold(self.job.get("mode", "")).startswith("remot")):
                return home
        return found

    def native(self):
        """Works in the country where the person lives and may work."""
        home = country_key(self.profile.value("country"))
        return bool(home) and home == self.place() and home in {country_key(v) for v in self.profile.value("workAuthorization") or []}

    def citizenship(self, q, facts):
        """Countries of nationality and residence, compared with the ones of the question."""
        p, text = self.profile, " ".join((q.norm, *map(fold, q.options)))
        home = country_key(p.value("country"))
        nations = {k for k, v in countries.NATIONS.items() if p.value("nationality") and re.search(r"\b(?:" + v + ")", fold(p.value("nationality")))} | ({country_key(p.value("nationality"))} - {""} if p.value("nationality") else set())
        facts = [dict(kind="profile", name="nationality", origin=p.origin("nationality"))]
        if q.intent == "sanctions":
            if not home or not nations:
                raise Refused("statement-missing")
            listed = set(countries_in(text)) | {"iran", "syria", "cuba", "north korea"}
            if listed & (nations | {home}):
                raise Refused("statement-missing")
            return self.shape(q, False, "statement-derived", dict(facts=facts))
        asked = {k for k, v in countries.NATIONS.items() if re.search(r"\b(?:" + v + ")", text)} | ({q.country} - {""})
        here = not asked and re.search(r"\b(?:country|pais)\b", q.norm)
        if here:
            asked = {self.place()} - {""}
        if len(asked) != 1 or not nations:
            raise Refused("statement-missing")
        if re.search(r"\bresident", q.norm) and not asked & nations and asked == {home}:
            raise Refused("statement-missing")  # Lives there: only the person knows under which status.
        return self.shape(q, bool(asked & nations), "statement-derived", dict(facts=facts))

    def neurodivergent(self, q, value, facts):
        kind = self.profile.value("disabilityType")
        if value is None and kind in ("neurodivergence", "autism"):
            value = "yes"
        if value is None:
            found = self.decline(q)
            if found:
                return found
            raise Refused("statement-missing")
        if value == "no" or options.pick_yes_no(True, q.options) is not None:
            return self.shape(q, value == "yes", "statement", dict(facts=facts))
        words = self.profile.value("disabilityDescription")
        index = options.pick_text(words, q.options) if words else None
        if index is None and kind == "autism":
            index = next((i for i in options.real(q.options) if options.match("autism", q.options[i])), None)
        if index is None:
            index = options.other(q.options)
        if index is None:
            raise Refused("no-option")
        return self.pick(q, index, "statement", facts=facts)

    def permission(self, q, allowed):
        """Work authorization written as sentences instead of Yes and No."""
        rows = [(i, fold(q.options[i])) for i in options.real(q.options)]
        denied = [i for i, o in rows if re.search(r"\b(?:do not|don'?t|not|no|nao|without|sem)\b.{0,40}\b(?:authori[sz]\w+|permi\w+|eligib\w+|autoriz\w+|visto|visa)\b", o) and not re.search(r"\b(?:do not|don'?t|not|no|nao|without|sem)\b.{0,20}\b(?:require|need|sponsor\w*|precis\w+|necess\w+)", o)]
        limited = [i for i, o in rows if i not in denied and re.search(r"\b(?:temporary|sponsored|may require|will require|i require|visa holder|student|opt|h-?1b|tempor\w+|estudante)\b", o)]
        lasting = [i for i, _ in rows if i not in denied and i not in limited]
        born = re.search(r"\bsource of your right\b|\bbasis (?:of|for) your\b|\borigem d[oa] (?:seu |sua )?(?:direito|autorizacao)\b", q.norm)
        if born:
            citizen = next((i for i, o in rows if re.match(r"(?:citizen|cidada[o]?)\b", o)), None)
            nations = [k for k, v in countries.NATIONS.items() if re.search(r"\b(?:" + v + ")", fold(self.profile.value("nationality") or ""))]
            if citizen is None or not allowed or self.place() not in nations:
                raise Refused("statement-missing")
            return citizen
        hit = lasting if allowed else denied or [i for i in limited if re.search(r"\b(?:require|need|precis\w+|necessit\w+)\b", fold(q.options[i]))]
        if allowed and len(hit) > 1:
            # Several ways of being allowed: the one that fits who was born or lives there.
            clear = [i for i in hit if re.search(r"\b(?:any employer|citizen or (?:a )?(?:permanent )?resident|cidada[o]? ou residente)\b", fold(q.options[i]))]
            hit = clear[:1] if self.native() else hit
        if len(hit) != 1 or not denied and not limited:
            raise Refused("no-option")
        return hit[0]

    def decline(self, q):
        """"I prefer not to say" gives nothing away. Used when the person asked for it, or
        when the autonomous mode was authorized and they did not ask to review."""
        chosen = self.profile.value("demographics")
        if q.intent not in OBLIGATORY or chosen != "decline" and (chosen == "review" or not self.rules["openQuestions"]):
            return None
        index = options.decline(q.options)
        return None if index is None else self.pick(q, index, "decline", facts=[dict(kind="statement", name="demographics", origin="user")])

    def disability(self, q):
        """"Do you have a disability?", which one, its report and what the person needs.
        Every value is a statement of the person; this only gives it the form's shape."""
        p, pt = self.profile, q.lang == "pt"
        has = p.value("disability")
        facts = dict(facts=[dict(kind="statement", name=q.key, origin=p.origin(q.key))])
        if q.intent == "accommodation":
            needs, detail = p.value("accommodationNeeded"), p.value("disabilityDetail")
            needs = needs or ("yes" if detail else "no" if has == "no" else None)
            if needs is None:
                raise Refused("statement-missing")
            if q.options and options.pick_yes_no(needs == "yes", q.options) is None:
                # A list of adaptations instead of Yes and No.
                if needs == "yes":
                    index = options.pick_text(detail, q.options) if detail else None
                else:
                    index = next((i for i in options.real(q.options) if re.search(r"\b(?:do not|don'?t|nao) (?:need|require|preciso|necessito)|^(?:none|nenhum\w*|no accom\w+)\b", fold(q.options[i]))), None)
                if index is None:
                    raise Refused("no-option" if needs == "no" or detail else "statement-missing")
                return self.pick(q, index, "statement", **facts)
            if q.kind in ("yesno", "check") or q.options:
                return self.shape(q, needs == "yes", "statement", facts)
            if needs == "no":
                return self.shape(q, "Não preciso de adaptações." if pt else "I do not need any accommodations.", "statement", facts)
            if not detail:
                raise Refused("statement-missing")
            return self.shape(q, detail, "statement", facts)
        if has is None:
            return None
        if q.intent == "disability" and has == "yes" and q.kind in ("choice", "multi") and p.value("disabilityType"):
            # "Yes, a physical one", "Yes, more than one": the kind decides, not the first yes.
            told = [i for i in options.real(q.options) if options.match(p.value("disabilityType"), q.options[i])]
            if told:
                return self.pick(q, told[0], "statement", **facts)
        if q.intent == "disability" and (q.kind in ("yesno", "check") or q.options and options.pick_yes_no(has == "yes", q.options) is not None):
            return self.shape(q, has == "yes", "statement", facts)
        if has == "no":
            if q.intent == "disability" and not q.options:
                return self.shape(q, False, "statement", facts)
            return self.void(q)
        if q.intent == "disabilityReport":
            return None
        kind, words, code = p.value("disabilityType"), p.value("disabilityDescription"), p.value("disabilityCode")
        if q.intent == "disabilityCode":
            if not code:
                raise Refused("statement-missing")
            return self.shape(q, code, "statement", facts)
        if q.options:
            rows = options.real(q.options)
            named = [i for i in rows if kind and kind != "other" and options.match(kind, q.options[i])]
            index = named[0] if named else options.pick_text(words, q.options) if words else None
            if index is None and (kind or words):
                index = options.other(q.options)
            near = p.value("disabilityNearest")
            if index is None and near:
                # The form offers a closed list without it: the category the person chose for that.
                index = options.decline(q.options) if near == "decline" else next((i for i in rows if options.match(near, q.options[i])), None)
            if index is None:
                raise Refused("statement-missing" if not kind else "no-option")
            return self.pick(q, index, "statement", **facts)
        if q.intent == "disability" and q.kind == "text" and len(q.norm.split()) <= 12 and re.search(r"^(?:do|are|voce|possui|tem|e )\b", q.norm):
            return self.shape(q, True, "statement", facts)
        text = words or (DISABILITIES[kind][pt] if kind else "")
        if not text:
            raise Refused("statement-missing")
        return self.shape(q, text, "statement", facts)

    # ------------------------------------------------- C, F and documents

    def compose(self, q, p):
        if q.intent in ("open", "approach") and not p["openQuestions"]:
            raise Refused("unknown")
        if q.intent == "open" and not (WORKISH.search(q.norm) or q.subjects or approach(q.norm)):
            raise Refused("no-material")
        if q.intent == "coverLetter" and not self.letters:
            raise Refused("review-category")
        if q.kind not in ("text", "area"):
            raise Refused("unknown")
        if q.kind == "text" and q.intent == "open" and "?" not in q.text and len(q.norm.split()) <= 5 and not approach(q.norm):
            raise Refused("no-material")  # "Company name": a label, not a question to write about.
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
            found = self.solve(part, sub)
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

