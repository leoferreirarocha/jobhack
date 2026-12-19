// Workbench tools share only small, explicitly typed local records.
const toolNames = () => ({
  project: L("Portfolio", "Portfólio"),
  person: L("Recruiter contacts", "Contatos de recrutamento"),
  gig: L("Freelance exchange", "Mural freelance"),
  quiz: L("Challenge editor", "Editor de desafios"),
  alerts: L("Listing alerts", "Alertas de vagas"),
  world: L("Remote from Brazil", "Remoto do Brasil"),
  studios: L("Brazilian studio radar", "Radar de estúdios brasileiros"),
  drills: L("Extra drills", "Treinos extras"),
});
function visibleAlerts(all = false) {
  const ids = new Set([...result.items, ...tracked.items].map((j) => j.id));
  const terms = state.profile.roles
    .split(/[,;\n]/)
    .map(normalizeWords)
    .filter(Boolean);
  return state.alerts.filter(
    (x) =>
      all ||
      ids.has(x.id) ||
      (!x.active &&
        terms.some((t) =>
          (" " + normalizeWords(x.title) + " ").includes(" " + t + " "),
        )),
  );
}
function signalBadges(j) {
  return (
    (j.scope === "br"
      ? badge(L("Remote · Brazil listed", "Remoto · Brasil citado"), "good")
      : j.scope === "wide"
        ? badge(
            L("Global or regional · check", "Global ou regional · verificar"),
          )
        : "") +
    (j.freelance ? badge(L("Freelance signal", "Indício freelance")) : "")
  );
}
function toolHub() {
  const names = toolNames();
  modal(
    L("Workbench", "Ferramentas"),
    `<div class="stack">${pathSummary()}
 <div class="pathGrid">${["project", "person", "alerts", "world", "gig", "drills", "quiz", ...(gameCareer() ? ["studios"] : [])].map((k, i) => `<button class="pathTile" data-action="tool-${k}"><span class="markNo">0${i + 1}</span>${names[k]}</button>`).join("")}</div>
 <small>${L("Tools use this PC. For portfolio ranking or AI coaching open a job. You control every export.", "As ferramentas usam este PC. Abra uma vaga para comparar projetos ou usar a IA. Você controla as exportações.")}</small></div>`,
  );
}
const toolHome = () =>
  btn("tool-hub", L("Workbench", "Ferramentas"), "arrow-left", "text");
