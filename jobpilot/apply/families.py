"""Professional families, work topics and employer sectors. Vocabulary only: every
claim about the candidate comes from the profile, never from these tables."""

import re
from functools import lru_cache

from ..matching import fold

# id: English, Portuguese, title pattern, body pattern, related skills, topics
FAMILIES = {
    "gameplay": ("Gameplay programming", "Programação de gameplay", r"gameplay (?:programmer|engineer|developer)|programador\w* de gameplay", r"gameplay", "C#,C++,Unity,Unreal Engine,Gameplay,Game mechanics,Game development", "gameplay prototyping performance"),
    "game_design": ("Game design", "Game design", r"(?:game|systems?|combat|economy|narrative|mission|quest) design\w*|designer de jogos|game economy", r"game design|gdd|game balanc\w+|monetization", "Game design,Game balance,Game economy,GDD,Prototyping,Playtesting,Systems design,LiveOps,Game mechanics", "mechanics progression balance prototyping playtests liveops documentation"),
    "level_design": ("Level design", "Level design", r"level (?:design\w*|artist)|design\w* de (?:fases|niveis)|world design\w*", r"level design|greybox\w*|blockout", "Level design,Unity,Unreal Engine,Playtesting,Prototyping,Blender", "levels prototyping playtests mechanics"),
    "technical_art": ("Technical art", "Technical art", r"tech(?:nical)? art\w*|artista tecnic\w+|shader\w*|vfx artist|pipeline artist", r"shaders?|hlsl|art pipeline|rigging|houdini", "Shaders,Blender,Maya,Unity,Unreal Engine,Python,Tool development,Animação", "artpipeline tools performance animation"),
    "game_dev": ("Game development", "Desenvolvimento de jogos", r"(?:game|unity|unreal|godot|games) (?:\w+ )?(?:developer|programmer|engineer|dev)\w*|(?:desenvolvedor\w*|programador\w*) (?:de )?(?:jogos|games|unity|unreal)|mobile games?", r"unity|unreal|game engine|jogos", "Unity,C#,Unreal Engine,C++,Game development,Gameplay,Mobile games,Multiplayer,Prototyping", "gameplay mobile performance progression prototyping teamwork"),
    "frontend": ("Front-end development", "Desenvolvimento front-end", r"front.?end|web (?:developer|designer)|ui (?:developer|engineer)|desenvolvedor\w* (?:react|angular|vue|web)|(?:react|angular|vue)(?:\.?js)? (?:developer|engineer)", r"react|angular|vue|css|html|front.?end", "JavaScript,TypeScript,React,HTML,CSS,Angular,Vue,Next.js,UI,UX,API", "interfaces accessibility usability apis code performance"),
    "backend": ("Back-end development", "Desenvolvimento back-end", r"back.?end|server.?side|(?:java|python|php|\.net|node(?:\.?js)?|golang|ruby) (?:developer|engineer)|desenvolvedor\w* (?:java|python|php|\.net|node)", r"back.?end|microservices?|rest apis?|databases?|banco de dados", "Python,Java,C#,.NET,Node.js,PHP,Golang,SQL,API,REST,Docker,PostgreSQL,Microservices", "apis data reliability code testing performance"),
    "fullstack": ("Full-stack development", "Desenvolvimento full stack", r"full.?stack", r"full.?stack", "JavaScript,TypeScript,React,Node.js,Python,SQL,API,HTML,CSS,Docker", "interfaces apis data code testing"),
    "mobile": ("Mobile development", "Desenvolvimento mobile", r"(?:mobile|android|ios|flutter|react native) (?:developer|engineer|app)\w*|desenvolvedor\w* (?:mobile|android|ios|flutter)", r"android|ios|flutter|react native|kotlin|swift", "Android,iOS,Kotlin,Swift,Flutter,React Native,Mobile games,API", "mobile interfaces performance apis"),
    "ux_writing": ("UX writing", "UX writing", r"ux writ\w+|content design\w*|copywriter|redator\w*", r"ux writing|microcopy|copywriting", "UX,Copywriting,SEO,Content strategy", "content usability research documentation"),
    "ux_ui": ("UX and UI design", "UX/UI design", r"\b(?:ux|ui|product) ?(?:/|&|and|e)? ?(?:ux|ui)? ?design\w*|designer (?:de )?(?:produto|interfaces?|ux|ui)", r"figma|wireframes?|user research|usabilidade", "UX,UI,Figma,Prototyping,Pesquisa de usuário,Acessibilidade", "interfaces usability research prototyping accessibility"),
    "product": ("Product management", "Gestão de produto", r"product (?:\w+ )?(?:manager|owner|lead|specialist|analyst|operations|ops)|(?:gerente|especialista|analista|lider|coordenador\w*|head) (?:\w+ )?de produtos?|produtor\w*|\bproducer\b|\bpm\b", r"roadmap|backlog|stakeholders?", "Product management,Scrum,Analytics,A/B testing,KPIs", "planning metrics teamwork research"),
    "data": ("Data", "Dados", r"\bdata (?:analyst|scientist|engineer|architect)|(?:analista|cientista|engenheir\w+) de dados|\bbi\b|machine learning|business intelligence", r"dashboards?|etl|data pipeline|analytics", "SQL,Python,Power BI,Excel,Data analysis,Analytics,Estatística,Tableau", "data dashboards metrics documentation"),
    "infrastructure": ("Infrastructure", "Infraestrutura", r"devops|\bsre\b|site reliability|infra\w*|cloud engineer|sysadmin|platform engineer|redes", r"kubernetes|terraform|aws|azure|ci/cd|observability", "Docker,Kubernetes,AWS,Azure,GCP,Terraform,Linux,CI/CD,DevOps", "reliability automation security documentation"),
    "qa": ("Quality assurance", "Qualidade de software", r"\bqa\b|quality (?:assurance|analyst|engineer)|test(?:er| engineer|e de software)|analista de (?:testes|qualidade)|sdet", r"test cases?|casos de teste|bug reports?|automation testing", "Testes manuais,Automação de testes,Selenium,Cypress,Playwright,Postman,SQL,Unit testing", "testing documentation automation reliability"),
    "support": ("Technical support", "Suporte técnico", r"(?:technical|it|customer|help.?desk) support|suporte|help.?desk|service desk|support (?:analyst|engineer|specialist)", r"tickets?|chamados|troubleshoot\w*", "Suporte técnico,Help Desk,Windows,Redes,Atendimento ao cliente,Linux", "support documentation communication reliability"),
    "marketing": ("Marketing", "Marketing", r"marketing|\bseo\b|social media|growth|community manager|midias?", r"campaigns?|campanhas|social media|seo", "SEO,Google Ads,Analytics,Social media,Copywriting,CRM", "campaigns content metrics communication"),
    "communication": ("Communication", "Comunicação", r"jornalis\w+|journalist|comunica\w+|communications?|relacoes publicas|public relations|editor\w*", r"press|imprensa|editorial", "Copywriting,Redação,Social media,Edição de vídeo", "content communication research"),
    "education": ("Education", "Educação", r"teacher|professor\w*|tutor\w*|instructor|instrutor\w*|pedagog\w+|educador\w*|educator", r"students|alunos|classroom|ensino", "Ensino,Pedagogia,Lesson planning,Didática,Tutoria,BNCC,Avaliação formativa", "teaching planning communication"),
    "administration": ("Administration", "Administração", r"administrat\w+|office (?:manager|assistant)|assistente|auxiliar|secretar\w+|recepcionista|financeiro|recursos humanos|\brh\b|human resources|accountant|contab\w+", r"planilhas|excel|rotinas administrativas|invoices", "Excel,Atendimento ao cliente,Rotinas administrativas,Microsoft Office", "organization documentation support communication"),
    "sales": ("Sales", "Vendas", r"sales|vendas|vendedor\w*|account (?:executive|manager)|comercial|customer success", r"prospec\w+|crm|leads|quota", "Vendas,CRM,Negociação,Atendimento ao cliente", "customers communication metrics"),
    "software": ("Software development", "Desenvolvimento de software", r"software|developer|desenvolvedor\w*|programmer|programador\w*|engineer|engenheir\w+ de (?:software|computacao)", r"software|programming|codigo", "Python,Java,C#,C++,JavaScript,SQL,Git,API,Software development", "code testing apis teamwork"),
}

