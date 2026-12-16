registerProfession("code", {
  name: ["Software engineering", "Desenvolvimento de software"],
  roles:
    "developer, desenvolvedor, desenvolvedora, software engineer, programmer, programador, frontend, backend, full stack, mobile engineer",
  hints: "programação, javascript, api, java, react, software",
  units: [
    {
      title: ["API design", "Design de APIs"],
      caseA: [
        "Retrying a timed-out order creates a duplicate.",
        "Repetir um pedido após demora cria duplicata.",
      ],
      caseB: [
        "A webhook delivers the same event after reconnecting.",
        "Um webhook entrega o mesmo evento ao reconectar.",
      ],
      answer: [
        "Deduplicate using a persistent operation key.",
        "Elimine duplicatas com chave de operação persistente.",
      ],
      b: [
        "Lengthen the timeout between successive attempts.",
        "Aumente o intervalo entre tentativas sucessivas.",
      ],
      c: [
        "Generate a fresh identifier on each delivery.",
        "Gere outro identificador a cada entrega.",
      ],
      why: [
        "A stable key links retries to one operation.",
        "Uma chave estável associa tentativas à mesma operação.",
      ],
      d: [
        "A longer timeout guarantees one successful write.",
        "Um prazo maior de resposta garante uma gravação única do pedido.",
      ],
      e: [
        "Each retry represents a separate purchase.",
        "Cada tentativa representa uma compra distinta.",
      ],
    },
    {
      title: ["Interface state", "Estado da interface"],
      caseA: [
        "A late search response overwrites newer results.",
        "Uma resposta tardia sobrescreve resultados recentes.",
      ],
      caseB: [
        "Changing tabs shows details from the previous tab.",
        "Trocar de aba mostra os detalhes da anterior.",
      ],
      answer: [
        "Only commit results for the active request.",
        "Exiba apenas o resultado da requisição ativa.",
      ],
      b: [
        "Debounce the input for a longer fixed interval.",
        "Espere um intervalo fixo maior após a digitação.",
      ],
      c: [
        "Cache each response under the last selected tab.",
        "Armazene cada resposta na última aba escolhida.",
      ],
      why: [
        "Request identity prevents out-of-order updates.",
        "Identificar a requisição evita atualizações fora de ordem.",
      ],
      d: [
        "An input delay preserves response order.",
        "Uma pausa após a digitação preserva a ordem das respostas da busca.",
      ],
      e: [
        "The last response always reflects current intent.",
        "A última resposta reflete a intenção atual.",
      ],
    },
    {
      title: ["Rollouts", "Implantação"],
      caseA: [
        "Older clients still depend on a field due for removal.",
        "Clientes antigos ainda dependem de um campo a remover.",
      ],
      caseB: [
        "Two app versions must coexist during a migration.",
        "Duas versões do app precisam coexistir durante a migração.",
      ],
      answer: [
        "Roll out compatible changes and track who upgrades.",
        "Faça mudanças em fases e acompanhe a adoção por versão.",
      ],
      b: [
        "Switch all consumers at the next release window.",
        "Troque todos os clientes na próxima janela de entrega.",
      ],
      c: [
        "Remove the field when new builds pass unit tests.",
        "Remova o campo ao passar nos testes da nova versão.",
      ],
      why: [
        "Consumers upgrade on different timelines.",
        "Clientes atualizam em momentos diferentes.",
      ],
      d: [
        "New client tests validate every old consumer.",
        "Testes do cliente novo validam os antigos.",
      ],
      e: [
        "Release dates synchronize all client upgrades.",
        "Datas de lançamento sincronizam as atualizações.",
      ],
    },
  ],
});

