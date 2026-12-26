"""Turn a form label into subject, intent, period, unit and answer type (PT and EN)."""

import re
from dataclasses import dataclass, field, replace
from difflib import SequenceMatcher

from .. import requirements
from ..matching import fold

NUMBERS = {
    w: n
    for n, words in enumerate(
        (
            "zero",
            "one um uma",
            "two dois duas",
            "three tres",
            "four quatro",
            "five cinco",
            "six seis",
            "seven sete",
            "eight oito",
            "nine nove",
            "ten dez",
            "eleven onze",
            "twelve doze",
        )
    )
    for w in words.split()
}
N = r"(\d{1,2}(?:[.,]\d)?|" + "|".join(sorted(NUMBERS, key=len, reverse=True)) + r")"
UNIT = r"(years?|yrs?|anos?|months?|mes(?:es)?)"
LEAST = r"(?:at least|a minimum of|minimum(?: of)?|min\.?|no less than|more than|over|pelo menos|no minimo|ao menos|minimo de|mais de|acima de)"
MINIMUM = re.compile(
    LEAST + r"\s+(?:de\s+)?" + N + r"\s*\+?\s*(?:\([^)]{1,8}\)\s*)?" + UNIT + r"\b"
    r"|\b" + N + r"\s*(?:\+|or more|ou mais)\s*(?:\([^)]{1,8}\)\s*)?" + UNIT + r"\b"
    r"|\b" + N + r"\s*" + UNIT + r"\s*(?:\([^)]{1,8}\)\s*)?(?:or more|ou mais|or above|no minimo|minimum)\b"
)
PLAIN = re.compile(r"\b" + N + r"\s*\+?\s*" + UNIT + r"\b")
WORDS = {
    "pt": "voce voces qual quais quantos quantas possui tem seu sua seus suas nome para com por que como sobre experiencia trabalhar trabalho vaga empresa pretensao salarial disponibilidade esta estaria aceita nosso nossa conte descreva anos inicio telefone sobrenome cidade estado pais endereco curriculo nao sim uma em de do da na no os as ao formacao ingles nivel concordo declaro li".split(),
    "en": "you your what which how many do does are is have the with for why our role experience years work company tell describe name first last phone city state country address resume salary expectations available start would please this to of in and or not yes any legally authorized agree".split(),
}
TOKENS = {k: set(v) for k, v in WORDS.items()}
SYNONYMS = {
    "expected": "expectation",
    "expectations": "expectation",
    "desired": "expectation",
    "pretensao": "expectativa",
    "pretensoes": "expectativa",
    "pay": "salary",
    "compensation": "salary",
    "remuneracao": "salario",
    "salarial": "salario",
    "possui": "tem",
    "utilizando": "com",
    "using": "with",
    "company": "organization",
    "empresa": "organizacao",
    "position": "role",
    "job": "role",
    "cargo": "vaga",
    "posicao": "vaga",
    "working": "work",
    "interested": "interest",
    "deseja": "quer",
}
FILLER = set(
    "a an the o os as um uma uns umas de do da dos das em no na nos nas to of in on at for por para com with please favor your seu sua you voce do does is are e and que any some algum alguma".split()
)


@dataclass
class Question:
    text: str
    norm: str
    lang: str
    intent: str = "unknown"
    category: str = "F"
    kind: str = "text"
    key: str = ""
    subjects: tuple = ()
    scope: str = "any"
    minimum: float | None = None
    strict: bool = False
    unit: str = ""
    country: str = ""
    options: tuple = ()
    parts: tuple = ()
    join: str = "all"
    negative: bool = False
    confidence: float = 0.0
    nature: str = "unknown"
    limits: dict = field(default_factory=dict)


# intent, category, profile key, expression. First hit wins, specific rules first.
RULES = []


def rule(intent, category, key, expression):
    RULES.append((intent, category, key, re.compile(expression)))