function alertPanel(all = false, limit = 60) {
  const labels = {
    closed: L(
      "Left employer board · likely closed",
      "Saiu do quadro · possível encerramento",
    ),
    new: L("New", "Nova"),
    reopened: L("Reopened", "Reaberta"),
    missing: L("Left preview", "Saiu da prévia"),
    returned: L("Returned to preview", "Voltou à prévia"),
  };
  const rows = visibleAlerts(all);
  modal(
    toolNames().alerts,
    `<div class="stack"><div class="actions">${toolHome()}${btn("tool-alerts", all ? L("My search", "Minha busca") : L("All sources", "Todas as fontes"), "", "", all ? "" : "all")}${btn("tool-read", L("Mark all read", "Marcar todas como lidas"), "circle-check")}</div>
 <small>${L("Latest change per listing after a successful refresh. The first snapshot is a baseline. Removed listings may be expired or unlisted. Match by current results, tracked jobs or removed titles.", "Última mudança por vaga após atualização bem-sucedida. A primeira consulta é a base. Uma vaga removida pode ter expirado ou saído do ar. O filtro usa resultados, vagas acompanhadas e títulos removidos.")}</small>
 ${
   rows
     .slice(0, limit)
     .map(
       (x) =>
         `<div class="record"><div>${badge(labels[x.kind], x.n > state.tools.read ? "good" : "")} <small>${stamp(x.at)}</small><b>${esc(x.title)}</b><small>${esc(x.company)}</small></div>${x.active ? btn("detail", L("Open", "Abrir"), "arrow-right", "", x.id) : ""}</div>`,
     )
     .join("") || empty(L("No changes yet", "Sem mudanças por enquanto"))
 }
 ${rows.length > limit ? btn("tool-alerts", L("More", "Mais"), "plus", "", (all ? "all" : "mine") + ":" + (limit + 60)) : ""}</div>`,
  );
}
function rankProjects(j, projects) {
  const corpus =
    " " +
    normalizeWords(j.title + " " + j.text + " " + (j.tags || []).join(" ")) +
    " ";
  const vocabulary = new Set(
    corpus
      .split(" ")
      .filter(
        (w) =>
          w.length >= 5 &&
          !"about their these those would other where which years experience conhecimento empresa trabalho vaga experiencia sobre para muito entre você nossa equipe".includes(
            w,
          ),
      ),
  );
  return projects
    .map((x) => {
      const tags = [
        ...new Set(
          x.tags
            .split(/[,;\n]/)
            .map((t) => t.trim())
            .filter(
              (t) =>
                normalizeWords(t) &&
                corpus.includes(" " + normalizeWords(t) + " "),
            ),
        ),
      ];
      const words = [
        ...new Set(
          normalizeWords(x.name + " " + x.text)
            .split(" ")
            .filter(
              (w) =>
                vocabulary.has(w) && !tags.some((t) => normalizeWords(t) === w),
            ),
        ),
      ].slice(0, 5);
      return {
        x,
        matched: [...tags, ...words],
        score: tags.length * 4 + words.length,
      };
    })
    .filter((r) => r.score)
    .sort((a, b) => b.score - a.score)
    .slice(0, 3);
}
function jobTools(j) {
  const list = rankProjects(
    j,
    state.tools.items.filter((x) => x.kind === "project"),
  );
  return `<details class="medalBook" ${list.length ? "open" : ""}><summary>${L("Portfolio & interview prep", "Portfólio e preparação")} · ${list.length}</summary>
 <div class="stack"><small>${list.length ? L("Show these first. Matching tags count more than shared words.", "Apresente estes primeiro. Etiquetas em comum pesam mais que palavras.") : L("Add a project with relevant skills to see recommendations.", "Cadastre um projeto com habilidades relevantes para receber sugestões.")}</small>
 ${list.map(({ x, matched }) => `<div class="record"><div><b>${esc(x.name)}</b><small>${esc(matched.join(" · "))}</small></div>${x.url ? link(x.url, L("Project", "Projeto")) : ""}</div>`).join("")}
 <div class="actions">${btn("tool-edit", L("Add project", "Novo projeto"), "plus", "", "project:job")}${btn("tool-edit", L("Add contact", "Novo contato"), "plus", "", "person:job")}${btn("tool-coach", L("Local AI review", "Revisão com IA local"), "star")}</div></div></details>`;
}
const toolCards = (kind) =>
  state.tools.items
    .filter((x) => x.kind === kind && (kind !== "quiz" || x.hero === heroKey()))
    .sort((a, b) => (a.due || "9999").localeCompare(b.due || "9999"));
