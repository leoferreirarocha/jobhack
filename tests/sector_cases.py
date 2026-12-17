"""Fictional inputs only. No expected outputs are embedded in the product."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    key: str
    title: str
    job: str
    resume: str
    profile: list
    other: str
    lang: str


# Area, role, degree, requirement, responsibility, preference, two work
# examples, portfolio deliverable, declared tools and unrelated background.
ROWS = [
    (
        "law",
        "Analista jurídico",
        "Bacharelado em Direito",
        "pesquisa jurídica, revisão de contratos e gestão de prazos",
        "Elaborar peças processuais para contencioso cível",
        "PJe e mediação",
        "Fui responsável pela revisão de contratos comerciais com fornecedores de 12 filiais.",
        "Realizei o controle de prazos de 48 processos e pesquisei jurisprudência para recursos.",
        "Redigi petições iniciais para a clínica de contencioso cível da universidade.",
        "PJe",
        "Organizei visitas à biblioteca.",
    ),
    (
        "education",
        "Professor de ciências",
        "Licenciatura em Ciências",
        "planejamento de aulas, avaliação formativa e BNCC",
        "Produzir material didático para ensino de ciências",
        "Google Classroom e tutoria",
        "Fui responsável por planejar aulas de ciências para 4 turmas do ensino fundamental.",
        "Elaborei rubricas de avaliação formativa para acompanhar o progresso de 96 estudantes.",
        "Produzi material didático sobre ecossistemas com atividades alinhadas à BNCC.",
        "Google Classroom",
        "Organizei o calendário de visitas.",
    ),
    (
        "math",
        "Research assistant",
        "BSc Mathematics",
        "statistical modeling, sampling and hypothesis testing",
        "Run numerical simulations and report confidence intervals",
        "MATLAB and Bayesian inference",
        "I was responsible for modeling time series from 18 weather stations.",
        "I performed hypothesis tests on paired samples and reported confidence intervals for 3 estimators.",
        "I ran numerical simulations to compare sampling strategies in Python.",
        "MATLAB",
        "I booked conference rooms.",
    ),
    (
        "software",
        "Software developer",
        "BSc Computer Science",
        "Java, REST APIs and unit tests",
        "Maintain microservices and implement continuous integration",
        "Docker and Kubernetes",
        "I was responsible for maintaining 4 Java microservices for order processing.",
        "I wrote unit tests for 32 failure cases in the REST API.",
        "I implemented continuous integration for a Java library using GitHub Actions.",
        "Docker",
        "I compiled attendance lists.",
    ),
    (
        "management",
        "Analista administrativo",
        "Bacharelado em Administração",
        "conciliação bancária, fluxo de caixa e orçamento",
        "Acompanhar indicadores de desempenho e contas a pagar",
        "Excel e SAP",
        "Fui responsável pela conciliação bancária de 6 contas da matriz.",
        "Realizei o acompanhamento do orçamento mensal e do fluxo de caixa de 3 unidades.",
        "Criei um painel de indicadores de desempenho para a equipe de contas a pagar.",
        "Excel",
        "Organizei o arquivo de fotografias.",
    ),
    (
        "marketing",
        "Content strategist",
        "BA Communications",
        "content strategy, SEO and campaign management",
        "Track conversion rates for social media campaigns",
        "Google Analytics and HubSpot",
        "I was responsible for planning content for 3 social media channels.",
        "I managed campaigns across 2 regions and tracked conversion rates by channel.",
        "I developed a content strategy and audited 24 landing pages for SEO.",
        "Google Analytics",
        "I maintained a supplier directory.",
    ),
    (
        "engineering",
        "Engenheiro de manutenção",
        "Engenharia Mecânica",
        "manutenção preventiva, análise de falhas e desenho técnico",
        "Investigar causas de falhas em equipamentos industriais",
        "AutoCAD e SolidWorks",
        "Fui responsável pela manutenção preventiva de 16 bombas industriais.",
        "Realizei a análise de falhas em 5 equipamentos e documentei as causas das paradas.",
        "Elaborei desenhos técnicos de peças de reposição para uma bancada de testes.",
        "AutoCAD",
        "Organizei eventos do departamento.",
    ),
    (
        "data",
        "Data analyst",
        "BSc Economics",
        "SQL, data visualization and data cleaning",
        "Build dashboards and monitor key performance indicators",
        "Power BI and dbt",
        "I was responsible for cleaning data from 12 branches with SQL.",
        "I built dashboards to track key performance indicators across 6 regions.",
        "I designed a data visualization for a public dataset and documented the transformations.",
        "Power BI",
        "I scheduled team meetings.",
    ),
    (
        "hr",
        "Analista de recursos humanos",
        "Psicologia",
        "recrutamento, triagem de currículos e entrevistas por competências",
        "Organizar integração de pessoas e acompanhar o processo seletivo",
        "Gupy e folha de pagamento",
        "Fui responsável pela triagem de currículos para 24 vagas de atendimento.",
        "Conduzi entrevistas por competências em 3 ciclos de recrutamento.",
        "Organizei a integração de novos colaboradores e documentei o processo seletivo.",
        "Gupy",
        "Reservei salas de reunião.",
    ),
    (
        "health",
        "Enfermeira assistencial",
        "Bacharelado em Enfermagem",
        "triagem de pacientes, prontuário eletrônico e segurança do paciente",
        "Acompanhar sinais vitais e orientar pacientes",
        "Tasy e gestão de leitos",
        "Fui responsável pela triagem de pacientes em 2 unidades de atendimento.",
        "Registrei sinais vitais no prontuário eletrônico em 3 setores da clínica.",
        "Elaborei material de orientação para pacientes sobre segurança do paciente.",
        "Tasy",
        "Organizei reuniões administrativas.",
    ),
]


def cases():
    for i, (
        area,
        role,
        degree,
        required,
        tasks,
        nice,
        first,
        second,
        project,
        tool,
        misc,
    ) in enumerate(ROWS, 1):
        en = i in (3, 4, 6, 8)
        job = "\n".join(
            [
                "Requirements" if en else "Requisitos",
                required,
                "Responsibilities" if en else "Responsabilidades",
                tasks,
                "Preferred" if en else "Diferenciais",
                nice,
            ]
        )
        head = f"Alex Demo {i}\nprofile{i}@example.org"
        summary = (
            "Summary\nOrganized professional interested in new challenges."
            if en
            else "Resumo\nProfissional com facilidade de aprendizado e boa comunicação."
        )
        work = (
            ("Experience\n" if en else "Experiência profissional\n")
            + role
            + " | Example A | 2023 - 2025"
        )
        prev = (
            ("Assistant" if en else "Assistente")
            + " | Example B | 2021 - 2022\n- "
            + (
                "Prepared weekly reports and organized client files."
                if en
                else "Preparei relatórios semanais e organizei arquivos de clientes."
            )
        )
        study = (
            ("Education" if en else "Formação acadêmica")
            + "\n"
            + degree
            + " | Campus Demo | 2021"
        )
        portfolio = (
            ("Projects\nApplied research" if en else "Projetos\nEstudo aplicado")
            + " | 2024\n- "
            + project
        )
        skills = "Skills" if en else "Habilidades"
        lang = "Languages\nEnglish C2" if en else "Idiomas\nInglês B2"
        for split in (True, False):
            examples = "- " + misc + "\n- " + first
            if split:
                original = [
                    head,
                    study,
                    summary,
                    work,
                    examples,
                    prev,
                    skills,
                    "\nExcel, Word".strip() if tool != "Excel" else "Word",
                    lang,
                ]
                other = "\n".join([head, work, "- " + second, portfolio, study])
            else:
                original = [
                    head,
                    summary,
                    work,
                    examples,
                    "- " + second,
                    prev,
                    portfolio,
                    skills,
                    tool,
                    study,
                    lang,
                ]
                other = ""
            yield Case(
                f"{i:02}-{area}-" + ("split" if split else "aligned"),
                role,
                job,
                "\n".join(original),
                [tool] if split else [],
                other,
                "en" if en else "pt",
            )


def run(case):
    from tempfile import TemporaryDirectory
    from jobpilot.service import Service
    from jobpilot.sources import listing
    from jobpilot.matching import analyze

    with TemporaryDirectory() as tmp:
        s = Service(tmp)
        job = analyze(
            listing(
                "lever:sample",
                "Demo",
                case.title,
                "Brazil",
                case.job,
                "https://example.org/job",
                "Remoto",
            )
        )
        with s.connection() as db:
            s.save_jobs(db, [job])
        s.action("language", dict(lang=case.lang))
        s.action("resume", dict(text=case.resume))
        s.action("expertise", dict(skills=case.profile))
        if case.other:
            s.action("saveVersion", dict(id=job["id"], text=case.other))
        draft = s.action("draft", dict(id=job["id"], sourceNum=0))
        num = draft["version"]
        saved = s.action("version", dict(num=num))
        assert saved["body"] == draft["text"]
        assert (
            s.action("evaluate", draft["analysis"] | dict(text=saved["body"]))
            == draft["analysis"]["after"]
        )
        return draft, s.action("archivePdf", dict(num=num))
