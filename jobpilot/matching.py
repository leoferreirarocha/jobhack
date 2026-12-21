"""Transparent term matching. No learned ranking, personal attributes or external services."""

import re
from collections import Counter
from datetime import date
from functools import lru_cache
from hashlib import sha256
from unicodedata import normalize
from .discovery import age_days, title_hit
from .games import classify, intent


def fold(value):
    return " ".join(
        normalize("NFKD", value).encode("ascii", "ignore").decode().lower().split()
    )


def terms(value):
    return list(
        dict.fromkeys(t.strip() for t in re.split(r"[,;\n]", value) if t.strip())
    )


@lru_cache(maxsize=2048)
def pattern(term):
    return re.compile(r"(?<!\w)" + re.escape(fold(term)) + r"(?!\w)")


def has(text, term):
    return bool(fold(term) and pattern(term).search(text))


# Aliases describe mentions, not qualifications. Users can extend the vocabulary.
VOCAB = """Python|Java|JavaScript,JS|TypeScript|C#|C++|.NET|PHP|Ruby|Golang|Rust|Swift|Kotlin|SQL|SQL Server|PostgreSQL|MySQL|SQLite|MongoDB|Redis|React,React.js,ReactJS|Node.js,NodeJS|Angular|Vue,Vue.js|Next.js|Django|Spring Boot|FastAPI|REST,RESTful|API,APIs|GraphQL|Git|GitHub|CI/CD|Docker|Kubernetes,K8s|Terraform|Linux|AWS|Azure|GCP,Google Cloud|DevOps|Unity,Unity3D,Unity 3D|Godot,Godot Engine|Unreal Engine,Unreal Engine 5,Unreal Engine 4,UE5,UE4,Unreal|GDScript|Flutter|HTML,HTML5|CSS|Playwright|Selenium|Cypress|Postman|Appium|TDD|BDD|Testes manuais,manual testing|Automação de testes,test automation,automated tests|Jira|Scrum|Kanban|Excel|Power BI|Tableau|PowerPoint|Google Sheets|Looker|ETL|Spark|Machine Learning|IA generativa,generative AI|IA,AI|Figma|UX|UI|Photoshop|Illustrator|Inglês,English|Francês,French|Espanhol,Spanish|Alemão,German|Atendimento ao cliente,customer service,customer support|Suporte técnico,technical support|ServiceNow|Zendesk|Windows|Active Directory|ITIL|CRM|Salesforce|SAP|ERP|Marketing|SEO|Google Ads|Vendas,sales|Negociação,negotiation|Prospecção,prospecting|Gestão de projetos,project management|Gestão de pessoas,people management|Liderança,leadership|Comunicação,communication|Trabalho em equipe,teamwork|Logística,logistics|Estoque,inventory|Compras,procurement|Contabilidade,accounting|Faturamento,billing|Cobrança,collections|Fluxo de caixa|Folha de pagamento|Recrutamento,recruitment|Recepção,reception|Hotelaria,hospitality|Enfermagem|AutoCAD|SolidWorks|Manutenção|Pacote Office,Microsoft Office|Redação,copywriting|Atendimento telefônico|Organização|Planejamento|Auditoria|Segurança da informação,information security"""
VOCAB += """|Game design,design de jogos,game designer,designer de jogos|Level design,design de níveis,level designer|Systems design|Game economy,economia de jogos|LiveOps,live ops|Playtesting,playtests,playtest|Game balance,balancing,balanceamento|Prototyping,prototipagem|Game mechanics,mecânicas de jogo|Gameplay|Narrative design|GDD,game design document|Blueprints|Lua|Blender|Maya|FMod|Wwise|Mobile games|Multiplayer|Game development,desenvolvimento de jogos|Monetization,monetização|A/B testing,testes A/B|Analytics|Data analysis,análise de dados|Software development,desenvolvimento de software|Backend,back-end|Frontend,front-end|Full stack,full-stack|OOP,POO|Unit testing,unit tests,testes unitários|Integration testing,integration tests,testes de integração|Microservices,microsserviços|Distributed systems,sistemas distribuídos|Cloud computing|GraphQL|ASP.NET|CMake|Jenkins|GitHub Actions|Spring|Laravel|React Native|Android|iOS|Dart|TensorFlow|Pandas|PyTorch|Pipelines|Kafka|RabbitMQ|OAuth|WebGL|Three.js|Accessibility,acessibilidade|UX research|User research|Wireframes|Customer success|Product management|Sales operations|B2B|SaaS|Business development|Technical writing|Documentation,documentação"""
VOCAB += """|Pedagogia,pedagogy|Ensino,teaching|BNCC|Lesson planning,plano de aula,planejamento de aulas|Gestão de sala,classroom management|Didática|Avaliação formativa,formative assessment|Tutoria,tutoring|Pesquisa científica,scientific research|Metodologia,methodology|Estatística,statistics|Amostragem,sampling|Revisão bibliográfica,literature review|Publicações,publications|Pesquisa jurídica,legal research|Direito,law|Contratos,contracts|Contencioso,litigation|OAB|PJe|Jurisprudência|Compliance|Ilustração,illustration|Animação,animation|Tipografia,typography|Direção de arte,art direction|Diagramação|InDesign|Identidade visual,brand identity|Orçamento,budgeting|Conciliação bancária,bank reconciliation|Contas a pagar,accounts payable|Seleção,hiring|Integração de pessoas,onboarding|Agendamento,scheduling|Gestão de estoque,inventory management|Transporte,transportation|Expedição,shipping|Produção,manufacturing|Qualidade,quality control|Prontuário,patient records|Acolhimento|Gestão de agenda|Edição de vídeo,video editing|Jornalismo,journalism|Redes sociais,social media|Cozinha,culinary|Culinária,cooking|Limpeza,cleaning|Montagem,assembly|Construção civil,construction|Turismo,tourism|Tradução,translation|Empatia,empathy|Resolução de problemas,problem solving"""
ALIASES = [row.split(",") for row in VOCAB.split("|")]
LOOKUP = {fold(word): group[0] for group in ALIASES for word in group}
FINDER = re.compile(
    r"(?<!\w)(?:"
    + "|".join(re.escape(w) for w in sorted(LOOKUP, key=len, reverse=True))
    + r")(?!\w)"
)