# --- E: statements about the person. Matched before anything that could infer.
rule("sponsorship", "E", "sponsorship", r"\b(?:sponsor\w*|patrocinio)\b|\b(?:need|require|precisa|necessita)\w*\b.{0,40}\bvis(?:a|to)\b")
rule("authorization", "E", "workAuthorization", r"\b(?:legally|legalmente)\b.{0,50}\b(?:work|authori[sz]ed|entitled|trabalhar|autorizad\w*)\b|\bauthori[sz](?:ed|ation) to work\b|\bwork (?:permit|authori[sz]ation|eligib\w+)\b|\bright to work\b|\beligible to work\b|\bautoriza(?:cao|d[oa]s?)\b.{0,30}\btrabalh\w+|\bpermissao (?:de|para) trabalh\w+|\bvisto de trabalho\b")
rule("race", "E", "race", r"\b(?:race|ethnicit\w+|hispanic|latin[oax]\b.{0,20}\?|raca|etnia|cor ou raca|cor/raca)\b|\bautodeclara\w*\b.{0,30}\b(?:cor|raca)\b")
rule("orientation", "E", "orientation", r"\b(?:sexual orientation|orientacao sexual|lgbt\w*)\b")
rule("pronouns", "E", "pronouns", r"\b(?:pronouns?|pronomes?)\b")
rule("gender", "E", "gender", r"\b(?:gender|genero|sex|sexo|transgender|identidade de genero)\b")
rule("veteran", "E", "veteran", r"\b(?:veteran\w*|military service|veterano|armed forces)\b")
rule("accommodation", "E", "disabilityDetail", r"\b(?:accommodations?|adaptac\w+|recursos? de acessibilidade)\b.{0,60}\b(?:need|require|interview|precis\w+|necess\w+|entrevista|processo)\b|\b(?:need|require|precis\w+|necessit\w+)\b.{0,40}\b(?:accommodations?|adaptac\w+)\b")
rule("disability", "E", "disability", r"\b(?:disabilit\w+|disabled|deficiencia|pcd)\b")
rule("criminal", "E", "criminalRecord", r"\b(?:criminal (?:record|history|offen\w+)|convicted|felony|misdemeanou?r|antecedentes criminais|condenad\w+)\b")
rule("background", "E", "backgroundCheck", r"\b(?:background (?:check|screening|investigation)|drug (?:test|screen\w*)|verificacao de antecedentes|exame toxicologico)\b")
rule("nonCompete", "E", "nonCompete", r"\b(?:non.?compet\w+|restrictive covenant|nao.concorrencia)\b")
rule("relatives", "E", "relatives", r"\b(?:relatives?|family members?|parentes?|familiares?|grau de parentesco)\b")
rule("workedHere", "E", "workedHere", r"\b(?:previously|ever|already|ja|anteriormente)\b.{0,40}\b(?:worked (?:for|at)|been employed (?:by|at)|employed (?:by|at)|trabalhou (?:na|no|para|em nossa)|foi funcionari\w+|foi colaborador\w*)\b(?! professionally)(?!.{0,40}\b(?:with|com|using|unity)\b)")
rule("licenseClass", "E", "licenseClass", r"\b(?:categoria|class|type)\b.{0,20}\b(?:cnh|habilitacao|licen[cs]e)\b|\bcnh\b.{0,12}\bcategoria\b")
rule("driverLicense", "E", "driverLicense", r"\b(?:driver'?s?.? licen[cs]e|driving licen[cs]e|carteira de (?:habilitacao|motorista)|cnh)\b")
rule("adult", "E", "adult", r"\b(?:18|dezoito|eighteen)\b.{0,20}\b(?:years|anos|or older|older|ou mais)\b.{0,20}(?:age|old|older|idade|ou mais)?|\bmaior de (?:18|idade)\b")
rule("birthDate", "E", "birthDate", r"\b(?:date of birth|birth ?date|data de nascimento|nascimento|birthday)\b")
rule("cpf", "E", "cpf", r"\bcpf\b|\b(?:national id|social security|ssn|documento de identidade|numero do rg)\b")
rule("nationality", "E", "nationality", r"\b(?:nationality|citizenship|nacionalidade|cidadania)\b")
rule("consentTruth", "E", "consentTruth", r"\b(?:certify|attest|declare|declaro|certifico|affirm)\b.{0,160}\b(?:true|accurate|correct|complete|verdadeir\w+|verid\w+|corret\w+)\b|\b(?:true and (?:accurate|complete|correct))\b|\binformacoes\b.{0,60}\bverdadeiras\b")
rule("consentPrivacy", "E", "consentPrivacy", r"\b(?:privacy (?:policy|notice|statement|terms)|data protection|process(?:ing)? (?:of )?my (?:personal )?data|personal data|gdpr|lgpd|politica de privacidade|aviso de privacidade|dados pessoais|tratamento d\w+ (?:meus )?dados)\b")
rule("talentPool", "D", "talentPool", r"\b(?:talent (?:pool|community|network)|future (?:opportunit\w+|openings|roles|positions)|banco de talentos|futuras (?:vagas|oportunidades)|outras vagas|other (?:roles|openings|opportunities))\b")
rule("marketing", "D", "marketing", r"\b(?:newsletter|marketing (?:emails?|communications?)|receber (?:novidades|comunicac\w+|promoc\w+)|job alerts?)\b")
rule("consentTerms", "E", "consentTerms", r"\b(?:terms (?:of (?:use|service)|and conditions)|termos (?:de uso|e condicoes)|i (?:have )?(?:read|agree|accept|consent)|li e (?:aceito|concordo)|concordo com|aceito os|you agree|do you agree|voce concorda)\b")