# Bilingual noun phrases. They read well after "with" and "in".
TOPICS = {
    "gameplay": ("gameplay systems", "sistemas de gameplay", r"gameplay|game systems|sistemas de jogo"),
    "mechanics": ("game mechanics", "mecânicas de jogo", r"mechanics|mecanicas"),
    "progression": ("progression systems", "sistemas de progressão", r"progression|progressao|meta.?game|economy|economia"),
    "balance": ("game balance", "balanceamento de jogo", r"balanc\w+"),
    "prototyping": ("fast prototyping", "prototipagem rápida", r"prototyp\w+|prototip\w+"),
    "playtests": ("playtests", "playtests", r"playtest\w*|teste\w* com jogadores"),
    "liveops": ("live operations", "operação de jogos ao vivo", r"live.?ops|live service|live game"),
    "levels": ("level building", "construção de fases", r"level design|greybox|blockout|fases|niveis"),
    "artpipeline": ("art pipelines", "pipelines de arte", r"shaders?|art pipeline|pipeline de arte|rendering|hlsl"),
    "animation": ("animation workflows", "fluxos de animação", r"animation|animacao|rigging"),
    "tools": ("internal tools", "ferramentas internas", r"\btools?\b|ferramentas internas|tooling"),
    "performance": ("performance optimization", "otimização de performance", r"performance|optimi[sz]\w+|otimiz\w+|profiling|frame ?rate"),
    "mobile": ("mobile development", "desenvolvimento mobile", r"mobile|android|ios|google play|app store"),
    "multiplayer": ("multiplayer features", "recursos multiplayer", r"multiplayer|netcode|networking"),
    "interfaces": ("user interfaces", "interfaces de usuário", r"interfaces?|front.?end|components?|componentes|\bui\b"),
    "accessibility": ("accessibility", "acessibilidade", r"accessib\w+|acessibilidade|wcag|a11y"),
    "usability": ("usability", "usabilidade", r"usab\w+|user experience|experiencia do usuario|\bux\b"),
    "research": ("user research", "pesquisa com usuários", r"user research|pesquisa (?:com|de) usuarios?|interviews? with users"),
    "apis": ("API integration", "integração com APIs", r"\bapis?\b|integrat\w+|integrac\w+|microservices?|webhooks?"),
    "data": ("data modeling", "modelagem de dados", r"\bsql\b|databases?|banco de dados|etl|data pipeline\w*|modelagem de dados"),
    "dashboards": ("dashboards", "dashboards", r"dashboards?|reports?|relatorios?|power bi|tableau"),
    "metrics": ("metrics-driven decisions", "decisões orientadas por métricas", r"metrics|metricas|kpis?|analytics|a/b test\w*|indicadores"),
    "reliability": ("system reliability", "confiabilidade de sistemas", r"reliab\w+|availability|scalab\w+|confiab\w+|escalab\w+|observability|monitoring|monitoramento"),
    "security": ("security practices", "práticas de segurança", r"secur\w+|seguranca|compliance"),
    "automation": ("process automation", "automação de processos", r"automat\w+|automac\w+|ci/cd"),
    "testing": ("software testing", "testes de software", r"\btest(?:s|ing|es)?\b|\bqa\b|test cases|casos de teste"),
    "code": ("maintainable code", "código fácil de manter", r"clean code|code quality|maintainab\w+|boas praticas|best practices|code review|refactor\w*"),
    "documentation": ("clear documentation", "documentação clara", r"document\w+|gdd|specs?|especificac\w+"),
    "teamwork": ("work with multidisciplinary teams", "trabalho com equipes multidisciplinares", r"cross.functional|multidisciplin\w+|collaborat\w+|colabor\w+|squads?|teams?|equipes?|times?"),
    "planning": ("backlog planning", "planejamento de backlog", r"roadmap|backlog|priorit\w+|prioriz\w+|planning|planejamento|scrum|agile|agil"),
    "support": ("user support", "atendimento a usuários", r"support|suporte|tickets?|chamados|troubleshoot\w*|help.?desk"),
    "customers": ("customer relationships", "relacionamento com clientes", r"customers?|clients?|clientes?"),
    "communication": ("clear communication", "comunicação clara", r"communicat\w+|comunicac\w+"),
    "content": ("content creation", "criação de conteúdo", r"content|conteudo|copywrit\w+|redacao"),
    "campaigns": ("marketing campaigns", "campanhas de marketing", r"campaigns?|campanhas"),
    "teaching": ("teaching activities", "atividades de ensino", r"teach\w*|students|alunos|ensino|aulas|lessons?"),
    "organization": ("day-to-day organization", "organização de rotinas", r"organi[sz]\w+|rotinas?|agenda|schedul\w+|planilhas"),
}

