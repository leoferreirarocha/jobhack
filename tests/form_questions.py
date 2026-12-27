"""Questions as real application forms word them (Greenhouse, Lever, Ashby, Workable and
Gupy, in Portuguese and English), for a fictitious candidate with a complete profile.

Each row: (label, type, options, required, expected). "expected" is a regular expression
for the answer, SKIP for a field that should stay blank, or ASK when only the person can
answer. Consecutive rows separated by None belong to the same form."""

SKIP, ASK = "<skip>", "<ask>"
YN, SN = ("Yes", "No"), ("Sim", "Não")
EEO_DISABILITY = (
    "Yes, I have a disability, or have had one in the past",
    "No, I do not have a disability and have not had one in the past",
    "I do not want to answer",
)
VETERAN = (
    "I am not a protected veteran",
    "I identify as one or more of the classifications of a protected veteran",
    "I don't wish to answer",
)
PCD = ("Física", "Auditiva", "Visual", "Intelectual", "Psicossocial", "Transtorno do Espectro Autista (TEA)", "Múltipla", "Reabilitado do INSS", "Não se aplica")

FACTS = dict(
    fullName="Ana Souza Lima", email="ana@example.org", phone="+55 (11) 98888-7777", country="Brazil", state="São Paulo", city="São Paulo",
    address="Rua Exemplo, 100", postalCode="01000-000", linkedin="https://www.linkedin.com/in/ana-example", portfolio="https://ana.example.org",
    nationality="Brasileira", birthDate="1995-04-20", cpf="000.000.000-00", educationLevel="bachelor",
    remote="yes", hybrid="yes", onsite="no", relocateCity="no", relocateCountry="no", travel="yes", shifts="no", flexibleHours="yes", fullTime="yes",
    partTime="no", temporary="no", contractor="yes", clt="yes", internship="no", overtime="yes", talentPool="yes", marketing="no", workModel="remote",
    salary=dict(min=8000, ideal=10000, max=12000, currency="BRL", period="month", negotiable=True),
    startMode="notice", noticeDays="30", weeklyHours="40", timezone="GMT-3",
    goalShort="Quero crescer como especialista de produto e liderar iniciativas de ponta a ponta.",
    motivation="Gosto de resolver problemas reais de usuários com times colaborativos.",
    strengths="Organização, comunicação clara e análise de dados.",
    about="Sou especialista de produto com experiência em jogos e web.",
    achievement="Lancei um recurso que aumentou a retenção em 12%.",
    challenge="Reorganizei um backlog com dezenas de demandas conflitantes.",
    weakness="Estou aprendendo a delegar mais cedo.", leaving="Busco um produto com mais impacto.",
    workAuthorization="Brazil", sponsorship="*", adult="yes", criminalRecord="no", backgroundCheck="yes", nonCompete="no", workedHere="no", relatives="no",
    disability="yes", disabilityType="visual", disabilityDescription="Baixa visão", accommodationNeeded="no", disabilityReport="yes",
    ownVehicle="no", publicOfficial="no", conflictInterest="no", neurodivergent="no",
    veteran="no", gender="Mulher cisgênero", pronouns="Ela/dela", race="Parda", orientation="Heterossexual",
    driverLicense="yes", licenseClass="B", consentPrivacy="yes", consentTruth="yes", consentTerms="yes",
)

RESUME = """Ana Souza Lima
ana@example.org | (11) 98888-7777 | São Paulo, SP, Brasil | linkedin.com/in/ana-example
Experience
Product Specialist | Sample Studio | 06/2023 - Present
- Led product discovery interviews and prioritized the roadmap with engineering and design.
- Defined metrics in SQL and built dashboards in Power BI for a mobile game.
Business Analyst | Example Agency | 01/2021 - 05/2023
- Wrote requirements and user stories in Jira for web applications.
- Integrated REST APIs with the development team using Scrum.
Education
Bachelor in Computer Science | Example University | 2017 - 2021
Languages
English fluent, Portuguese native
Skills
SQL, Power BI, Jira, Scrum, Figma, Python, Excel
"""