# --- D: preferences
rule("currentSalary", "E", "currentSalary", r"\b(?:current|present|last|previous|atual|ultim[oa]|anterior)\b.{0,20}\b(?:salary|compensation|pay|salario|remuneracao)\b|\b(?:salario|remuneracao)\b.{0,12}\b(?:atual|anterior)\b")
rule("salary", "D", "salary", r"\b(?:salar(?:y|ies|io|ial)|compensation|remunera\w+|pretens(?:ao|oes)|pay (?:expectation|range|rate)|hourly rate|desired pay|ctc|valor hora|expected pay)\b")
rule("notice", "D", "noticeDays", r"\b(?:notice period|aviso.previo|how much notice)\b")
rule("start", "D", "start", r"\b(?:when (?:can|could|would|are) you.{0,30}\b(?:start|begin|join|available)|start date|earliest.{0,20}(?:start|available)|available to start|start immediately|immediate(?:ly)? (?:start|availab\w+)|availability(?! to)|data de inicio|inicio imediato|quando.{0,30}(?:comecar|iniciar)|disponibilidade (?:para|de) (?:inicio|iniciar|comecar)|disponibilidade imediata|date available)\b")
rule("relocateCountry", "D", "relocateCountry", r"\b(?:relocat\w+|mov(?:e|ing)|mudar|mudanca)\b.{0,50}\b(?:another country|abroad|internationally|other countries|de pais|outro pais|exterior)\b")
rule("relocateCity", "D", "relocateCity", r"\b(?:relocat\w+|willing to move|mudar(?:.se)? (?:de|para)|mudanca de (?:cidade|estado|residencia)|disponibilidade (?:para|de) mudanca|se mudar)\b")
rule("travel", "D", "travel", r"\b(?:travel\w*|viaj\w+|viagens?)\b")
rule("overtime", "D", "overtime", r"\b(?:overtime|horas? extras?)\b")
rule("shifts", "D", "shifts", r"\b(?:shifts?|weekends?|nights?|on.call|escala|turnos?|fins? de semana|noturno|plantao|madrugada|6x1|12x36)\b")
rule("timezone", "D", "timezone", r"\b(?:time ?zones?|fusos?(?: horarios?)?|(?:est|pst|cet|gmt|utc)\b.{0,20}\b(?:hours|overlap))\b")
rule("hybrid", "D", "hybrid", r"\b(?:hybrid|hibrid\w+)\b(?!.{0,40}\b(?:remote|remoto|onsite|on.site|presencial)\b.{0,20}\bor\b)")
rule("workModel", "D", "workModel", r"\b(?:work (?:model|arrangement|mode|setting)|modelo de trabalho|modalidade|remote.{0,20}(?:hybrid|on.?site).{0,30}prefer\w*|prefer\w*.{0,30}remote.{0,20}(?:hybrid|on.?site))\b")
rule("onsite", "D", "onsite", r"\b(?:on.?site|in.(?:the.)?office|in person|commut\w+|presencial(?:mente)?|escritorio|deslocamento|deslocar)\b")
rule("remote", "D", "remote", r"\b(?:remote(?:ly)?|work from home|remot[oa](?:mente)?|home.?office)\b")
rule("internship", "D", "internship", r"\b(?:willing|interested|accept|aceita|interesse|disponi\w+)\b.{0,40}\b(?:internship|estagio)\b")
rule("contractor", "D", "contractor", r"\b(?:contractor|freelance contract|independent contract\w*|c2c|corp.to.corp|\bpj\b|pessoa juridica|prestac\w+ de servico\w*|cnpj)\b")
rule("temporary", "D", "temporary", r"\b(?:temporary|fixed.term|temporari\w+|prazo determinado|contract role)\b")
rule("partTime", "D", "partTime", r"\b(?:part.?time|meio periodo|jornada parcial|tempo parcial)\b")
rule("fullTime", "D", "fullTime", r"\b(?:full.?time|periodo integral|jornada integral|tempo integral|44 ?h\w*|40 ?h\w*)\b")
rule("clt", "D", "clt", r"\b(?:clt|regime celetista)\b")
rule("contractType", "D", "contractType", r"\b(?:employment type|contract type|tipo de contrat\w+|regime de contratacao)\b")
rule("flexibleHours", "D", "flexibleHours", r"\b(?:flexible (?:hours|schedule)|horarios? flexive\w+)\b")
rule("weeklyHours", "D", "weeklyHours", r"\b(?:hours (?:per|a) week|weekly hours|horas (?:por semana|semanais))\b")
rule("heardFrom", "D", "heardFrom", r"\b(?:how did you (?:hear|find|learn)|where did you (?:hear|find)|como (?:voce )?(?:soube|ficou sabendo|conheceu|encontrou)|onde (?:voce )?(?:viu|encontrou|soube)|referral source|source of application|origem da candidatura)\b")
rule("referral", "F", "", r"\b(?:refer(?:red|ral)|indicad\w+ por|indicacao de|quem (?:te )?indicou)\b")

# --- C: composed answers
rule("whyCompany", "C", "motivation", r"\bwhy\b.{0,40}\b(?:(?:want|like|love|choose|interest\w*|excit\w*|join\w*|work)\b.{0,50}\b(?:us|company|here|team|organi[sz]ation|join)|us)\b|\bwhat (?:attracts|interests|excites|draws) you\b.{0,40}\b(?:us|company|here|working|joining)\b|\b(?:por que|porque|por qual motivo|o que)\b.{0,50}\b(?:quer|gostaria|deseja|motiva|atrai|interess\w+|escolh\w+)\b.{0,60}\b(?:empresa|conosco|nos|aqui|time|equipe|organizacao|fazer parte|trabalhar n\w+)\b")
rule("whyRole", "C", "motivation", r"\bwhy\b.{0,60}\b(?:role|position|job|opportunity|appl\w+|interest\w*)\b|\bwhat (?:attracts|interests|excites|draws|motivat\w+)\b.{0,40}\b(?:role|position|job|opportunity|apply)\b|\b(?:por que|porque|o que|qual)\b.{0,50}\b(?:vaga|cargo|posicao|oportunidade|candidat\w+)\b.{0,40}|\binterest(?:ed)? in this (?:role|position|job)\b|\bmotivac\w+ para (?:a |se )?(?:vaga|candidat\w+)\b")
rule("contribution", "C", "contribution", r"\b(?:how|what)\b.{0,40}\b(?:contribut\w+|add value|bring to|help (?:us|our)|offer (?:us|our)|impact)\b|\b(?:contribui\w*|agregar?|somar|acrescentar)\b.{0,60}\b(?:empresa|equipe|time|conosco|nos|organizacao|projeto|vaga)\b|\bcomo\b.{0,40}\b(?:contribuir|agregar)\b")
rule("fit", "C", "strengths", r"\b(?:good|great|strong|right|ideal|best|perfect)\b.{0,15}\b(?:fit|candidate|match|person)\b|\bwhy should we (?:hire|choose|consider)\b|\bqualif\w+ you\b|\b(?:candidat\w+ ideal|adequad\w+ (?:a|para)|por que (?:devemos|deveriamos)|perfil (?:ideal|se encaixa))\b|\bwhat makes you\b")
rule("strengths", "C", "strengths", r"\b(?:strengths?|sets? you apart|unique about you|superpower|stand out|diferencia(?:l|is)|pontos? fortes?|qualidades)\b")
rule("weakness", "C", "weakness", r"\b(?:weakness\w*|areas? (?:for|of) improvement|pontos? (?:fracos?|a melhorar|de melhoria))\b")
rule("leaving", "C", "leaving", r"\b(?:why (?:are|did) you (?:leav\w+|looking)|reason for leaving|motivo d[ae] (?:saida|desligamento)|por que (?:esta|voce esta) (?:saindo|buscando|procurando))\b")
rule("achievement", "C", "achievement", r"\b(?:achievements?|accomplish\w+|proud(?:est)?|conquistas?|realizac(?:ao|oes)|orgulh\w+)\b")
rule("challenge", "C", "challenge", r"\b(?:challeng\w+|difficult (?:problem|situation)|hardest|toughest|desafi\w+|problema (?:dificil|complexo)|situacao dificil)\b")
rule("goals", "C", "goalShort", r"\b(?:career (?:goals?|aspirations?|plans?|objectives?)|see yourself|(?:five|5|three|3) years from now|objetivos?(?: profissiona\w+| de carreira)?|onde (?:voce )?se ve|metas?|planos (?:de|para) (?:a )?carreira)\b")
rule("projectDescribe", "C", "project", r"\b(?:describe|tell|share|descreva|conte|fale|cite)\b.{0,50}\b(?:projects?|projetos?)\b|\b(?:project|projeto)\b.{0,50}\b(?:worked on|participou|trabalhou|built|desenvolv\w+)\b")
rule("about", "C", "about", r"\b(?:tell us (?:more |a bit |a little )?about (?:you|yourself)|about you(?:rself)?|introduce yourself|describe yourself|fale (?:um pouco |mais )?sobre (?:voce|si)|conte (?:um pouco |mais |nos )*(?:sobre (?:voce|si|sua (?:trajetoria|carreira))|sua trajetoria)|apresente.se|sobre voce|resumo profissional|professional summary|mini ?bio|biography|\bbio\b|descreva sua trajetoria|trajetoria profissional)\b")
rule("coverLetter", "C", "coverLetter", r"\b(?:cover letter|carta de (?:apresentacao|motivacao)|motivation letter|message to (?:the )?(?:hiring|recruit\w+)|mensagem (?:para|ao) (?:o )?recrutador\w*)\b")
rule("additional", "C", "additional", r"\b(?:anything else|additional (?:information|comments|details)|informac(?:ao|oes) adiciona\w+|algo (?:mais|a mais)|observac(?:ao|oes)|comentarios?|other information)\b")

