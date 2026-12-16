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
 ${btn("tool-drills", L("Extra drills", "Treinos extras"), "star")}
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
const expertCase = (key) =>
  ({
    code: [
      L(
        "Requests time out during a rollout. The database looks healthy. What would isolate the change with the least customer impact?",
        "Requisições expiram durante uma atualização. O banco parece saudável. Como isolar a mudança com o menor impacto?",
      ),
      L(
        "Limit exposure and compare traces of similar requests on both versions.",
        "Limitar a exposição e comparar rastros de pedidos similares nas duas versões.",
      ),
      L(
        "Reduce traffic and compare all requests before and after the rollout.",
        "Reduzir o tráfego e comparar o total de pedidos antes e depois da mudança.",
      ),
      L(
        "Add capacity to the new version and compare timeout rates across regions.",
        "Aumentar a capacidade da nova versão e comparar falhas em regiões diferentes.",
      ),
      L(
        "Align timeout thresholds and replay only failures on the new version.",
        "Alinhar os prazos e repetir somente as falhas na versão mais recente.",
      ),
      L(
        "Pause the rollout and compare database medians against last week's peak.",
        "Pausar a expansão e comparar a mediana do banco com o pico da última semana.",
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
        "Randomize both versions within each channel and track the two outcomes.",
        "Sortear versões por canal de aquisição e medir os dois resultados.",
      ),
      L(
        "Compare return rates by version among players who finished the tutorial.",
        "Comparar o retorno por versão entre quem concluiu o tutorial.",
      ),
      L(
        "Compare organic traffic this month with paid traffic before the update.",
        "Comparar o tráfego orgânico atual com o pago antes da atualização.",
      ),
      L(
        "Match groups by playtime after the tutorial and measure next-day return.",
        "Parear grupos por tempo jogado após o tutorial e medir o retorno.",
      ),
      L(
        "Run each version for a different week using the same acquisition budget.",
        "Testar cada versão em semanas distintas com o mesmo orçamento.",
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
        "Delay the reply after commit, retry and verify one order and one charge.",
        "Atrasar a resposta após gravar, repetir e verificar um pedido e uma cobrança.",
      ),
      L(
        "Delay the reply before commit, retry and check the final response code.",
        "Atrasar antes de gravar, repetir e verificar o código da resposta final.",
      ),
      L(
        "Drop the first request on the client and verify the retry creates one order.",
        "Descartar o pedido no cliente e verificar a gravação da segunda tentativa.",
      ),
      L(
        "Replay a successful checkout twice with a new identifier on each attempt.",
        "Repetir a mesma compra concluída com um novo identificador por tentativa.",
      ),
      L(
        "Repeat the request after a lost reply and count confirmation screens.",
        "Repetir após perder a resposta e contar as telas de confirmação exibidas.",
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
        "Compare the total and row count for each order before and after the join.",
        "Comparar o valor e o número de linhas de cada pedido antes e depois da junção.",
      ),
      L(
        "Sum distinct monetary amounts and compare them with the original total.",
        "Somar valores monetários distintos e comparar o resultado com o total original.",
      ),
      L(
        "Compare the number of unique customers before and after the join.",
        "Conferir a quantidade de clientes únicos antes e depois de juntar as tabelas.",
      ),
      L(
        "Reconcile the average item price across the previous two reporting periods.",
        "Comparar o preço médio dos itens nos dois últimos períodos de divulgação.",
      ),
      L(
        "Exclude orders with unusually high revenue and compare the remaining totals.",
        "Remover pedidos de valor muito alto e comparar as somas dos demais registros.",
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
        "Compare error logs from working and failing sites running the same version.",
        "Comparar registros de escritórios com e sem falhas na mesma versão.",
      ),
      L(
        "Compare local device performance with the previous month's office average.",
        "Comparar o desempenho local com a média mensal do escritório afetado.",
      ),
      L(
        "Roll back all devices in that office and compare the number of open tickets.",
        "Reverter a versão no escritório e observar a variação de chamados abertos.",
      ),
      L(
        "Test an administrator account at headquarters and review account policies.",
        "Testar uma conta de administrador na sede e revisar as políticas de acesso.",
      ),
      L(
        "Check service availability at the provider and wait for the next status report.",
        "Consultar a disponibilidade no provedor e aguardar o próximo boletim.",
      ),
      L(
        "A working site on the same version provides a comparison without disrupting other offices.",
        "Um local funcional na mesma versão permite comparar condições sem interromper os demais escritórios.",
      ),
    ],
  })[key];
