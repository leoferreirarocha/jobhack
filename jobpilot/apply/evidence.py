"""What the profile supports about a skill: period, kind of use and sources."""

import re
from dataclasses import dataclass, field

from ..knowledge import NEGATIVE
from ..matching import LOOKUP, fold, has, skills
from . import families, tenure
from .profile import interval

PRACTICE = ("independent", "volunteer")
WORK = ("professional", "internship", "freelance")
GROUPS = {
    "programming": r"programming|programacao|coding|codificacao|software (?:development|engineering)|desenvolvimento de software",
    "game_dev": r"game (?:development|industry|programming)|games industry|desenvolvimento de jogos|industria de jogos|games?|jogos",
    "frontend": r"front.?end(?: development)?",
    "backend": r"back.?end(?: development)?",
    "mobile": r"mobile (?:development|apps?)|desenvolvimento mobile",
    "data": r"data (?:analysis|science|engineering)|analise de dados",
    "qa": r"software testing|quality assurance|\bqa\b",
    "support": r"technical support|customer support|suporte(?: tecnico)?",
    "marketing": r"(?:digital )?marketing(?: digital)?",
    "product": r"product (?:management|ownership|development|area|roles?)|gestao de produtos?(?: digitais)?|(?:digital )?products?|produtos?(?: digitais)?|(?:area|time) de produtos?",
    "agile": r"(?:agile|metodologias? ageis|metodos ageis|agilidade|agile (?:methodolog\w+|methods?|frameworks?|environments?|teams?|practices)|frameworks? ageis|times? ageis)",
}
METHODS = {"Scrum", "Kanban", "Agile", "SAFe", "Lean", "Jira"}
# Words of the same meaning, so a resume in one language supports a form in the other.
SAME = {}
for _row in """product produto produtos products|management gestao gerenciamento gerenciar managing manage managed gestor manager|discovery descoberta|metrics metricas metric metrica kpis indicadores
roadmap roadmaps|requirements requisitos|stories historias|user usuario usuarios users|research pesquisa pesquisas|interviews entrevistas interview entrevista|customer customers cliente clientes client clients
success sucesso|sales vendas|support suporte atendimento|project projects projeto projetos|team teams equipe equipes time times|leadership lideranca|development desenvolvimento desenvolver developed desenvolvi
analysis analise analises analytics analytical|data dados|digital digitais|quality qualidade|process processes processo processos|improvement melhoria melhorias|financial financeiro financeira finance financas
payments pagamentos payment pagamento|bank banking banco bancos bancario|health saude healthcare|education educacao|games jogos game jogo|design designer|integration integracao integracoes integrations integrated
automation automacao|strategy estrategia strategic estrategico|planning planejamento|documentation documentacao|reports relatorios report relatorio|dashboards dashboard paineis|writing redacao escrita
training treinamento treinamentos|business negocios negocio|features funcionalidades funcionalidade feature|launch lancamento lancamentos launched|testing testes teste test tests|budget orcamento
marketing|content conteudo|social|media midia|hr rh|recruiting recrutamento|logistics logistica|retail varejo|commerce comercio|web|mobile|platform plataforma plataformas platforms|cloud nuvem""".replace("\n", "|").split("|"):
    _words = _row.split()
    SAME.update({w: _words[0] for w in _words})
COMMON = set("a an the of in on with and or to for as at by de da do das dos em no na nos nas com e ou para por como area areas field role using similar other tools".split())


def terms_of(text):
    return {SAME.get(w, w) for w in re.findall(r"[\w+#]{2,}", text)} - COMMON


CODE = {"Python", "Java", "JavaScript", "TypeScript", "C#", "C++", ".NET", "PHP", "Ruby", "Golang", "Rust", "Swift", "Kotlin", "GDScript", "Lua", "Software development", "Game development"}


@dataclass
class Record:
    """Months by kind of use. "listed" means the skill is mentioned at all."""

    name: str
    listed: bool = False
    professional: int = 0
    practical: int = 0
    academic: int = 0
    declared: dict = field(default_factory=dict)
    level: str = ""
    sources: list = field(default_factory=list)
    used: bool = False

    def months(self, scope):
        # Typed durations are explicit user information and come first.
        for key in ({"professional": "professional", "practical": "practical", "academic": "academic"}.get(scope, "any"), "any"):
            if key in self.declared:
                return round(self.declared[key] * 12)
        if scope == "professional":
            return self.professional
        if scope == "academic":
            return self.academic
        return self.practical

    def explicit(self, scope):
        return bool({scope, "any"} & self.declared.keys())

    def kind(self):
        if self.level:
            return self.level
        if self.professional >= 60:
            return "specialist"
        if self.professional:
            return "proven"
        if self.practical:
            return "practical"
        if self.academic:
            return "academic"
        return "familiar" if self.listed else ""