# As the real form of a Greenhouse employer asks it, for a job in another country.
ABROAD = [
    ("Privacy Notice*", "combobox", ("I confirm that I am aware of the Privacy Notice.",), True, r"aware"),
    ("Level of English *", "combobox", ("None", "Basic (can read and write documents with assistance)", "Intermediate (can read and write well, speaks shyly)", "Advanced (can read and write well and speaks naturally)"), True, r"Advanced"),
    ("Demographic Information*", "combobox", ("I Agree", "I Disagree"), True, r"^I Agree"),
    ("Work Location Availability*", "combobox", ("I'm based in Singapore", "I'm based elsewhere but I'm willing to move to Singapore", "I'm not available to work in Singapore"), True, r"not available"),
    ("If you are a person with a disability and you answered yes in the previous question, please indicate what disability you have: *", "combobox", ("Physical", "Intellectual", "Psychosocial", "Visual", "Rehabilitated/ Readapted", "Other", "I prefer not to disclose", "Not applicable"), True, r"Visual"),
    ("Are you eligible to work in the country of the job position you are applying to?*", "combobox", YN, True, r"No"),
    ("What is your current work authorization or visa status for the country where this role is based? (Singapore)*", "combobox", ("I have permanent work authorization (citizenship, permanent residency, or equivalent)", "I have a temporary or sponsored work visa and may require support now or in the future", "I do not currently have work authorization for this country"), True, r"do not currently"),
]

# As the real form of a Lever employer in Brazil asks it, in two languages at once.
BOTH = [
    ("Confirm the name of the company where you work/ Confirme o nome da empresa em que você trabalha atualmente✱", "text", (), True, r"^Sample Studio$"),
    ("What is your salary expectation (R$)? Only the numeric value (no currency, text, or benefits)/ Qual é a sua pretensão salarial (R$)?", "text", (), True, r"^10000$"),
    ("How comfortable do you feel working in an English-speaking environment?✱", "text", (), True, r"(?i)fluent|advanced"),
    ("Do you have availability for on-site work at the Campinas office (Brazil) every day? Just for informational purposes, in case your application is considered for other open positions.✱", "select", ("Select...", "Yes, I live in Campinas or near the region and can go to the office every day.", "Yes, I do not currently live in Campinas, but I am interested in a possible move.", "No, I am not available."), True, r"^No"),
    ("Do you require any type of accessibility for the selection process and/or in your daily life??✱", "select", ("Select...", "Image descriptions and video audio descriptions", "Sign Language Interpreter or Captioning", "Elevator/Ramp", "I do not require any accessibility"), True, r"do not require"),
    ("Are you a person with disabilities?", "select", ("Select...", "Yes", "No"), False, r"Yes"),
    ("If so, tell us what type of disability you have", "select", ("Select...", "Visual", "Physical", "Hearing", "Mental/Intellectual", "Neurodiversity"), False, r"Visual"),
]

