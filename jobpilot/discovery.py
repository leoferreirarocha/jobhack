"""Explicit title alternatives, recency and evidence for search results."""

import re
from datetime import date
from functools import lru_cache

# Only a complete, recognized search phrase expands. Seniority and named stacks
# in a query remain constraints. Existing plans require explicit opt-in.
TITLE_GROUPS = """
teacher|professor|professora|docente
educator|educador|educadora
researcher|pesquisador|pesquisadora
research assistant|assistente de pesquisa
lawyer|attorney|advogado|advogada
legal analyst|analista jurídico|analista jurídica
scientist|cientista
illustrator|ilustrador|ilustradora
artist|artista
journalist|jornalista
nurse|enfermeiro|enfermeira
accountant|contador|contadora
sales associate|vendedor|vendedora
logistics analyst|analista de logística
translator|tradutor|tradutora
cook|cozinheiro|cozinheira
mechanic|mecânico|mecânica
game designer|game design|designer de jogos|designer de games
level designer|level design|designer de fases|designer de níveis
game programmer|game developer|desenvolvedor de jogos|desenvolvedora de jogos|programador de jogos|programadora de jogos|gameplay programmer|gameplay engineer
unity developer|unity engineer|unity programmer|desenvolvedor unity|desenvolvedora unity|programador unity|programadora unity
software developer|software engineer|desenvolvedor de software|desenvolvedora de software|engenheiro de software|engenheira de software|programador de software|programadora de software|software development engineer
programmer|developer|programador|programadora|desenvolvedor|desenvolvedora|software engineer|engenheiro de software|engenheira de software
backend|back end|back-end
frontend|front end|front-end
full stack|full-stack|fullstack
quality assurance engineer|qa engineer|software quality engineer|analista de qualidade de software|engenheiro de qualidade de software|engenheira de qualidade de software
qa|software tester|software testing|analista de testes|tester de software|sdet
sdet|test automation engineer|software development engineer in test|qa automation|analista de automação de testes
mobile developer|mobile engineer|desenvolvedor mobile|desenvolvedora mobile|desenvolvedor de aplicativos
data analyst|analista de dados|analista de data analytics
data scientist|cientista de dados
data engineer|engenheiro de dados|engenheira de dados
machine learning engineer|engenheiro de machine learning|engenheira de machine learning
devops|dev ops
site reliability engineer|sre|engenheiro de confiabilidade
it support|technical support|suporte técnico|suporte de ti|help desk|helpdesk|service desk
customer support|customer service|atendimento ao cliente|suporte ao cliente|atendimento ao consumidor
customer success|sucesso do cliente
receptionist|recepcionista
product manager|gerente de produto|gerente de produtos
project manager|gerente de projetos|gestor de projetos|gestora de projetos
product designer|designer de produto
ux designer|user experience designer|designer de experiência do usuário
graphic designer|designer gráfico|designer gráfica
recruiter|recrutador|recrutadora|talent acquisition
business analyst|analista de negócios
sales development representative|sdr|pré-vendas
administrative assistant|assistente administrativo|assistente administrativa
"""


@lru_cache(maxsize=512)
def equivalents(term):
    from .matching import fold

    key = fold(term)
    output = []
    for line in TITLE_GROUPS.strip().splitlines():
        group = line.split("|")
        if key in map(fold, group):
            output.extend(t for t in group if fold(t) != key)
    return tuple(dict.fromkeys(output))


def title_hit(title, roles, alternatives):
    from .matching import has

    if not roles:
        return ""
    for role in roles:
        if has(title, role):
            return role
    if alternatives:
        for role in roles:
            for other in equivalents(role):
                if has(title, other):
                    return other
    return None


def age_days(value, today):
    try:
        days = (today - date.fromisoformat(value)).days
        return days if days >= 0 else None
    except (ValueError, TypeError):
        return None


def evidence(resume, job, extra):
    """Pair literal source excerpts so a candidate can check context and gaps."""
    from .matching import fold, skills
    from .onepage import positive

    def index(text):
        found = {}
        for line in text.splitlines():
            if not line.strip():
                continue
            for sentence in re.split(r"(?<=[.?!])\s+", line.strip()):
                if not sentence:
                    continue
                for tag in skills(fold(sentence), extra):
                    if tag in found:
                        continue
                    if len(sentence) > 320:
                        from .onepage import ALIASES_BY_KEY

                        offset = max(
                            [
                                fold(sentence).find(fold(s))
                                for s in ALIASES_BY_KEY.get(tag, [tag])
                            ]
                        )
                        start = max(0, offset - 100)
                        found[tag] = (
                            ("…" if start else "")
                            + sentence[start : start + 290]
                            + ("…" if start + 290 < len(sentence) else "")
                        )
                    else:
                        found[tag] = sentence
        return found

    mine = index(resume)
    post = index(job["text"] + "\n" + job["title"])
    positive_terms = positive(resume, extra)
    return [
        dict(
            term=k,
            source=mine.get(k, ""),
            listing=post[k],
            review=k in mine and k not in positive_terms,
        )
        for k in sorted(post, key=lambda k: (k not in mine, k not in positive_terms, k))
    ][:40]