registerProfession("support", {
  name: ["IT support & infrastructure", "Suporte e infraestrutura de TI"],
  roles:
    "help desk, suporte técnico, service desk, IT support, suporte de TI, infraestrutura, devops, site reliability",
  hints: "drivers, windows, active directory, linux, servicenow",
  units: [
    {
      title: ["Triage", "Triagem"],
      caseA: [
        "Calls spike across several departments at once.",
        "Chamados aumentam em vários setores ao mesmo tempo.",
      ],
      caseB: [
        "Many sites report the same outage minutes apart.",
        "Várias unidades relatam a mesma falha em minutos.",
      ],
      answer: [
        "Group by affected service and scope the impact.",
        "Agrupe por serviço e dimensione o impacto.",
      ],
      b: [
        "Work through each case in strict arrival order.",
        "Trate cada caso pela ordem de chegada.",
      ],
      c: [
        "Open separate escalations for each caller.",
        "Abra um escalonamento para cada pessoa.",
      ],
      why: [
        "Shared symptoms can indicate one underlying issue.",
        "Sintomas comuns podem ter uma única causa.",
      ],
      d: [
        "Shared symptoms confirm one cause immediately.",
        "Sintomas iguais confirmam a mesma causa na hora.",
      ],
      e: [
        "Arrival order accurately reflects impact.",
        "A ordem de chegada reflete o impacto.",
      ],
    },
    {
      title: ["Diagnosis", "Diagnóstico"],
      caseA: [
        "Only one workstation cannot print.",
        "Só uma estação não consegue imprimir.",
      ],
      caseB: [
        "A shared tool fails just on one laptop.",
        "Uma ferramenta falha em apenas um notebook.",
      ],
      answer: [
        "Compare with a working machine under similar conditions.",
        "Compare com uma máquina funcional em condições similares.",
      ],
      b: [
        "Reinstall the shared service during a quiet period.",
        "Reinstale o serviço comum em período tranquilo.",
      ],
      c: [
        "Replace the shared device before testing locally.",
        "Troque o dispositivo comum antes do teste local.",
      ],
      why: [
        "A working comparison narrows local differences.",
        "Um caso funcional delimita diferenças locais.",
      ],
      d: [
        "A local failure confirms a shared service outage.",
        "Um sintoma local confirma a falha de todo o serviço.",
      ],
      e: [
        "Reinstallation identifies the original cause.",
        "A reinstalação identifica a causa original.",
      ],
    },
    {
      title: ["Handoff", "Repasse"],
      caseA: [
        "A recurring incident crosses shifts.",
        "Um incidente recorrente atravessa turnos.",
      ],
      caseB: [
        "Another team takes over an unresolved ticket.",
        "Outro time assume um chamado ainda aberto.",
      ],
      answer: [
        "Record symptoms, tests, outcomes and next owner.",
        "Registre sintomas, testes, resultados e responsável.",
      ],
      b: [
        "Forward the full chat without selecting key events.",
        "Encaminhe a conversa inteira sem selecionar eventos.",
      ],
      c: [
        "Summarize only the leading theory and its priority.",
        "Resuma apenas a hipótese principal e a prioridade.",
      ],
      why: [
        "The next owner can build on tests already run.",
        "Quem assume consegue aproveitar os testes já feitos.",
      ],
      d: [
        "A leading theory substitutes for recorded tests.",
        "A hipótese central substitui o registro de testes.",
      ],
      e: [
        "Chat history always clarifies the next owner.",
        "A conversa sempre esclarece o responsável.",
      ],
    },
  ],
});

