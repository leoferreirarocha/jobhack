registerProfession("education", {
  name: ["Education & training", "Educação e ensino"],
  roles:
    "teacher, professor, professora, docente, educator, educador, pedagogo, instrutor, instructor, tutor, pedagoga",
  hints: "pedagogia, classroom, BNCC, lesson plan, didática, ensino, escola",
  units: [
    {
      title: ["Learning goals", "Objetivos de aprendizagem"],
      caseA: [
        "Students recall a rule but cannot apply it.",
        "A turma lembra a regra, mas não consegue aplicá-la.",
      ],
      caseB: [
        "Learners copy a worked example but freeze when the numbers change.",
        "Os alunos repetem o exemplo, mas travam quando os números mudam.",
      ],
      answer: [
        "Ask for a solution to an unfamiliar example.",
        "Peça a resolução de um exemplo inédito.",
      ],
      b: [
        "Repeat the definition from memory in pairs.",
        "Repita a definição de memória em duplas.",
      ],
      c: [
        "Time a second attempt at the same worksheet.",
        "Cronometre uma segunda tentativa da mesma lista.",
      ],
      why: [
        "A new context tests transfer beyond recall.",
        "Um novo contexto testa a aplicação além da memória.",
      ],
      d: [
        "Faster recall shows the learner can use the rule.",
        "Recordar com mais rapidez comprova o domínio da aplicação.",
      ],
      e: [
        "An unfamiliar format measures only speed.",
        "Um formato novo mede apenas velocidade.",
      ],
    },
    {
      title: ["Assessment", "Avaliação"],
      caseA: [
        "Two teachers assign very different marks to the same essay.",
        "Dois docentes dão notas muito diferentes à mesma redação.",
      ],
      caseB: [
        "A practical exam gets inconsistent scores across campuses.",
        "Uma prova prática recebe notas inconsistentes entre unidades.",
      ],
      answer: [
        "Score sample work together with shared criteria.",
        "Avaliem exemplos juntos com critérios comuns.",
      ],
      b: [
        "Use the average score from the previous class.",
        "Usem a média de notas da turma anterior.",
      ],
      c: [
        "Standardize the time each assessor spends reading.",
        "Padronizem o tempo de leitura de cada avaliador.",
      ],
      why: [
        "Calibration makes differences in judgment visible.",
        "A calibração revela diferenças de julgamento.",
      ],
      d: [
        "The class average resolves differences in marking.",
        "A média da turma resolve diferenças na correção.",
      ],
      e: [
        "Equal review time implies equally strict grading.",
        "Tempos iguais garantem o mesmo rigor.",
      ],
    },
    {
      title: ["Participation", "Participação"],
      caseA: [
        "Only three voices dominate every class discussion.",
        "Três vozes dominam todo debate da turma.",
      ],
      caseB: [
        "You need input from quiet students before moving on.",
        "Você precisa ouvir alunos mais quietos antes de avançar.",
      ],
      answer: [
        "Ask each learner for one short answer first.",
        "Colete antes uma resposta individual curta.",
      ],
      b: [
        "Have the usual speakers summarize group opinion.",
        "Peça aos porta-vozes habituais um resumo do grupo.",
      ],
      c: [
        "Add extra time for volunteers to raise questions.",
        "Dê mais tempo para perguntas voluntárias.",
      ],
      why: [
        "Independent responses reveal more of the class.",
        "Respostas individuais dão visibilidade ao restante da turma.",
      ],
      d: [
        "Volunteers reflect the views of quieter peers.",
        "A opinião dos voluntários representa os colegas mais quietos.",
      ],
      e: [
        "A longer debate makes each view equally visible.",
        "Um debate longo expõe igualmente todas as opiniões.",
      ],
    },
  ],
});

