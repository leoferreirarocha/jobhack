registerProfession("business", {
  name: ["Finance & administration", "Finanças e administração"],
  roles:
    "financeiro, financeira, administrativo, administrativa, accounting, accountant, contador, assistente administrativo, financial analyst, office manager",
  hints: "fluxo de caixa, accounting, contas a pagar, orçamento, planilha",
  units: [
    {
      title: ["Reconciliation", "Conciliação"],
      caseA: [
        "The bank and ledger balances differ at month end.",
        "Banco e razão divergem no fim do mês.",
      ],
      caseB: [
        "A payment appears in just one of two reports.",
        "Um pagamento aparece em só um dos relatórios.",
      ],
      answer: [
        "Match references, posting dates and open items.",
        "Concilie referências, datas e itens em aberto.",
      ],
      b: [
        "Post one adjustment for the entire difference.",
        "Lance um ajuste único para toda a diferença.",
      ],
      c: [
        "Accept the balance from the newest export.",
        "Aceite o saldo da exportação mais recente.",
      ],
      why: [
        "Matching individual entries distinguishes timing from errors.",
        "Conferir cada lançamento distingue atrasos de erros.",
      ],
      d: [
        "Matching closing totals validates every individual transaction.",
        "Saldos finais idênticos validam as transações individuais.",
      ],
      e: [
        "The newest export settles timing differences.",
        "A exportação recente resolve diferenças de data.",
      ],
    },
    {
      title: ["Planning", "Planejamento"],
      caseA: [
        "Monthly spending exceeds the approved budget.",
        "A despesa mensal supera o orçamento aprovado.",
      ],
      caseB: [
        "Supplier costs rose while demand fluctuated.",
        "Custos de fornecedores subiram com demanda instável.",
      ],
      answer: [
        "Separate changes in volume from unit cost.",
        "Separe a variação de volume da de custo unitário.",
      ],
      b: [
        "Compare the annual total against a single month.",
        "Compare o total anual com um único mês.",
      ],
      c: [
        "Project the same increase across every line item.",
        "Projete o mesmo aumento sobre todas as rubricas.",
      ],
      why: [
        "Cost and volume have different causes.",
        "Custo e volume têm causas diferentes.",
      ],
      d: [
        "Total spending measures unit cost directly.",
        "A despesa total mede diretamente o custo unitário.",
      ],
      e: [
        "A higher total implies higher unit prices.",
        "Um total maior implica preços unitários maiores.",
      ],
    },
    {
      title: ["Workflow", "Fluxo documental"],
      caseA: [
        "An invoice arrives twice via different channels.",
        "Uma fatura chega duas vezes por canais distintos.",
      ],
      caseB: [
        "Two departments submit the same purchase expense.",
        "Dois setores registram uma mesma despesa de compra.",
      ],
      answer: [
        "Check issuer and document ID before approval.",
        "Confira emissor e identificação antes da aprovação.",
      ],
      b: [
        "Sort requests by the department that sent them.",
        "Ordene pedidos pelo departamento que os enviou.",
      ],
      c: [
        "Process the latest copy under a new internal ID.",
        "Processe a cópia mais recente com novo código.",
      ],
      why: [
        "References let you detect the same charge twice.",
        "Referências permitem detectar uma cobrança em duplicidade.",
      ],
      d: [
        "Different channels indicate separate expenses.",
        "Documentos recebidos por canais diferentes indicam despesas distintas.",
      ],
      e: [
        "A new internal ID proves a new charge.",
        "Novo código interno prova nova cobrança.",
      ],
    },
  ],
});