# --- A: direct facts
rule("preferredName", "A", "preferredName", r"\b(?:preferred (?:first )?name|nickname|nome (?:social|preferencial)|como (?:gostaria|prefere) (?:de )?ser chamad\w+|apelido)\b")
rule("firstName", "A", "firstName", r"\b(?:first|given|legal first) name\b|\bprimeiro nome\b|^(?:nome|name) ?(?:\*|\(primeiro\))?$(?<!name)(?<!nome)|\bforename\b")
rule("lastName", "A", "lastName", r"\b(?:last|family|sur) ?name\b|\bsobrenome\b|\bultimo nome\b")
rule("fullName", "A", "fullName", r"\b(?:full|legal|complete|your) name\b|\bnome completo\b|^(?:name|nome|seu nome|candidate name)\W*$|\bassinatura\b|^signature\W*$")
rule("email", "A", "email", r"\be.?mail\b|\bcorreio eletronico\b")
rule("phone", "A", "phone", r"\b(?:phone|mobile (?:number|phone)|cell|telefone|celular|whatsapp|contact number|telephone)\b")
rule("linkedin", "A", "linkedin", r"\blinked.?in\b")
rule("github", "A", "github", r"\b(?:git ?hub|gitlab|bitbucket)\b")
rule("portfolio", "A", "portfolio", r"\b(?:portfolio|art ?station|behance|dribbble|itch\.io|demo reel|work samples?)\b")
rule("website", "A", "website", r"\b(?:web ?site|personal (?:site|page|url)|blog|site pessoal|other (?:links?|urls?)|\burl\b)\b")
rule("postalCode", "A", "postalCode", r"\b(?:zip|postal|post) ?code\b|\bcep\b|^zip\W*$")
rule("educationLevel", "A", "educationLevel", r"\b(?:highest|level of|nivel de|grau de|maior)\b.{0,30}\b(?:education|degree|escolaridade|instrucao|formacao|qualification)\b|\bescolaridade\b|\beducation level\b|\bdegree (?:earned|obtained|level|type)\b")
rule("hasDegree", "A", "educationLevel", r"\b(?:do you (?:have|hold|possess)|have you (?:completed|obtained|earned)|voce (?:possui|tem|concluiu)|possui|tem|concluiu)\b.{0,50}\b(?:degree|bachelor\w*|master\w*|phd|diploma|ensino superior|graduacao|curso superior|bacharelado|licenciatura|mestrado|doutorado|ensino medio|formacao (?:superior|completa|em))\b")
rule("graduationDate", "A", "graduationDate", r"\b(?:graduat\w+|completion|conclusao|formatura|termino do curso|previsao de (?:conclusao|formatura|graduacao))\b.{0,30}\b(?:date|year|when|data|ano|mes)?\b")
rule("institution", "A", "institution", r"\b(?:school|university|college|institution|universidade|faculdade|instituicao(?: de ensino)?|escola)\b")
rule("course", "A", "course", r"\b(?:major|field of study|discipline|area of study|course of study|curso|area de (?:estudo|formacao)|formacao academica|graduacao em)\b(?!.{0,30}\b(?:complement\w+|livres?)\b)")
rule("degree", "A", "degree", r"^degree\W*$|\bgrau academico\b|\btitulacao\b|\btipo de (?:curso|formacao)\b")
rule("certification", "A", "certifications", r"\b(?:certifi\w+|licensed|credentials?|registro profissional)\b")
rule("courses", "A", "courses", r"\b(?:cursos (?:complementares|livres|extracurriculares)|additional (?:courses|training)|relevant courses)\b")
rule("currentCompany", "A", "currentCompany", r"\b(?:current|most recent|present|last|atual|ultima|mais recente)\b.{0,20}\b(?:company|employer|organi[sz]ation|empresa|empregador)\b|\bempresa atual\b|^(?:company|employer|empresa)\W*$")
rule("currentRole", "A", "currentRole", r"\b(?:current|most recent|present|last|atual|ultimo|mais recente)\b.{0,20}\b(?:title|role|position|job|cargo|funcao)\b|\bcargo atual\b|^(?:headline|job title|cargo)\W*$")
rule("softSkills", "A", "softSkills", r"\b(?:soft skills|competencias (?:comportamentais|interpessoais)|habilidades (?:comportamentais|interpessoais))\b")
rule("address", "A", "address", r"\b(?:street|address|endereco|logradouro|rua)\b")
rule("city", "A", "city", r"\b(?:city|town|cidade|municipio)\b")
rule("state", "A", "state", r"^(?:state|province|region|estado|uf)\b|\b(?:state|province)/?(?:or|/)? ?(?:region|province)\b|\bestado (?:onde|em que|de residencia)\b")
rule("country", "A", "country", r"\b(?:country|pais)\b")
rule("location", "A", "location", r"\b(?:location|where (?:are you|do you) (?:located|based|live)|currently (?:located|based|living)|onde (?:voce )?(?:mora|reside)|localizacao|residencia|localidade)\b")