registerProfession("law", {
  name: ["Law & legal operations", "Direito e operações jurídicas"],
  roles:
    "lawyer, advogado, advogada, jurídico, jurídica, paralegal, counsel, legal analyst, legal assistant",
  hints: "direito, OAB, contracts, contencioso, jurisprudência",
  units: [
    {
      title: ["Case files", "Organização processual"],
      caseA: [
        "Two signed exhibits give different event dates.",
        "Dois anexos assinados indicam datas divergentes.",
      ],
      caseB: [
        "An interview contradicts a date in the case file.",
        "Uma entrevista contradiz uma data nos autos.",
      ],
      answer: [
        "Log both sources and flag the dates for review.",
        "Registre as duas fontes e destaque o conflito.",
      ],
      b: [
        "Use the date repeated most often in the summary.",
        "Adote a data mais frequente no resumo do caso.",
      ],
      c: [
        "Adopt the date in the most recent document.",
        "Adote a data no documento mais recente.",
      ],
      why: [
        "A traceable chronology preserves unresolved facts.",
        "Uma cronologia rastreável preserva fatos em aberto.",
      ],
      d: [
        "Later reports settle which account is accurate.",
        "Relatos recentes resolvem versões conflitantes.",
      ],
      e: [
        "Repeated statements are independent verification.",
        "Repetições de um relato são confirmações independentes.",
      ],
    },
    {
      title: ["Contract review", "Revisão contratual"],
      caseA: [
        "Two versions of a clause circulate before a meeting.",
        "Duas versões de uma cláusula circulam antes da reunião.",
      ],
      caseB: [
        "A counterparty sends a clean draft after negotiation.",
        "A outra parte envia uma minuta limpa após a negociação.",
      ],
      answer: [
        "Compare edits against the last agreed draft.",
        "Confira mudanças contra a última minuta acordada.",
      ],
      b: [
        "Review only paragraphs flagged in the cover note.",
        "Revise apenas os trechos citados na mensagem.",
      ],
      c: [
        "Use file modification dates to infer approvals.",
        "Use as datas dos arquivos para inferir aprovações.",
      ],
      why: [
        "A reference copy reveals unmarked revisions.",
        "A versão de referência revela revisões sem marcação.",
      ],
      d: [
        "The most recent file reflects joint approval.",
        "A versão mais recente do arquivo reflete aprovação conjunta.",
      ],
      e: [
        "A clean draft contains only agreed changes.",
        "Uma minuta limpa contém só alterações acordadas.",
      ],
    },
    {
      title: ["Source review", "Pesquisa jurídica"],
      caseA: [
        "A quoted passage lacks its original context.",
        "Um trecho citado está fora do contexto original.",
      ],
      caseB: [
        "A briefing relies on a third-party summary of a decision.",
        "Um parecer interno usa um resumo de terceiros de uma decisão.",
      ],
      answer: [
        "Read the original text and record its scope.",
        "Leia o texto original e registre seu alcance.",
      ],
      b: [
        "Compare the quote with several secondary digests.",
        "Compare a citação com diversos resumos secundários.",
      ],
      c: [
        "Prioritize the commentary with the most citations.",
        "Priorize o comentário com maior número de citações.",
      ],
      why: [
        "Primary context can change the meaning of a quote.",
        "O contexto original pode mudar o sentido da citação.",
      ],
      d: [
        "Frequent citation confirms the intended scope.",
        "Citações frequentes comprovam o alcance pretendido.",
      ],
      e: [
        "Agreement across summaries restores missing context.",
        "O consenso entre resumos recupera o contexto ausente.",
      ],
    },
  ],
});

registerProfession("science", {
  name: ["Science & research", "Ciências e pesquisa"],
  roles:
    "researcher, cientista, pesquisador, pesquisadora, research assistant, research fellow, biólogo, geólogo, físico, químico",
  hints:
    "pesquisa científica, estatística, peer review, metodologia, publicações",
  units: [
    {
      title: ["Sampling", "Amostragem"],
      caseA: [
        "A city survey includes just one district.",
        "Uma pesquisa municipal só ouviu um bairro.",
      ],
      caseB: [
        "A national study only recruits in the capital.",
        "Um estudo nacional recruta apenas na capital.",
      ],
      answer: [
        "Recruit from the full range of target groups.",
        "Amplie a coleta entre os grupos de interesse.",
      ],
      b: [
        "Double the sample in the original location.",
        "Dobre a amostra dentro do local inicial.",
      ],
      c: [
        "Increase the number of items on the questionnaire.",
        "Aumente o número de itens do questionário.",
      ],
      why: [
        "More observations cannot fix missing groups.",
        "Mais observações não corrigem grupos ausentes.",
      ],
      d: [
        "Sample size matters more than coverage here.",
        "O tamanho pesa mais que a cobertura neste caso.",
      ],
      e: [
        "Location bias fades with repeated local interviews.",
        "O viés local cai ao repetir entrevistas na região.",
      ],
    },
    {
      title: ["Reproducibility", "Reprodutibilidade"],
      caseA: [
        "A colleague cannot reproduce a published chart.",
        "Uma colega não reproduz o gráfico publicado.",
      ],
      caseB: [
        "Two teams report different results from the same survey.",
        "Duas equipes obtêm resultados distintos da mesma pesquisa.",
      ],
      answer: [
        "Check input versions and each step of the analysis.",
        "Compare versões dos dados e transformações.",
      ],
      b: [
        "Align the final chart scales before comparing.",
        "Padronize as escalas dos gráficos antes de comparar.",
      ],
      c: [
        "Use the most recent output as a new baseline.",
        "Use o resultado mais recente como nova referência.",
      ],
      why: [
        "Tracing intermediate outputs isolates the divergence.",
        "Resultados intermediários localizam a divergência.",
      ],
      d: [
        "A common scale guarantees identical calculations.",
        "Uma mesma escala visual garante cálculos equivalentes.",
      ],
      e: [
        "The latest report verifies all previous steps.",
        "O relatório recente valida cada etapa anterior.",
      ],
    },
    {
      title: ["Inference", "Inferência"],
      caseA: [
        "A trend started months before the program launch.",
        "Uma tendência começou meses antes do lançamento do programa.",
      ],
      caseB: [
        "A comparison group improved just as much as participants.",
        "Um grupo de comparação melhorou tanto quanto os participantes.",
      ],
      answer: [
        "Test other causes before attributing the observed gains.",
        "Teste explicações alternativas antes de atribuir impacto.",
      ],
      b: [
        "Base the estimate on participants after launch.",
        "Estime usando apenas participantes após o lançamento.",
      ],
      c: [
        "Report the total increase as a program effect.",
        "Atribua o aumento total ao efeito do programa.",
      ],
      why: [
        "A shared trend can mimic a treatment effect.",
        "Uma tendência comum pode simular efeito da intervenção.",
      ],
      d: [
        "Larger gains rule out outside influences.",
        "Ganhos maiores descartam a influência de fatores externos.",
      ],
      e: [
        "Any improvement after launch identifies its cause.",
        "Toda melhora após o início revela a causa.",
      ],
    },
  ],
});