registerProfession("service", {
  name: ["Sales & customer care", "Vendas e atendimento"],
  roles:
    "customer success, customer service, vendas, vendedor, vendedora, sales, atendimento, recepcionista, receptionist, comercial, account executive",
  hints: "CRM, prospecção, negociação, recepção, hotelaria",
  units: [
    {
      title: ["Discovery", "Diagnóstico"],
      caseA: [
        "A buyer asks for a discount before describing their needs.",
        "O cliente pede desconto antes de explicar a necessidade.",
      ],
      caseB: [
        "A lead asks for your largest package without a use case.",
        "Um contato pede o maior pacote sem explicar o uso.",
      ],
      answer: [
        "Ask about the buyer’s goal and key constraints.",
        "Pergunte pelo resultado desejado e pelas limitações de uso.",
      ],
      b: [
        "Open with the highest discount still available.",
        "Comece com o maior desconto ainda disponível.",
      ],
      c: [
        "Walk through every package in price order.",
        "Mostre todos os pacotes em ordem de preço.",
      ],
      why: [
        "Fit depends on what the buyer needs to accomplish.",
        "A adequação depende do objetivo do cliente.",
      ],
      d: [
        "Price alone identifies the right package.",
        "Preço sozinho define o pacote adequado.",
      ],
      e: [
        "The first request captures every constraint.",
        "O primeiro pedido mostra todas as restrições.",
      ],
    },
    {
      title: ["Expectations", "Expectativas"],
      caseA: [
        "A customer needs a resolution time you cannot verify.",
        "O cliente pede um prazo que você não pode verificar.",
      ],
      caseB: [
        "An upset guest asks for a guarantee before a supplier replies.",
        "Um hóspede exige garantia antes da resposta do fornecedor.",
      ],
      answer: [
        "Agree on a specific time for the next update.",
        "Combine um horário para a próxima atualização.",
      ],
      b: [
        "Promise the typical turnaround as a firm deadline.",
        "Prometa o prazo médio como uma data garantida.",
      ],
      c: [
        "Wait for a complete solution before replying.",
        "Aguarde a solução completa antes de responder.",
      ],
      why: [
        "A reliable update is a promise within your control.",
        "Uma atualização é um compromisso sob seu controle.",
      ],
      d: [
        "A typical turnaround guarantees a deadline.",
        "O prazo médio de atendimento garante a data de entrega.",
      ],
      e: [
        "Silence until resolution reduces uncertainty.",
        "O silêncio até a solução reduz a incerteza.",
      ],
    },
    {
      title: ["Retention", "Retenção"],
      caseA: [
        "Several buyers leave after their first month.",
        "Vários compradores saem após o primeiro mês.",
      ],
      caseB: [
        "New customers cancel just after the first order.",
        "Novos clientes cancelam após o primeiro pedido.",
      ],
      answer: [
        "Review early usage and ask leavers about friction.",
        "Analise o uso inicial e ouça quem cancelou.",
      ],
      b: [
        "Extend a renewal coupon to every existing account.",
        "Ofereça cupom de renovação a todas as contas.",
      ],
      c: [
        "Optimize lead volume in the busiest channel.",
        "Aumente o volume de contatos no canal mais ativo.",
      ],
      why: [
        "Early exits point to specific issues in the first experience.",
        "Saídas precoces sinalizam problemas no primeiro contato.",
      ],
      d: [
        "A discount accepted at renewal reveals why customers leave.",
        "Aceitar um desconto na renovação revela a causa da desistência.",
      ],
      e: [
        "Lead volume shows what made buyers leave.",
        "O volume de contatos explica os cancelamentos.",
      ],
    },
  ],
});

registerProfession("operations", {
  name: ["Operations & skilled trades", "Operações e ofícios"],
  roles:
    "logistics, logística, operações, operations, warehouse, almoxarife, supervisor, manutenção, mecânico, produção, operador, auxiliar de produção",
  hints: "estoque, inventário, expedição, transporte, qualidade, manutenção",
  units: [
    {
      title: ["Stock", "Estoque"],
      caseA: [
        "Physical inventory differs from the system.",
        "O inventário físico diverge do sistema.",
      ],
      caseB: [
        "A bin is empty despite a positive balance.",
        "Uma caixa está vazia apesar do saldo positivo.",
      ],
      answer: [
        "Recount independently and trace recent movements.",
        "Reconte separadamente e rastreie movimentações.",
      ],
      b: [
        "Adjust the balance to match the first count.",
        "Ajuste o saldo para refletir a primeira contagem.",
      ],
      c: [
        "Order enough stock to cover the entire gap.",
        "Reponha de imediato toda a quantidade em falta.",
      ],
      why: [
        "A second count tests the observation before adjustments.",
        "Uma recontagem valida a observação antes de ajustes.",
      ],
      d: [
        "One physical count confirms the amount of missing stock.",
        "Uma primeira contagem comprova a quantidade perdida no estoque.",
      ],
      e: [
        "Reordering reveals the original mistake.",
        "A reposição revela o erro original.",
      ],
    },
    {
      title: ["Capacity", "Capacidade"],
      caseA: [
        "Orders queue at one stage of production.",
        "Pedidos acumulam em uma etapa da produção.",
      ],
      caseB: [
        "Output stalls despite more work entering the line.",
        "A produção estagna apesar do aumento de entradas.",
      ],
      answer: [
        "Measure throughput and waits at each stage.",
        "Meça vazão e espera em cada etapa.",
      ],
      b: [
        "Speed up the first station to feed the queue.",
        "Acelere a estação inicial para alimentar a fila.",
      ],
      c: [
        "Distribute extra shifts evenly across all stations.",
        "Distribua turnos extras igualmente entre as estações.",
      ],
      why: [
        "The bottleneck limits the entire flow.",
        "O gargalo limita todo o fluxo.",
      ],
      d: [
        "Faster intake increases every station’s output.",
        "Uma entrada rápida acelera todas as etapas.",
      ],
      e: [
        "An even allocation targets the slowest step.",
        "Dividir igualmente prioriza a etapa mais lenta.",
      ],
    },
    {
      title: ["Quality", "Qualidade"],
      caseA: [
        "Defects cluster in a recent batch.",
        "Defeitos se concentram em um lote recente.",
      ],
      caseB: [
        "Returns rise for goods made during one shift.",
        "Devoluções sobem para itens feitos em um turno.",
      ],
      answer: [
        "Isolate the lot and compare production records.",
        "Separe o lote e compare os registros de produção.",
      ],
      b: [
        "Compare annual averages across all product lines.",
        "Compare médias anuais de todas as linhas.",
      ],
      c: [
        "Rework every batch before identifying the pattern.",
        "Refaça todos os lotes antes de identificar o padrão.",
      ],
      why: [
        "A batch record helps trace what changed.",
        "O registro do lote ajuda a rastrear mudanças.",
      ],
      d: [
        "Annual averages isolate a single shift.",
        "Médias anuais isolam um turno específico.",
      ],
      e: [
        "Reworking everything identifies the source.",
        "Refazer tudo identifica a origem.",
      ],
    },
  ],
});

