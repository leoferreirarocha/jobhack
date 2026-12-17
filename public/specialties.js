// Private practice paths. These rewards are never added to a resume.
const branchData = () => ({
  code: [
    L("Development", "Desenvolvimento"),
    "C# · SQL · API",
    [
      [
        "API",
        L(
          "A client retries an order after a timeout. How do you avoid a duplicate?",
          "O cliente repete um pedido após um timeout. Como evitar uma duplicata?",
        ),
        L(
          "Reuse the order key to retrieve the saved result.",
          "Reutilizar a chave do pedido para obter o resultado salvo.",
        ),
        L(
          "Generate a fresh key for each retry of the order.",
          "Criar uma nova chave para cada tentativa do mesmo pedido.",
        ),
        L(
          "Retry with a longer timeout and the same payload.",
          "Repetir o envio do pedido com um prazo de espera maior.",
        ),
        L(
          "The server must recognize a repeated operation even when the first reply was lost.",
          "O servidor precisa reconhecer a operação repetida mesmo se a primeira resposta se perder.",
        ),
      ],
      [
        "SQL",
        L(
          "Which join keeps customers without orders?",
          "Qual junção mantém clientes sem pedidos?",
        ),
        L("Customers LEFT JOIN Orders", "Clientes LEFT JOIN Pedidos"),
        L("Customers INNER JOIN Orders", "Clientes INNER JOIN Pedidos"),
        L("Orders LEFT JOIN Customers", "Pedidos LEFT JOIN Clientes"),
        L(
          "A left join retains unmatched rows on its left side.",
          "LEFT JOIN preserva as linhas da esquerda sem correspondência.",
        ),
      ],
      [
        L("Reliability", "Confiabilidade"),
        L(
          "A deployment increases error rates. What evidence best isolates the change?",
          "Após uma implantação os erros aumentam. O que ajuda a isolar a causa?",
        ),
        L(
          "Compare both versions under similar traffic at the same time.",
          "Comparar as duas versões ao mesmo tempo com cargas similares.",
        ),
        L(
          "Compare this release to last week's peak across all regions.",
          "Comparar esta versão com o pico da semana em todas as regiões.",
        ),
        L(
          "Compare the new version in one region to a quieter region.",
          "Comparar a versão atual com a de uma região menos ocupada.",
        ),
        L(
          "A concurrent control reduces the impact of traffic changes.",
          "Um grupo de controle simultâneo reduz o efeito de mudanças no tráfego.",
        ),
      ],
    ],
  ],
  games: [
    L("Game design", "Jogos"),
    "Unity · Godot · UX",
    [
      [
        L("Onboarding", "Tutorial"),
        L(
          "Players miss the dash prompt. What would you observe?",
          "Jogadores não percebem o aviso de esquiva. O que observar?",
        ),
        L(
          "First attempts and input just before the missed dash.",
          "Primeiras tentativas e comandos antes da esquiva perdida.",
        ),
        L(
          "The completion rate of players who finished the tutorial.",
          "Taxa de sucesso entre quem já concluiu todo o tutorial.",
        ),
        L(
          "Average completion time for the entire first level.",
          "Tempo médio de conclusão de toda a primeira fase.",
        ),
        L(
          "Observe the exact point of friction before changing the tutorial.",
          "Observe o ponto de dificuldade antes de mudar o tutorial.",
        ),
      ],
      [
        L("Frame time", "Desempenho"),
        L(
          "What is the approximate frame budget at 60 FPS?",
          "Qual o tempo aproximado por quadro a 60 FPS?",
        ),
        L("16.7 ms", "16,7 ms"),
        L("33.3 ms", "33,3 ms"),
        L("13.3 ms", "13,3 ms"),
        L(
          "Divide one second in milliseconds by the target frame rate.",
          "Divida um segundo em milissegundos pela taxa desejada.",
        ),
      ],
      [
        L("Economy", "Economia"),
        L(
          "Which comparison helps diagnose currency inflation?",
          "Qual comparação ajuda a diagnosticar inflação da moeda do jogo?",
        ),
        L(
          "Currency created and spent per active player over each period.",
          "Moeda criada e gasta por jogador ativo ao longo do tempo.",
        ),
        L(
          "Total currency issued per account since the first launch.",
          "Total de moeda emitida por conta desde o lançamento do jogo.",
        ),
        L(
          "Shop purchases per paying player during promotional weeks.",
          "Compras por pagante em semanas com promoções na loja.",
        ),
        L(
          "Measure inflows and outflows against the size of the active population.",
          "Compare entradas e saídas com o tamanho da população ativa.",
        ),
      ],
    ],
  ],
  qa: [
    "QA",
    "Tests · APIs · CI",
    [
      [
        L("Boundary", "Limites"),
        L(
          "The minimum accepted integer is 18. Which tests cover the boundary?",
          "O inteiro mínimo aceito é 18. Quais casos cobrem o limite?",
        ),
        "17, 18, 19",
        "16, 18, 20",
        "18, 19, 20",
        L(
          "Check both sides of the exact threshold and the threshold itself.",
          "Verifique os dois lados e o próprio limite.",
        ),
      ],
      [
        L("Isolation", "Isolamento"),
        L(
          "A test fails only after another test. Where do you look first?",
          "Um teste falha só depois de outro. Por onde começar?",
        ),
        L(
          "Look for state left behind by the preceding test run.",
          "Verificar o estado deixado pela execução anterior.",
        ),
        L(
          "Check the timeout for the failing test in isolation.",
          "Medir o tempo limite do teste que falha isolado.",
        ),
        L(
          "Compare runner versions between local and CI builds.",
          "Comparar versões do executor local e do servidor.",
        ),
        L(
          "Changing the order can reveal state leaking between tests.",
          "Trocar a ordem pode revelar estado residual entre testes.",
        ),
      ],
      [
        L("Regression", "Regressão"),
        L(
          "What best verifies a regression test?",
          "Como validar um teste de regressão?",
        ),
        L(
          "Fail before the fix and pass after it on identical input.",
          "Falhar antes e passar depois da correção com a mesma entrada.",
        ),
        L(
          "Pass after the fix on two independent build environments.",
          "Passar após a correção em dois ambientes independentes.",
        ),
        L(
          "Pass on repeated runs with new inputs for every build.",
          "Passar em execuções repetidas com dados diferentes a cada versão.",
        ),
        L(
          "A test must demonstrate it can detect the original failure.",
          "O teste deve demonstrar que detecta a falha original.",
        ),
      ],
    ],
  ],
  data: [
    L("Data", "Dados"),
    "SQL · Python · BI",
    [
      [
        L("Missing data", "Ausência"),
        L(
          "A blank sales cell has unknown meaning. What comes first?",
          "Uma célula vazia em vendas tem sentido desconhecido. O que fazer primeiro?",
        ),
        L(
          "Check how the source represents missing observations.",
          "Conferir como a fonte representa as observações ausentes.",
        ),
        L(
          "Calculate a median value for similar accounts first.",
          "Calcular a mediana das vendas de contas semelhantes.",
        ),
        L(
          "Use the last reported value until the next data refresh.",
          "Usar o último valor informado até a próxima atualização.",
        ),
        L(
          "Zero sales and missing observations are different measurements.",
          "Vendas iguais a zero e dados ausentes têm significados diferentes.",
        ),
      ],
      [
        L("Median", "Mediana"),
        L(
          "What is the median of 2, 4, 6, 9 and 99?",
          "Qual é a mediana de 2, 4, 6, 9 e 99?",
        ),
        "6",
        "9",
        "4",
        L(
          "The middle value in the ordered list is 6.",
          "O valor central na lista ordenada é 6.",
        ),
      ],
      [
        L("Experiments", "Experimentos"),
        L(
          "Which design best isolates a new checkout effect?",
          "Que desenho ajuda a isolar o efeito de um novo checkout?",
        ),
        L(
          "Randomize users concurrently with a predefined outcome.",
          "Sortear os grupos no mesmo período com métrica predefinida.",
        ),
        L(
          "Compare this month with a similar period from last year.",
          "Comparar o mês com o mesmo período do ano anterior.",
        ),
        L(
          "Let users opt in and compare them with the remaining users.",
          "Oferecer adesão voluntária e comparar com os demais usuários.",
        ),
        L(
          "A simultaneous control helps limit seasonal bias.",
          "Um controle simultâneo ajuda a reduzir viés sazonal.",
        ),
      ],
    ],
  ],
  support: [
    L("IT support", "Suporte de TI"),
    "Windows · ITIL · Service desk",
    [
      [
        L("Triage", "Triagem"),
        L(
          "Which information helps prioritize a ticket?",
          "Que informação ajuda a priorizar um chamado?",
        ),
        L(
          "Impact on service, affected users and available workarounds.",
          "Impacto no serviço, quantos são afetados e como contornar.",
        ),
        L(
          "Reported urgency, message count and seniority of the caller.",
          "Urgência relatada, número de mensagens e cargo do solicitante.",
        ),
        L(
          "Ticket age, estimated effort and available technician time.",
          "Idade do chamado, esforço previsto e técnicos disponíveis.",
        ),
        L(
          "Estimate both impact and urgency.",
          "Estime o impacto e a urgência.",
        ),
      ],
      [
        L("Diagnosis", "Diagnóstico"),
        L(
          "A printer works for everyone except one person. What do you compare first?",
          "A impressora funciona para todos menos uma pessoa. O que comparar primeiro?",
        ),
        L(
          "Compare the selected print queue to a working one.",
          "Comparar a fila selecionada com uma que funcione.",
        ),
        L(
          "Compare print server utilization to its monthly baseline.",
          "Comparar a carga do servidor com a média do mês.",
        ),
        L(
          "Compare the device firmware with the latest vendor release.",
          "Comparar o firmware com a versão mais recente do fabricante.",
        ),
        L(
          "Start with a reversible check within the affected scope.",
          "Comece por uma verificação reversível no escopo afetado.",
        ),
      ],
      [
        L("Escalation", "Escalonamento"),
        L(
          "What makes a handoff actionable?",
          "O que torna o encaminhamento de um chamado útil?",
        ),
        L(
          "Steps, scope, timestamps and sanitized diagnostic results.",
          "Passos, alcance, horários e diagnósticos sem dados pessoais.",
        ),
        L(
          "Ticket history, customer tier and the current target date.",
          "Histórico, categoria do cliente e prazo atual do chamado.",
        ),
        L(
          "System versions, team contacts and the original priority.",
          "Versões instaladas, contatos da equipe e prioridade inicial.",
        ),
        L(
          "Share evidence and the results of earlier attempts.",
          "Compartilhe as evidências e os resultados das tentativas anteriores.",
        ),
      ],
    ],
  ],
});
const learned = () =>
  Object.keys(state.progress.paths).filter(
    (k) => k.startsWith("node_") || k.startsWith("path_"),
  ).length;