registerProfession("games", {
  name: ["Game development", "Jogos digitais"],
  roles:
    "game developer, game designer, desenvolvedor de jogos, game programmer, Unity developer, Godot developer, gameplay, game artist",
  hints:
    "unity, unreal engine, godot, gdscript, jogos, playtesting, game design",
  units: [
    {
      title: ["Onboarding", "Tutorial"],
      caseA: [
        "New players quit before their first successful move.",
        "Novos jogadores saem antes do primeiro movimento.",
      ],
      caseB: [
        "Testers miss the jump prompt in the opening room.",
        "Quem testa ignora a dica de pulo na primeira sala.",
      ],
      answer: [
        "Watch new players try the task without hints.",
        "Observe a primeira partida sem dar dicas de controle.",
      ],
      b: [
        "Survey veteran players about the opening pace.",
        "Ouça jogadores veteranos sobre o ritmo inicial.",
      ],
      c: [
        "Increase rewards for completing the first room.",
        "Aumente recompensas por concluir a primeira sala.",
      ],
      why: [
        "Unprompted play reveals what the interface teaches.",
        "Jogar sem ajuda revela o que a interface ensina.",
      ],
      d: [
        "Experienced players share a beginner’s first impression.",
        "Veteranos têm a primeira impressão de iniciantes.",
      ],
      e: [
        "Completion bonuses make the controls clearer.",
        "Bônus por conclusão esclarecem os controles.",
      ],
    },
    {
      title: ["Balance", "Balanceamento"],
      caseA: [
        "One starting build wins nearly every match.",
        "Uma configuração inicial vence quase toda partida.",
      ],
      caseB: [
        "The latest item dominates high-rank matches.",
        "O novo item domina as partidas de alto nível.",
      ],
      answer: [
        "Compare win rates by skill and matchup.",
        "Compare as vitórias por nível de habilidade e por confronto.",
      ],
      b: [
        "Tune the strongest item by overall pick rate.",
        "Ajuste o item mais forte pela frequência de escolha.",
      ],
      c: [
        "Normalize damage across the full item catalog.",
        "Uniformize o dano em todo o catálogo de itens.",
      ],
      why: [
        "Player mix can distort aggregate balance.",
        "A composição dos grupos pode distorcer o balanço geral.",
      ],
      d: [
        "Pick rates directly measure a build’s advantage.",
        "A frequência de escolha revela a vantagem real da configuração.",
      ],
      e: [
        "Overall wins isolate the effect of a single item.",
        "Vitórias gerais isolam o efeito de um item.",
      ],
    },
    {
      title: ["Frame pacing", "Fluidez"],
      caseA: [
        "A scene stutters despite a high average FPS.",
        "Uma cena engasga apesar da média alta de FPS.",
      ],
      caseB: [
        "A boss spawn briefly freezes older phones.",
        "Um chefe aparece e trava celulares antigos por instantes.",
      ],
      answer: [
        "Profile individual slow frames on target devices.",
        "Analise o tempo de cada quadro nos aparelhos afetados.",
      ],
      b: [
        "Measure average throughput on a desktop build.",
        "Meça desempenho médio na versão de computador.",
      ],
      c: [
        "Reduce the global texture budget on every device.",
        "Reduza o limite de texturas em todos os dispositivos.",
      ],
      why: [
        "Frame spikes hide in long-run averages.",
        "Picos de tempo se perdem na média de quadros.",
      ],
      d: [
        "Average FPS reveals every perceptible pause.",
        "A média de FPS revela toda pausa perceptível.",
      ],
      e: [
        "A faster desktop reproduces phone frame costs.",
        "Um computador rápido reproduz o custo no celular.",
      ],
    },
  ],
});

registerProfession("data", {
  name: ["Data & analytics", "Dados e análise"],
  roles:
    "data analyst, analista de dados, analytics, data engineer, cientista de dados, data scientist, business intelligence",
  hints: "sql, dashboards, power bi, tableau, pandas",
  units: [
    {
      title: ["Joins", "Junções"],
      caseA: [
        "Revenue doubles after joining order lines.",
        "A receita dobra após juntar os itens dos pedidos.",
      ],
      caseB: [
        "Customer counts jump after adding addresses.",
        "O total de clientes dispara ao adicionar endereços.",
      ],
      answer: [
        "Count rows per key on each side.",
        "Confira a multiplicidade das chaves dos dois lados.",
      ],
      b: [
        "Remove duplicated final amounts from the report.",
        "Remova valores finais duplicados do relatório.",
      ],
      c: [
        "Round totals before joining the data sources.",
        "Arredonde os totais antes de juntar as fontes.",
      ],
      why: [
        "One-to-many matches repeat parent rows.",
        "Relações de um para muitos repetem a linha original.",
      ],
      d: [
        "Matching amounts identify the same purchase.",
        "Compras com valores iguais correspondem ao mesmo pedido.",
      ],
      e: [
        "Every output row represents a distinct customer.",
        "Cada linha representa um cliente diferente.",
      ],
    },
    {
      title: ["Metrics", "Métricas"],
      caseA: [
        "Conversion reports disagree across teams.",
        "Relatórios de conversão divergem entre equipes.",
      ],
      caseB: [
        "Two dashboards show different retention for May.",
        "Dois painéis mostram retenções diferentes para maio.",
      ],
      answer: [
        "Check who is counted and over which period.",
        "Compare quem entra na métrica e em qual período.",
      ],
      b: [
        "Choose the dashboard updated most recently.",
        "Escolha o painel atualizado mais recentemente.",
      ],
      c: [
        "Rebuild both views with the same visual theme.",
        "Refaça os painéis usando o mesmo tema visual.",
      ],
      why: [
        "A metric requires a consistent population and period.",
        "Uma métrica exige população e período consistentes.",
      ],
      d: [
        "The most recent refresh settles the definition.",
        "A atualização mais recente resolve a definição.",
      ],
      e: [
        "Identical charts imply identical populations.",
        "Gráficos iguais implicam populações iguais.",
      ],
    },
    {
      title: ["Forecasts", "Previsões"],
      caseA: [
        "A forecast looks perfect offline but fails next month.",
        "Uma previsão perfeita na avaliação falha no mês seguinte.",
      ],
      caseB: [
        "Your training data contains revised future values.",
        "Os dados de treino incluem revisões futuras.",
      ],
      answer: [
        "Validate chronologically using data available then.",
        "Valide por data com os dados disponíveis na época.",
      ],
      b: [
        "Shuffle historical rows into larger random splits.",
        "Embaralhe o histórico em grupos aleatórios maiores.",
      ],
      c: [
        "Train for longer using all the revised records.",
        "Treine mais tempo com todos os registros revisados.",
      ],
      why: [
        "Future information leaks into unrealistic evaluations.",
        "Dados futuros geram avaliações irreais.",
      ],
      d: [
        "A random train-test split prevents information leakage.",
        "Uma divisão aleatória evita vazamento futuro.",
      ],
      e: [
        "More training makes future inputs realistic.",
        "Mais treino torna dados futuros realistas.",
      ],
    },
  ],
});