def skills(text, extra=()):
    found = {LOOKUP[m[0]] for m in FINDER.finditer(text)}
    for t in extra:
        if has(text, t):
            found.add(LOOKUP.get(fold(t), t))
    return found


def salary(text):
    """Read only explicitly denominated fixed BRL values and keep other bases for review."""
    amounts = []
    review = False
    for line in text.splitlines():
        line = fold(line)
        if not re.search(
            r"\b(salario|salario.base|remuneracao|salario fixo|faixa salarial|salary|base pay|vencimento|salarios)\b",
            line,
        ):
            if re.search(r"r\$|\b(?:brl|usd|eur)\b", line) and not re.search(
                r"beneficio|refeicao|alimentacao|auxilio|vale|bonus|comissao|reembolso|ajuda de custo",
                line,
            ):
                review = True
            continue
        base = re.split(r"\+|beneficios|bonus|comissao|vale.alimentacao", line)[0]
        if re.search(r"r\$|\bbrl\b", line) and not re.search(r"r\$|\bbrl\b", base):
            review = True
        if not re.search(r"\d{3}|\d[.,]\d|r\$|brl|usd|eur|\d\s*k\b", base):
            continue
        if re.search(
            r"\b(ate|up to|variavel|anual|ano|annual|year|hour|hourly|hora|dia|daily|semana|usd|eur|por projeto|comissionado)\b|/\s*(h|hr|yr)\b",
            base,
        ):
            review = True
            continue
        values = re.findall(r"(?:r\$|\bbrl)\s*(\d[\d.,]*)\s*(mil|k\b)?", base)
        if not values:
            review = True
        for number, factor in values:
            number = number.rstrip(".,")
            if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", number):
                number = re.sub(r"[,.]", "", number)
            elif "," in number:
                number = number.replace(".", "").replace(",", ".")
            try:
                value = float(number) * (1000 if factor else 1)
            except ValueError:
                review = True
                continue
            if 100 <= value <= 150000:
                amounts.append(value)
            else:
                review = True
    return (min(amounts) if amounts else None), review