LANGUAGE = re.compile(r"\b(ingles|english|portugues|portuguese|espanhol|spanish|frances|french|alemao|german|italiano|italian|japones|japanese|mandarim|mandarin|chinese|chines|coreano|korean|russo|russian)\b")
SPOKEN = re.compile(r"\b(?:level|nivel|fluen\w*|speak|fala|proficien\w*|comunica\w*|communicat\w*|idioma|language|conversa\w*|read|write|escrita|leitura|advanced|avancado|intermediari\w+|intermediate|entrevista|interview)\b")
QUANTITY = re.compile(r"\b(?:how many|how much|quant[oa]s?|number of|numero de|total (?:de|of))\b.{0,40}\b(?:years?|yrs|anos?|months?|meses|experience|experiencia|tempo)\b|\b(?:how long|ha quanto tempo|por quanto tempo|quanto tempo|tempo (?:total )?de experiencia|years of experience|years.? experience|anos de experiencia|tempo de (?:atuacao|uso))\b")
EXPERIENCE = re.compile(r"\b(?:experience\w*|experiencias?|worked|work(?:ed|ing)? (?:with|on|in)|used|using|trabalh(?:ou|ei|a) (?:com|em|profissionalmente)|ja (?:trabalhou|atuou|utilizou|usou|desenvolveu)|utiliz\w+|atu(?:ou|ar|acao)|familiar\w*|proficien\w*|knowledge|conhecimentos?|dominio|domina|skilled|comfortable with|expert\w*|built|develop(?:ed)?|shipped|desenvolv(?:eu|er))\b")
LEVELQ = re.compile(r"\b(?:rate|level|nivel|scale of|escala de|classifi\w+|avalie|how (?:proficient|comfortable|familiar|skilled|strong))\b")
DESCRIBE = re.compile(r"\b(?:describe|tell|explain|share|elaborate|give (?:us )?an example|provide (?:details|an example)|what (?:is|was) your experience|descreva|conte|explique|fale|cite|detalhe|qual (?:e |foi )?(?:a )?sua experiencia|quais (?:sao |foram )?(?:as )?suas experiencias|relevant experience|experiencias? relevantes?|experiences? .{0,20}relevant)\b")
POLAR = re.compile(r"^(?:\W*)(?:do|does|did|are|is|have|has|can|could|will|would|voce|possui|tem|ja|esta|estaria|aceita|pode|poderia|consegue|gostaria|concorda|precisa|necessita|trabalhou|atuou|sabe|domina|fala|tem disponibilidade|ha)\b")
PROFESSIONAL = re.compile(r"\b(?:professional(?:ly)?|commercial|industry|paid|work experience|profissional(?:mente)?|no mercado|remunerad\w+|full.time experience)\b")
ACADEMIC = re.compile(r"\b(?:academic\w*|coursework|university project|academic[ao]s?|na faculdade)\b")
PRACTICAL = re.compile(r"\b(?:hands.on|practical|pratic[ao])\b")
KNOWLEDGE = re.compile(r"\b(?:familiar\w*|knowledge|conhecimentos?|nocoes|understanding|entendimento|comfortable)\b")
LEAD = re.compile(r"\b(?:leader\w*|leading|led|manag(?:ed|ing|ement) (?:people|teams?|direct)|people manag\w+|direct reports|lideran\w*|liderar|gestao de (?:pessoas|equipes?|times?)|liderou|gerenci\w+ (?:pessoas|equipes?|times?))\b")
TEAMS = re.compile(r"\b(?:team ?work|work(?:ing|ed)? (?:in|with) (?:\w+ ){0,3}teams?|cross.functional|trabalh\w+ em (?:equipe|times?)|equipes? (?:multidisciplinar\w*|ageis))\b")
TOTAL = re.compile(r"\b(?:total|overall|professional|work(?:ing)?|relevant|profissional|geral|full.time)\b")
SUBJECT = re.compile(
    r"(?:experiences?|experiencias?|work(?:ed|ing)?|used|using|familiar\w*|proficien\w*|knowledge|conhecimentos?|dominio|trabalhou|trabalha|atuou|atuacao|skilled|expertise|comfortable|years|anos)"
    r"(?:\s+(?:professionally|profissionalmente|pratica|profissional|professional|previa|comprovada|solida|you have|voce (?:possui|tem)|do you have))*"
    r"\s+(?:working\s+|trabalhando\s+)?(?:with|in|using|of|on|as an?|as|com|em|de|no|na|usando|utilizando|como)\s+(?:the\s+|a\s+|an\s+|o\s+|uso de\s+)?(?!experien)([^?.,;:()]{2,70})"
)
GENERIC = re.compile(r"^(?:(?:this|the|a|an|our|your|same|similar|seu|sua|essa|esta|nesta|na|no|area|field|industry|role|position|vaga|cargo|funcao|setor|mercado|relevant|related|professional|work|experience|experiencia|trabalho|total|overall|area de atuacao|similar role|semelhante|do you have|voce possui|you|have|possui|tem|de|com|in|of|years?|anos?)\s*)+$")
COUNTRIES = {
    "brazil": r"brazil|brasil",
    "united states": r"united states|usa|u\.s\.(?:a\.)?|estados unidos|eua",
    "canada": r"canada",
    "portugal": r"portugal",
    "united kingdom": r"united kingdom|uk|u\.k\.|reino unido|great britain|england",
    "germany": r"germany|alemanha",
    "spain": r"spain|espanha",
    "france": r"france|franca",
    "ireland": r"ireland|irlanda",
    "netherlands": r"netherlands|holanda",
    "poland": r"poland|polonia",
    "argentina": r"argentina",
    "mexico": r"mexico",
    "australia": r"australia",
    "european union": r"european union|uniao europeia",
}