const leadCase = (key) =>
  ({
    code: [
      L(
        "Two requests can reserve the last seat at the same instant. What protects it across servers?",
        "Duas requisições disputam a última vaga ao mesmo tempo. O que a protege entre servidores?",
      ),
      L(
        "Use an atomic update conditional on capacity.",
        "Fazer uma atualização atômica condicionada ao saldo.",
      ),
      L(
        "Read capacity before each update in the web client.",
        "Consultar o saldo no cliente antes de cada gravação.",
      ),
      L(
        "Give both servers a shared cached copy of capacity.",
        "Dividir uma cópia em cache entre os dois servidores.",
      ),
      L(
        "Queue requests separately on each application server.",
        "Enfileirar pedidos separadamente em cada servidor.",
      ),
      L(
        "The check and the reservation must be a single operation at the shared source of truth.",
        "A verificação e a reserva precisam ocorrer em uma operação na fonte de dados compartilhada.",
      ),
    ],
    games: [
      L(
        "A game averages 60 FPS but players notice brief freezes. Which measurement exposes them?",
        "Um jogo mantém média de 60 FPS, mas há travadas curtas. Qual medida as revela?",
      ),
      L(
        "The 99th percentile of frame times during play.",
        "Percentil 99 do tempo por quadro durante a partida.",
      ),
      L(
        "Mean frame rate across complete player sessions.",
        "Média de quadros por segundo nas partidas completas.",
      ),
      L(
        "Median render time across all frames in a level.",
        "Mediana do tempo de renderização da fase inteira.",
      ),
      L(
        "Average CPU utilization over a full play session.",
        "Uso médio do processador ao longo de uma partida.",
      ),
      L(
        "A slow tail can be invisible in the average. Frame time spikes are visible at a high percentile.",
        "Travadas são picos no tempo por quadro. A média pode ocultá-las e um percentil alto ajuda a percebê-las.",
      ),
    ],
    qa: [
      L(
        "A test fails after another suite only on CI. Which experiment best identifies shared state?",
        "Um teste falha após outra suíte apenas na integração contínua. Qual experimento isola estado compartilhado?",
      ),
      L(
        "Repeat that order with and without a clean test fixture.",
        "Repetir a ordem com e sem limpeza dos dados de teste.",
      ),
      L(
        "Increase retries and compare final pass rates in CI.",
        "Aumentar as tentativas e comparar as taxas de aprovação.",
      ),
      L(
        "Run each suite on a separate machine and compare CPU.",
        "Executar cada suíte em uma máquina e comparar uso de CPU.",
      ),
      L(
        "Measure execution time before and after the first suite.",
        "Medir a duração da execução antes e depois da primeira suíte.",
      ),
      L(
        "Hold order and environment fixed while changing whether state survives.",
        "Mantenha a ordem e o ambiente fixos e varie apenas a persistência do estado.",
      ),
    ],
    data: [
      L(
        "A region's rate rose in both age groups but fell overall. Which check addresses the apparent contradiction?",
        "A taxa regional subiu nas duas faixas etárias e caiu no total. O que pode explicar isso?",
      ),
      L(
        "Compare group shares before and after the change.",
        "Comparar o peso das faixas nos dois períodos.",
      ),
      L(
        "Compare absolute gains for the two largest cities.",
        "Comparar o ganho absoluto das maiores cidades.",
      ),
      L(
        "Recompute each rate with more decimal places.",
        "Recalcular cada taxa com mais casas decimais.",
      ),
      L(
        "Calculate a moving average of the overall rate.",
        "Calcular a média móvel da taxa regional total.",
      ),
      L(
        "Shifts toward a group with a lower baseline can outweigh improvements within both groups.",
        "Uma mudança de composição pode concentrar pessoas na faixa com menor taxa e inverter o resultado geral.",
      ),
    ],
    support: [
      L(
        "A shared printer fails for one account on two PCs. Another user can print on both. What comes next?",
        "Uma conta não imprime em dois PCs. Outro usuário imprime nos dois. Qual é o próximo passo?",
      ),
      L(
        "Check queue permissions on the affected user account.",
        "Conferir as permissões da conta na fila de impressão.",
      ),
      L(
        "Compare the printer drivers between the two PCs.",
        "Comparar os drivers de impressão nos dois computadores.",
      ),
      L(
        "Check the printer's connection to the office router.",
        "Testar a conexão da impressora com a rede da empresa.",
      ),
      L(
        "Review the spooler service on both workstations.",
        "Revisar o serviço de impressão das duas estações.",
      ),
      L(
        "The failure follows the account across devices. Check access before making wider changes.",
        "A falha acompanha a conta em máquinas diferentes. Verifique o acesso antes de alterar os equipamentos.",
      ),
    ],
  })[key];