QUESTIONS = [
    # Greenhouse, Brazilian employer in English
    ("First Name *", "text", (), True, r"Ana"),
    ("Last Name *", "text", (), True, r"Souza Lima"),
    ("Preferred First Name", "text", (), False, r"Ana"),
    ("Email *", "text", (), True, r"ana@example\.org"),
    ("Country *", "combobox", ("Afghanistan +93", "Brazil +55", "United States +1"), True, r"Brazil"),
    ("Phone *", "tel", (), True, r"98888"),
    ("Location (City) *", "text", (), True, r"São Paulo"),
    ("LinkedIn Profile", "text", (), False, r"linkedin"),
    ("Website", "text", (), False, r"example\.org"),
    ("How did you hear about this job? *", "text", (), True, r"(?i)careers"),
    ("How did you hear about us?", "select", ("LinkedIn", "Referral", "Indeed", "Other"), True, r"Other"),
    ("What are your salary expectations (monthly, in BRL)? *", "text", (), True, r"10|8"),
    ("Do you have a disability? *", "select", YN, True, r"Yes"),
    ("If yes, please specify which one", "text", (), True, r"(?i)vis"),
    ("Do you need any special accommodation during the selection process?", "select", YN, True, r"No"),
    ("If so, what accommodation do you need?", "text", (), False, SKIP),
    None,
    ("Are you currently based in Brazil? *", "select", YN, True, r"Yes"),
    ("Are you legally authorized to work in the country where this job is located?", "select", YN, True, r"Yes"),
    ("Will you now or in the future require sponsorship for employment visa status?", "select", YN, True, r"No"),
    ("Have you ever worked for Acme before? *", "select", YN, True, r"No"),
    ("Do you have relatives working at Acme?", "select", YN, True, r"No"),
    ("What is your level of English? *", "select", ("A1/A2 - Basic", "B1/B2 - Intermediate", "C1/C2 - Advanced/Fluent", "Native"), True, r"C1"),
    ("Are you comfortable conducting interviews in English?", "select", YN, True, r"Yes"),
    ("How many years of experience do you have in Product Management? *", "text", (), True, r"[3-9]"),
    ("Do you have experience with product discovery?", "select", YN, True, r"Yes"),
    ("Describe your experience with product discovery and metrics.", "textarea", (), True, r".{40}"),
    ("Do you have experience working with cross-functional teams?", "select", YN, True, r"Yes"),
    ("Have you worked with agile methodologies?", "select", YN, True, r"Yes"),
    ("Which of the following tools have you used?", "checkboxes", ("Jira", "Figma", "Amplitude", "SQL", "None of the above"), True, r"Jira, Figma, SQL"),
    ("Do you have previous experience in fintech or payments?", "select", YN, True, r"No|Yes"),
    ("Are you available to work in a hybrid model, 2 days a week in our office?", "select", YN, True, r"Yes"),
    ("What is your current employment status?", "select", ("Employed", "Unemployed", "Freelancer"), True, r"Employed"),
    ("What is your notice period? *", "text", (), True, r"30"),
    ("I agree with the privacy policy and the processing of my data *", "checkbox", (), True, r"Yes"),
    ("Do you agree that we keep your data for future opportunities?", "select", YN, True, r"Yes"),
    None,
    # Diversity, in both languages
    ("Voluntary Self-Identification of Disability", "select", EEO_DISABILITY, False, r"Yes, I have"),
    ("Veteran Status", "select", VETERAN, False, r"I am not"),
    ("Gender", "select", ("Male", "Female", "Decline To Self Identify"), False, r"Female"),
    ("Are you Hispanic/Latino?", "select", ("Yes", "No", "Decline To Self Identify"), False, SKIP + r"|Decline.*"),
    ("Race", "select", ("White", "Black or African American", "Two or More Races", "Asian", "Decline To Self Identify"), False, SKIP + r"|Decline.*"),
    ("Com qual gênero você se identifica?", "radio", ("Mulher cisgênero", "Homem cisgênero", "Mulher trans", "Não binário", "Prefiro não responder"), True, r"Mulher cis"),
    ("Gênero", "radio", ("Feminino", "Masculino", "Outro"), True, r"Feminino"),
    ("Qual sua cor ou raça? (IBGE)", "radio", ("Branca", "Preta", "Parda", "Amarela", "Indígena", "Prefiro não informar"), True, r"Parda"),
    ("Qual sua orientação sexual?", "radio", ("Heterossexual", "Homossexual", "Bissexual", "Prefiro não responder"), False, r"Hetero"),
    ("Quais são os seus pronomes?", "select", ("Ela/dela", "Ele/dele", "Elu/delu"), False, r"Ela"),
    ("Pronouns", "select", ("She/her", "He/him", "They/them"), False, r"She"),
    ("Você se considera parte da comunidade LGBTQIAPN+?", "radio", ("Sim", "Não", "Prefiro não responder"), True, r"Não"),
    None,
    # Gupy and Brazilian forms
    ("Você é uma pessoa com deficiência (PCD)?", "radio", SN, True, r"Sim"),
    ("Se sim, qual o tipo de deficiência?", "radio", PCD, True, r"Visual"),
    ("Qual é a sua deficiência? Descreva.", "textarea", (), True, r"Baixa visão"),
    ("Você possui laudo médico?", "radio", SN, True, r"Sim"),
    ("Você precisa de alguma acomodação especial ou recurso de acessibilidade?", "radio", SN, True, r"Não"),
    ("Caso precise de adaptações, descreva quais:", "textarea", (), True, r"(?i)n[ãa]o"),
    ("Qual a sua pretensão salarial (CLT)?", "text", (), True, r"R\$|10"),
    ("Pretensão salarial (somente números)", "number", (), True, r"^10000$"),
    ("Você aceita a faixa salarial de R$ 9.000 a R$ 11.000?", "radio", SN, True, r"Sim"),
    ("Você tem disponibilidade para trabalhar de forma presencial em São Paulo?", "radio", SN, True, r"Não"),
    ("Qual sua disponibilidade para início?", "text", (), True, r"30 dias"),
    ("Em quanto tempo você poderia começar?", "radio", ("Imediato", "15 dias", "30 dias", "Mais de 30 dias"), True, r"30 dias"),
    ("Você tem alguma relação de parentesco com colaboradores da empresa?", "radio", SN, True, r"Não"),
    ("Se sim, informe o nome e o grau de parentesco", "text", (), True, r"(?i)n[ãa]o"),
    ("Você já trabalhou na Acme?", "radio", SN, True, r"Não"),
    ("Você já participou de algum processo seletivo conosco?", "radio", SN, True, r"Não"),
    ("Qual o seu nível de inglês?", "radio", ("Não possuo", "Básico", "Intermediário", "Avançado", "Fluente"), True, r"Fluente"),
    ("Qual sua escolaridade?", "radio", ("Ensino médio completo", "Superior incompleto", "Superior completo", "Pós-graduação"), True, r"Superior completo"),
    ("Você possui ensino superior completo?", "radio", SN, True, r"Sim"),
    ("Em qual curso você é formado?", "text", (), True, r"Computer Science"),
    ("Em qual cidade e estado você reside?", "text", (), True, r"São Paulo"),
    ("Há quanto tempo você trabalha com produtos digitais?", "radio", ("Menos de 1 ano", "1 a 3 anos", "3 a 5 anos", "Mais de 5 anos"), True, r"3 a 5|1 a 3|Mais"),
    ("Você tem experiência com metodologias ágeis (Scrum, Kanban)?", "radio", SN, True, r"Sim"),
    ("Você tem conhecimento em SQL?", "radio", ("Não tenho", "Básico", "Intermediário", "Avançado"), True, r"Básico|Interm|Avan"),
    ("Conte um pouco sobre sua experiência com gestão de produtos.", "textarea", (), True, r".{40}"),
    ("Por que você quer trabalhar na Acme?", "textarea", (), True, r".{40}"),
    ("O que te motiva no dia a dia?", "textarea", (), True, r".{20}"),
    ("Declaro que as informações prestadas são verdadeiras", "checkbox", (), True, r"Sim"),
    ("Li e concordo com a Política de Privacidade", "checkbox", (), True, r"Sim"),
    ("CPF", "text", (), True, r"000"),
    ("CEP", "number", (), True, r"^01000000$"),
    ("Celular", "number", (), True, r"98888"),
    ("Data de nascimento", "date", (), True, r"1995"),
    ("Você possui CNPJ ativo para contratação PJ?", "radio", SN, True, r"Sim"),
    ("Qual regime de contratação você prefere?", "radio", ("CLT", "PJ", "Cooperado"), True, r"CLT|PJ"),
    ("Você possui equipamento próprio e internet estável para o trabalho remoto?", "radio", SN, True, r"Sim"),
    ("Você tem disponibilidade para viagens?", "radio", SN, True, r"Sim"),
    ("Como você ficou sabendo da vaga?", "radio", ("Site da empresa", "LinkedIn", "Indicação", "Outros"), True, r"Site"),
    None,
    # Open and behavioural questions
    ("Why are you interested in this role? *", "textarea", (), True, r".{40}"),
    ("What makes you a great fit for this position?", "textarea", (), True, r".{40}"),
    ("Tell us about a project you are proud of.", "textarea", (), True, r".{30}"),
    ("Describe a time you had to deal with conflicting priorities. How did you handle it?", "textarea", (), True, r".{30}"),
    ("How do you prioritize a backlog?", "textarea", (), True, r".{30}"),
    ("How do you measure the success of a product?", "textarea", (), True, r".{30}"),
    ("What AI tools do you use in your daily work and how?", "textarea", (), True, r".{20}"),
    ("What do you know about our products?", "textarea", (), True, r".{20}"),
    ("Tell us about a challenge you overcame", "textarea", (), True, r".{20}"),
    ("What are you looking for in your next role?", "textarea", (), True, r".{20}"),
    ("Why are you leaving your current job?", "textarea", (), True, r".{20}"),
    ("Anything else you would like to share?", "textarea", (), False, r".*"),
    ("What is your favourite colour and why?", "textarea", (), True, ASK),
    None,
    # Willingness, tools of work and small checks
    ("Are you comfortable working in a fast-paced environment?", "select", YN, True, r"Yes"),
    ("Are you able to overlap at least 4 hours with EST?", "select", YN, True, r"Yes"),
    ("Can you commit to a full-time schedule of 40 hours per week?", "select", YN, True, r"Yes"),
    ("Do you have a reliable internet connection and a quiet place to work?", "select", YN, True, r"Yes"),
    ("Are you willing to complete a technical assessment?", "select", YN, True, r"Yes"),
    ("How would you rate your analytical skills?", "select", ("1", "2", "3", "4", "5"), True, r"[345]"),
    ("Have you previously applied to Acme?", "select", YN, True, r"No"),
    ("Are you 18 years of age or older?", "select", YN, True, r"Yes"),
    ("Are you subject to a non-compete agreement?", "select", YN, True, r"No"),
    ("In which time zone are you located?", "text", (), True, r"GMT|UTC|-3"),
    ("What is your current job title?", "text", (), True, r"Product Specialist"),
    ("Current company", "text", (), True, r"Sample Studio"),
    ("How many people have you managed?", "select", ("None", "1-5", "6-10", "More than 10"), True, r"None|1-5"),
    ("What seniority level best describes you?", "select", ("Junior", "Mid-level", "Senior", "Lead"), True, r"Mid|Senior"),
    ("Do you have any restriction that prevents you from starting this job?", "select", YN, True, ASK),
    ("Are you a member of a political party or union?", "select", YN, True, ASK),
    ("Have you been a government official in the last 5 years?", "select", YN, True, r"No"),
    ("Please confirm you have read the job description", "checkbox", (), True, r"Yes"),
    ("Do you consent to receive messages by WhatsApp about this process?", "select", YN, True, r"Yes"),
    ("Você autoriza o contato por WhatsApp?", "radio", SN, True, r"Sim"),
    ("Portfolio URL", "text", (), False, r"example"),
    ("Please share a link to your GitHub, if any", "text", (), False, SKIP),
]