def country_key(text):
    # "US" and "EU" only count in capitals: "work with us" names no country.
    if re.search(r"\bUS\b", text or "") and not (text or "").isupper():
        return "united states"
    if re.search(r"\bEU\b(?!\w)", text or "") and not (text or "").isupper():
        return "european union"
    text = fold(text or "")
    for key, names in COUNTRIES.items():
        if re.search(r"(?<!\w)(?:" + names + r")(?!\w)", text):
            return key
    return ""


def language_of(text, default="en"):
    words = set(re.findall(r"[a-z]+", fold(text)))
    pt, en = len(words & TOKENS["pt"]), len(words & TOKENS["en"])
    if re.search(r"[ãõçáéíóúâêô]", text.lower()):
        pt += 2
    return "pt" if pt > en else "en" if en > pt else default


def normalize(text):
    """Folded text without required marks, numbering or helper punctuation."""
    text = fold(re.sub(r"[*✱•]|\((?:required|obrigat[oó]rio|optional|opcional)\)", " ", text or "", flags=re.I))
    text = re.sub(r"^\s*\d{1,2}\s*[.)-]\s+", "", text)
    return " ".join(re.sub(r"[\"“”‘’`_]", " ", text).split()).strip(" :-")


def tokens(norm):
    words = re.findall(r"[\w+#.]+", norm)
    return {SYNONYMS.get(w.strip("."), w.strip(".")) for w in words} - FILLER - {""}


def similarity(a, b):
    """Meaning-preserving similarity. A different number, skill or negation is a
    different question, whatever the rest of the sentence says."""
    if a == b:
        return 1.0
    one, two = tokens(a), tokens(b)
    if not one or not two:
        return 0.0
    odd = one ^ two
    if any(re.fullmatch(r"\d+", t) or t in {"not", "nao", "never", "nunca"} or t in NUMBERS for t in odd):
        return 0.0
    if set(requirements.recognized(a)) != set(requirements.recognized(b)):
        return 0.0
    overlap = len(one & two) / len(one | two)
    return round(0.65 * overlap + 0.35 * SequenceMatcher(None, a, b).ratio(), 3)


def number(text):
    return float(NUMBERS[text]) if text in NUMBERS else float(text.replace(",", "."))


def minimum_of(norm):
    """(years, strict) for "at least two years", "3+ anos", "mais de 2 anos"."""
    hit = MINIMUM.search(norm)
    if not hit:
        return None, False
    groups = [g for g in hit.groups() if g]
    amount, unit = number(groups[0]), groups[1]
    if unit.startswith("m"):
        amount /= 12
    return amount, bool(re.match(r"more than|over|mais de|acima de", hit[0]))


def free_subject(norm):
    hit = SUBJECT.search(norm)
    if not hit:
        return ""
    text = re.split(
        r"\b(?:do you|have you|did you|you have|voce|and how|which|that|para|for (?:at least|the)|within|at least|pelo menos|no minimo|em anos|in years|\bor more\b|\bexperience\b|\bexperiencia\b|professionally|profissionalmente)\b",
        hit[1],
    )[0].strip(" -/")
    text = re.sub(r"^(?:the|uma?|determinad[oa]|ferramenta|tecnologia|technology|tool)\s+", "", text).strip()
    if not text or len(text.split()) > 6 or GENERIC.match(text) or not re.search("[a-z]", text):
        return ""
    return text


def subjects_of(norm, extra=()):
    body = MINIMUM.sub(" ", norm)
    known = [
        k for k in requirements.recognized(body, extra)
        if k not in ("Inglês", "Francês", "Alemão", "Espanhol")
    ]
    # Keep the reading order and drop a term contained in a longer one.
    folded = {k: fold(k) for k in known}
    known = [
        k for k in known
        if not any(k != o and re.search(r"(?<!\w)" + re.escape(folded[k]) + r"(?!\w)", folded[o]) and folded[o] in body for o in known)
    ]
    known.sort(key=lambda k: body.find(folded[k]) if folded[k] in body else 999)
    if known:
        return tuple(known)
    free = free_subject(body)
    return (free,) if free else ()