SECTORS = {
    "mobile_games": ("mobile games", "jogos mobile", r"mobile games?|jogos (?:mobile|para celular)|casual games|hyper.?casual|free.to.play"),
    "games": ("games", "jogos", r"video ?games?|game studio|estudio de jogos|\bgames?\b|\bjogos\b|players|jogadores"),
    "fintech": ("financial technology", "tecnologia financeira", r"fintech|payments?|pagamentos|banking|\bbanco\b|credit|credito|financial services|servicos financeiros|crypto|investiment\w+|investments?"),
    "health": ("health", "saúde", r"health\w*|saude|medical|hospital\w*|patients?|pacientes?|clinic\w*"),
    "education": ("education", "educação", r"edtech|e.?learning|education\w*|educac\w+|schools?|escolas?|students|alunos"),
    "ecommerce": ("e-commerce and retail", "e-commerce e varejo", r"e.?commerce|retail|varejo|marketplace|loja\w*"),
    "logistics": ("logistics", "logística", r"logistic\w*|delivery|supply chain|entregas?|transport\w*"),
    "saas": ("software products", "produtos de software", r"saas|b2b software|software as a service|cloud platform|plataforma (?:digital|em nuvem)"),
    "media": ("media and entertainment", "mídia e entretenimento", r"streaming|media company|entertainment|entretenimento|midia|publisher"),
    "security": ("digital security", "segurança digital", r"cyber.?security|ciberseguranca|infosec"),
    "industry": ("industry", "indústria", r"manufactur\w+|industria\w*|factory|fabrica"),
    "agency": ("client projects", "projetos para clientes", r"agency|agencia|consult(?:ing|oria|ancy)|outsourc\w+"),
    "public": ("social impact", "impacto social", r"non.?profit|\bong\b|\bngo\b|setor publico|public sector|social impact"),
}
COMPILED = {k: (re.compile(r"(?<!\w)(?:" + v[2] + r")(?!\w)"), re.compile(r"(?<!\w)(?:" + v[3] + r")(?!\w)")) for k, v in FAMILIES.items()}
TOPIC_RULES = {k: re.compile(r"(?<!\w)(?:" + v[2] + r")(?!\w)") for k, v in TOPICS.items()}
SECTOR_RULES = {k: re.compile(r"(?<!\w)(?:" + v[2] + r")(?!\w)") for k, v in SECTORS.items()}


