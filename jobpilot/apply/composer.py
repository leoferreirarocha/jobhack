"""Open answers assembled from documented experience and the posting. No model, no
network. The posting only selects topics from a closed vocabulary; its sentences are
never copied, so text inside a page cannot speak for the candidate."""

import re
from hashlib import sha256

from ..matching import fold, skills
from ..structure import clean_title
from . import families, tenure
from .questions import language_of

PAST = re.compile(r"^(?:\w+ed|built|led|wrote|ran|made|taught|drove|won|grew|cut|kept|shot|drew|sold|began|brought|oversaw|took|gave|held|sent|set|spoke)\b", re.I)
PRETERITE = re.compile(r"^(?:[a-zà-ÿ]{2,}ei|[a-zà-ÿ]{3,}(?:di|vi|ni|ti|ri|zi|li|gi)|fiz|fui|atuei|dei|pus|escrevi)\b", re.I)
WORD_LIMIT = re.compile(r"(?:max(?:imum|imo)?\.?|up to|ate|in|em|no more than|under|limit(?:e)?(?: of| de)?)\s*:?\s*(\d{2,4})\s*(words?|palavras?|characters?|caracteres|chars?)")


def join(items, pt):
    items = [i for i in items if i]
    if len(items) < 2:
        return "".join(items)
    return ", ".join(items[:-1]) + (" e " if pt else " and ") + items[-1]


def sentence(text):
    text = " ".join(text.split()).strip()
    if not text:
        return ""
    text = text[0].upper() + text[1:]
    return text if text[-1] in ".!?" else text + "."


def lower(text):
    first = text.split(" ")[0]
    # Keep acronyms and product names.
    return text if len(first) > 1 and not first[1:].islower() else text[:1].lower() + text[1:]


def limit_of(question, default):
    """Smallest of the form limit, the limit in the label and a sensible length."""
    size = int(question.limits.get("max") or 0) or default
    hit = WORD_LIMIT.search(question.norm)
    if hit:
        amount = int(hit[1])
        size = min(size, int(amount * 5.2) if hit[2].startswith(("word", "palavra")) else amount)
    return min(size, 4000)


def trim(parts, size):
    """Whole sentences only. The first one is always the direct answer."""
    text = ""
    for part in parts:
        candidate = (text + " " + part).strip() if "\n" not in part and not text.endswith("\n") else text + part
        if len(candidate) <= size:
            text = candidate
        elif not text:
            for piece in re.split(r"(?<=[.;,])\s", part):
                if len((text + " " + piece).strip()) > size - 1:
                    break
                text = (text + " " + piece).strip()
            return sentence(text.rstrip(",;")) if text else ""
    return text.strip()


