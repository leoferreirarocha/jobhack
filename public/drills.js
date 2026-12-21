// Typed practice decks never execute code from the editor.
const drillLabels = () => ({
  logic: L("Logic", "Lógica"),
  office: L("Computer skills", "Informática"),
  programming: L("Programming", "Programação"),
  reading: L("Code reading", "Interpretação de código"),
  quiz: L("My questions", "Minhas perguntas"),
});
function skillDrills(kind) {
  const decks = {
    logic: [
      [
        L(
          "All A are B. No B is C. Can an A be C?",
          "Todo A é B. Nenhum B é C. Um A pode ser C?",
        ),
        L(
          "All trains use rails. No bus uses rails. Can a bus be a train?",
          "Todo trem usa trilhos. Nenhum ônibus usa trilhos. Um ônibus pode ser trem?",
        ),
        L("No", "Não"),
        L("Yes", "Sim"),
        L("It depends", "Depende"),
        L(
          "The two sets cannot intersect.",
          "Os dois conjuntos não podem se cruzar.",
        ),
      ],
      [
        L(
          "If A then B. B is true. What follows about A?",
          "Se A então B. B é verdadeiro. O que saber sobre A?",
        ),
        L(
          "Every rose is a flower. Is this flower a rose?",
          "Toda rosa é flor. Esta flor é uma rosa?",
        ),
        L("Unknown", "Indeterminado"),
        L("Always true", "Sempre verdadeiro"),
        L("Always false", "Sempre falso"),
        L(
          "An implication need not hold in reverse.",
          "A implicação inversa não é garantida.",
        ),
      ],
      [
        L(
          "A before B, C after B. Who comes last?",
          "A antes de B, C depois de B. Quem é o último?",
        ),
        L(
          "B follows A and precedes C. Which is last?",
          "B sucede A e precede C. Quem vem por último?",
        ),
        "C",
        "A",
        "B",
        L("The constraints imply A, B, C.", "A ordem exigida é A, B, C."),
      ],
    ],
    office: [
      [
        L(
          "Which spreadsheet reference locks both axes?",
          "Qual referência fixa linha e coluna?",
        ),
        L(
          "Which reference stays unchanged when copied diagonally?",
          "Qual referência não muda ao copiar na diagonal?",
        ),
        "$A$1",
        "$A1",
        "A$1",
        L("Each dollar sign fixes one axis.", "Cada cifrão fixa um eixo."),
      ],
      [
        L(
          "Which file is plain tabular text?",
          "Qual arquivo contém texto tabular simples?",
        ),
        L(
          "Which export can use commas between data fields?",
          "Qual exportação usa vírgulas entre os campos de dados?",
        ),
        "CSV",
        "PNG",
        "DOCX",
        L(
          "CSV stores records as delimited text.",
          "CSV guarda registros em texto delimitado.",
        ),
      ],
      [
        L(
          "Which control keeps headers visible while scrolling?",
          "Qual recurso mantém títulos visíveis ao rolar?",
        ),
        L(
          "Keep row 1 on screen when reading row 500.",
          "Mantenha a linha 1 na tela ao ler a linha 500.",
        ),
        L("Freeze panes", "Congelar painéis"),
        L("Protect range", "Proteger intervalo"),
        L("Filter rows", "Filtrar linhas"),
        L(
          "Freezing keeps the selected area in view.",
          "O congelamento fixa a área na tela.",
        ),
      ],
    ],
    programming: [
      [
        L(
          "Which structure implements FIFO?",
          "Qual estrutura implementa FIFO?",
        ),
        L(
          "Serve requests in order of arrival.",
          "Atenda pedidos na ordem em que chegaram.",
        ),
        L("Queue", "Fila"),
        L("Stack", "Pilha"),
        L("Set", "Conjunto"),
        L(
          "The first item in leaves first.",
          "O primeiro a entrar sai primeiro.",
        ),
      ],
      [
        L(
          "Which operation typically halves an ordered search interval?",
          "Qual busca costuma dividir o intervalo ordenado ao meio?",
        ),
        L(
          "Pick a search for a sorted array with logarithmic worst case.",
          "Busque em vetor ordenado com pior caso logarítmico.",
        ),
        L("Binary search", "Busca binária"),
        L("Linear search", "Busca linear"),
        L("Depth-first search", "Busca em profundidade"),
        L(
          "Comparison with the middle eliminates half.",
          "Comparar com o meio elimina metade.",
        ),
      ],
      [
        L(
          "Which operation can preserve an existing input array in JavaScript?",
          "Qual operação preserva o vetor de entrada em JavaScript?",
        ),
        L(
          "Select the operation that returns a new array without sorting in place.",
          "Qual operação retorna outro vetor sem ordenar no original?",
        ),
        "a.map(x => x+1)",
        "a.splice(0,1)",
        "a.reverse()",
        L(
          "This map callback leaves the original array intact.",
          "Este map não modifica o vetor original.",
        ),
      ],
    ],
    reading: [
      [
        "Python · sum(range(1, 4))",
        "Python · sum([2, 1, 3])",
        "6",
        "10",
        "3",
        L("The inputs are 1, 2 and 3.", "As parcelas são 1, 2 e 3."),
      ],
      [
        "JavaScript · [1,2,3].filter(x=>x>1).length",
        "JavaScript · [4,5,6].filter(x=>x<6).length",
        "2",
        "1",
        "3",
        L("Two items pass the condition.", "Dois itens passam pela condição."),
      ],
      [
        "Python · len(set([1,2,2,3]))",
        "Python · len(set('abca'))",
        "3",
        "4",
        "2",
        L(
          "A set stores distinct values.",
          "Conjuntos guardam elementos distintos.",
        ),
      ],
    ],
  };
  return kind === "quiz"
    ? state.tools.items
        .filter((x) => x.kind === "quiz" && x.hero === heroKey())
        .map((x) => [x.name, x.variant, x.answer, x.b, x.c, x.text, x.id])
    : decks[kind];
}
function retryVariant(topic) {
  const prev = state.roster.attempts[topic];
  const review = reviewFor(topic);
  return review ? 1 - review.variant : prev ? 1 - prev.variant : 0;
}
function prioritize(items) {
  const weight = (x) => {
    const p = state.roster.attempts[x.topic];
    const review = reviewFor(x.topic);
    if (review) return review.due <= state.progress.day ? -20000 : 20000;
    return p?.retry ? -10000 : p ? p.hits : 0;
  };
  return randomOrder(items).sort((a, b) => weight(a) - weight(b));
}
function drillSession(kind) {
  const rows = skillDrills(kind);
  if (rows.length < 3) return toolCollection("quiz");
  const qs = prioritize(
    rows.map(([a, b, ...rest], i) => {
      const topic = kind + ":" + (rest[4] || i),
        variant = retryVariant(topic);
      return { q: [variant ? b : a, ...rest.slice(0, 4)], topic, variant };
    }),
  ).slice(0, 3);
  playFX("duel");
  session = { qs, n: 0, score: 0, combo: 0, drill: kind };
  showQuestion();
}
function pathRounds(tier = 0, job = null) {
  const reg = professions(),
    a = heroKey(),
    jobPicks = job ? rankPaths(reg, job.title, job.tags?.join(" ") || "") : [];
  const pack = !a && jobPicks[0]?.weight ? jobPicks[0] : activePack(a, reg);
  const qs = prioritize(
    pack.units.map((u, i) => {
      const topic =
        (pack.id === a || (!a && pack.id === "general") ? "path" : pack.id) +
        ":" +
        i;
      const row = caseRow(pack, i, retryVariant(topic), tier || 2, job);
      row.topic = topic;
      if (!job) row.q[0] = u.title + " · " + row.q[0];
      return row;
    }),
  );
  if (tier) {
    // Keep expert and engine-specific cases when the vacancy fits this class.
    const matches = job && fieldCase(job) === pack.id;
    const pool = interview(tier, matches ? job : null);
    const expert = matches && tier >= 2;
    const extra = expert ? 0 : 2;
    if (!state.roster.attempts[qs[2].topic]?.retry) {
      const q = pool[extra];
      if (job && !matches)
        q[0] = job.company + " · " + job.title + " — " + q[0];
      qs[2] = { q, topic: "tier:" + tier + ":" + extra };
    }
  }
  return qs;
}

function reviewFor(topic) {
  return state.practiceReviews?.[heroKey() + ":" + (topic || "general")];
}
async function saveReflection(item, text, clear = false) {
  try {
    state.practiceReviews = await api("practiceReview", {
      hero: heroKey(),
      topic: item.topic || "general",
      variant: item.variant || 0,
      note: text.trim(),
      clear,
    });
  } catch (error) {
    fail(error);
  }
}
function reflection(item) {
  const prior = reviewFor(item.topic);
  return `<div class="inlineReview"><label>${L("What would you change and why? (optional)", "O que você mudaria e por quê? (opcional)")}<textarea id="explainChoice" rows="2" maxlength="300"></textarea></label>
 <small>${L("Self-check: identify the risk, describe your decision and say how to verify it. A different case takes priority in three days, on this device.", "Confira se identificou o risco, explicou sua decisão e disse como verificá-la. Outro cenário ganha prioridade em três dias neste computador.")}</small>
 ${prior?.note ? `<p>${L("Last note", "Nota anterior")} · ${esc(prior.note)}</p>` : ""}</div>`;
}