registerProfession("care", {
  name: ["Health service coordination", "Gestão e atendimento em saúde"],
  roles:
    "enfermagem, enfermeiro, enfermeira, clínica, saúde, hospital, care coordinator, nurse, healthcare, clinic",
  hints: "acolhimento, agendamento, prontuário, recepção hospitalar",
  units: [
    {
      title: ["Scheduling", "Agenda"],
      caseA: [
        "A clinic has two bookings for one slot.",
        "Uma clínica tem duas reservas no mesmo horário.",
      ],
      caseB: [
        "Two departments reserved the same consultation room.",
        "Dois setores reservaram a mesma sala de consulta.",
      ],
      answer: [
        "Check confirmed slots and offer a choice of times.",
        "Confira as reservas e ofereça opções de horário.",
      ],
      b: [
        "Keep both appointments without contacting anyone.",
        "Mantenha os dois horários sem avisar ninguém.",
      ],
      c: [
        "Automatically cancel the more recent request.",
        "Cancele automaticamente o pedido mais recente.",
      ],
      why: [
        "Coordinated alternatives preserve confirmed commitments.",
        "Alternativas coordenadas preservam os acordos confirmados.",
      ],
      d: [
        "The most recent request takes priority over confirmed slots.",
        "O pedido mais recente tem prioridade sobre reservas anteriores.",
      ],
      e: [
        "Silently moving bookings prevents conflicts.",
        "Trocar reservas em silêncio evita conflitos.",
      ],
    },
    {
      title: ["Communication", "Comunicação"],
      caseA: [
        "Visitors keep getting lost on the same floor.",
        "Visitantes se perdem sempre no mesmo andar.",
      ],
      caseB: [
        "A patient misunderstands the check-in instructions.",
        "Um paciente não entende as orientações da recepção.",
      ],
      answer: [
        "Give simple directions and check what was understood.",
        "Oriente em linguagem simples e confira a compreensão.",
      ],
      b: [
        "Repeat the same department codes more slowly.",
        "Repita os códigos dos setores mais devagar.",
      ],
      c: [
        "Hand out a directory of every department.",
        "Entregue uma lista de todos os departamentos.",
      ],
      why: [
        "Checking comprehension catches misunderstandings early.",
        "Conferir compreensão revela enganos a tempo.",
      ],
      d: [
        "Repeating the same directions confirms understanding.",
        "Repetir a orientação confirma o entendimento da mensagem.",
      ],
      e: [
        "A complete directory confirms comprehension.",
        "Uma lista completa confirma a compreensão.",
      ],
    },
    {
      title: ["Service flow", "Fluxo de atendimento"],
      caseA: [
        "Registration queues spike after lunch.",
        "As filas do cadastro crescem após o almoço.",
      ],
      caseB: [
        "Reception waits rise after a change of shifts.",
        "A espera aumenta após a troca de turnos.",
      ],
      answer: [
        "Compare arrivals and service times by interval.",
        "Compare chegadas e tempo de atendimento por faixa horária.",
      ],
      b: [
        "Use monthly volume to assign one fixed schedule.",
        "Use o volume mensal para definir uma escala fixa.",
      ],
      c: [
        "Time the final checkout step across the whole day.",
        "Cronometre só a etapa de saída ao longo do dia.",
      ],
      why: [
        "A daily average hides concentrated peaks.",
        "Uma média diária esconde picos de demanda.",
      ],
      d: [
        "Monthly volume identifies the busiest minute.",
        "O volume mensal identifica o minuto mais cheio.",
      ],
      e: [
        "A daily mean captures every peak.",
        "A média diária captura todos os picos.",
      ],
    },
  ],
});