const engineCases = () => ({
  unity: [
    [
      L(
        "In Unity a constant speed is applied in Update. How do you keep movement independent of frame rate?",
        "No Unity, a velocidade é constante em Update. Como evitar que a distância dependa da taxa de quadros?",
      ),
      L(
        "Multiply speed by Time.deltaTime each frame.",
        "Multiplicar a velocidade por Time.deltaTime a cada quadro.",
      ),
      L(
        "Divide speed by Time.deltaTime each frame.",
        "Dividir a velocidade por Time.deltaTime a cada quadro.",
      ),
      L(
        "Multiply speed by Time.fixedDeltaTime on each Update.",
        "Multiplicar a velocidade por Time.fixedDeltaTime em Update.",
      ),
      L(
        "Update runs once per frame. Integrate speed over the actual elapsed time.",
        "Update executa a cada quadro. A distância depende do tempo transcorrido entre eles.",
      ),
    ],
    [
      L(
        "A pooled Unity component subscribes to a persistent event on every OnEnable. Calls accumulate. Which fix keeps the listener active only while enabled?",
        "Um componente reutilizado no Unity assina um evento persistente em OnEnable. Chamadas se acumulam. Como ouvir apenas enquanto estiver ativo?",
      ),
      L(
        "Remove the same handler in OnDisable each time.",
        "Remover o mesmo método em cada OnDisable.",
      ),
      L(
        "Remove the same handler when OnDestroy runs.",
        "Remover o mesmo método em cada OnDestroy.",
      ),
      L(
        "Subscribe in Start and remove it on destruction.",
        "Assinar em Start e remover na destruição.",
      ),
      L(
        "Register a new anonymous handler in each OnEnable.",
        "Registrar uma nova função anônima em OnEnable.",
      ),
      L(
        "Disabling an object in a pool rarely destroys it. Pair registration and removal using the same delegate.",
        "Devolver o objeto à reserva não o destrói. Remova o mesmo método ao desativar o objeto.",
      ),
    ],
    [
      L(
        "Unity profiler shows regular pauses and allocations during waves. How do you test whether spawning drives the pauses?",
        "O profiler do Unity mostra pausas e alocações durante ondas de inimigos. Como testar se a criação dos objetos causa as pausas?",
      ),
      L(
        "Replay a fixed wave with and without reuse and compare allocations and frame times.",
        "Repetir a mesma onda com e sem reúso e comparar alocações e tempo por quadro.",
      ),
      L(
        "Compare peak memory after two different waves on devices set to the same target frame rate.",
        "Comparar picos de memória de ondas diferentes com a mesma meta de quadros.",
      ),
      L(
        "Record average FPS in an empty scene before and after adding pooled objects.",
        "Medir a média de FPS numa cena vazia antes e depois de adicionar a reserva.",
      ),
      L(
        "Switch render settings and pooling together and compare the next two play sessions.",
        "Mudar a renderização e o reúso juntos e comparar as duas sessões seguintes.",
      ),
      L(
        "Compare total allocated bytes in the editor with frame times on the target device.",
        "Comparar alocações no editor com o tempo por quadro no dispositivo final.",
      ),
      L(
        "Change one variable on the same device. Align allocation and collection events with frame time spikes.",
        "Varie apenas o reúso no mesmo dispositivo. Alinhe alocações e coleta de memória aos picos de tempo por quadro.",
      ),
    ],
  ],
  godot: [
    [
      L(
        "In Godot, which callback runs at fixed physics intervals by default?",
        "No Godot, qual rotina é chamada em intervalos fixos da física por padrão?",
      ),
      L(
        "Use the _physics_process(delta) callback on the node.",
        "Usar a função _physics_process(delta) no nó.",
      ),
      L(
        "Implement _process(delta) on the same node.",
        "Implementar _process(delta) no mesmo nó.",
      ),
      L(
        "Implement _input(event) on the moving node.",
        "Implementar _input(event) no nó que se move.",
      ),
      L(
        "Physics ticks have their own cadence independent of rendered frames.",
        "A física tem uma frequência própria, independente dos quadros renderizados.",
      ),
    ],
    [
      L(
        "In Godot 4, a CharacterBody2D moves too slowly because velocity is multiplied by delta before move_and_slide(). What should you supply?",
        "No Godot 4, um CharacterBody2D fica lento ao multiplicar velocity por delta antes de move_and_slide(). O que fornecer?",
      ),
      L(
        "Velocity in pixels per second without scaling by delta.",
        "Velocidade em pixels por segundo sem outro fator delta.",
      ),
      L(
        "Displacement per tick multiplied by the physics interval.",
        "Deslocamento por passo multiplicado pelo intervalo físico.",
      ),
      L(
        "A normalized direction divided by the frame duration.",
        "Direção normalizada dividida pela duração do quadro.",
      ),
      L(
        "Velocity multiplied by delta once per rendered frame.",
        "Velocidade vezes delta a cada quadro renderizado.",
      ),
      L(
        "move_and_slide() uses the physics step internally. Multiplying velocity again scales the displacement twice.",
        "move_and_slide() já considera o passo da física. Outra multiplicação aplica a escala de tempo duas vezes.",
      ),
    ],
    [
      L(
        "Two Godot scene instances share a mutable material resource. Only one should change color. What isolates future edits at runtime?",
        "Duas instâncias de uma cena Godot usam o mesmo material mutável. Como mudar a cor de apenas uma durante o jogo?",
      ),
      L(
        "Assign a duplicate of the material to that instance before editing.",
        "Duplicar o material e atribuir a cópia à instância antes de editar.",
      ),
      L(
        "Duplicate the node without changing the referenced material resource.",
        "Duplicar o nó mantendo a referência ao mesmo recurso de material.",
      ),
      L(
        "Keep a second local variable pointing to the material before editing it.",
        "Guardar outra variável local apontando para o material antes de editar.",
      ),
      L(
        "Load the same resource path again with the default resource cache enabled.",
        "Carregar o mesmo caminho com o cache padrão de recursos ativado.",
      ),
      L(
        "Change the resource on the selected node and queue a redraw for it alone.",
        "Alterar o recurso no nó selecionado e redesenhar apenas esse nó.",
      ),
      L(
        "The nodes reference the same resource. A separate material instance isolates its own properties.",
        "Os nós compartilham o recurso. Uma cópia independente do material isola a alteração das propriedades.",
      ),
    ],
  ],
});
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
          "Explain one decision and how you verified the result.",
          "Dizer o que decidi e como conferi o resultado.",
        ),
        L(
          "Describe the final outcome and the team's overall plan.",
          "Descrever o resultado final e o plano geral da equipe.",
        ),
        L(
          "An example makes your part observable.",
          "Um exemplo deixa clara a sua participação.",
        ),
      ],
      [
        L(
          "How can you show what you can already do and where you still need support?",
          "Como mostrar o que você já sabe fazer e onde precisa de apoio?",
        ),
        L(
          "Name a related skill and a gap you are working on.",
          "Citar uma habilidade próxima e uma lacuna que está resolvendo.",
        ),
        L(
          "Name the courses and tools on your learning plan.",
          "Citar os cursos e as ferramentas do seu plano de estudos.",
        ),
        L(
          "A course list shows exposure. The interviewer also needs to know your current limits.",
          "Os cursos indicam contato com o tema. Quem entrevista também precisa saber até onde você atua com autonomia.",
        ),
      ],
      [
        L(
          "Which question clarifies what you should deliver early on?",
          "Que pergunta esclarece o que você deve entregar no início?",
        ),
        L(
          "What result would define a successful first month here?",
          "Que resultado define um bom primeiro mês nesta equipe?",
        ),
        L(
          "How often will the team review my progress with me?",
          "Com que frequência a equipe vai avaliar meu progresso?",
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
          "Describe the constraint, your decision and its actual impact.",
          "Explicar a restrição, sua decisão e o resultado.",
        ),
        L(
          "Explain the project timeline and which teams took part.",
          "Explicar o cronograma e as equipes participantes.",
        ),
        L(
          "Present the final metrics against the initial team target.",
          "Comparar o resultado final com a meta da equipe.",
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
          "Show the class project and explain what remains untested.",
          "Mostrar o projeto da disciplina e o que falta validar.",
        ),
        L(
          "Quantify the hours spent studying the tool over the term.",
          "Quantificar as horas de estudo da ferramenta no curso.",
        ),
        L(
          "Compare the course syllabus to the company's requirements.",
          "Comparar o plano da disciplina com os requisitos da vaga.",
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
          "Agree on a passing case and a clear counterexample.",
          "Combinar um caso que passa e outro que deve falhar.",
        ),
        L(
          "Ask for a deadline and prioritize the simplest flow.",
          "Definir o prazo e priorizar o fluxo mais simples.",
        ),
        L(
          "Estimate both interpretations and start the faster one.",
          "Estimar as duas leituras e iniciar a de menor prazo.",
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
          "Agree on critical checks and scope cuts with the project owner.",
          "Preservar testes críticos e negociar o escopo com o responsável.",
        ),
        L(
          "Keep the scope and move most testing to the monitoring window.",
          "Preservar o escopo e testar a maior parte durante o monitoramento.",
        ),
        L(
          "Split the work evenly and keep the launch date under review.",
          "Dividir as tarefas e reavaliar a data de lançamento a cada dia.",
        ),
        L(
          "Reduce each team's scope in proportion to its remaining work.",
          "Cortar o escopo de cada equipe na proporção do trabalho restante.",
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
          "Agree on a criterion and compare both options in a small trial.",
          "Definir um critério e testar as duas opções em escala menor.",
        ),
        L(
          "Compare both estimates and use the approach with the least effort.",
          "Comparar estimativas e usar a opção de menor esforço previsto.",
        ),
        L(
          "Ask the most experienced teammate to review each proposal.",
          "Solicitar a revisão das propostas ao colega mais experiente.",
        ),
        L(
          "Use the solution with the strongest adoption in similar teams.",
          "Adotar a opção mais usada em equipes com projetos semelhantes.",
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
          "Observed gap, known impact, next check and owner.",
          "Desvio, efeito, quem vai agir e o que verificar a seguir.",
        ),
        L(
          "Estimated cause, new target and staffing changes.",
          "Causa estimada, nova meta e mudanças na alocação da equipe.",
        ),
        L(
          "Progress by team, blockers and time already spent.",
          "Avanço por equipe, obstáculos e tempo gasto até agora.",
        ),
        L(
          "Current timeline, expected cost and recovery date.",
          "Cronograma atual, custo estimado e nova data de entrega.",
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
          "Report the observed lift and propose a concurrent comparison.",
          "Relatar o ganho observado e propor uma comparação simultânea.",
        ),
        L(
          "Adjust the lift by the campaign's average effect last year.",
          "Descontar do ganho o efeito médio das campanhas do ano passado.",
        ),
        L(
          "Compare two longer periods on either side of the release date.",
          "Comparar períodos maiores antes e depois da data de lançamento.",
        ),
        L(
          "Attribute the lift to the change for users who finished the flow.",
          "Atribuir o ganho à mudança entre usuários que concluíram o fluxo.",
        ),
        L(
          "Credit the change if the gain persists after the campaign ends.",
          "Creditar a mudança se o ganho persistir após o fim da campanha.",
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
          "Investigate affected groups and set a rollback limit before expansion.",
          "Investigar grupos afetados e definir um limite de reversão antes de expandir.",
        ),
        L(
          "Increase exposure in stages and monitor the average at each milestone.",
          "Ampliar em etapas e conferir a média geral a cada aumento de exposição.",
        ),
        L(
          "Retest with the median as the primary measure to reduce outlier effects.",
          "Repetir o teste usando a mediana para reduzir a influência de casos extremos.",
        ),
        L(
          "Compare two larger samples using the original mean completion target.",
          "Comparar duas amostras maiores com a meta original de tempo médio.",
        ),
        L(
          "Expand where the average improved and audit slower sessions next month.",
          "Expandir onde a média melhorou e revisar sessões lentas no próximo mês.",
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
          "Reconcile definitions, cohorts and dates on the same sample of events.",
          "Conferir definições, grupos e períodos na mesma amostra de eventos.",
        ),
        L(
          "Weight the estimates by sample size and report a combined interval.",
          "Ponderar cada estimativa pela amostra e relatar o intervalo conjunto.",
        ),
        L(
          "Use the team with the longest measurement period as the reference.",
          "Adotar como referência o relatório que cobre o período mais longo.",
        ),
        L(
          "Repeat both analyses on fresh traffic with their original definitions.",
          "Repetir as análises em novos dados com as definições de cada equipe.",
        ),
        L(
          "Compare percentage changes after normalizing each report to its baseline.",
          "Comparar variações percentuais após normalizar cada linha de base.",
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
    const tech = (j.title + " " + (j.tags || []).join(" ")).toLowerCase();
    const engine = /\bgodot\b|gdscript/.test(tech)
      ? "godot"
      : /\bunity(?:3d)?\b/.test(tech)
        ? "unity"
        : "";
    if (
      tier >= 2 &&
      engine &&
      /engineer|programm|developer|programad|desenvolv|engenh/i.test(j.title) &&
      branch !== "qa"
    ) {
      chosen[0] = engineCases()[engine][tier - 2];
    } else if (branch && tier === 4) chosen[0] = expertCase(branch);
    else if (branch && tier === 3) chosen[0] = leadCase(branch);
    else if (branch && tier === 2) {
      const [title, q, ...options] = branchData()[branch][2][0];
      chosen[0] = [title + " · " + q, ...options];
    }
    chosen[0][0] = org + " · " + role + " — " + chosen[0][0];
    chosen[1][0] = gap + " — " + chosen[1][0];
    chosen[2][0] = org + " · " + point + " — " + chosen[2][0];
  }
  return chosen;
}
function startTier(tier) {
  playFX("duel");
  const set = pathRounds(tier, bossJob);
  session = {
    n: 0,
    score: 0,
    combo: 0,
    tier,
    boss: bossJob,
    qs: set,
  };
  showQuestion();
}