def forms():
    out = [[]]
    for row in QUESTIONS:
        if row is None:
            out.append([])
        else:
            out[-1].append(row)
    return out

# Wordings and lists taken from the forms of 45 employers, without their names. The
# ones that broke the first real campaign are here.
SEEN = [
    ("Which racial/ethnic group best represents you? *", "combobox", ("White", "Black", "Pardo (IBGE category)", "Asian", "Other"), True, r"Pardo"),
    ("Do you have any accessibility needs you would like to share? *", "combobox", ("Yes (Please specify)", "No", "I don't wish to answer"), True, r"^No"),
    ("Do you have any special needs we should be aware of during the process? *", "textarea", (), True, r"do not need"),
    ("Can you perform the essential functions of the job with reasonable accommodation? *", "combobox", YN, True, r"Yes"),
    ("Do you identify as a neurodivergent person? *", "combobox", ("I do not consider myself neurodivergent", "Autism Spectrum Disorder (ASD)", "Dyslexia", "Other"), True, r"do not consider"),
    ("Do you have authorization to live and work in your country? *", "combobox", YN, True, r"Yes"),
    ("Privacidade e Dados *", "combobox", ("Confirmo a leitura",), True, r"Confirmo"),
    ("Please confirm receipt of the notice above. *", "combobox", ("Confirmed",), True, r"Confirmed"),
    ("Você está de acordo em fornecer os dados citados neste formulário? *", "combobox", ("De acordo",), True, r"De acordo"),
    ("Consentimento de diversidade *", "combobox", ("Sim. Eu concordo com a coleta e uso dos meus dados", "Não. Eu não concordo com a coleta e uso dos meus dados"), True, r"^Sim"),
    ("Você se identifica com quais opções? *", "combobox", ("Mulher cisgênera", "Homem cisgênero", "Mulher trans", "Homem trans"), True, r"Mulher cis"),
    ("Please select one of the following: *", "combobox", ("I am a Brazilian National", "I am not a Brazilian National"), True, r"I am a Braz"),
    ("Please confirm whether any of the below applies to you *", "checkboxes", ("Citizen of Cuba, Iran, North Korea or Syria", "Resident of Cuba, Iran, North Korea or Syria", "None of the above"), True, r"None"),
    ("Are you a current government official? *", "combobox", ("Yes, I am a current official", "Yes, I am a former official", "No, I am not a current or former official"), True, r"^No"),
    ("Please indicate if any situation below applies to you regarding conflicts of interest *", "checkboxes", ("I have nothing to declare.", "I hold an equity stake in a competitor", "I have a family member at a vendor"), True, r"nothing"),
    ("Which of the following best describes you? *", "combobox", ("I am an AI or automated program", "I am a human being"), True, ASK),
    ("Country *", "combobox", ("BRA (+55)", "USA (+1)", "ARG (+54)"), True, r"BRA"),
    ("What is your time zone? *", "combobox", ("UTC-5: Lima", "UTC-4: Caracas", "UTC-3: Brasília", "UTC+3: Moscow"), True, r"UTC-3"),
    ("Estado *", "combobox", ("AC", "RJ", "SC", "SP"), True, r"SP"),
    ("Cidade *", "combobox", ("Recife, PE", "São Paulo, SP", "São Carlos, SP"), True, r"São Paulo, SP"),
    ("Please choose the country in which you are located *", "combobox", ("Singapore", "Australia", "Everywhere else"), True, r"Everywhere"),
    ("Do you reside in Canada? *", "combobox", YN, True, r"No"),
    ("Level of Spanish *", "combobox", ("Ninguna", "Básico", "Intermedio", "Avanzado"), True, r"Ninguna"),
    ("Qual é o seu nível de fluência na língua inglesa? *", "combobox", ("Não tenho", "Básico", "Intermediário", "Avançado", "Fluente"), True, r"Fluente"),
    ("In which languages are you business fluent? *", "checkboxes", ("Czech", "English", "French", "German", "Portuguese"), True, r"English, Portuguese"),
    ("Qual a previsão de conclusão da sua graduação? *", "combobox", ("2027/1", "2027/2", "Já sou formado"), True, r"formado"),
    ("Do you know anyone who works at this company? *", "combobox", YN, True, r"No"),
    ("Você foi indicado por alguém da empresa? *", "combobox", YN, True, r"No|Não"),
    ("Do you have experience closing enterprise sales contracts? *", "combobox", YN, True, r"No"),
    ("How many years of experience do you have in sales? *", "combobox", ("0 years", "1 year", "2 years", "3+ years"), True, r"0 years"),
    ("Do you use AI tools in your work? *", "combobox", ("I haven't used AI tools yet", "I'm starting to explore AI", "I use AI occasionally", "I regularly use AI", "I build AI systems"), True, r"occasionally"),
    ("Do you have advanced proficiency with spreadsheets (e.g. Google Sheets, Microsoft Excel)? *", "combobox", YN, True, r"Yes"),
    ("Do you have 6 to 8 years of experience in communications, political campaigns or media relations? *", "combobox", YN, True, r"No"),
    ("Você possui veículo próprio para visitar clientes? *", "combobox", YN, True, r"No"),
    ("Você possui alguma das certificações abaixo? *", "combobox", ("CPA-20", "CEA", "CFP"), True, ASK),
    ("Qual foi sua última remuneração? *", "text", (), True, ASK),
    ("How should we communicate with you during the process? *", "combobox", ("Phone", "Email", "Text message"), True, r"Email"),
    ("Qual é o seu cargo atual? *", "text", (), True, r"^Product Specialist$"),
    ("If you're currently employed, where are you currently working? (please enter the full company name) *", "text", (), True, r"^Sample Studio$"),
    ("Company name *", "text", (), True, r"^Sample Studio$"),
    ("Did someone refer you? Tell us their name! *", "text", (), True, r"^No$"),
    ("How did you hear about us? *", "combobox", ("LinkedIn", "Careers page", "Other"), True, r"Careers"),
    ("If you selected 'Other', please share additional details. *", "text", (), True, r"Not applicable"),
    ("Tell us about something you built with AI. *", "textarea", (), True, r"^I see AI tools"),
    ("Please note this is a contract role. Please confirm that you understand *", "combobox", YN, True, r"Yes"),
]