@lru_cache(4096)
def classify(title, text=""):
    """(primary, secondary...) A posting may belong to more than one family."""
    title, body = fold(title), fold(text[:12000])
    scores = {}
    for order, (key, (head, rest)) in enumerate(COMPILED.items()):
        score = 0
        if head.search(title):
            # Specific families are listed before the general ones.
            score += 12 - order * 0.1
        score += min(4, 0.5 * len(rest.findall(body)))
        if key == "software":
            score *= 0.55
        if score >= 1.5:
            scores[key] = score
    ranked = sorted(scores, key=lambda k: -scores[k])
    if not ranked:
        return ()
    best = scores[ranked[0]]
    return tuple(k for k in ranked if scores[k] >= max(2.5, best * 0.3) or k == ranked[0])[:3]


def label(key, lang):
    return FAMILIES[key][1 if lang == "pt" else 0] if key in FAMILIES else ""


def related(keys):
    out = []
    for key in keys:
        out += FAMILIES[key][4].split(",")
    return list(dict.fromkeys(out))


def topics(text, families=()):
    """Topics present in the posting, ordered by family relevance and frequency."""
    body = fold(text[:12000])
    preferred = [t for k in families for t in FAMILIES[k][5].split()]
    counts = {k: len(rule.findall(body)) for k, rule in TOPIC_RULES.items()}
    found = [k for k, n in counts.items() if n]
    return sorted(
        found,
        key=lambda k: (-(3 if k in preferred else 0) - min(3, counts[k]), preferred.index(k) if k in preferred else 99),
    )


def sector(company, text):
    body = fold(company + " \n " + text[:12000])
    counts = {k: len(rule.findall(body)) for k, rule in SECTOR_RULES.items()}
    best = max(counts, key=lambda k: counts[k])
    if counts["mobile_games"]:
        return "mobile_games"
    # A single stray mention is not enough to describe the employer.
    return best if counts[best] >= 2 else ""