# How the work is done, for questions about method. General and in the first person:
# it states no fact, number or employer. Used only by the autonomous mode, next to an
# experience of the candidate.
APPROACH = (
    (r"priorit\w+|prioriz\w+|backlog|trade.?offs?|roadmap",
     "I start from the goal and compare each item by impact, effort and risk, agree on the order with the people involved and review it when the data changes.",
     "Parto do objetivo e comparo cada item por impacto, esforço e risco, combino a ordem com as pessoas envolvidas e reviso quando os dados mudam."),
    (r"success|metrics?|kpis?|measure\w*|sucesso|metricas?|indicadores|medir|mede\b|mensur\w+",
     "I define the expected result before starting, choose a few metrics tied to it, measure the starting point and compare after the change.",
     "Defino o resultado esperado antes de começar, escolho poucas métricas ligadas a ele, meço o ponto de partida e comparo depois da mudança."),
    (r"conflict\w*|disagree\w*|conflitos?|divergenc\w+|discord\w+|difficult (?:person|people|stakeholders?|clients?)",
     "I listen to each side, bring the conversation back to the shared goal and to the facts, and agree on a next step with an owner.",
     "Ouço cada lado, trago a conversa de volta para o objetivo comum e para os fatos, e combino um próximo passo com responsável."),
    (r"deadlines?|pressure|prazos?|pressao|time management|gestao d[eo] tempo|multiple (?:tasks|projects)|varias (?:tarefas|demandas)|organi[sz]\w+",
     "I split the work into small deliveries, start with what blocks other people and warn early when something puts the date at risk.",
     "Divido o trabalho em entregas pequenas, começo pelo que bloqueia outras pessoas e aviso cedo quando algo ameaça o prazo."),
    (r"feedback|criticism|criticas?",
     "I ask for concrete examples, separate the point from the person, choose what to change and check later whether it improved.",
     "Peço exemplos concretos, separo o ponto da pessoa, escolho o que mudar e confiro depois se melhorou."),
    (r"(?:artificial intelligence|inteligencia artificial|\bai\b|\bia\b|chatgpt|copilot|llms?|genai)",
     "I see AI tools as support for research, drafts and review, and I check the result before relying on it.",
     "Vejo as ferramentas de IA como apoio para pesquisa, rascunhos e revisão, e confiro o resultado antes de confiar nele."),
    (r"learn\w*|up.to.date|aprend\w+|atualizad\w+|new (?:technolog\w+|tools?|skills?)|estud\w+",
     "I learn by applying: I look for the official material, try it on a small real problem and write down what worked.",
     "Aprendo aplicando: busco o material oficial, testo num problema real pequeno e registro o que funcionou."),
    (r"remote\w*|remot[oa]\w*|distribut\w+|asynchron\w+|assincron\w+",
     "I keep decisions and progress in writing, answer at agreed times and use calls for what is hard to solve in text.",
     "Mantenho decisões e andamento por escrito, respondo em horários combinados e uso chamadas para o que é difícil resolver por texto."),
    (r"stakeholders?|communicat\w+|comunic\w+|present\w*|align\w*|alinh\w+",
     "I adapt the message to who will use it, put the decision first and the details after, and confirm in writing what was agreed.",
     "Adapto a mensagem a quem vai usar, coloco a decisão primeiro e os detalhes depois, e confirmo por escrito o que foi combinado."),
    (r"ambigu\w+|uncertain\w*|incerte\w+|unclear|change\w*|mudancas?",
     "I write down what is known and what is assumed, test the riskiest assumption first and adjust the plan with what I learn.",
     "Registro o que é conhecido e o que é suposição, testo primeiro a suposição mais arriscada e ajusto o plano com o que aprendo."),
    (r"quality|qualidade|bugs?|errors?|erros?|tests?\b|testing|testes?",
     "I agree on what done means before starting, review my own work against it and turn each error found into a check.",
     "Combino o que significa pronto antes de começar, reviso meu trabalho com esse critério e transformo cada erro encontrado em uma verificação."),
    (r"(?:solve|solving|resolv\w+|approach|abord\w+|investigat\w+|analy[sz]\w+|analis\w+|problems?|problemas?|process\w*|decisions?|decis\w+)",
     "I start by understanding who is affected and how to reproduce the problem, compare a few options, try the simplest one and check the result.",
     "Começo entendendo quem é afetado e como reproduzir o problema, comparo algumas opções, testo a mais simples e confiro o resultado."),
)
APPROACH = tuple((re.compile(r"\b(?:" + a + r")"), b, c) for a, b, c in APPROACH)


def approach(norm):
    """(English, Portuguese) for a question about method, or None."""
    return next(((en, pt) for rule, en, pt in APPROACH if rule.search(norm)), None)


# Where to look for the person's own words when nothing can be written in the language of
# the form. Better their words in the other language than an empty field.
OWN = dict(
    whyCompany=("motivation",), whyRole=("motivation",), motivates=("motivation",), nextRole=("goalShort", "motivation"), contribution=("contribution", "strengths"),
    fit=("strengths",), strengths=("strengths",), about=("about",), achievement=("achievement",), challenge=("challenge",), weakness=("weakness",),
    leaving=("leaving", "goalShort"), goals=("goalShort", "goalLong"), projectDescribe=("achievement",),
)


