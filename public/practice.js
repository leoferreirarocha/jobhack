// Fictional scenarios only. No applicant recordings, external requests or pass/fail predictions.
const rounds = () => [
  [
    L(
      "Tell me about a defect you found.",
      "Conte sobre um defeito que encontrou.",
    ),
    L(
      "I reproduced a checkout failure, isolated the retry step and added a regression test. The same case passed after the fix.",
      "Reproduzi uma falha no pagamento, isolei a etapa de repetição e criei um teste de regressão. O mesmo cenário passou após a correção.",
    ),
    L(
      "I pay close attention to detail and the team takes quality seriously.",
      "Presto muita atenção nos detalhes e a equipe leva qualidade a sério.",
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
      "I compared two proposals with the same test data. We agreed on the faster one and documented the trade-off.",
      "Comparei duas propostas com os mesmos dados. Escolhemos a mais rápida e documentamos a desvantagem.",
    ),
    L(
      "I explained why my approach was best until everyone agreed.",
      "Expliquei por que minha abordagem era melhor até todos concordarem.",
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
      "I used it in a prototype. In production I used a similar tool. Here is what transferred and what I still need to learn.",
      "Usei em um protótipo. Em produção usei outra ferramenta parecida. Posso mostrar o que aproveitei e o que ainda preciso aprender.",
    ),
    L(
      "I have a year of experience because I first heard about it last year.",
      "Tenho um ano de experiência porque ouvi falar dela no ano passado.",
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
      "A manual report now ran on schedule. I checked its totals against the original for two weeks.",
      "O relatório manual passou a rodar sozinho. Comparei os totais com o original durante duas semanas.",
    ),
    L(
      "I would estimate a huge productivity gain across the company.",
      "Estimo um ganho de produtividade enorme para toda a empresa.",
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
      "I owned the import logic and validation rules. A teammate designed the interface. We tested the workflow together.",
      "Fiz a importação e as regras de validação. Um colega desenhou a interface. Testamos o fluxo juntos.",
    ),
    L(
      "We all worked on the project from beginning to end.",
      "Todos trabalhamos no projeto do começo ao fim.",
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
      "I asked which step was blocking the customer, tried it with them and verified that they could complete it alone.",
      "Perguntei qual etapa travava o cliente, testei com ele e confirmei que conseguia terminar sozinho.",
    ),
    L(
      "I showed the customer all our available features.",
      "Mostrei ao cliente todas as funcionalidades disponíveis.",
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
    qs: rounds()
      .map((q) => ({ q, rand: Math.random() }))
      .sort((a, b) => a.rand - b.rand)
      .slice(0, 3),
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
 <div class="duelLine"><div class="eyebrow">${L("ROUND", "RODADA")} 0${n + 1} / 03 · ${session.tier ? tierNames()[session.tier - 1] : L("Quick play", "Partida rápida")}</div>${session.boss ? badge(session.boss.company) : btn("levels", L("Levels", "Níveis"), "trophy", "text")}</div><h3>${esc(question)}</h3>
 <p>${L("Choose the stronger fictional answer. Use your own facts in an interview.", "Escolha a melhor resposta fictícia. Na entrevista, use seus próprios fatos.")}</p>
 ${choices.map((c, i) => `<button type="button" class="answer" data-option="${i}">${esc(c)}</button>`).join("")}<div id="explain" class="stack"></div></div>`,
  );
  dialog.querySelectorAll(".answer").forEach(
    (el) =>
      (el.onclick = () => {
        dialog.querySelectorAll(".answer").forEach((b) => {
          b.disabled = true;
          if (choices[b.dataset.option] === a) b.classList.add("right");
        });
        const yes = choices[el.dataset.option] === a;
        combat(yes);
        if (yes) {
          session.score++;
        }
        $("#explain").innerHTML =
          `<div class="info"><strong>${yes ? L("Good choice. ", "Boa escolha. ") : L("Try the highlighted option. ", "Veja a opção destacada. ")}</strong>${esc(why)}</div><button type="button" class="primary" id="nextQ">${n === 2 ? L("Finish", "Concluir") : L("Next round", "Próxima rodada")}</button>`;
        $("#nextQ").focus();
        $("#nextQ").onclick = async (e) => {
          e.target.disabled = true;
          if (++session.n < 3) return showQuestion();
          try {
            const perfect = session.score === 3;
            if (perfect) {
              const data = await api("practice", {
                tier: session.tier || 1,
                job: session.boss?.id,
              });
              state.progress = data.progress;
              refreshHud();
            }
            modal(
              L("Challenge complete", "Desafio concluído"),
              `<div class="stack"><div class="medal">${avatar()}<div><span>${perfect ? L("VICTORY", "VITÓRIA") : L("PRACTICE REPORT", "RESULTADO DO TREINO")}</span><h2>${session.score} / 3</h2></div></div><p>${perfect ? L("Now rehearse a real example in your own words.", "Agora pratique um caso real com suas palavras.") : L("Try again to get all three right. There is no penalty.", "Tente acertar as três. Sem penalidade.")}</p>${btn(session.tier ? "tier" : "practice", L("Try again", "Tentar de novo"), "rotate-ccw", "", session.tier || 1)}${btn(session.boss ? "boss" : "levels", L("All levels", "Todos os níveis"), "trophy")}${btn("player", L("Back to profile", "Voltar ao perfil"), "arrow-left")}</div>`,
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
