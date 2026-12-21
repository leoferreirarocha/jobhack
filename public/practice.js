// Each row contains a prompt, the key, plausible alternatives and an explanation. Shuffle before display.
const rounds = () => [
  [
    L(
      "How did you verify that a defect you found was resolved?",
      "Como você comprovou que o defeito encontrado foi corrigido?",
    ),
    L(
      "I reproduced a double charge on retry, then verified the fix with the same order details.",
      "Reproduzi a cobrança dupla e repeti o mesmo pedido para validar a correção.",
    ),
    L(
      "I reproduced a double charge on retry and attached the logs to the incident ticket.",
      "Reproduzi a cobrança duplicada e anexei os registros ao chamado técnico.",
    ),
    L(
      "Connect the issue to your own action and a verifiable result.",
      "Ligue o problema à sua ação e a um resultado verificável.",
    ),
  ],
  [
    L(
      "Describe a disagreement at work.",
      "Descreva uma divergência no trabalho.",
    ),
    L(
      "We tested both designs on one workload and picked the faster one together.",
      "Testamos as opções na mesma carga e escolhemos juntos a mais rápida.",
    ),
    L(
      "I presented both designs and sent my preferred option to the team for review.",
      "Apresentei as duas opções e enviei minha favorita para avaliação da equipe.",
    ),
    L(
      "Explain the decision criteria and how people reached agreement.",
      "Explique o critério e como a equipe chegou a um acordo.",
    ),
  ],
  [
    L(
      "You have not used a required tool in production. What do you say?",
      "Você ainda não usou a ferramenta exigida em produção. O que dizer?",
    ),
    L(
      "I used it in class. I still need to learn how to monitor it in production.",
      "Usei a ferramenta em aula. Preciso aprender a monitorá-la em produção.",
    ),
    L(
      "I have followed the project for a year and kept up with its major releases.",
      "Acompanho o projeto há um ano e estudei as últimas versões da ferramenta.",
    ),
    L(
      "Separate hands-on practice from employment and describe the next learning step.",
      "Separe prática de experiência profissional e explique o próximo passo.",
    ),
  ],
  [
    L(
      "What was the impact of your work? You have no reliable percentages.",
      "Qual foi o impacto do trabalho? Você não tem porcentagens confiáveis.",
    ),
    L(
      "I automated the report and verified its totals for two full weeks.",
      "Automatizei o relatório e conferi todos os totais por duas semanas.",
    ),
    L(
      "I projected the time saved from our original project estimate.",
      "Calculei a economia com a estimativa de horas do planejamento.",
    ),
    L(
      "Use a specific outcome you verified. A percentage is optional.",
      "Use um resultado específico que verificou. Porcentagem é opcional.",
    ),
  ],
  [
    L(
      "What did you personally own in the project?",
      "Qual parte do projeto era sua?",
    ),
    L(
      "I wrote the import logic. My teammate designed the file upload screen.",
      "Implementei a lógica de importação. Minha colega desenhou a interface.",
    ),
    L(
      "Our team built the import screen and validated the upload process.",
      "Nossa equipe criou a tela de importação e validou todo o processo.",
    ),
    L(
      "Give credit to the team and name your own responsibilities.",
      "Dê crédito à equipe e identifique suas responsabilidades.",
    ),
  ],
  [
    L(
      "How did you choose a solution for a customer?",
      "Como decidiu qual solução oferecer a um cliente?",
    ),
    L(
      "I observed the blocker and verified the customer could finish unaided.",
      "Observei o problema e confirmei que o cliente concluiu tudo sozinho.",
    ),
    L(
      "I applied our most common fix and demonstrated the steps to the customer.",
      "Apliquei a correção mais comum e demonstrei os passos para o cliente.",
    ),
    L(
      "Describe what you learned about the need and how you validated the outcome.",
      "Conte o que descobriu sobre a necessidade e como validou a solução.",
    ),
  ],
];
let session;
function practice() {
  playFX("duel");
  session = {
    n: 0,
    score: 0,
    combo: 0,
    qs: pathRounds(),
  };
  showQuestion();
}
function showQuestion() {
  const { qs, n, score } = session;
  const [question, a] = qs[n].q,
    why = qs[n].q.at(-1);
  const choices = randomOrder(qs[n].q.slice(1, -1));
  modal(
    L("Interview challenge", "Desafio de entrevista"),
    `<div class="stack">${arena()}
 <div class="duelLine"><div class="eyebrow">${L("ROUND", "RODADA")} 0${n + 1} / 03 · ${session.drill ? drillLabels()[session.drill] : session.tier ? tierNames()[session.tier - 1] : L("Quick play", "Partida rápida")}</div>${session.boss ? badge(session.boss.company) : btn("levels", L("Levels", "Níveis"), "trophy", "text")}</div><h3>${esc(question)}</h3>
 <p>${L("Choose the stronger fictional answer. Use your own facts in an interview.", "Escolha a melhor resposta fictícia. Na entrevista, use seus próprios fatos.")}</p>
 ${choices.map((c, i) => `<button type="button" class="answer" data-option="${i}">${esc(c)}</button>`).join("")}<div id="explain" class="stack"></div></div>`,
  );
  dialog.querySelectorAll(".answer").forEach(
    (el) =>
      (el.onclick = async () => {
        dialog.querySelectorAll(".answer").forEach((b) => {
          b.disabled = true;
          if (choices[b.dataset.option] === a) b.classList.add("right");
        });
        const yes = choices[el.dataset.option] === a;
        combat(yes);
        if (yes) {
          session.score++;
        }
        try {
          await logAnswer(qs[n], yes);
        } catch (e) {
          fail(e);
        }
        if (!el.isConnected) return;
        $("#explain").innerHTML =
          `<div class="info"><strong>${yes ? L("Good choice. ", "Boa escolha. ") : L("Try the highlighted option. ", "Veja a opção destacada. ")}</strong>${esc(why)}</div>${yes ? "" : reflection(qs[n])}<button type="button" class="primary" id="nextQ">${n === 2 ? L("Finish", "Concluir") : L("Next round", "Próxima rodada")}</button>`;
        $("#nextQ").focus();
        $("#nextQ").onclick = async (e) => {
          e.target.disabled = true;
          if (!yes && $("#explainChoice"))
            await saveReflection(qs[n], $("#explainChoice").value);
          if (++session.n < 3) return showQuestion();
          try {
            const perfect = session.score === 3;
            if (perfect) {
              const data = await api("practice", {
                tier: session.tier || 1,
                job: session.boss?.id,
              });
              Object.assign(state, data);
              refreshHud();
            }
            modal(
              L("Challenge complete", "Desafio concluído"),
              `<div class="stack"><div class="medal">${avatar()}<div><span>${perfect ? L("VICTORY", "VITÓRIA") : L("PRACTICE REPORT", "RESULTADO DO TREINO")}</span><h2>${session.score} / 3</h2></div></div><p>${perfect ? L("Now rehearse a real example in your own words.", "Agora pratique um caso real com suas palavras.") : L("Try again to get all three right. There is no penalty.", "Tente acertar as três. Sem penalidade.")}</p>${btn(session.drill ? "tool-drill" : session.tier ? "tier" : "practice", L("Try again", "Tentar de novo"), "rotate-ccw", "", session.drill || session.tier || 1)}${btn(session.boss ? "boss" : "levels", L("All levels", "Todos os níveis"), "trophy")}${btn("player", L("Back to profile", "Voltar ao perfil"), "arrow-left")}</div>`,
            );
            finale();
            progressFeedback();
          } catch (err) {
            fail(err);
          }
        };
      }),
  );
}