class Composer:
    def __init__(self, evidence, job, lang, families_=()):
        self.e = evidence
        self.p = evidence.profile
        self.job = job
        self.lang = lang
        self.pt = lang == "pt"
        self.families = tuple(families_) or families.classify(job["title"], job.get("text", ""))
        self.facts = []
        self.structure = []
        self.said = ()
        self.company = re.sub(r"\s+", " ", job.get("company", "")).strip()[:80]
        self.role = clean_title(job["title"]) or job["title"][:80]
        text = job.get("text", "")
        self.topics = families.topics(text, self.families)
        self.sector = families.sector(self.company, text)
        wanted = skills(fold(job["title"] + " \n " + text))
        related = families.related(self.families)
        mine = evidence.all_skills()
        rank = {k: i for i, k in enumerate(related)}
        # Topics such as "mobile" are not tools; they read badly in a tool list.
        self.skills = sorted(
            (k for k in mine if k in wanted),
            key=lambda k: (rank.get(k, 99), k),
        ) or [k for k in related if k in mine]
        if "REST" in self.skills:
            self.skills = [k for k in self.skills if k != "API"]
        own = evidence.resume or "\n".join(str(r.get("text", "")) for _, r in evidence.rows)
        self.home = language_of(own, lang)
        self.rows = self.rank_rows(set(self.skills), set(related))

    def rank_rows(self, wanted, related):
        scored = []
        for order, (kind, row, text) in enumerate(self.e.texts):
            if kind == "study":
                continue
            found = skills(text, self.e.extra)
            topics = sum(bool(families.TOPIC_RULES[t].search(text)) for t in self.topics[:8])
            head = families.classify(str(row.get("title") or row.get("name") or ""), text)
            score = 3 * len(found & wanted) + len(found & related) + topics + 4 * bool(set(head) & set(self.families))
            scored.append((-score, order, kind, row, found))
        scored.sort(key=lambda x: x[:2])
        return [(kind, row, found, -score) for score, _, kind, row, found in scored]

    def choose(self, slot, *variants):
        """Stable per posting and slot, different between postings."""
        seed = sha256((str(self.job.get("id")) + self.company + self.role + slot).encode()).digest()
        self.structure.append(slot + ":" + str(seed[0] % len(variants)))
        return variants[seed[0] % len(variants)]

    def use(self, kind, name, origin=""):
        fact = dict(kind=kind, name=str(name)[:120], origin=origin)
        if fact not in self.facts:
            self.facts.append(fact)

    def topic(self, count=2, supported=None):
        """Topics of the posting. supported=True keeps those the candidate documented."""
        body = " \n ".join(t for _, _, t in self.e.texts) + " \n " + self.e.body
        out = []
        for key in self.topics:
            if key == "teamwork" and supported is None:
                continue
            if supported and not families.TOPIC_RULES[key].search(body):
                continue
            out.append(families.TOPICS[key][self.pt])
            if len(out) == count:
                break
        return out

    def names(self, count=3, among=None):
        rows = [k for k in self.skills if among is None or k in among][:count]
        # Vocabulary labels are bilingual; use the wording of the application.
        return [LABELS.get(k, (k, k))[self.pt] for k in rows]

    def own(self, key, sentences=2, any=False):
        """Text written by the candidate, only in the language it was written."""
        text = self.p.value(key)
        if not text or not any and language_of(text, self.lang) != self.lang:
            return ""
        self.use("profile", key, "user")
        return " ".join(sentence(s) for s in re.split(r"(?<=[.!?])\s+", " ".join(text.split()))[:sentences] if s)

    def place(self, kind, row):
        name = row.get("company") if kind == "work" else row.get("name")
        return str(name or "").strip()

    def example(self, index=0, only=None, skill=None):
        """One documented experience, written in first person."""
        backed = {s["id"] for s in self.e.skill(skill).sources} if skill else ()
        rows = [r for r in self.rows if (only is None or r[0] == only) and (skill is None or skill in r[2] or r[1]["id"] in backed)]
        if index >= len(rows) or index and rows[index][3] < 3 and skill is None:
            return ""
        kind, row, found, _ = rows[index]
        place = self.place(kind, row)
        self.use(kind, place or row.get("title", ""), row["origin"])
        bullets = [b.strip(" -•") for b in str(row.get("text") or "").splitlines() if b.strip(" -•")]
        bullets = [b for b in bullets if len(b) <= 260 and language_of(b, self.home) == self.lang]
        targets = {skill} if skill else set(self.skills)
        bullets.sort(key=lambda b: -len(skills(fold(b), self.e.extra) & targets) - sum(bool(families.TOPIC_RULES[t].search(fold(b))) for t in self.topics[:6]) * 0.6)
        if kind == "work":
            start = (f"Em {place}, " if self.pt else f"At {place}, ") if place else ("No meu trabalho, " if self.pt else "In my work, ")
        else:
            start = f"No projeto {place}, " if self.pt else f"In my project {place}, "
        if bullets:
            text = re.split(r"(?<=[.!?])\s+", bullets[0])[0].rstrip(".")
            if self.pt and PRETERITE.match(text):
                return sentence(start + lower(text))
            if not self.pt and PAST.match(text):
                return sentence(start + "I " + lower(text))
            if kind == "project":
                return sentence(f"{'Meu projeto' if self.pt else 'My project'} {place}: {lower(text)}")
            return sentence(start + ("minha atuação incluiu " if self.pt else "my work included ") + lower(text))
        tools = self.names(4, found) or [LABELS.get(k, (k, k))[self.pt] for k in sorted(found)[:3]]
        if not tools:
            title = str(row.get("title") or "")
            return sentence(start + (f"atuei como {title}" if self.pt else f"I worked as {title}")) if title else ""
        if place and set(tools) <= set(self.said):
            return f"Foi em {place} que usei essas tecnologias." if self.pt else f"I used these technologies at {place}."
        return sentence(start + ("trabalhei com " if self.pt else "I worked with ") + join(tools, self.pt))

    def study(self):
        for row in self.p.items("education"):
            if row.get("course"):
                self.use("education", row["course"], row["origin"])
                ongoing = row.get("status") == "ongoing"
                text = ", ".join(x for x in (row["course"], row.get("institution")) if x)
                if ongoing:
                    return sentence(("Curso em andamento: " if self.pt else "Currently studying: ") + text)
                return sentence(("Formação: " if self.pt else "Education: ") + text)
        return ""

    def sector_text(self):
        return families.SECTORS[self.sector][self.pt] if self.sector else ""

    # -------------------------------------------------------------- intents

    def opening(self):
        """Why this employer: its sector and the topics of this posting."""
        topics, sector = self.topic(2), self.sector_text()
        where = join(topics, self.pt)
        company = self.company or ("empresa" if self.pt else "your company")
        if where and sector:
            return self.choose(
                "opening",
                *(
                    (
                        f"Quero trabalhar em {company} pelo foco em {where} no setor de {sector}.",
                        f"O que me aproxima de {company} é o trabalho com {where} voltado para {sector}.",
                        f"A vaga de {self.role} reúne {join([*topics, sector], True)}, a combinação que procuro.",
                    )
                    if self.pt
                    else (
                        f"I want to work at {company} because the role is centered on {where} in {sector}.",
                        f"What draws me to {company} is the work on {where} for {sector}.",
                        f"The {self.role} role brings together {join([*topics, sector], False)}, which is the combination I am looking for.",
                    )
                ),
            )
        if where:
            return self.choose(
                "opening",
                *(
                    (
                        f"A vaga de {self.role} em {company} é centrada em {where}, que é o que quero fazer.",
                        f"Meu interesse em {company} vem do trabalho com {where} descrito para esta vaga.",
                    )
                    if self.pt
                    else (
                        f"The {self.role} role at {company} is centered on {where}, which is the work I want to do.",
                        f"My interest in {company} comes from the work on {where} described for this role.",
                    )
                ),
            )
        area = families.label(self.families[0], self.lang).lower() if self.families else sector
        if not area:
            return ""
        return f"Procuro uma vaga de {area} e o cargo de {self.role} corresponde a isso." if self.pt else f"I am looking for a role in {area}, and the {self.role} position matches that."

    def link(self):
        """Connect documented topics to the role."""
        topics = self.topic(2, supported=True)
        names = self.names(3)
        if not topics and not names:
            return ""
        what = join(topics, self.pt) or join(names, self.pt)
        return self.choose(
            "link",
            *(
                (
                    f"Quero aplicar essa experiência em {what} na posição de {self.role}.",
                    f"É essa prática com {what} que levo para a vaga.",
                )
                if self.pt
                else (
                    f"I want to apply that experience in {what} to the {self.role} position.",
                    f"That practice with {what} is what I would bring to the role.",
                )
            ),
        )

    def tools(self):
        names = self.names(4)
        if not names:
            return ""
        for name in names:
            self.use("skill", name)
        listed = join(names, self.pt)
        self.said = names
        return self.choose(
            "tools",
            *(
                (
                    f"Dos requisitos da vaga, já trabalho com {listed}.",
                    f"Tenho prática com {listed}, que fazem parte do dia a dia descrito.",
                )
                if self.pt
                else (
                    f"From the requirements, I already work with {listed}.",
                    f"I have hands-on practice with {listed}, which are part of the work described.",
                )
            ),
        ) if self.practised(names) else (f"Conheço {listed}, citados na vaga." if self.pt else f"I know {listed}, which the posting mentions.")

    def practised(self, names):
        known = {v[self.pt]: k for k, v in LABELS.items()}
        return all(self.e.skill(known.get(n, n)).used for n in names)

    def soft(self):
        rows = [s for s in self.p.items("softSkills") if language_of(s, self.lang) == self.lang or len(s.split()) < 3][:2]
        if not rows:
            return ""
        self.use("profile", "softSkills", "user")
        listed = join([lower(r.rstrip(".")) for r in rows], self.pt)
        return f"Também contribuo com {listed}." if self.pt else f"I also contribute with {listed}."

    def experience_time(self):
        months, sources = self.e.area(self.families)
        area = families.label(self.families[0], self.lang).lower() if self.families else ""
        if months < 12 or not area:
            return ""
        for s in sources[:3]:
            self.use(s["kind"], s["name"], s["origin"])
        years = months // 12
        if self.pt:
            return f"Tenho {years} {'ano' if years == 1 else 'anos'} de experiência profissional em {area}."
        return f"I have {years} {'year' if years == 1 else 'years'} of professional experience in {area}."

    def compose(self, question):
        intent = question.intent
        short = question.kind == "text"
        size = limit_of(question, 280 if short else 900)
        parts = self.plan(intent, question)
        parts = list(dict.fromkeys(p for p in parts if p))
        if not parts:
            parts = [p for k in OWN.get(intent, ()) if (p := self.own(k, 6, any=True))][:1]
        if not parts:
            return None
        text = trim(parts, size)
        return text or None

    def plan(self, intent, question):
        example = self.example
        if intent == "whyCompany":
            return [self.own("motivation", 1) if not self.topics else "", self.opening(), example(0), self.link(), self.own("motivation")]
        if intent == "whyRole":
            return [self.opening(), self.tools(), example(0), self.own("motivation"), self.link()]
        if intent == "motivates":
            return [self.own("motivation", 3), self.own("goalShort", 1)]
        if intent == "nextRole":
            return [self.own("motivation"), self.own("goalShort"), self.opening()]
        if intent == "knowCompany":
            return [self.opening(), self.link()]
        if intent == "contribution":
            topics = self.topic(2, supported=True) or self.names(3)
            company = self.company or ("a equipe" if self.pt else "your team")
            first = ""
            if topics:
                what = join(topics, self.pt)
                first = self.choose(
                    "contribute",
                    *(
                        (f"Posso contribuir com {company} em {what}.", f"Minha contribuição mais direta para {company} seria em {what}.")
                        if self.pt
                        else (f"I can contribute to {company} in {what}.", f"My most direct contribution to {company} would be in {what}.")
                    ),
                )
            return [first or self.own("contribution"), example(0), self.tools(), example(1), self.own("contribution"), self.soft()]
        if intent == "fit":
            return [self.tools() or self.experience_time(), example(0), self.experience_time(), example(1), self.own("strengths", 1), self.study()]
        if intent == "strengths":
            return [self.own("strengths"), self.tools(), example(0), self.soft()]
        if intent == "about":
            return [self.own("about"), self.experience_time(), example(0), self.tools(), self.study(), self.own("goalShort", 1)]
        if intent == "relevantExperience":
            return [example(0), example(1), self.tools(), self.link()]
        if intent == "achievement":
            result = ""
            for kind, row, _, _ in self.rows:
                if row.get("results") and language_of(row["results"], self.home) == self.lang:
                    self.use(kind, self.place(kind, row), row["origin"])
                    result = sentence(row["results"])
                    break
            return [self.own("achievement", 4) or result or example(0), example(1) if not result else ""]
        if intent == "projectDescribe":
            return [example(0, "project") or example(0, "work"), example(1, "project"), self.tools()]
        if intent == "skillDescribe":
            return self.about_skill(question)
        if intent == "goals":
            return [self.own("goalShort"), self.own("goalLong")]
        if intent == "challenge":
            return [self.own("challenge", 6) or self.own("achievement", 4) or example(0)]
        if intent in ("weakness", "leaving"):
            # Only the candidate can tell these; nothing is invented.
            return [self.own(intent, 6)]
        if intent == "coverLetter":
            return self.letter()
        if intent == "additional":
            link = self.p.value("portfolio") or self.p.value("github")
            if not link:
                return []
            self.use("profile", "portfolio", self.p.origin("portfolio"))
            return [f"Exemplos do meu trabalho: {link}" if self.pt else f"Examples of my work: {link}"]
        if intent == "open":
            return self.open(question)
        return []

    def about_skill(self, question):
        parts, absent = [], []
        for name in question.subjects[:3]:
            record = self.e.skill(name)
            shown = lower(families.label(record.name, self.lang)) or LABELS.get(record.name, (name, name))[self.pt]
            if not record.listed:
                absent.append(shown)
                continue
            for s in record.sources[:3]:
                self.use(s["kind"], s["name"], s["origin"])
            years = tenure.years(record.months(question.scope))
            detail = self.example(0, skill=record.name)
            if years:
                unit = ("ano" if years == 1 else "anos") if self.pt else ("year" if years == 1 else "years")
                parts.append(f"Trabalho com {shown} há {years} {unit}." if self.pt else f"I have worked with {shown} for {years} {unit}.")
            elif not detail:
                parts.append(f"{shown} faz parte das minhas competências." if self.pt else f"{shown} is one of my skills.")
            parts += [detail, self.example(1, skill=record.name)]
        if parts or not absent:
            return parts
        method = approach(question.norm)
        if method:  # How that kind of work is done says more than its absence.
            self.structure.append("approach")
            return [method[self.pt], self.example(0)]
        what = join(absent, self.pt)
        return [
            (f"Ainda não trabalhei diretamente com {what}. O que tenho de mais próximo:" if self.pt else f"I have not worked directly with {what} yet. The closest I have:")
            if self.rows else (f"Ainda não trabalhei diretamente com {what}." if self.pt else f"I have not worked directly with {what} yet."),
            self.example(0), self.tools(),
        ]

    def open(self, question):
        """New question: the subject it shares with real evidence, how that kind of work
        is done and the closest documented experience."""
        for name in question.subjects:
            if self.e.skill(name).listed:
                return self.about_skill(question)
        method = approach(question.norm)
        past = re.search(r"\b(?:time (?:when|you)|example of|situation|situacao|exemplo|momento em que|uma vez)\b", question.norm)
        if method:
            text = method[self.pt]
            self.structure.append("approach")
            return [self.own("challenge", 4) or self.example(0), text] if past else [text, self.example(0)]
        for key in self.topics + [k for k in families.TOPICS if k not in self.topics]:
            if families.TOPIC_RULES[key].search(question.norm):
                for i, (kind, row, _, _) in enumerate(self.rows):
                    text = fold(str(row.get("text", "")) + " " + str(row.get("title", "")))
                    if families.TOPIC_RULES[key].search(text):
                        return [self.example(i)]
        return [self.own("challenge", 4) if past else "", self.example(0), self.tools(), self.link()]

    def letter(self):
        name = self.p.name()
        company = self.company
        head = f"Olá, equipe {'de ' + company if company else 'de recrutamento'}," if self.pt else f"Dear {company or 'hiring'} team,"
        middle = " ".join(p for p in (self.opening(), self.tools()) if p)
        proof = " ".join(p for p in (self.example(0), self.example(1), self.link()) if p)
        if not proof and not middle:
            return []
        end = "Fico à disposição para conversar sobre a vaga." if self.pt else "I would be glad to talk about the role."
        sign = ("Atenciosamente," if self.pt else "Best regards,") + "\n" + name
        return ["\n\n".join(p for p in (head, middle, proof, end, sign) if p)]