const growth = () =>
  Math.min(
    4,
    Math.floor(state.progress.xp / 175) +
      Math.floor(learned() / 3) +
      Math.floor(
        (state.progress.chapters?.filter((c) => c.claimed).length || 0) / 2,
      ),
  );
function trainingBar() {
  return `<div class="dojoBar">${btn("tree", L("Skill tree", "Habilidades") + " · " + completedNodes() + "/9", "star")}${btn("week", L("Weekly", "Semanais"), "calendar-days")}${btn("levels", L("Bosses", "Chefes"), "trophy")}</div>`;
}
function skillTree(branch = "code") {
  const tracks = { [branch]: branchData()[branch] },
    p = state.progress;
  modal(
    L("Skill tree", "Árvore de habilidades"),
    `<div class="stack tree">
 <div class="pathHeader"><div>${avatar()}</div><div><span>${L("CAREER PATHS", "ESPECIALIZAÇÕES")}</span><h2>${tracks[branch][0]}</h2><small>${tracks[branch][1]}</small></div><b>${[0, 1, 2].filter((i) => p.paths["node_" + branch + "_" + i]).length}/3</b></div>
 <div class="treeTabs">${Object.entries(tracks)
   .map(([k, [name]]) =>
     btn("specialize", name, "", branch === k ? "primary" : "", k),
   )
   .join("")}</div>
 <div class="course">${tracks[branch][2]
   .map(([title], i) => {
     const key = "node_" + branch + "_",
       done = p.paths[key + i],
       open = !i || p.paths[key + (i - 1)];
     return `<button class="skillNode ${done ? "lit" : ""}" data-action="node" data-id="${branch}:${i}" ${open ? "" : "disabled"}>
 <span>${done ? "✓" : "0" + (i + 1)}</span><strong>${title}</strong><small>${done ? L("Review", "Revisar") : open ? "+" + [15, 25, 40][i] + " XP" : L("Locked", "Bloqueado")}</small></button>`;
   })
   .join("")}</div>
 <small>${L("Solve a scenario to unlock the next one. Progress is private practice and never adds qualifications to your resume.", "Resolva um cenário para liberar o próximo. A prática é privada e não acrescenta qualificações ao currículo.")}</small>
 <div class="actions">${btn("city", L("City stage", "Fase da cidade") + " " + (growth() + 1) + "/5", "compass")}${btn("week", L("Weekly missions", "Missões semanais"), "star")}</div></div>`,
  );
}
function randomOrder(a) {
  const copy = a.slice();
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}
function challengeNode(id) {
  const [branch, n] = id.split(":"),
    index = Number(n);
  const [title, prompt, answer, b, c, why] = branchData()[branch][2][index];
  const options = randomOrder([answer, b, c]);
  modal(
    title,
    `<div class="stack"><h3>${prompt}</h3>${options.map((s, i) => `<button class="answer" data-node="${i}">${esc(s)}</button>`).join("")}<div id="nodeResult"></div></div>`,
  );
  const buttons = dialog.querySelectorAll("[data-node]");
  buttons.forEach(
    (x, i) =>
      (x.onclick = async () => {
        buttons.forEach((y) => (y.disabled = true));
        const correct = options[i] === answer;
        playFX(correct ? "win" : "miss");
        await logAnswer({ topic: "legacy:" + id }, correct);
        if (correct) {
          try {
            const res = await api("skill", { branch, index });
            state.progress = res.progress;
            refreshHud();
            progressFeedback();
          } catch (e) {
            fail(e);
            return;
          }
        }
        if (!x.isConnected) return;
        buttons[options.indexOf(answer)].classList.add("right");
        $("#nodeResult").innerHTML =
          info(why) +
          btn(
            "specialize",
            correct
              ? L("Continue path", "Continuar trilha")
              : L("Try again", "Tentar de novo"),
            "arrow-right",
            "primary",
            branch,
          );
      }),
  );
}
async function weeklyPanel() {
  const w = await api("week");
  modal(
    L("Weekly missions", "Missões semanais"),
    `<div class="stack">
 <div class="pathHeader">${glyph("star")}<div><span>${L("WEEK OF ", "SEMANA DE ")}${esc(w.week.split("@")[0])}</span><h2>${esc(w.focus || L("Market practice", "Treino de mercado"))}</h2><small>${w.sample} ${L("fresh matches · fixed until Monday", "vagas atualizadas · seleção fixa até segunda")}</small></div></div>
 ${w.targets.length ? `<small>${L("Three frequent skills at most. Write a practical exercise and a way to check the result. Notes stay off your resume.", "Até três competências frequentes. Descreva um exercício e como verificar o resultado. As notas ficam fora do currículo.")}</small>` : info(L("Refresh jobs or widen your filters to find skills.", "Atualize as vagas ou amplie os filtros para encontrar competências."))}
 ${w.targets
   .map(([tag, count], i) => {
     const note = w.notes[i];
     return `<details class="weekly" ${i === 0 ? "open" : ""}><summary>${esc(tag)} · ${count}/${w.sample} ${badge(note ? "✓" : "+35 XP", note ? "good" : "")}</summary>
 <div class="stack"><label>${L("What will you build or practice?", "O que você vai criar ou praticar?")}<textarea maxlength="500" rows="2">${esc(note?.plan)}</textarea></label>
 <label>${L("How will you test the result?", "Como vai testar o resultado?")}<textarea maxlength="500" rows="2">${esc(note?.outcome)}</textarea></label>
 <button class="primary" data-plan="${i}">${L("Save practice note", "Salvar exercício")}</button><small role="status">${L("At least 12 characters per field", "Mínimo de 12 caracteres por campo")}</small></div></details>`;
   })
   .join(
     "",
   )}${btn("notes", L("Practice notebook", "Caderno de exercícios"), "book-open")}</div>`,
  );
  dialog.querySelectorAll("[data-plan]").forEach(
    (b) =>
      (b.onclick = async () => {
        const slot = Number(b.dataset.plan),
          box = b.closest("details"),
          [a, c] = box.querySelectorAll("textarea");
        try {
          const res = await api("week", {
            slot,
            week: w.week,
            skill: w.targets[slot][0],
            plan: a.value,
            outcome: c.value,
          });
          state.progress = res.progress;
          refreshHud();
          progressFeedback();
          box.querySelector("summary .badge").textContent = "✓";
          box.querySelector("[role=status]").textContent = L(
            "Saved locally",
            "Salvo neste PC",
          );
        } catch (e) {
          fail(e);
        }
      }),
  );
}
async function notebook() {
  const { items } = await api("notes");
  modal(
    L("Practice notebook", "Caderno de exercícios"),
    `<div class="stack">${items.map((n) => `<div class="panel"><small>${esc(n.monday.split("@")[0])} · ${esc(activePack(n.monday.split("@")[1] || "").name)}</small><h3>${esc(n.term)}</h3><p>${esc(n.plan)}</p><b>${esc(n.outcome)}</b></div>`).join("") || empty(L("No notes yet", "Nenhum exercício salvo"))}${btn("week", L("Weekly missions", "Missões semanais"), "star")}</div>`,
  );
}