def analyze(job):
    headline = fold(job["location"] + " " + job["title"])
    title = fold(job["title"])
    body = fold(job["text"])
    mode = job["mode"]
    for text in (headline, body):
        if mode:
            break
        if re.search(r"\b(hibrid[oa]|hybrid)\b", text):
            mode = "Híbrido"
        elif re.search(r"\b(presencial|on.site|onsite)\b", text):
            mode = "Presencial"
        elif re.search(r"\b(remot[oea]|home office|work from home)\b", text):
            mode = "Remoto"
    kinds = set(re.findall(r"\b(clt|pj)\b", title + " " + body))
    pay, review = salary(job["title"] + "\n" + job["text"])
    if job.get("pool"):
        review = True
    level = "Não informado"
    for name, expression in [
        ("Estágio", r"estagio|estagiari[oa]|intern|internship|aprendiz"),
        ("Sênior+", r"senior|sr|staff|lead|principal|especialista|diretor|gerente|iii"),
        ("Pleno", r"pleno|pl|mid.level|middle|mid|ii"),
        ("Júnior", r"junior|jr|entry.level|trainee|i"),
    ]:
        if re.search(r"\b(?:" + expression + r")\b", title):
            level = name
            break
    credential = re.search(
        r"\b(?:OAB|CRM[- /]?[A-Z]{2}|COREN|CREA|CRP|CRC|CREF|CRQ|CAU|CRO|licenciatura|bacharelado|bachelor[’']s degree|teaching license|registro profissional|ensino superior|graduação|mestrado|doutorado|PhD)\b",
        job["text"],
        re.I,
    )
    return job | dict(
        credentialMention=credential[0] if credential else "",
        mode=mode or "A confirmar",
        level=level,
        pay=pay,
        review=review,
        kind=next(iter(kinds)).upper() if len(kinds) == 1 else "A confirmar",
        tags=sorted(skills(title + " " + body)),
        location=job["location"] or "A confirmar",
    )


def channels(job):
    result = []
    for line in job["text"].splitlines():
        if not re.search(
            r"recrut|recruit|talent acquisition|talent@|hiring team|equipe de sele[cç][aã]o|equipa de recrutamento|(?:envie|enviar|encaminhe|mande).*(?:curr[ií]culo|cv)|send.*resume|hiring manager|candidaturas? (para|por)|career[s]?@|vagas@|jobs@|rh@",
            line,
            re.IGNORECASE,
        ):
            continue
        if re.search(
            r"privacy|privacidade|dpo@|accommodation|fraud|denunc|golpe|do not|não (?:envie|mande)|lgpd|acessibilidade",
            line,
            re.IGNORECASE,
        ):
            continue
        for address in re.findall(
            r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}|https://(?:[\w-]+\.)?linkedin\.com/in/[\w%-]+/?",
            line,
        ):
            if address not in result:
                result.append(address)
    return result[:3]


def matches_place(job, places, local_only):
    if not places:
        return True
    loc = fold(job["location"])
    for place in places:
        if fold(place) in {"brasil", "brazil"}:
            if job["source"].startswith("community:") and re.search(
                r"/(?:ac|al|ap|am|ba|ce|df|es|go|ma|mt|ms|mg|pa|pb|pr|pe|pi|rj|rn|rs|ro|rr|sc|sp|se|to)\b",
                loc,
            ):
                return True
            if re.search(
                r"\b(brasil|brazil|br|sao paulo|rio de janeiro|curitiba|porto alegre|belo horizonte|florianopolis|recife|brasilia|salvador|fortaleza|campinas|sao jose dos campos)\b",
                loc,
            ):
                return True
        elif fold(place) in {"anywhere", "worldwide", "latin america", "latam"}:
            if loc in {
                fold(place),
                "remote - " + fold(place),
                fold(place) + " - remote",
                "remote, " + fold(place),
            }:
                return True
        elif has(loc, place):
            return True
    return (
        not local_only
        and job["mode"] == "Remoto"
        and bool(re.search(r"\b(brasil|brazil|br)\b", loc))
    )