# Vocabulary keys whose label exists in a single language in matching.py.
LABELS = {
    "IA": ("AI", "IA"),
    "Testes manuais": ("manual testing", "testes manuais"),
    "Automação de testes": ("test automation", "automação de testes"),
    "Software development": ("software development", "desenvolvimento de software"),
    "Game development": ("game development", "desenvolvimento de jogos"),
    "Game balance": ("game balance", "balanceamento de jogo"),
    "Game economy": ("game economy", "economia de jogo"),
    "Game mechanics": ("game mechanics", "mecânicas de jogo"),
    "Game design": ("game design", "game design"),
    "Level design": ("level design", "level design"),
    "Systems design": ("systems design", "design de sistemas"),
    "Narrative design": ("narrative design", "design de narrativa"),
    "Prototyping": ("prototyping", "prototipagem"),
    "Playtesting": ("playtesting", "playtests"),
    "Gameplay": ("gameplay", "gameplay"),
    "Monetization": ("monetization", "monetização"),
    "Mobile games": ("mobile games", "jogos mobile"),
    "Data analysis": ("data analysis", "análise de dados"),
    "Data visualization": ("data visualization", "visualização de dados"),
    "Tool development": ("tool development", "desenvolvimento de ferramentas"),
    "Ensino": ("teaching", "ensino"),
    "Didática": ("teaching methods", "didática"),
    "Tutoria": ("tutoring", "tutoria"),
    "Pedagogia": ("pedagogy", "pedagogia"),
    "Lesson planning": ("lesson planning", "planejamento de aulas"),
    "Animação": ("animation", "animação"),
    "Ilustração": ("illustration", "ilustração"),
    "Estatística": ("statistics", "estatística"),
    "Atendimento ao cliente": ("customer service", "atendimento ao cliente"),
    "Vendas": ("sales", "vendas"),
    "Inglês": ("English", "inglês"),
    "Espanhol": ("Spanish", "espanhol"),
    "Francês": ("French", "francês"),
    "Alemão": ("German", "alemão"),
}