registerProfession("people", {
  name: ["People & recruitment", "Pessoas e recrutamento"],
  roles:
    "recruiter, recrutador, recrutadora, talent acquisition, RH, human resources, recursos humanos, HR analyst",
  hints: "recrutamento, seleção, onboarding, folha de pagamento",
  units: [
    {
      title: ["Selection", "Seleção"],
      caseA: [
        "Interviewers score personal impressions differently.",
        "Entrevistadores julgam impressões pessoais de modo distinto.",
      ],
      caseB: [
        "A panel cannot explain why two candidates ranked differently.",
        "O painel não explica a classificação de duas pessoas.",
      ],
      answer: [
        "Compare job-related examples under one rubric.",
        "Compare exemplos da função sob critérios comuns.",
      ],
      b: [
        "Rank by overall rapport after an open conversation.",
        "Ordene por afinidade após uma conversa aberta.",
      ],
      c: [
        "Adopt the most senior interviewer’s ranking.",
        "Adote a ordem de quem tem mais experiência.",
      ],
      why: [
        "A common rubric ties the decision to job evidence.",
        "Critérios comuns ligam a decisão às evidências da função.",
      ],
      d: [
        "Rapport measures job performance directly.",
        "Afinidade mede diretamente o desempenho profissional.",
      ],
      e: [
        "Seniority makes ratings comparable by default.",
        "Experiência garante notas comparáveis por padrão.",
      ],
    },
    {
      title: ["Onboarding", "Integração"],
      caseA: [
        "New hires wait days for basic resources.",
        "Novas pessoas aguardam dias por recursos básicos.",
      ],
      caseB: [
        "Multiple starters miss the first task for lack of access.",
        "Vários novatos perdem a primeira tarefa por falta de acesso.",
      ],
      answer: [
        "Assign owners and check readiness before day one.",
        "Defina responsáveis e confira tudo antes da entrada.",
      ],
      b: [
        "Extend orientation until requests are processed.",
        "Estenda a integração até processarem os pedidos.",
      ],
      c: [
        "Add a detailed FAQ about delays to welcome emails.",
        "Inclua dúvidas sobre atrasos na mensagem de chegada.",
      ],
      why: [
        "Prerequisites are easier to resolve before someone is blocked.",
        "Antecipar dependências evita atrasos no início.",
      ],
      d: [
        "An extra day of orientation resolves resource and access delays.",
        "Uma integração longa resolve acessos ausentes.",
      ],
      e: [
        "Written instructions guarantee resource readiness.",
        "Instruções escritas garantem recursos disponíveis.",
      ],
    },
    {
      title: ["Recruiting funnel", "Funil seletivo"],
      caseA: [
        "Candidates disappear between interview rounds.",
        "Candidatos somem entre etapas de entrevista.",
      ],
      caseB: [
        "Applicants withdraw most often after the work sample.",
        "As desistências se concentram após o teste prático.",
      ],
      answer: [
        "Check stage delays and ask about withdrawal reasons.",
        "Meça atrasos por etapa e ouça quem desistiu.",
      ],
      b: [
        "Increase sourcing volume across every channel.",
        "Aumente a captação em todos os canais.",
      ],
      c: [
        "Focus solely on time until the first interview.",
        "Foque só no tempo até a primeira entrevista.",
      ],
      why: [
        "Stage evidence identifies where and why people drop out.",
        "Os dados por etapa ajudam a localizar e entender desistências.",
      ],
      d: [
        "Higher applicant volumes explain withdrawal at each stage.",
        "O volume de candidatos explica o motivo das desistências na etapa.",
      ],
      e: [
        "First response time isolates later delays.",
        "O prazo inicial isola atrasos posteriores.",
      ],
    },
  ],
});

