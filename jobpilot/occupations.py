"""Small bilingual packs. Labels, precise surface forms, role cues and exercises.

Only a matched surface form can become a claim. The role cues decide how
to present it, and the exercises live outside the document and mail path.
"""

from .matching import fold

# Canonical key, English, Portuguese and other equivalent expressions.
TERMS = """
Pesquisa jurídica|legal research|pesquisa jurídica|pesquisei jurisprudência|pesquisar jurisprudência|researched case law
Jurisprudência|case law|jurisprudência
Contract review|contract review|revisão de contratos|revisei contratos|revisar contratos|reviewed contracts|review contracts|contract reviews|análise de contratos|analisei contratos
Contratos|contracts|contratos
Litigation drafting|drafting pleadings|elaboração de peças processuais|elaborar peças processuais|redigi petições|redação de petições|petições iniciais|drafted pleadings
Contencioso|litigation|contencioso
Deadline management|deadline management|gestão de prazos|controle de prazos|controlei prazos|monitorei prazos|managed deadlines
Mediation|mediation|mediação
Civil law|civil law|direito civil
Lesson planning|lesson planning|planejamento de aulas|planejar aulas|plan lessons
Avaliação formativa|formative assessment|avaliação formativa|formative assessments
Teaching materials|teaching materials|material didático|materiais didáticos|instructional materials
Gestão de sala|classroom management|gestão de sala
Tutoria|tutoring|tutoria
Google Classroom|Google Classroom|Google Classroom
Statistical modeling|statistical modeling|modelagem estatística|statistical modelling|modelos estatísticos|statistical models
Time series|time series|séries temporais
Amostragem|sampling|amostragem
Hypothesis testing|hypothesis testing|testes de hipóteses|teste de hipótese|hypothesis tests|tested hypotheses|testei hipóteses
Simulation|numerical simulation|simulação numérica|numerical simulations|simulações numéricas
Confidence intervals|confidence intervals|intervalos de confiança|confidence interval|intervalo de confiança
Bayesian inference|Bayesian inference|inferência bayesiana
Pesquisa científica|scientific research|pesquisa científica
Revisão bibliográfica|literature review|revisão bibliográfica
MATLAB|MATLAB|MATLAB
Continuous integration|continuous integration|integração contínua
Code review|code review|revisão de código|reviewed code|code reviews|revisei código
API|APIs|APIs
Microservices|microservices|microsserviços|microserviços
Integration testing|integration testing|testes de integração
Conciliação bancária|bank reconciliation|conciliação bancária|conciliei saldos bancários|reconciled bank accounts
Orçamento|budgeting|orçamento|orçamentos|budgets
Contas a pagar|accounts payable|contas a pagar
Fluxo de caixa|cash flow|fluxo de caixa
KPIs|key performance indicators|indicadores de desempenho|KPI|KPIs|performance indicators
Gestão de projetos|project management|gestão de projetos|gerenciamento de projetos|gerenciei projetos|managed projects
Campaign management|campaign management|gestão de campanhas|managed campaigns|manage campaigns|managing campaigns|gerenciei campanhas
Content strategy|content strategy|estratégia de conteúdo|estratégia de conteúdos
Conversion rates|conversion rates|taxas de conversão|conversion rate|taxa de conversão
Redes sociais|social media|redes sociais
Google Analytics|Google Analytics|Google Analytics
HubSpot|HubSpot|HubSpot
Preventive maintenance|preventive maintenance|manutenção preventiva|preventative maintenance
Failure analysis|failure analysis|análise de falhas|analisei falhas|investigar causas de falhas|investigated failures
Technical drawing|technical drawing|desenho técnico|desenhos técnicos|technical drawings
Root cause analysis|root cause analysis|análise de causa raiz|RCA
Data cleaning|data cleaning|limpeza de dados|data cleansing|cleaning data|cleaned data|limpei dados|higienização de dados
Data visualization|data visualization|visualização de dados|data visualisation
Dashboards|dashboards|painéis de indicadores|dashboard|painel de indicadores|painéis interativos
dbt|dbt|dbt
Recrutamento|recruitment|recrutamento|recruiting
Screening|resume screening|triagem de currículos|screened resumes|screened applicants|triagem curricular|analisei currículos
Competency interviews|competency-based interviews|entrevistas por competências|entrevista por competências|competency based interviews
Integração de pessoas|onboarding|integração de pessoas|integração de novos colaboradores|integrei novos colaboradores|employee onboarding
Folha de pagamento|payroll|folha de pagamento
Selection process|selection process|processo seletivo|processos seletivos
Gupy|Gupy|Gupy
Patient triage|patient triage|triagem de pacientes|triagem clínica|triaged patients|triagem dos pacientes|fiz a triagem de pacientes
Electronic records|electronic health records|prontuário eletrônico|prontuários eletrônicos|EHR|electronic medical records
Patient safety|patient safety|segurança do paciente
Vital signs|vital signs|sinais vitais
Patient education|patient education|orientação a pacientes|orientação para pacientes|orientar pacientes|orientei pacientes|educated patients
Bed management|bed management|gestão de leitos
Tasy|Tasy|Tasy
Enfermagem|nursing|enfermagem
Training|staff training|treinamento de equipes|treinamentos corporativos|capacitação de equipes|treinei equipes|treinei funcionários|trained staff|employee training
Workshop facilitation|workshop facilitation|facilitação de oficinas|facilitei oficinas|facilitated workshops|conduzi oficinas
Conflict resolution|conflict resolution|resolução de conflitos|mediei conflitos|resolved conflicts
Suporte técnico|technical support|suporte técnico|IT support|suporte de TI
Atendimento ao cliente|customer service|atendimento ao cliente|served customers|atendimento ao público|atendi o público|atendi hóspedes|assisted guests
Case management|case management|gestão de casos|gerenciamento de casos
Regulatory compliance|regulatory compliance|conformidade regulatória|compliance regulatório
Public speaking|public speaking|oratória|apresentações em público
Report writing|report writing|elaboração de relatórios|preparei relatórios|redigi relatórios|wrote reports|prepared reports
Trabalho em equipe|teamwork|trabalho em equipe
Gestão de pessoas|people management|gestão de pessoas|gestão de equipes
Customer success|customer success|sucesso do cliente
Test planning|test planning|planejamento de testes|test plans|planos de teste|planos de testes
Regression testing|regression testing|testes de regressão|regression tests
Quality assurance|quality assurance|garantia da qualidade|QA
Data governance|data governance|governança de dados
Database design|database design|modelagem de dados|data modeling|data modelling
Power Query|Power Query|Power Query
SPSS|SPSS|SPSS
Literacy|literacy|alfabetização
Differentiated instruction|differentiated instruction|ensino diferenciado
Inclusive education|inclusive education|educação inclusiva
Process improvement|process improvement|melhoria de processos|melhoria contínua|continuous improvement
Lean manufacturing|lean manufacturing|manufatura enxuta
Six Sigma|Six Sigma|Seis Sigma
Risk assessment|risk assessment|avaliação de riscos|risk assessments
Budget tracking|budget tracking|controle orçamentário|acompanhamento de orçamento
Supply chain|supply chain|cadeia de suprimentos
Inventory control|inventory control|controle de estoque
Financial analysis|financial analysis|análise financeira
Social research|social research|pesquisa social
Labor law|labor law|direito do trabalho|direito trabalhista|employment law
Patient care|patient care|assistência ao paciente|cuidados ao paciente
BIM|BIM|BIM
Revit|Revit|Revit
"""
DISPLAY = {}
ALIASES = {}
for row in TERMS.strip().splitlines():
    key, en, pt, *variants = row.split("|")
    DISPLAY[key] = (en, pt)
    ALIASES[key] = tuple(dict.fromkeys((en, pt, *variants)))