class Evidence:
    def __init__(self, profile, resume="", extra=(), today=None):
        self.profile = profile
        self.resume = resume
        self.extra = extra
        self.today = today
        self.rows = [
            *(("work", r) for r in profile.items("experiences")),
            *(("project", r) for r in profile.items("projects")),
            *(("study", r) for r in profile.items("education")),
        ]
        self.cache = {}
        self.texts = [
            (kind, row, fold(" \n ".join(str(row.get(k, "")) for k in ("title", "name", "text", "tools", "results", "course", "detail"))))
            for kind, row in self.rows
        ]
        plain = [
            line for line in resume.splitlines()
            if line.strip() and not NEGATIVE.search(fold(line))
        ]
        self.body = fold(" \n ".join(plain))
        self.known = skills(self.body, extra)
        self.vocabulary = set(LOOKUP.values())

    def mentions(self, text, name):
        if name in families.FAMILIES:
            return bool(families.COMPILED[name][0].search(text) or skills(text) & set(families.FAMILIES[name][4].split(",")))
        return name in skills(text, self.extra) or has(text, name)

    def close(self, name, text):
        """A free expression such as "product discovery": every word of it in one line,
        in either language. Vocabulary terms are exact and never read this way."""
        if name in self.vocabulary:
            return False
        wanted = terms_of(fold(name))
        if len(wanted) < 2 or len(wanted) > 4:
            return False
        return any(wanted <= terms_of(line) for line in re.split(r"\n|(?<=[.;])\s", text))

    def lookup(self, name):
        """Canonical skill, area of work or literal term."""
        folded = fold(name)
        for key, rule in GROUPS.items():
            if re.fullmatch(rule, folded):
                return key
        found = skills(folded, self.extra)
        return next(iter(found)) if len(found) == 1 else name

    def group(self, key, text, row):
        if key == "agile":
            return bool(skills(text) & METHODS or re.search(r"\b(?:agile|ageis|agil|sprints?|squads?)\b", text))
        if key == "programming":
            return bool(skills(text) & CODE)
        head = fold(str(row.get("title") or row.get("name") or ""))
        return bool(families.COMPILED[key][0].search(head)) or key in families.classify(head, text)

    def skill(self, name):
        name = self.lookup(name)
        if name in self.cache:
            return self.cache[name]
        record = Record(name)
        grouped = name in GROUPS
        spans = dict(professional=[], practical=[], academic=[])
        for kind, row, text in self.texts:
            if NEGATIVE.search(text) and not grouped:
                text = " \n ".join(t for t in text.split(" \n ") if not NEGATIVE.search(t))
            if not (self.group(name, text, row) if grouped else self.mentions(text, name) or self.close(name, text)):
                continue
            record.listed = True
            record.used = record.used or kind != "study"
            when = interval(row, self.today)
            record.sources.append(dict(kind=kind, name=str(row.get("company") or row.get("name") or row.get("institution") or row.get("title")), id=row["id"], origin=row["origin"], dated=bool(when)))
            use = row.get("kind") or ("academic" if kind == "study" else "professional" if kind == "work" else "independent")
            if use in WORK:
                spans["professional"].append(when)
            if use == "academic" or kind == "study":
                spans["academic"].append(when)
            if kind != "study":
                spans["practical"].append(when)
        record.professional = tenure.union(spans["professional"])
        record.practical = tenure.union(spans["practical"])
        record.academic = tenure.union(spans["academic"])
        for row in self.profile.items("skills"):
            if self.lookup(row["name"]) != name and fold(row["name"]) != fold(name):
                continue
            record.listed = True
            record.level = record.level or row.get("level", "")
            for source, target in (("years", "any"), ("professionalYears", "professional"), ("practicalYears", "practical"), ("academicYears", "academic")):
                if row.get(source):
                    record.declared[target] = float(row[source])
            record.sources.append(dict(kind="skill", name=row["name"], id=row["id"], origin=row["origin"], dated=False))
        if not record.listed and name == "agile" and self.known & METHODS:
            record.listed = True
            record.sources.append(dict(kind="resume", name="resume", id="", origin="resume", dated=False))
        if not record.listed and not grouped and (name in self.known or has(self.body, name) or any(self.close(name, line) for line in self.body.split(" \n "))):
            record.listed = True
            record.sources.append(dict(kind="resume", name="resume", id="", origin="resume", dated=False))
        self.cache[name] = record
        return record

    def work(self, match=None):
        """Months of professional experience, optionally in one area or role."""
        spans, sources = [], []
        for kind, row, text in self.texts:
            if kind != "work" or (row.get("kind") or "professional") not in WORK:
                continue
            if match and not match(row, text):
                continue
            when = interval(row, self.today)
            if when:
                spans.append(when)
                sources.append(dict(kind="work", name=row["company"] or row["title"], id=row["id"], origin=row["origin"], dated=True))
        return tenure.union(spans), sources

    def area(self, keys):
        """Experience in the family of a posting. "software" is shared by most technical
        titles, so it only counts when the posting itself is that general."""
        general = keys[:1] == ("software",)
        wanted = set(keys) if general else set(keys) - {"software"}

        def match(row, text):
            found = families.classify(row["title"], text)[:2]
            return bool(wanted & set(found if general else [k for k in found if k != "software"]))

        return self.work(match)

    def leadership(self):
        rule = re.compile(r"\b(?:lead|leader|head|manager|coordinator|supervisor|lider|coordenador\w*|gerente|gestor\w*|diretor\w*|led a team|liderei|gerenciei)\b")
        return self.work(lambda row, text: bool(rule.search(text)))

    def teams(self):
        rule = re.compile(r"\b(?:teams?|equipes?|times?|squads?|collaborat\w+|colabor\w+|cross.functional|scrum|agile)\b")
        return [r for k, r, text in self.texts if k != "study" and rule.search(text)]

    def all_skills(self):
        found = set(self.known)
        for row in self.profile.items("skills"):
            found |= skills(fold(row["name"]), self.extra) or {row["name"]}
        for kind, row, text in self.texts:
            found |= skills(text, self.extra)
        return found