NATURE = {"A": "fact", "B": "inference", "C": "composed", "D": "preference", "E": "statement", "F": "unknown"}
AUTOCOMPLETE = {
    "name": "fullName", "given-name": "firstName", "family-name": "lastName",
    "email": "email", "tel": "phone", "country": "country", "country-name": "country",
    "address-level1": "state", "address-level2": "city", "street-address": "address",
    "address-line1": "address", "postal-code": "postalCode", "bday": "birthDate",
    "organization": "currentCompany", "organization-title": "currentRole",
}
FILES = (
    ("coverLetter", r"cover|carta|motivation letter"),
    ("certificate", r"certific|diploma|transcript|historico escolar"),
    ("portfolio", r"portfolio|work sample|demo reel"),
    ("photo", r"\b(?:photo|foto|picture|avatar)\b"),
    ("resume", r"\b(?:resume|cv|curriculo|curriculum)\b"),
)
BY_INTENT = {}
for _intent, _category, _key, _ in RULES:
    BY_INTENT.setdefault(_intent, (_category, _key))


def answer_kind(raw, options):
    kind = raw.get("type", "text")
    if kind in ("radio", "select", "combobox", "buttons") and options:
        named = {yes_no(o) for o in options if o.strip()}
        if {"yes", "no"} <= named and len([o for o in options if o.strip()]) <= 3:
            return "yesno"
        return "choice"
    if kind in ("checkboxes", "multiselect"):
        return "multi"
    return {
        "checkbox": "check",
        "textarea": "area",
        "select": "choice",
        "radio": "choice",
        "combobox": "choice",
        "tel": "text",
        "email": "text",
        "url": "text",
    }.get(kind, kind)


def yes_no(text):
    text = fold(text).strip(" .!")
    if re.match(r"(?:yes|sim|true|verdadeiro|y|s)\b(?!.{60})", text):
        return "yes"
    if re.match(r"(?:no|nao|false|falso|n)\b(?!.{60})", text):
        return "no"
    return ""


def make(base, intent, confidence, **more):
    category, key = BY_INTENT.get(intent, ("F", ""))
    category = more.pop("category", category)
    return replace(
        base, intent=intent, category=category, key=more.pop("key", key),
        nature=NATURE[category], confidence=confidence, **more,
    )


def experience(base, norm, extra):
    """Duration, minimum, possession, level or description of an experience."""
    amount, strict = minimum_of(norm)
    scope = (
        "professional" if PROFESSIONAL.search(norm)
        else "academic" if ACADEMIC.search(norm)
        else "practical" if PRACTICAL.search(norm)
        else "knowledge" if KNOWLEDGE.search(norm)
        else "any"
    )
    quantity = bool(QUANTITY.search(norm))
    subjects = subjects_of(norm, extra)
    about = dict(subjects=subjects, scope=scope, category="B", key="")
    join = "any" if len(subjects) > 1 and re.search(r"\b(?:or|ou)\b", norm) else "all"
    if amount is None and not quantity and base.kind in ("yesno", "check"):
        plain = PLAIN.search(norm)
        if plain and EXPERIENCE.search(norm):
            amount = number(plain[1]) / (12 if plain[2].startswith("m") else 1)
    # A statement such as "tell me about" is answered in text even if years appear.
    if DESCRIBE.search(norm) and base.kind in ("text", "area") and not quantity:
        intent = "skillDescribe" if subjects else "relevantExperience"
        return make(base, intent, 0.85, **(about | dict(category="C")))
    if not (quantity or amount is not None or EXPERIENCE.search(norm) or LEAD.search(norm) or TEAMS.search(norm) or subjects and LEVELQ.search(norm)):
        return None
    if LEAD.search(norm):
        intent = "leadershipYears" if quantity else "leadershipMinimum" if amount is not None else "leadershipHas"
        return make(base, intent, 0.9, **(about | dict(subjects=(), key="leadershipYears", minimum=amount, strict=strict, unit="years")))
    if quantity and not (amount is not None and base.kind in ("yesno", "check")):
        unit = "months" if re.search(r"\b(?:how many|quantos) (?:months|meses)\b", norm) else "years"
        if subjects:
            return make(base, "skillYears", 0.95, **(about | dict(minimum=amount, unit=unit, join=join)))
        area = re.search(r"\b(?:this|similar|same|nesta|nessa|na|related|relevant|semelhante)\b.{0,20}\b(?:area|field|industry|role|position|funcao|cargo|setor|experience)\b", norm)
        return make(base, "areaYears" if area else "totalYears", 0.9, **(about | dict(minimum=amount, unit=unit)))
    if amount is not None:
        if subjects:
            return make(base, "skillMinimum", 0.95, **(about | dict(minimum=amount, strict=strict, unit="years", join=join)))
        area = re.search(r"\b(?:area|field|industry|role|position|funcao|cargo|setor)\b", norm)
        return make(base, "areaMinimum" if area else "totalMinimum", 0.88, **(about | dict(minimum=amount, strict=strict, unit="years")))
    if TEAMS.search(norm) and not subjects:
        return make(base, "teams", 0.85, **about)
    if LEVELQ.search(norm) and subjects:
        return make(base, "skillLevel", 0.88, **(about | dict(join=join)))
    if base.kind == "multi":
        return make(base, "skillsSelect", 0.85, **about)
    if subjects and (base.kind in ("yesno", "check") or POLAR.match(norm)):
        return make(base, "skillHas", 0.9, **(about | dict(join=join)))
    if subjects and base.kind == "choice":
        return make(base, "skillLevel", 0.75, **(about | dict(join=join)))
    if subjects and base.kind in ("text", "area"):
        return make(base, "skillDescribe", 0.7, **(about | dict(category="C")))
    if base.kind == "area":
        return make(base, "relevantExperience", 0.7, **(about | dict(category="C")))
    if base.kind in ("yesno", "check") and re.search(r"\bexperienc", norm):
        area = re.search(r"\b(?:area|field|industry|role|position|funcao|cargo|setor|similar)\b", norm)
        return make(base, "areaHas" if area else "totalHas", 0.8, **about)
    return None