# The first three columns are used for classification, never as evidence.
PACKS = [
    (
        "law",
        "advog|juridic|paralegal|legal counsel|attorney",
        "Contract review|Pesquisa jurídica|Litigation drafting|Deadline management|Contencioso",
        "Compare two public contract clauses and annotate risks and deadlines.",
        "Compare duas cláusulas públicas e anote riscos e prazos.",
    ),
    (
        "education",
        "teacher|professor|docente|pedagog",
        "Ensino|Lesson planning|Avaliação formativa|Teaching materials|BNCC",
        "Draft a lesson plan with learning goals and an assessment rubric.",
        "Crie um plano de aula com objetivos e uma rubrica de avaliação.",
    ),
    (
        "research",
        "research|pesquisa|matemat|statistic|estatistic",
        "Hypothesis testing|Statistical modeling|Simulation|Amostragem|Time series",
        "Use open data to compare two estimators and explain uncertainty.",
        "Compare dois estimadores com dados abertos e explique a incerteza.",
    ),
    (
        "software",
        "developer|desenvolv|software|backend|frontend|programador",
        "Software development|Unit testing|Microservices|Continuous integration|Code review",
        "Build a small API with tests and document one failure mode.",
        "Crie uma API com testes e documente um cenário de falha.",
    ),
    (
        "operations",
        "administr|operations|financ|contabil",
        "Orçamento|Conciliação bancária|Contas a pagar|Fluxo de caixa",
        "Reconcile a sample ledger and explain each variance.",
        "Concilie um livro-caixa fictício e explique cada diferença.",
    ),
    (
        "marketing",
        "marketing|content|conteudo|publicidad",
        "Content strategy|Campaign management|SEO|Conversion rates|Redes sociais",
        "Outline a two-channel campaign and define a conversion metric.",
        "Planeje uma campanha em dois canais e defina uma métrica de conversão.",
    ),
    (
        "engineering",
        "engenh|engineer|manutencao",
        "Preventive maintenance|Technical drawing|Failure analysis|AutoCAD|SolidWorks",
        "Use a sample fault log to design a maintenance checklist.",
        "Use um histórico fictício de falhas para propor um plano de manutenção.",
    ),
    (
        "analytics",
        "dados|analytics|data analyst|data scien",
        "Data analysis|Data cleaning|Data visualization|Dashboards|SQL|ETL",
        "Clean a public dataset and publish a dashboard with validation notes.",
        "Trate uma base pública e monte um painel com notas de validação.",
    ),
    (
        "people",
        "recursos humanos|recruit|human resources|talent",
        "Recrutamento|Screening|Competency interviews|Integração de pessoas|Folha de pagamento",
        "Design a structured interview with a scoring rubric.",
        "Monte uma entrevista estruturada com critérios de avaliação.",
    ),
    (
        "health",
        "enferm|nurs|clinica|health",
        "Patient triage|Patient safety|Electronic records|Vital signs|Patient education",
        "Map a fictional patient handoff using synthetic data only.",
        "Mapeie uma passagem de plantão apenas com dados fictícios.",
    ),
    (
        "games",
        "tech art|technical art|jogos|game ",
        "Tech Art|Game development|Shaders|Game design|Blender",
        "Profile a small demo scene and document the performance trade-offs.",
        "Meça o desempenho de uma cena de demonstração e documente as escolhas.",
    ),
]


def classify(title, weights):
    name = fold(title)

    def value(row):
        return 12 * any(h in name for h in row[1].split("|")) + sum(
            weights.get(k, 0) for k in row[2].split("|")
        )

    pack = max(PACKS, key=value)
    return (
        pack
        if value(pack)
        else (
            "general",
            "",
            "",
            "Document a sample task, your approach and a verifiable result.",
            "Documente uma tarefa de exemplo, seu método e um resultado verificável.",
        )
    )
