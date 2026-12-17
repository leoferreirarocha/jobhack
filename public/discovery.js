function filterAdditions(p) {
  return `<div class="grid">
 <label>${L("Posting date", "Data da publicação")}<select name="days">${["", 1, 3, 7, 14, 30, 90].map((d) => `<option value="${d}" ${Number(d) === Number(p.days || 0) ? "selected" : ""}>${d ? (d === 1 ? L("Today", "Hoje") : L("Last " + d + " days", "Últimos " + d + " dias")) : L("Any date", "Qualquer data")}</option>`).join("")}</select></label>
 </div>
 ${affinityFilters(p)}
 ${input(L("Exclude companies (comma-separated)", "Excluir empresas (separadas por vírgula)"), "companies", p.companies || "")}
 ${check("equivalent", L("Include related English and Portuguese titles", "Incluir cargos equivalentes em português e inglês"), p.equivalent)}
 ${check("newOnly", L("Only jobs discovered today", "Somente vagas descobertas hoje"), p.newOnly)}
 ${check("untracked", L("Hide jobs already saved or applied to", "Ocultar vagas salvas ou com candidatura"), p.untracked)}
 <small>${L("A date limit excludes undated postings. Discovery refers to the first time this PC saw a listing, even if it was posted earlier.", "Um limite de data exclui anúncios sem data. A descoberta considera a primeira vez que este PC encontrou a vaga, mesmo quando a publicação for anterior.")}</small>`;
}
function dueJobs() {
  return tracked.items.filter(
    (j) =>
      j.follow &&
      j.follow <= result.today &&
      !["Oculta", "Encerrada"].includes(j.status),
  );
}
function searchTools() {
  const due = dueJobs().length;
  const count = result.items.filter(
    (j) => j.firstSeen === result.today && !j.stale,
  ).length;
  return `<div class="queryTools">${gamesButton()}${btn("saveSearch", L("Save search", "Salvar busca"), "bookmark", "")}
 ${btn("savedSearches", L("Saved searches", "Buscas salvas") + " (" + Object.keys(state.searches).length + ")", "list-checks")}
 ${btn("today", L("Found today", "Descobertas hoje") + " · " + count, "sparkles", state.profile.newOnly ? "primary" : "")}
 ${due ? btn("due", L("Follow-ups due", "Retornos pendentes") + " · " + due, "calendar-days", "attention") : ""}</div>`;
}
function savedSearches() {
  const names = Object.keys(state.searches);
  modal(
    L("Saved searches", "Buscas salvas"),
    `<div class="stack">${
      names
        .map((name) => {
          const f = state.searches[name];
          return `<section class="panel"><div class="heading"><h3>${esc(name)}</h3>${btn("forget", t("Remove"), "trash-2", "icon danger", name)}</div>
  <p>${esc(f.roles || t("All roles"))} · ${esc(f.place || t("All locations"))}</p>
  ${btn("useSearch", L("Open search", "Abrir busca"), "arrow-right", "primary", name)}</section>`;
        })
        .join("") ||
      empty(
        L("No saved searches yet", "Nenhuma busca salva"),
        L(
          "Set your filters and choose Save search.",
          "Ajuste os filtros e selecione Salvar busca.",
        ),
      )
    }</div>`,
  );
}
async function saveCurrent() {
  const profile = {
    ...state.profile,
    ...Object.fromEntries(new FormData($("#search"))),
  };
  const name = prompt(
    L("Name this search", "Nome da busca"),
    [profile.roles, profile.place].filter(Boolean).join(" · ").slice(0, 60),
  )
    ?.trim()
    .slice(0, 60);
  if (!name) return;
  if (
    Object.hasOwn(state.searches, name) &&
    !confirm(L("Replace this saved search?", "Substituir esta busca salva?"))
  )
    return;
  await api("filters", { profile });
  await api("saveSearch", { name });
  limit = 16;
  await load();
  render();
  toast(
    L(
      "Search saved. Your scheduled plan has not changed.",
      "Busca salva. A rotina agendada continua igual.",
    ),
  );
}
async function showEvidence(id) {
  const version =
    activeJob?.id === id ? (activeJob.sourceNum ?? equipped) : equipped;
  const { pairs } = await api("evidence", { id, version });
  modal(
    L("Compare the evidence", "Conferir as evidências"),
    `<div class="stack">
 ${sourceName(version)}${removeDoc(version)}${info(L("Read the surrounding text before relying on a match. A mention may be a preference or a negation.", "Leia o contexto antes de considerar um termo como correspondência. Pode ser uma preferência ou uma negação."))}
 ${
   pairs
     .map(
       (
         p,
       ) => `<section class="panel"><div class="heading"><h3>${esc(labelOf(p.term))}</h3>${badge(p.source ? (p.review ? L("Review context", "Rever contexto") : L("Both", "Em ambos")) : L("Listing only", "Só na vaga"), p.source && !p.review ? "good" : "warm")}</div>
 <small>${L("JOB DESCRIPTION", "ANÚNCIO")}</small><p>${esc(p.listing)}</p>
 ${p.source ? `<small>${L("YOUR RESUME", "CURRÍCULO")}</small><p>${esc(p.source)}</p>` : ""}</section>`,
     )
     .join("") || empty(L("No terms detected", "Nenhum termo detectado"))
 }
 ${btn("detail", L("Back to job", "Voltar à vaga"), "arrow-left", "", id)}</div>`,
  );
}
function planDetails(f) {
  return [
    f.equivalent ? L("Related titles", "Cargos equivalentes") : "",
    f.days ? f.days + L(" days", " dias") : "",
    f.newOnly ? L("Discovered today", "Descobertas hoje") : "",
    f.untracked ? L("Untracked only", "Sem acompanhamento") : "",
    f.minMatch ? f.minMatch + "%+" : "",
    f.companies
      ? L("Exclude companies ", "Excluir empresas ") + f.companies
      : "",
  ];
}