FAMILIES = {
    "Education / Educação": (
        "teacher",
        "professor",
        "professora",
        "docente",
        "educator",
        "tutor",
        "pedagogo",
    ),
    "Science / Ciências": (
        "researcher",
        "research assistant",
        "pesquisador",
        "pesquisadora",
        "cientista",
    ),
    "Law / Direito": (
        "advogado",
        "advogada",
        "jurídico",
        "jurídica",
        "legal",
        "counsel",
        "paralegal",
    ),
    "Art / Arte": (
        "artist",
        "artista",
        "illustrator",
        "ilustrador",
        "designer",
        "animator",
    ),
    "Operations / Operações": (
        "operations",
        "operações",
        "logística",
        "operador",
        "produção",
        "almoxarife",
    ),
    "Game design": (
        "game designer",
        "game design",
        "level designer",
        "designer de jogos",
    ),
    "Desenvolvimento": (
        "developer",
        "desenvolvedor",
        "desenvolvedora",
        "software engineer",
    ),
    "Qualidade de software": (
        "qa",
        "tester",
        "sdet",
        "analista de testes",
        "quality assurance",
    ),
    "Dados": (
        "data analyst",
        "analista de dados",
        "data engineer",
        "engenheiro de dados",
    ),
    "Suporte": ("suporte", "support", "help desk"),
    "Atendimento": (
        "atendimento",
        "recepcionista",
        "customer service",
        "customer success",
    ),
    "Vendas": ("comercial", "sales", "vendas"),
    "Finanças": ("financeiro", "finance", "cobrança", "crédito"),
    "Design": ("designer", "design", "ux"),
    "Gestão de produto": ("product manager", "gerente de produto", "product owner"),
    "Marketing": ("marketing", "social media", "seo"),
    "Operações": ("operations", "operações", "logística"),
}


def suggestions(result):
    families = Counter()
    for item in result:
        if len(item["common"]) < 2:
            continue
        title = fold(item["title"])
        for name, labels in FAMILIES.items():
            if any(has(title, t) for t in labels):
                families[name] += 1
    return [
        dict(name=name, count=count, roles=", ".join(FAMILIES[name]))
        for name, count in families.most_common(4)
    ]