registerProfession("qa", {
  name: ["Quality engineering", "Qualidade de software"],
  roles:
    "quality engineer, QA, tester, analista de testes, SDET, test engineer",
  hints: "selenium, playwright, test automation, testes, cypress",
  units: [
    {
      title: ["Coverage", "Cobertura"],
      caseA: [
        "A reset form accepts 8 to 20 characters.",
        "Um formulário aceita de 8 a 20 caracteres.",
      ],
      caseB: [
        "An order allows between 2 and 12 items.",
        "Um pedido permite de 2 a 12 itens.",
      ],
      answer: [
        "Check both limits and their immediate neighbors.",
        "Teste os limites e os vizinhos imediatos.",
      ],
      b: [
        "Sample three values near the middle first.",
        "Selecione três valores próximos ao centro.",
      ],
      c: [
        "Repeat the minimum value across all browsers.",
        "Repita o valor mínimo em todos os navegadores.",
      ],
      why: [
        "Adjacent inputs expose boundary mistakes.",
        "Valores adjacentes expõem erros de limite.",
      ],
      d: [
        "Interior values reveal every cutoff error.",
        "Valores internos revelam todos os erros de corte.",
      ],
      e: [
        "Repeating a valid input tests rejection behavior.",
        "Repetir uma entrada válida testa a rejeição.",
      ],
    },
    {
      title: ["Reliability", "Confiabilidade"],
      caseA: [
        "A browser test fails only after a slow page transition.",
        "Um teste falha após uma transição lenta de página.",
      ],
      caseB: [
        "A table assertion runs before the refresh finishes.",
        "A verificação ocorre antes da atualização da tabela.",
      ],
      answer: [
        "Wait for the expected visible state with a timeout.",
        "Aguarde o estado visível esperado com prazo limite.",
      ],
      b: [
        "Repeat every failure until the suite turns green.",
        "Repita cada falha até a suíte ficar verde.",
      ],
      c: [
        "Use a delay twice the average transition time.",
        "Espere o dobro da duração média da transição.",
      ],
      why: [
        "A state check tolerates variation and still fails on timeout.",
        "Verificar o estado tolera variações e ainda detecta demora excessiva.",
      ],
      d: [
        "A fixed delay based on the mean handles variable response times.",
        "Uma espera fixa baseada na média cobre as oscilações de tempo de resposta.",
      ],
      e: [
        "Repeated retries prove consistent behavior.",
        "Tentativas repetidas provam comportamento estável.",
      ],
    },
    {
      title: ["Regression", "Regressão"],
      caseA: [
        "A fixed defect returns after a refactor.",
        "Um erro corrigido retorna após refatoração.",
      ],
      caseB: [
        "A patch works but no existing test reproduced the bug.",
        "Uma correção funciona, mas nenhum teste reproduzia o erro.",
      ],
      answer: [
        "Demonstrate a failing case before the fix and pass after.",
        "Mostre um caso que falha antes e passa depois.",
      ],
      b: [
        "Add a smoke check for the whole product area.",
        "Adicione uma verificação geral da área afetada.",
      ],
      c: [
        "Count coverage on the changed lines after merging.",
        "Meça a cobertura das linhas alteradas após a integração.",
      ],
      why: [
        "A red-to-green check demonstrates sensitivity to the defect.",
        "A mudança de resultado demonstra que o teste detecta o erro.",
      ],
      d: [
        "Line coverage confirms that the test caught the original error.",
        "A cobertura de linhas comprova que a falha original foi detectada.",
      ],
      e: [
        "A passing smoke test isolates the original defect.",
        "Um teste geral aprovado isola o defeito original.",
      ],
    },
  ],
});