function auditPanel(id) {
  return `<div class="audit"><div class="actions">${btn("previewPdf", L("Preview PDF", "Ver PDF"), "file-text", "", id)}${btn("audit", L("Check resume before applying", "Verificar currículo antes de enviar"), "list-checks", "", id)}</div><div id="audit-${id}"></div></div>`;
}
async function checkResume(id) {
  const textarea = $("#" + id),
    value = textarea.value;
  const slot = $("#audit-" + id);
  await saveStyle;
  const report = await api("audit", { text: value, style: activeStyle(id) });
  if (textarea.value !== value || !slot.isConnected) return;
  const tips = {
    email: L(
      "Check your contact details. No email address was recognized.",
      "Confira o contato. Nenhum endereço de e-mail foi identificado.",
    ),
    name: L(
      "Use your name alone on the first line. Put contact details below.",
      "Use apenas seu nome na primeira linha e os contatos abaixo.",
    ),
    dates: L(
      "Include the actual dates of your work or projects.",
      "Informe as datas reais de trabalho ou projetos.",
    ),
    evidence: L(
      "Add an Experience or Projects heading to make the work easier to find.",
      "Use um título como Experiência ou Projetos para facilitar a leitura.",
    ),
    long: L(
      "Split long passages into shorter accomplishments.",
      "Divida trechos longos em entregas mais curtas.",
    ),
    impact: L(
      "If you have records, include a concrete result or scale of work in one bullet.",
      "Se houver registros, inclua em um item um resultado concreto ou a escala do trabalho.",
    ),
    repeated: L(
      "Check for repeated bullet points.",
      "Confira se há itens repetidos.",
    ),
  };
  slot.innerHTML = `<div class="stack panel"><div class="chips">${badge(report.words + L(" words", " palavras"))}${badge(report.bullets + L(" bullets", " itens"))}${report.error ? "" : badge(L("A4 · 1 page · text verified", "A4 · 1 página · texto verificado"), "good")}</div>
 ${report.error ? info(labelOf(report.error)) : ""}
 ${report.issues.length ? "<ul>" + report.issues.map((k) => "<li>" + esc(tips[k]) + "</li>").join("") + "</ul>" : ""}
 ${report.extracted ? `<details><summary>${L("Read what the PDF parser sees", "Ler o que o extrator vê no PDF")}</summary><div class="pre">${esc(report.extracted)}</div></details>` : ""}
 <small>${L("These checks flag possible issues. Review the text and verify that the facts are correct.", "Os testes indicam possíveis problemas. Revise o texto e confirme os fatos.")}</small></div>`;
}
document.addEventListener("input", (event) => {
  if (["draft", "cvText"].includes(event.target.id))
    $("#audit-" + event.target.id)?.replaceChildren();
});