registerProfession("general", {
  name: ["Transferable skills", "Competências gerais"],
  roles: "assistant, auxiliar, assistente, trainee",
  hints: "organização, planejamento, communication",
  units: [
    {
      title: ["Priorities", "Prioridades"],
      caseA: [
        "Two commitments compete for the same afternoon.",
        "Dois compromissos disputam a mesma tarde.",
      ],
      caseB: [
        "An urgent request conflicts with a prior deadline.",
        "Um pedido urgente coincide com um prazo já combinado.",
      ],
      answer: [
        "Clarify impact and negotiate the sequence.",
        "Esclareça o impacto e negocie a sequência.",
      ],
      b: [
        "Take the newest request as the top priority.",
        "Trate o pedido mais recente como prioridade.",
      ],
      c: [
        "Start both and communicate only after finishing.",
        "Inicie ambos e avise apenas após concluir.",
      ],
      why: [
        "Clear priorities help others plan for delays.",
        "Prioridades claras ajudam todos a planejar atrasos.",
      ],
      d: [
        "The latest request carries the highest impact.",
        "O pedido mais recente traz o maior impacto para a equipe.",
      ],
      e: [
        "Simultaneous starts prevent schedule conflicts.",
        "Começar junto evita conflitos de agenda.",
      ],
    },
    {
      title: ["Teamwork", "Colaboração"],
      caseA: [
        "A handoff leaves the next person unsure what is due.",
        "O repasse deixa dúvidas sobre a próxima entrega.",
      ],
      caseB: [
        "Your colleague is waiting on an unclear assignment.",
        "Um colega aguarda uma tarefa pouco clara.",
      ],
      answer: [
        "Agree on an owner, result and due date.",
        "Defina quem entrega o quê e até quando.",
      ],
      b: [
        "Forward the original thread to the whole team.",
        "Encaminhe a conversa original a toda a equipe.",
      ],
      c: [
        "Send a weekly summary of all completed work.",
        "Envie um resumo semanal de todo trabalho concluído.",
      ],
      why: [
        "A shared definition of done prevents gaps.",
        "Um critério comum de entrega evita lacunas.",
      ],
      d: [
        "Forwarding a thread assigns clear ownership.",
        "Encaminhar a conversa define o responsável.",
      ],
      e: [
        "A list of past tasks specifies the next handoff.",
        "Uma lista passada define o próximo repasse.",
      ],
    },
    {
      title: ["Learning", "Aprendizagem"],
      caseA: [
        "A new task has unfamiliar quality standards.",
        "Uma tarefa nova tem padrões de qualidade desconhecidos.",
      ],
      caseB: [
        "Feedback arrives too late to adjust a large delivery.",
        "A avaliação chega tarde para ajustar uma entrega grande.",
      ],
      answer: [
        "Review a small sample against a reference early.",
        "Valide uma amostra inicial com uma referência.",
      ],
      b: [
        "Finish the full batch and request one review.",
        "Conclua o lote completo e peça uma revisão.",
      ],
      c: [
        "Allocate more time using the usual approach.",
        "Reserve mais tempo mantendo a abordagem habitual.",
      ],
      why: [
        "Early review limits costly rework.",
        "Avaliação antecipada limita o retrabalho.",
      ],
      d: [
        "More time clarifies an unfamiliar standard.",
        "Mais tempo esclarece um padrão desconhecido.",
      ],
      e: [
        "One final review prevents all early mistakes.",
        "Uma revisão final evita todos os erros iniciais.",
      ],
    },
  ],
});