def find(jobs, profile, resume, *, known=None, gaming=False, ranker=None):
    roles, omit, places, extra = [
        terms(profile.get(k, "")) for k in ("roles", "omit", "place", "extra")
    ]
    from .onepage import positive

    mine = set(positive(resume, extra) if known is None else known)
    today = date.today()
    days = max(0, int(profile.get("days") or 0))
    threshold = max(0, int(profile.get("minMatch") or 0))
    excluded = terms(profile.get("companies", ""))
    required = terms(profile.get("required", ""))
    broaden = profile.get("equivalent", False)
    fresh = profile.get("newOnly", False)
    untracked = profile.get("untracked", False)
    result = []
    pending = []
    frequency = Counter()
    seen = set()
    direct_posts = set()
    limits = {k: float(profile.get(k) or 0) for k in ("CLT", "PJ")}

    def source_order(job):
        return (
            bool(job.get("teaser")),
            job.get("location") == "A confirmar",
            job.get("source", ""),
        )

    if gaming:
        jobs = sorted(jobs, key=source_order)
    direct = [x for x in roles if not (gaming and intent(x))]
    # Count each excluded job once at the first rejecting condition.
    cuts = {}

    def drop(key, job):
        row = cuts.setdefault(key, dict(count=0, examples=[]))
        row["count"] += 1
        if len(row["examples"]) < 4:
            row["examples"].append([job["id"], job["title"], job["company"]])

    for job in jobs:
        title = fold(job["title"])
        hit = title_hit(title, direct, broaden) if direct or not roles else None
        reason = None
        if gaming and hit is None:
            reason = classify(job, title, roles)
            if reason:
                if profile.get("directGames") and reason[1] in {"studio", "feed"}:
                    drop("role", job)
                    continue
                hit = reason[0]
        if hit is None:
            drop("role", job)
            continue
        if untracked and (job.get("status") or job.get("delivery")):
            drop("tracked", job)
            continue
        if excluded and any(has(fold(job["company"]), x) for x in excluded):
            drop("company", job)
            continue
        age = age_days(job.get("date"), today)
        if fresh and (job.get("firstSeen") != today.isoformat() or job.get("stale")):
            drop("age", job)
            continue
        if any(has(title, t) for t in omit):
            drop("role", job)
            continue
        if not matches_place(job, places, profile.get("strict", False)):
            drop("location", job)
            continue
        if job.get("partialIndex") and not job.get("stale") and profile.get("signals"):
            if not profile.get("modes") or job["mode"] in profile["modes"]:
                pending.append({k: job[k] for k in ("id", "company", "title")})
        if days and (age is None or age >= days):
            drop("age", job)
            continue
        if any(
            profile.get(field) and job[key] not in profile[field]
            for field, key in [
                ("levels", "level"),
                ("modes", "mode"),
                ("kinds", "kind"),
            ]
        ):
            drop("type", job)
            continue
        floor = limits.get(job["kind"], max(limits.values()))
        if job["pay"] is not None and floor > job["pay"]:
            drop("salary", job)
            continue
        if job["review"] and (floor or profile.get("paid")):
            drop("salary", job)
            continue
        if job["pay"] is None and profile.get("paid"):
            drop("salary", job)
            continue
        if required and not all(
            has(fold(job["text"] + " " + job["title"]), t) for t in required
        ):
            drop("terms", job)
            continue
        key = job["id"] if job["source"] == "studio:67bits" else job["url"] or job["id"]
        signature = (fold(job["company"]), title)
        if gaming and job.get("teaser") and not job.get("status"):
            if signature in direct_posts:
                drop("duplicate", job)
                continue
            if (
                job.get("source", "").startswith("feed:")
                and job["location"] == "A confirmar"
            ):
                key = ("feed", signature)
        if (
            job["source"].startswith("community:")
            and not job.get("status")
            and not job.get("delivery")
        ):
            key = sha256(
                fold(job["title"] + " " + job["text"].rsplit("\n", 1)[0]).encode()
            ).hexdigest()
        if key in seen:
            drop("duplicate", job)
            continue
        info = {k: v for k, v in job.items() if k != "text"}
        if profile.get("signals"):
            from .radar import signals

            info.update(signals(job))
        mentioned = set() if job.get("partialIndex") else set(job["tags"])
        if extra and not job.get("partialIndex"):
            mentioned.update(skills(fold(job["text"] + " " + title), extra))
        common = sorted(mentioned & mine)
        info.update(
            titleHit=hit,
            alternative=bool(not reason and hit and hit not in roles),
            gameMatch=reason,
            age=age,
            common=common,
            gaps=sorted(mentioned - mine),
            score=round(100 * len(common) / len(mentioned))
            if mentioned
            and resume.strip()
            and not (job.get("teaser") and not job["text"])
            else None,
        )
        if ranker:
            ranker(job, info)
        if threshold and (info["score"] is None or info["score"] < threshold):
            drop("match", job)
            continue
        seen.add(key)
        if not job.get("teaser") and not job.get("stale"):
            direct_posts.add(signature)
        frequency.update(mentioned)
        result.append(info)

    def relevance(item):
        # Smooth tiny samples so a single incidental match cannot dominate the list.
        coverage = len(item["common"]) / (len(item["common"]) + len(item["gaps"]) + 4)
        if ranker:
            coverage = (item["score"] or 0) / 100
        age = item["age"]
        # Keep older evidence available. A seven-day posting gets a modest advantage.
        decay = 1.0 if age is None else 1.0 + 0.12 / (1 + age / 7)
        return (
            not item.get("stale"),
            not item.get("pool"),
            {"title": 4, "description": 3, "studio": 2, "feed": 1}.get(
                (item.get("gameMatch") or ("", ""))[1], 4
            ),
            not item.get("teaser"),
            coverage * decay,
            item["date"] if age is not None else item.get("updatedAt", ""),
            item["pay"] or 0,
        )

    result.sort(key=relevance, reverse=True)
    market = sorted(frequency.items(), key=lambda p: (-p[1], p[0]))
    return dict(
        items=result,
        pendingCount=len(pending),
        cuts=cuts,
        pendingBatch=pending[:8],
        gaming=gaming,
        market=market,
        mine=sorted(mine),
        today=str(date.today()),
        suggestions=suggestions(result) if mine and not roles else [],
    )