def spoken(base, norm):
    hit = LANGUAGE.search(norm)
    if not hit:
        return None
    from .profile import language_key

    name = language_key(hit[1])
    if base.kind in ("yesno", "check") or POLAR.match(norm) and base.kind not in ("choice", "multi"):
        return make(base, "languageHas", 0.92, category="A", key="languages", subjects=(name,))
    if SPOKEN.search(norm) or base.kind == "choice" or len(norm.split()) <= 4:
        return make(base, "languageLevel", 0.92, category="A", key="languages", subjects=(name,))
    return None


SPLIT = re.compile(r"\s*(?:,\s*)?\b(and|e|or|ou|as well as|bem como)\b\s+")


def compound(base, norm, extra):
    """"Two years of C# and one year of Unity" or "work on site and travel"."""
    if base.kind not in ("yesno", "check"):
        return None
    pieces = SPLIT.split(norm)
    if len(pieces) != 3:
        return None
    left, word, right = pieces
    if minimum_of(left)[0] is not None and minimum_of(right)[0] is not None:
        one, two = experience(base, left, extra), experience(base, "experience: " + right, extra)
    else:
        one, two = direct(base, left), direct(base, right)
        # "Read and accept the terms and the privacy policy": both have to be consented.
        # A piece about the act of accepting alone is not a condition of its own.
        if one and one.intent == "consentTerms" and not re.search(r"\b(?:terms|termos)\b", left):
            return None
        if one and two and (one.intent == two.intent or not {one.category, two.category} <= set("DE")):
            return None
    if not one or not two:
        return None
    category = max(one.category, two.category)
    return replace(
        one, intent="compound", category=category, parts=(one, two), nature=NATURE[category],
        join="any" if word in ("or", "ou") else "all", confidence=min(one.confidence, two.confidence) - 0.05,
    )


def direct(base, norm):
    for intent, category, key, expression in RULES:
        if expression.search(norm):
            return make(base, intent, 0.9, category=category, key=key)
    return None


def interpret(raw, *, lang="", extra=(), hints=None):
    """raw: label, type, options, name, autocomplete, placeholder, description, limits."""
    label = " ".join(str(raw.get("label") or "").split())
    norm = normalize(label)
    technical = normalize(re.sub(r"([a-z])([A-Z])", r"\1 \2", re.sub(r"[\[\]_.\-]+", " ", str(raw.get("name") or ""))))
    options = tuple(str(o) for o in raw.get("options") or ())
    base = Question(
        text=label, norm=norm, lang=language_of(label, lang or "en"),
        kind=answer_kind(raw, options), options=options, limits=dict(raw.get("limits") or {}),
        negative=bool(re.search(r"\b(?:not|nao)\b", norm)),
        country=country_key(label),
    )
    if raw.get("type") == "file":
        body = norm + " " + technical
        for key, expression in FILES:
            if re.search(expression, body):
                return replace(base, intent=key, category="A", key=key, kind="file", confidence=0.95, nature="document")
        return replace(base, intent="attachment", category="F", kind="file", confidence=0.3, nature="document")
    # Provider-specific names are exact, so they come before the text rules.
    for name, intent in (hints or {}).items():
        if name == raw.get("name") or name == raw.get("id"):
            return make(base, intent, 0.99)
    auto = str(raw.get("autocomplete") or "").split(" ")[-1]
    if auto in AUTOCOMPLETE and len(norm.split()) <= 8:
        return make(base, AUTOCOMPLETE[auto], 0.97)
    if raw.get("type") == "email":
        return make(base, "email", 0.95)
    if raw.get("type") == "tel" and not re.search(r"emergency|emergencia", norm):
        return make(base, "phone", 0.95)
    if not norm:
        norm = technical or normalize(raw.get("placeholder"))
        base = replace(base, norm=norm, text=raw.get("placeholder") or raw.get("name") or "")
    if len(norm) > 1200:
        norm = norm[:1200]
    many = compound(base, norm, extra)
    if many:
        return many
    # Statements about the person win over any reading that could be inferred.
    personal = next((r for r in RULES if r[1] == "E" and r[3].search(norm)), None)
    if personal and not (personal[0] == "workedHere" and requirements.recognized(norm, extra)):
        if not (personal[0] == "adult" and EXPERIENCE.search(norm)):
            return make(base, personal[0], 0.92)
    for reading in (spoken(base, norm),):
        if reading:
            return reading
    timed = QUANTITY.search(norm) or minimum_of(norm)[0] is not None
    if timed:
        found = experience(base, norm, extra)
        if found:
            return found
    found = direct(base, norm)
    lived = experience(base, norm, extra)
    if lived and (
        not found
        or found.category == "A" and found.intent in ("course", "location", "website", "country", "portfolio", "courses")
        or lived.subjects and found.category in "AD" and EXPERIENCE.search(norm) and lived.confidence >= 0.85
    ):
        return lived
    if found:
        if len(norm.split()) > 25 and found.category == "A":
            found = replace(found, confidence=0.55)
        return found
    if base.kind == "multi" and options and sum(bool(requirements.recognized(fold(o), extra)) for o in options) >= max(2, len(options) // 3):
        return make(base, "skillsSelect", 0.8, category="B", key="")
    subjects = subjects_of(norm, extra)
    if subjects and len(norm.split()) <= 4 and base.kind in ("choice", "yesno", "number", "check"):
        intent = {"number": "skillYears", "choice": "skillLevel"}.get(base.kind, "skillHas")
        return make(base, intent, 0.7, category="B", key="", subjects=subjects, unit="years")
    if technical and technical != norm:
        for expression in (technical,):
            hit = direct(replace(base), expression)
            if hit and hit.category == "A":
                return replace(hit, confidence=0.7)
    if base.kind == "area" and len(norm.split()) >= 3:
        # An open question about something new is answered by context, if authorized.
        return make(base, "open", 0.45, category="F", key="", subjects=subjects)
    return base
