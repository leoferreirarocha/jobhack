// Interviews are practice scenarios, never a claim about an employer's interview process.
let bossJob = null;
const tierNames = () => [
  L("Warm-up", "Aquecimento"),
  L("Specialist", "Especialista"),
  L("Lead", "Liderança"),
  L("Final boss", "Chefe final"),
];
function levelsPanel(job = null) {
  bossJob = job;
  modal(
    L("Interview arena", "Arena de entrevista"),
    `<div class="stack">
 <div class="pathHeader">${avatar({ avatar: job ? "fox" : "bot", tint: "gold" })}<div><span>${esc(job?.company || L("PRACTICE", "TREINO"))}</span><h2>${esc(job?.title || L("Choose a level", "Escolha o nível"))}</h2></div></div>
 ${
   job
     ? `<div class="chips">${(job.tags || [])
         .slice(0, 6)
         .map((k) => badge(k))
         .join("")}</div>`
     : ""
 }
 <small>${job ? L("Practice based on this posting. These are fictional questions.", "Treino baseado no anúncio. As perguntas são fictícias.") : L("Open a listing for a custom boss. Each match has three rounds.", "Abra uma vaga para um chefe personalizado. Cada duelo tem três rodadas.")}</small>
 <div class="tierList">${tierNames()
   .map(
     (name, i) =>
       `<button class="tier" data-action="tier" data-id="${i + 1}"><strong>0${i + 1}</strong><span>${name}<small>${i + 2} ${L("choices per question", "opções por pergunta")}</small>${state.progress.paths[i ? "duel_" + (i + 1) : "practice"] ? "✓" : glyph("trophy")}</button>`,
   )
   .join("")}</div>
 ${job ? btn("detail", L("Back to listing", "Voltar à vaga"), "arrow-right", "", job.id) : btn("nav", t("Find jobs"), "search", "", "explore")}</div>`,
  );
}
function fieldCase(j) {
  const roles = [
    [/qa\b|quality|test|sdet|qualidade/i, "qa"],
    [/unity|game|jogo|unreal|godot|level design|designer de fases/i, "games"],
    [/analyt|dados|data|business intelligence/i, "data"],
    [/help.?desk|support|suporte|service desk/i, "support"],
    [
      /engineer|developer|programador|engenh|desenvolv|devops|back.end/i,
      "code",
    ],
  ];
  const key = roles.find(([rx]) => rx.test(j.title))?.[1];
  return key;
}
function expertCase(key) {
  return {
    code: [
      L(
        "Requests time out during a rollout. The database looks healthy. What would isolate the change with the least customer impact?",
        "Requisições expiram durante uma atualização. O banco parece saudável. Como isolar a mudança com o menor impacto?",
      ),
      L(
        "Limit exposure and compare traces from similar requests on both versions.",
        "Limitar a exposição e comparar rastros de pedidos similares nas duas versões.",
      ),
      L(
        "Increase all timeouts and compare successful responses tomorrow.",
        "Aumentar todos os limites de tempo e comparar os sucessos amanhã.",
      ),
      L(
        "Double the instance count before measuring the two versions.",
        "Dobrar o número de instâncias antes de medir as duas versões.",
      ),
      L(
        "Compare total CPU this week with last week.",
        "Comparar o uso total de CPU desta semana com a anterior.",
      ),
      L(
        "Use the database median to rule out slow queries.",
        "Usar a mediana do banco para descartar consultas lentas.",
      ),
      L(
        "A limited rollout bounds the impact. Comparable traces help distinguish a regression from a different traffic mix.",
        "Limitar a atualização reduz o impacto. Rastros comparáveis ajudam a separar uma regressão de uma mudança no tráfego.",
      ),
    ],
    games: [
      L(
        "After a tutorial update, more players finish it but fewer return the next day. A new acquisition campaign also began. What should you test?",
        "Com o novo tutorial, mais jogadores concluem a etapa e menos voltam no dia seguinte. Uma campanha começou junto. Como investigar?",
      ),
      L(
        "Randomize both versions within each acquisition channel and track completion and next-day return.",
        "Sortear versões por canal de aquisição e medir conclusão e retorno no dia seguinte.",
      ),
      L(
        "Compare only returning players who finished the tutorial.",
        "Comparar apenas quem concluiu o tutorial e voltou.",
      ),
      L(
        "Compare this month's total sessions with last month's.",
        "Comparar o total de sessões do mês com o mês anterior.",
      ),
      L(
        "Use time to complete the tutorial as the only success measure.",
        "Usar apenas o tempo de conclusão como medida de sucesso.",
      ),
      L(
        "Give all paid traffic the new version and organic traffic the old one.",
        "Mostrar a versão nova ao tráfego pago e a antiga ao orgânico.",
      ),
      L(
        "The channel can change who enters the game. Random assignment within each channel separates that effect from the design change.",
        "O canal pode mudar o perfil de quem entra. Sortear as versões em cada canal separa esse efeito da alteração no design.",
      ),
    ],
    qa: [
      L(
        "Checkout sometimes records two orders after a delayed reply. Which regression test most directly covers this risk?",
        "Uma resposta atrasada às vezes gera dois pedidos. Qual teste de regressão cobre melhor esse risco?",
      ),
      L(
        "Delay the reply after commit, retry the same request and verify one persisted order and charge.",
        "Atrasar a resposta após gravar, repetir o pedido e verificar um registro e uma cobrança.",
      ),
      L(
        "Run two successful checkouts with different customer IDs.",
        "Fazer duas compras bem-sucedidas com clientes diferentes.",
      ),
      L(
        "Retry a failed validation before the order is written.",
        "Repetir uma validação que falhou antes de gravar o pedido.",
      ),
      L(
        "Check the response code of the retry alone.",
        "Conferir apenas o código da resposta à segunda tentativa.",
      ),
      L(
        "Measure the number of confirmation dialogs during a normal checkout.",
        "Contar as confirmações visuais durante uma compra normal.",
      ),
      L(
        "A lost reply after the first write creates the ambiguity. Verify the business effects independently of the UI.",
        "O risco aparece quando a gravação ocorreu e a resposta se perdeu. Confira os efeitos da transação independentemente da interface.",
      ),
    ],
    data: [
      L(
        "Revenue rises 18% after joining orders to line items while order count is stable. What do you inspect first?",
        "A receita sobe 18% após juntar pedidos e itens. O número de pedidos é estável. Por onde começar?",
      ),
      L(
        "Compare totals per order before and after the join and check duplicate order IDs.",
        "Comparar os totais por pedido antes e depois da junção e conferir IDs repetidos.",
      ),
      L(
        "Sum only distinct amounts in the joined table.",
        "Somar apenas os valores monetários distintos após a junção.",
      ),
      L(
        "Exclude the highest-value orders and recalculate.",
        "Excluir os maiores pedidos e recalcular.",
      ),
      L(
        "Compare the dashboard refresh time with last week.",
        "Comparar o horário de atualização do painel com o da semana anterior.",
      ),
      L(
        "Treat unchanged unique order counts as proof the total is correct.",
        "Considerar a contagem de pedidos únicos como garantia do valor total.",
      ),
      L(
        "One order can have several items. The join may repeat order-level revenue even when distinct counts stay constant.",
        "Um pedido pode ter vários itens. A junção pode repetir o valor total mesmo sem alterar a contagem de pedidos distintos.",
      ),
    ],
    support: [
      L(
        "After a software update, one office loses access to a shared service. What will narrow the cause quickly?",
        "Após uma atualização, um escritório perde acesso a um serviço compartilhado. Como delimitar a causa rapidamente?",
      ),
      L(
        "Compare affected and working sites on the same version, record errors and check service status.",
        "Comparar locais na mesma versão, registrar os erros e conferir o estado do serviço.",
      ),
      L(
        "Roll back every office before checking the affected versions.",
        "Reverter todos os escritórios antes de verificar as versões afetadas.",
      ),
      L(
        "Reset all accounts for that office at once.",
        "Redefinir todas as contas do escritório de uma vez.",
      ),
      L(
        "Use one successful test at headquarters to close the incident.",
        "Encerrar o incidente após um teste bem-sucedido na sede.",
      ),
      L(
        "Reinstall the application across the whole site before collecting diagnostics.",
        "Reinstalar o aplicativo em todo o escritório antes de coletar dados.",
      ),
      L(
        "A working site on the same version provides a comparison without disrupting other offices.",
        "Um local funcional na mesma versão permite comparar condições sem interromper os demais escritórios.",
      ),
    ],
  }[key];
}
function interview(tier, j) {
  const org = j?.company || L("your team", "sua equipe");
  const role = j?.title || L("this role", "este cargo");
  const point =
    j?.common?.[0] ||
    j?.tags?.[0] ||
    L("a key requirement", "um requisito importante");
  const gap =
    j?.gaps?.[0] || j?.tags?.[1] || L("a new tool", "uma nova ferramenta");
  const pool = [
    [
      [
        L(
          "Which example best demonstrates your contribution?",
          "Qual exemplo demonstra melhor sua contribuição?",
        ),
        L(
          "Explain a real action you took and how you checked its effect.",
          "Explique uma ação real sua e como verificou o efeito.",
        ),
        L(
          "Read every tool from the listing.",
          "Leia todas as ferramentas da vaga.",
        ),
        L(
          "An example makes your part observable.",
          "Um exemplo deixa clara a sua participação.",
        ),
      ],
      [
        L(
          "How would you discuss a skill you are still learning?",
          "Como explicaria uma habilidade que ainda está aprendendo?",
        ),
        L(
          "Explain your limits, a nearby skill and how you would practice.",
          "Explique seu limite, uma habilidade relacionada e como treinaria.",
        ),
        L(
          "Use a job title as proof of proficiency.",
          "Use um cargo como prova de domínio.",
        ),
        L(
          "Give a truthful account of your experience.",
          "Descreva a experiência com precisão.",
        ),
      ],
      [
        L(
          "What would you ask the hiring manager first?",
          "O que perguntaria primeiro à liderança?",
        ),
        L(
          "Which result would signal a good first month?",
          "Que resultado indicaria um bom primeiro mês?",
        ),
        L(
          "Could you repeat the entire posting?",
          "Poderia repetir todo o anúncio?",
        ),
        L(
          "A concrete outcome clarifies expectations.",
          "Um resultado concreto esclarece expectativas.",
        ),
      ],
    ],
    [
      [
        L(
          "Which example would you use to explain a difficult delivery?",
          "Que exemplo usaria para explicar uma entrega difícil?",
        ),
        L(
          "Describe a constraint, your decision and the result you verified.",
          "Descreva uma restrição, a sua decisão e o resultado verificado.",
        ),
        L(
          "Describe every planning meeting in order.",
          "Descreva todas as reuniões em ordem.",
        ),
        L(
          "Present the team result without explaining your part.",
          "Mostre o resultado do grupo sem explicar seu papel.",
        ),
        L(
          "The interviewer needs to distinguish your decisions from the wider team effort.",
          "É importante distinguir suas decisões do esforço coletivo.",
        ),
      ],
      [
        L(
          "You have used it in class only. What is the clearest answer?",
          "Você só usou isso em aula. Qual é a resposta mais precisa?",
        ),
        L(
          "Say where you used it, show the exercise and name what you would validate at work.",
          "Diga onde usou, apresente o exercício e o que validaria no trabalho.",
        ),
        L(
          "Quote the time since first hearing about it.",
          "Cite o tempo desde que ouviu falar do tema.",
        ),
        L(
          "List other tools and avoid mentioning the setting.",
          "Liste outras ferramentas e omita o contexto.",
        ),
        L(
          "A concrete example keeps the scope of your experience clear.",
          "Um exemplo concreto delimita o alcance da experiência.",
        ),
      ],
      [
        L(
          "How would you clarify an ambiguous request?",
          "Como esclarecer um pedido ambíguo?",
        ),
        L(
          "Ask for an example, a counterexample and an acceptance check.",
          "Peça exemplo, contraexemplo e um critério de aceite.",
        ),
        L(
          "Choose the cheapest interpretation before speaking to users.",
          "Escolha a interpretação mais barata antes de falar com usuários.",
        ),
        L(
          "Schedule a recurring meeting without a success criterion.",
          "Agende reuniões sem definir sucesso.",
        ),
        L(
          "An acceptance check turns assumptions into testable expectations.",
          "Um critério de aceite permite testar as expectativas.",
        ),
      ],
    ],
    [
      [
        L(
          "A release is late. What proposal protects the most important outcome?",
          "Uma entrega está atrasada. Que proposta preserva o resultado mais importante?",
        ),
        L(
          "Agree on minimum scope, critical checks and an owner for remaining risk.",
          "Combine escopo mínimo, verificações críticas e responsável pelo risco residual.",
        ),
        L(
          "Drop all checks to recover the promised date.",
          "Remova todas as verificações para manter a data.",
        ),
        L(
          "Add people without identifying the bottleneck.",
          "Adicione pessoas sem identificar o gargalo.",
        ),
        L(
          "Move the date privately and defer the discussion.",
          "Mude a data em particular e adie a conversa.",
        ),
        L(
          "Make scope and risk explicit to people who own the decision.",
          "Deixe o escopo e os riscos claros para quem decide.",
        ),
      ],
      [
        L(
          "A teammate disputes your proposed approach. How do you decide?",
          "Alguém contesta sua abordagem. Como decidir?",
        ),
        L(
          "Define the trade-off together and run a small reversible trial.",
          "Definam o que está em jogo e executem um teste pequeno e reversível.",
        ),
        L(
          "Vote on the solution before defining criteria.",
          "Votem antes de definir critérios.",
        ),
        L("Compare unrelated past projects.", "Comparem projetos sem relação."),
        L(
          "Adopt both proposals indefinitely.",
          "Mantenham as duas propostas indefinidamente.",
        ),
        L(
          "Shared criteria make the disagreement measurable.",
          "Critérios comuns tornam a divergência mensurável.",
        ),
      ],
      [
        L(
          "What belongs in the first progress update after a missed goal?",
          "O que incluir na primeira atualização após perder uma meta?",
        ),
        L(
          "Observed gap, known impact, next check and responsible person.",
          "Desvio observado, impacto conhecido, próxima verificação e responsável.",
        ),
        L(
          "A precise recovery date without validating dependencies.",
          "Data exata de recuperação sem validar dependências.",
        ),
        L(
          "A timeline of every internal chat.",
          "Cronologia de todas as conversas.",
        ),
        L(
          "Wait until every root cause is proven.",
          "Esperar até provar todas as causas.",
        ),
        L(
          "An early update lets others act on known facts.",
          "Uma comunicação cedo permite que outros ajam com os fatos disponíveis.",
        ),
      ],
    ],
    [
      [
        L(
          "A metric improved 12% after your change. A campaign started the same day. What can you defend?",
          "Uma métrica melhorou 12% após sua mudança. Uma campanha começou no mesmo dia. O que pode defender?",
        ),
        L(
          "Report the observation, name the confounder and propose a concurrent comparison.",
          "Relate a observação, a possível influência da campanha e uma comparação simultânea.",
        ),
        L(
          "Take credit for the full gain because the dates align.",
          "Atribua todo o ganho à entrega pela coincidência de datas.",
        ),
        L(
          "Split the gain equally between both interventions.",
          "Divida o ganho igualmente entre as intervenções.",
        ),
        L(
          "Compare only the best-performing segment.",
          "Compare só o segmento com melhor desempenho.",
        ),
        L(
          "Report a longer time series as conclusive proof.",
          "Trate uma série histórica maior como prova conclusiva.",
        ),
        L(
          "Timing alone cannot isolate a causal effect.",
          "A coincidência de datas não isola um efeito causal.",
        ),
      ],
      [
        L(
          "A pilot improved average completion but worsened the slowest 5%. What do you recommend?",
          "Um piloto melhorou a média mas piorou os 5% mais lentos. O que recomendar?",
        ),
        L(
          "Review affected users and guardrails, then stage a reversible rollout if safe.",
          "Analise os usuários afetados e os limites combinados, depois avalie uma expansão gradual e reversível.",
        ),
        L(
          "Release everywhere because the mean improved.",
          "Libere para todos porque a média melhorou.",
        ),
        L(
          "Remove the slowest users from the report.",
          "Remova os usuários mais lentos do relatório.",
        ),
        L(
          "Reject any future trial of this idea.",
          "Descarte qualquer novo teste dessa ideia.",
        ),
        L(
          "Change the success threshold after seeing the result.",
          "Altere o critério de sucesso após ver o resultado.",
        ),
        L(
          "Averages can conceal important harm in a subgroup.",
          "Médias podem esconder problemas relevantes para um subgrupo.",
        ),
      ],
      [
        L(
          "Two teams report conflicting results for the same launch. How would you advise leadership?",
          "Duas equipes relatam resultados opostos da mesma entrega. Como orientar a liderança?",
        ),
        L(
          "Reconcile definitions, cohorts and time windows on shared examples before recommending expansion.",
          "Concilie definições, grupos e períodos em exemplos comuns antes de recomendar expansão.",
        ),
        L(
          "Average both reports regardless of population.",
          "Tire a média dos relatórios sem distinguir as populações.",
        ),
        L(
          "Trust the larger sample without checking definitions.",
          "Confie na amostra maior sem conferir definições.",
        ),
        L("Choose the newest dashboard.", "Escolha o painel mais novo."),
        L(
          "Treat any disagreement as a failed launch.",
          "Interprete qualquer divergência como fracasso da entrega.",
        ),
        L(
          "Align the measurement before comparing the conclusions.",
          "Alinhe a medição antes de comparar as conclusões.",
        ),
      ],
    ],
  ];
  const chosen = pool[tier - 1];
  if (j) {
    const branch = fieldCase(j);
    if (branch && tier === 4) chosen[0] = expertCase(branch);
    else if (branch && tier >= 2) {
      const [title, prompt, a, b, c, why] = branchData()[branch][2][tier - 2];
      const fourth = {
        code: "Orders INNER JOIN Customers",
        games: "8.33 ms",
        qa: L(
          "Retry failed tests without saving evidence.",
          "Repetir os testes sem guardar as evidências.",
        ),
        data: "4",
        support: L(
          "Reinstall every driver before checking the queue.",
          "Reinstalar todos os drivers antes de conferir a fila.",
        ),
      };
      chosen[0] = [
        title + " · " + prompt,
        a,
        b,
        c,
        ...(tier === 3 ? [fourth[branch]] : []),
        why,
      ];
    }
    chosen[0][0] = org + " · " + role + " — " + chosen[0][0];
    chosen[1][0] = gap + " — " + chosen[1][0];
    chosen[2][0] = org + " · " + point + " — " + chosen[2][0];
  }
  return chosen;
}
function startTier(tier) {
  playFX("duel");
  const set = interview(tier, bossJob);
  session = {
    n: 0,
    score: 0,
    combo: 0,
    tier,
    boss: bossJob,
    qs: set.map((q) => ({ q })),
  };
  showQuestion();
}