function toolCollection(kind) {
  const items = toolCards(kind),
    shared = kind === "gig" || kind === "quiz";
  modal(
    toolNames()[kind],
    `<div class="stack"><div class="actions">${toolHome()}${btn("tool-edit", L("Add", "Adicionar"), "plus", "primary", kind)}${kind === "gig" ? btn("tool-market", L("Search connected sources", "Buscar nas fontes"), "search") : ""}${kind === "quiz" && items.length >= 3 ? btn("tool-drill", L("Play", "Jogar"), "trophy", "", "quiz") : ""}</div>
 ${kind === "person" ? contactOverview(items) : ""}
 ${kind === "quiz" ? info(L("Add three questions for a duel with this career. The second prompt tests the same answer in a different situation.", "Adicione três perguntas para duelar nesta carreira. A segunda pergunta testa a mesma resposta em outra situação.")) : ""}
 ${
   shared
     ? `<details class="medalBook"><summary>${L("Share a local pack", "Compartilhar pacote local")}</summary>
 <small>${L("Export includes all displayed entries and any text or links you added. Check them before sharing. Import only trusted files. No public upload.", "A exportação inclui todos os registros exibidos e seus textos e links. Confira antes de compartilhar. Importe apenas arquivos confiáveis. Não há publicação pública.")}</small>
 <div class="actions">${items.length ? btn("tool-export", L("Export JSON", "Exportar JSON"), "download", "", kind) : ""}</div>
 <label>${L("Import JSON", "Importar JSON")}<input id="packFile" type="file" accept=".json"></label>${btn("tool-import", L("Import", "Importar"), "upload", "", kind)}</details>`
     : ""
 }
 ${
   items
     .map(
       (
         x,
       ) => `<div class="record"><div><b>${esc(x.name)}</b><small>${esc([x.company, x.address, x.tags].filter(Boolean).join(" · "))}</small>
 ${x.due ? badge(x.due + (x.due <= state.progress.day ? (kind === "gig" ? L(" · check deadline", " · conferir prazo") : L(" · follow up", " · retomar")) : ""), x.due <= state.progress.day ? "warm" : "") : ""}
 <p>${esc(x.text)}</p>${x.url ? link(x.url, L("Visit link", "Abrir link")) : ""}</div>${kind === "person" ? btn("quest-log", L("Timeline", "Histórico"), "calendar-days", "", x.id) : ""}${btn("tool-edit", L("Edit", "Editar"), "", "", "" + kind + ":" + x.id)}</div>`,
     )
     .join("") || empty(L("Nothing saved yet", "Nada salvo ainda"))
 }</div>`,
  );
}
function editCard(id) {
  const [kind, key] = id.split(":"),
    j = key === "job" ? activeJob : null;
  const v = toolCards(kind).find((x) => x.id === key) || {
    company: j?.company,
    address: j?.contacts?.[0],
  };
  const labels = {
    name:
      kind === "quiz"
        ? L("Question", "Pergunta")
        : kind === "person"
          ? L("Contact name", "Nome do contato")
          : L("Title", "Título"),
    company: L("Organization", "Organização"),
    address: L("Email or profile", "E-mail ou perfil"),
    due:
      kind === "person"
        ? L("Next follow-up", "Próximo contato")
        : L("Deadline", "Prazo"),
    url: L("Link (HTTPS)", "Link (HTTPS)"),
    tags: L("Skills, comma-separated", "Habilidades separadas por vírgula"),
    answer: L("Correct answer", "Resposta certa"),
    variant: L("Alternative scenario", "Cenário alternativo"),
    b: L("Alternative 1", "Alternativa 1"),
    c: L("Alternative 2", "Alternativa 2"),
  };
  const keys = {
    quiz: ["name", "variant", "answer", "b", "c"],
    gig: ["name", "company", "url", "due"],
    project: ["name", "tags", "url"],
    person: ["name", "company", "address", "url", "due"],
  }[kind];
  modal(
    toolNames()[kind],
    `<form id="toolForm" class="stack">
 ${keys.map((k) => input(labels[k], k, v[k] || "", "", k === "due" ? "date" : k === "url" ? "url" : "text", k === "name" || kind === "quiz" ? "required" : "")).join("")}
 <label>${kind === "quiz" ? L("Explanation", "Explicação") : L("Notes or description", "Notas ou descrição")}<textarea name="text" rows="4">${esc(v.text || "")}</textarea></label>
 <div class="actions">${btn("tool-save", t("Save"), "bookmark", "primary", id)}${v.id ? btn("tool-delete", t("Remove"), "trash-2", "danger", id) : ""}${j ? btn("detail", L("Back", "Voltar"), "arrow-left", "", j.id) : btn("tool-" + kind, L("Back", "Voltar"), "arrow-left")}</div></form>`,
  );
  $("#toolForm").onsubmit = (e) => {
    e.preventDefault();
    $("#toolForm [data-action=tool-save]").click();
  };
}
async function commitTool(payload) {
  state.tools = await api("toolkit", { ...payload, hero: heroKey() });
  if ($(".pathDock")) $(".pathDock").outerHTML = careerDock();
  refreshBell();
}
async function findScope(kind, limit = 50) {
  const world = kind === "world";
  const profile = {
    ...state.profile,
    signals: true,
    ...(world ? { place: "", modes: [], strict: false } : {}),
  };
  const resp = await api("search", { profile, version: equipped });
  const rows = resp.items
    .filter(
      (x) =>
        !x.stale && (world ? ["br", "wide"].includes(x.scope) : x.freelance),
    )
    .sort((a, b) => Number(b.scope === "br") - Number(a.scope === "br"));
  modal(
    world ? toolNames().world : toolNames().gig,
    `<div class="stack">${toolHome()}${info(world ? L("Cached remote roles across locations. Brazil mentioned first, then regional and global signals. Check country and work authorization in the original.", "Vagas remotas já consultadas, sem filtro de local. Brasil citado primeiro, depois sinais regionais ou globais. Confira país e autorização no anúncio.") : L("Freelance and contractor terms in your filtered jobs. Verify the arrangement.", "Termos de trabalho independente nas vagas filtradas. Confira o contrato."))}
 ${
   rows
     .slice(0, limit)
     .map(
       (j) =>
         `<div class="record"><div>${signalBadges(j)}<b>${esc(j.title)}</b><small>${esc(j.company + " · " + j.location)}</small></div>${btn("detail", L("Open", "Abrir"), "arrow-right", "", j.id)}</div>`,
     )
     .join("") ||
   empty(
     L(
       "No current signals. Refresh jobs or widen your filters.",
       "Sem indícios atuais. Atualize a busca ou amplie os filtros.",
     ),
   )
 }
 ${limit < rows.length ? btn("tool-" + kind, L("More", "Mais"), "plus", "", limit + 50) : ""}</div>`,
  );
}
function indieRadar() {
  if (!gameCareer()) return picker();
  const leads = [
    ["1M Bits Horde", "www.1mbitshorde.com/jobs"],
    ["Big Moxi Games", "bigmoxigames.com/careers"],
    ["Double Dash Studios", "www.doubledashstudios.com/careers"],
    ["Rogue Snail", "roguesnail.com/pt/Vagas/"],
    ["Mobo Games", "mobogames.com.br/trabalhe-conosco/"],
    ["Pipa Studios", "www.pipastudios.com/jobs/"],
    ["LT Studios", "ltstudios.com.br/"],
    ["Long Hat House", "www.longhathouse.com/"],
    ["Behold Studios", "www.beholdstudios.com.br/"],
    ["Dumativa", "www.dumativa.com.br/"],
    ["Gixer", "www.gixer.com.br/"],
    ["Games From The Abyss", "www.gamesfromtheabyss.net/"],
  ];
  modal(
    toolNames().studios,
    `<div class="stack">${toolHome()}${info(L("Curated career pages and independent studios. Links are leads, not confirmed openings.", "Páginas de carreiras e estúdios independentes selecionados. Os links são pistas, sem confirmação de vaga aberta."))}
 ${leads.map(([name, href], i) => `<div class="record"><b>${name}</b>${link("https://" + href, i < 6 ? L("Careers", "Carreiras") : L("Studio", "Estúdio"))}</div>`).join("")}
 ${link("https://www.industriadejogos.com.br/empregos/talent-pool/", L("More studios at IDJ", "Mais estúdios na IDJ"))}${btn("tool-person", toolNames().person, "bookmark")}</div>`,
  );
}
async function coachPanel() {
  const job = activeJob.id;
  modal(
    L("Local AI coach", "Assistente de IA local"),
    `<div class="stack"><b>${esc(activeJob.title)}</b>
 ${info(L("Optional Ollama on this PC. Use a downloaded model and set OLLAMA_NO_CLOUD=1. On request only, send the listing and your written answer or equipped resume excerpt to localhost. Check every suggestion.", "Ollama opcional neste PC. Use modelo baixado e configure OLLAMA_NO_CLOUD=1. Só ao clicar, envie a vaga e sua resposta ou trecho do currículo equipado ao servidor local. Confira cada sugestão."))}
 ${link("https://docs.ollama.com/faq", "Ollama FAQ")}
 <div id="coachSetup">${L("Checking installed models…", "Verificando modelos instalados…")}</div>
 <div class="pre" role="status" id="coachText"></div>${btn("detail", L("Back to job", "Voltar à vaga"), "arrow-left", "", job)}</div>`,
  );
  const target = $("#coachSetup");
  const { models } = await api("toolkit", { op: "models" });
  if (!target.isConnected) return;
  target.innerHTML = models.length
    ? `<label>${L("Local model", "Modelo local")}<select id="model">${options(models, "")}</select></label>
 <label>${L("How would your experience help you in this role?", "Como sua experiência ajudaria nesta vaga?")}<textarea id="response" maxlength="3000"></textarea></label>
 <div class="actions">${btn("tool-feedback", L("Review answer", "Revisar resposta"), "star", "primary", "answer")}${btn("tool-feedback", L("Review resume", "Revisar currículo"), "file-text", "", "resume")}</div>`
    : info(L("No local model found.", "Nenhum modelo local encontrado."));
}
async function toolAction(cmd, id = "") {
  if (["person", "project", "quiz", "gig"].includes(cmd))
    return toolCollection(cmd);
  const [kind, key] = id.split(":");
  switch (cmd) {
    case "hub":
      return toolHub();
    case "studios":
      return indieRadar();
    case "alerts":
      return alertPanel(kind === "all", Number(key) || 60);
    case "read":
      await commitTool({ op: "read", n: state.alerts[0]?.n || 0 });
      return alertPanel();
    case "world":
    case "market":
      return findScope(cmd, Number(id) || 50);
    case "edit":
      return editCard(id);
    case "save":
    case "delete": {
      const form = $("#toolForm");
      if (cmd === "save" && !form.reportValidity()) return;
      if (
        cmd === "delete" &&
        !confirm(L("Delete this record?", "Excluir este registro?"))
      )
        return;
      await commitTool({
        op: cmd,
        id: key === "job" ? "" : key,
        card: { kind, ...Object.fromEntries(new FormData(form)) },
      });
      return key === "job" ? detail(activeJob.id) : toolCollection(kind);
    }
    case "drills":
      return modal(
        toolNames().drills,
        `<div class="stack">${Object.entries(drillLabels())
          .map(([k, name]) => btn("tool-drill", name, "trophy", "", k))
          .join(
            "",
          )}${btn("tool-quiz", toolNames().quiz, "plus")}${toolHome()}</div>`,
      );
    case "drill":
      return drillSession(id);
    case "export":
      return download(
        new Blob(
          [
            JSON.stringify(
              toolCards(id).map(({ hero, id, ...rest }) => rest),
              null,
              2,
            ),
          ],
          { type: "application/json" },
        ),
        "JobHack-" + id + ".json",
      );
    case "import": {
      const file = $("#packFile").files[0];
      if (!file || file.size > 800000)
        throw Error(
          L(
            "Select a JSON file under 800 KB.",
            "Selecione um JSON com menos de 800 KB.",
          ),
        );
      const cards = JSON.parse(await file.text());
      if (!Array.isArray(cards) || cards.some((x) => x?.kind !== id))
        throw Error(L("Wrong pack type.", "Tipo de pacote incorreto."));
      await commitTool({ op: "import", cards });
      return toolCollection(id);
    }
    case "coach":
      return coachPanel();
    case "feedback": {
      const panel = $("#coachText");
      panel.textContent = L("Reviewing…", "Revisando…");
      try {
        const r = await api("toolkit", {
          op: "coach",
          job: activeJob.id,
          answer: $("#response").value,
          mode: id,
          model: $("#model").value,
        });
        panel.textContent = r.feedback;
      } catch (e) {
        panel.textContent = "";
        throw e;
      }
    }
  }
}
