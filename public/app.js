const $ = (selector) => document.querySelector(selector);
const content = $("#content"),
  dialog = $("#dialog");
const token = location.hash.slice(1) || sessionStorage.getItem("session");
sessionStorage.setItem("session", token);
history.replaceState(null, "", "/");
const navigation = [
  ["explore", "compass", "Explorar vagas"],
  ["track", "bookmark", "Minhas vagas"],
  ["cv", "file-text", "Currículo"],
  ["market", "chart-column", "Mercado"],
  ["auto", "send", "Piloto automático"],
  ["reports", "list-checks", "Relatórios"],
  ["sources", "database", "Fontes de vagas"],
  ["privacy", "shield-check", "Privacidade"],
];
const modes = ["Remoto", "Híbrido", "Presencial", "A confirmar"];
const levels = ["Júnior", "Pleno", "Sênior+", "Estágio", "Não informado"];
const kinds = ["CLT", "PJ", "A confirmar"];
const stages = [
  "Salva",
  "Candidatura",
  "Entrevista",
  "Proposta",
  "Encerrada",
  "Oculta",
];
const esc = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (ch) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        ch
      ],
  );
const icon = (name) =>
  name
    ? '<i aria-hidden="true" style="--icon:url(/icons/' + name + '.svg)"></i>'
    : "";
const btn = (action, label, ico = "", cls = "", id = "") =>
  `<button type="button" class="${cls}" data-action="${action}" data-id="${esc(id)}">${icon(ico)}${esc(label)}</button>`;
const badge = (label, cls = "") =>
  `<span class="badge ${cls}">${esc(label)}</span>`;
const options = (list, current) =>
  list
    .map(
      (item) =>
        `<option ${item === current ? "selected" : ""}>${esc(item)}</option>`,
    )
    .join("");
const price = (n) =>
  Number(n).toLocaleString("pt-BR", {
    style: "currency",
    currency: "BRL",
    maximumFractionDigits: 0,
  });
const stamp = (value) =>
  value
    ? new Date(value).toLocaleString("pt-BR", {
        day: "2-digit",
        month: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
      })
    : "";
const input = (label, k, v = "", placeholder = "", type = "text", attrs = "") =>
  `<label>${label}<input name="${k}" placeholder="${esc(placeholder)}" type="${type}" value="${esc(v)}" ${attrs}></label>`;
const check = (name, label, selected = false, value = "yes") =>
  `<label class="check"><input type="checkbox" name="${name}" value="${esc(value)}" ${selected ? "checked" : ""}>${esc(label)}</label>`;
const info = (text) => `<div class="info">${esc(text)}</div>`;
const link = (url, text) =>
  `<a class="btn" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(text)} ${icon("arrow-up-right")}</a>`;
let state,
  result,
  tracked,
  view = "explore",
  sort = "Relevância",
  limit = 16,
  stage = "",
  timer,
  busy = false;
let activeJob;
function toast(text) {
  clearTimeout(timer);
  const target = $("#toast");
  target.textContent = text;
  target.className = "show";
  timer = setTimeout(() => (target.className = ""), 5500);
}
function fail(e) {
  if (dialog.open) {
    dialog.querySelector(".error")?.remove();
    const err = document.createElement("div");
    err.className = "error";
    err.textContent = e.message;
    dialog.querySelector(".inside").append(err);
    err.scrollIntoView({ block: "nearest" });
  } else toast(e.message);
}
async function api(cmd, data = {}, file = null) {
  const headers = { "X-JobPilot": token };
  if (file) headers["X-Name"] = encodeURIComponent(file.name);
  const r = await fetch("/api/" + cmd, {
    method: "POST",
    headers,
    body: file || JSON.stringify(data),
  });
  if (cmd === "pdf" && r.ok) return r.blob();
  const value = await r.json();
  if (!r.ok)
    throw new Error(value.error || "Não foi possível completar a operação.");
  return value;
}
function modal(title, html) {
  dialog.innerHTML = `<div class="top"><h2>${esc(title)}</h2><button class="icon" aria-label="Fechar" data-action="close">${icon("x")}</button></div><div class="inside">${html}</div>`;
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop = 0;
}
function download(blob, name) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}
function empty(label, sub = "") {
  return `<div class="empty">${icon("inbox")}<h3>${esc(label)}</h3>${sub ? "<p>" + esc(sub) + "</p>" : ""}</div>`;
}
function busyLabel() {
  $("#sync").disabled = busy;
  $("#sync").innerHTML =
    icon("refresh-cw") + (busy ? "Atualizando…" : "Atualizar vagas");
}
async function load() {
  state = await api("state");
  const profile = state.profile;
  [result, tracked] = await Promise.all([
    api("search", { profile }),
    api("search", { profile, tracked: true }),
  ]);
  const latest = state.boards
    .map((b) => b.updated)
    .sort()
    .at(-1);
  $("#timestamp").textContent = latest ? "Atualizado em " + stamp(latest) : "";
}
async function sync(mode = "sync") {
  if (busy) return toast("A busca está em andamento.");
  busy = true;
  busyLabel();
  try {
    const report = await api(mode);
    await load();
    const typed =
      view === "explore"
        ? Object.fromEntries(new FormData($("#search")))
        : null;
    if (["explore", "market", "track", "reports", "sources"].includes(view))
      render();
    if (typed)
      for (const key of ["roles", "place"])
        $("#search").elements[key].value = typed[key];
    if (mode !== "sync") showReport(state.reports[0]);
    else
      toast(
        report.scanned +
          " anúncios consultados. " +
          report.rows.length +
          " nos filtros." +
          (report.errors.length ? " Confira as fontes com falha." : ""),
      );
  } finally {
    busy = false;
    busyLabel();
  }
}
function render() {
  const selected = navigation.find((n) => n[0] === view);
  $("#title").textContent = selected[2];
  document.title = "JobPilot • " + selected[2];
  $("#nav").innerHTML = navigation
    .map(
      ([k, i, name], idx) =>
        (idx === 0
          ? '<div class="navlabel">Área de trabalho</div>'
          : idx === 4
            ? '<div class="navlabel">Automação</div>'
            : "") + btn("nav", name, i, k === view ? "active" : "", k),
    )
    .join("");
  content.innerHTML = {
    explore,
    cv,
    track,
    market,
    auto,
    reports,
    sources,
    privacy,
  }[view]();
  if (view === "explore" || view === "track") list();
}
function navigate(to) {
  if (
    view === "cv" &&
    $("#cvText")?.value !== state.resume &&
    !confirm("Descartar alterações ainda não salvas do currículo?")
  )
    return;
  dialog.close();
  view = to;
  limit = 16;
  render();
  window.scrollTo(0, 0);
}
function stats() {
  const n = (s) => tracked.items.filter((j) => j.status === s).length;
  return `<section class="panel"><h3>${icon("briefcase-business")}Minha jornada</h3><div class="stats">${[
    ["Salvas", n("Salva")],
    ["Candidaturas", n("Candidatura")],
    ["Entrevistas", n("Entrevista")],
    ["Propostas", n("Proposta")],
  ]
    .map(([k, v]) => `<div><b>${v}</b><small>${k}</small></div>`)
    .join("")}</div>
 <div class="rule"></div>${btn("nav", "Acompanhar vagas", "arrow-right", "text", "track")}</section>`;
}
function bars(n) {
  return result.market
    .slice(0, n)
    .map(
      ([term, num]) =>
        `<div class="barlabel"><strong>${esc(term)}</strong><span>${num} de ${result.items.length}</span></div><div class="bar"><div class="${result.mine.includes(term) ? "owned" : ""}" style="width:${(100 * num) / result.items.length}%"></div></div>`,
    )
    .join("");
}
function explore() {
  const p = state.profile;
  const count =
    ["omit", "extra", "required", "CLT", "PJ", "paid", "strict"].filter(
      (k) => p[k],
    ).length + ["modes", "levels", "kinds"].filter((k) => p[k].length).length;
  const has = !!state.resume;
  return `<section class="hero"><div><h2>${has ? "Seu radar de vagas" : "Encontre sua próxima vaga"}</h2><p>${has ? "Compare os anúncios com seu currículo e prepare uma versão para cada oportunidade." : "Adicione seu currículo para ver quais vagas combinam com a sua experiência."}</p>
 ${has ? btn("nav", "Ver análise do mercado", "chart-column", "primary", "market") : btn("nav", "Adicionar currículo", "upload", "primary", "cv")}</div></section>
 <form id="search" class="search"><label>${icon("search")}<input aria-label="Cargos" name="roles" placeholder="Cargo ou termos separados por vírgula" value="${esc(p.roles)}"></label><label>${icon("map-pin")}<input aria-label="Local" name="place" placeholder="Cidade ou país" value="${esc(p.place)}"></label>
 ${btn("filters", "Filtros" + (count ? " (" + count + ")" : ""), "sliders-horizontal")}<button class="primary">Buscar</button></form>
 ${result.suggestions.length ? '<div class="actions" style="margin:-6px 0 22px"><small>Áreas com termos em comum</small>' + result.suggestions.map((s) => btn("suggest", s.name + " · " + s.count, "", "", s.roles)).join("") + "</div>" : ""}
 ${state.boards.some((b) => b.error) ? "<p>Algumas fontes falharam. " + btn("nav", "Ver detalhes", "", "text", "sources") + "</p>" : ""}
 <div class="layout"><section><div class="heading"><h2>${result.items.length} ${result.items.length === 1 ? "oportunidade" : "oportunidades"}</h2><select id="sort" class="sort" aria-label="Ordenar">${options(["Relevância", "Mais recentes", "Maior salário"], sort)}</select></div>
 <div class="joblist" id="list"></div></section>
 <div class="stack">${stats()}<section class="panel"><h3>${icon("chart-no-axes-column")}Termos frequentes</h3><p>Menções nas vagas filtradas</p>${bars(5) || "<small>Sem termos para comparar.</small>"}${btn("nav", "Explorar mercado", "arrow-right", "text", "market")}</section>
 <div class="panel"><h3>${icon("plus")}Outra oportunidade</h3><p>Analise um anúncio encontrado em outro site.</p>${btn("manual", "Colar anúncio", "file-text")}</div></div></div>`;
}
function card(j) {
  const palettes = [
    ["#e6e6ff", "#5642a4"],
    ["#e3f3f7", "#12647b"],
    ["#ffebdf", "#b94a14"],
    ["#dbf5e8", "#086649"],
    ["#fee6ed", "#b53665"],
  ];
  const idx =
    [...j.company].reduce((sum, c) => sum + c.codePointAt(0), 0) %
    palettes.length;
  const [bg, fg] = palettes[idx];
  const initials = j.company
    .split(/\s+/)
    .slice(0, 2)
    .map((t) => t[0])
    .join("")
    .toUpperCase();
  const date = j.date
    ? Math.floor((Date.parse(result.today) - Date.parse(j.date)) / 86400000)
    : null;
  const age =
    date === null
      ? ""
      : date <= 0
        ? "Hoje"
        : date === 1
          ? "Ontem"
          : "Há " + date + " dias";
  const mark = j.status || j.delivery;
  return `<article class="card" data-job="${j.id}"><div class="entry">
 <div class="logo" style="--tint:${bg};--color:${fg}">${esc(initials)}</div>
 <div class="name"><button data-action="detail" data-id="${j.id}">${esc(j.title)}</button><div class="company">${esc(j.company)}${age ? " &nbsp;·&nbsp; " + age : ""}</div></div>
 <button aria-label="${mark ? "Acompanhar" : "Salvar"} vaga" title="${mark ? "Acompanhar" : "Salvar"}" class="icon bookmark ${mark ? "on" : ""}" data-action="save" data-id="${j.id}">${icon(mark ? "circle-check" : "bookmark")}</button></div>
 <div class="meta"><span>${icon("map-pin")}${esc(j.location)}</span><span>${icon("laptop")}${esc(j.mode)}</span>${j.pay ? "<span>" + icon("banknote") + price(j.pay) + "</span>" : ""}</div>
 <div class="bottom"><div class="chips">${mark ? badge(mark, "good") : ""}${j.stale ? badge("Verificar anúncio", "warm") : ""}${j.review ? badge("Revisar salário", "warm") : ""}
 ${j.kind !== "A confirmar" ? badge(j.kind) : ""}${j.level !== "Não informado" ? badge(j.level) : ""}${[
   ...j.common,
   ...j.gaps,
 ]
   .slice(0, 3)
   .map((t) => badge(t, j.common.includes(t) ? "good" : ""))
   .join("")}</div>
 ${j.score !== null ? badge(j.score + "% dos termos", "good") : ""}</div>${view === "track" && j.follow ? "<p>Retorno em " + esc(j.follow.split("-").reverse().join("/")) + "</p>" : ""}</article>`;
}
function list() {
  let items = [...(view === "track" ? tracked : result).items];
  if (view === "track") {
    if (stage) items = items.filter((x) => x.status === stage);
    items.sort((a, b) =>
      (a.follow || "9999").localeCompare(b.follow || "9999"),
    );
  } else if (sort === "Mais recentes")
    items.sort((a, b) => b.date.localeCompare(a.date));
  else if (sort === "Maior salário")
    items.sort((a, b) => (b.pay || 0) - (a.pay || 0));
  $("#list").innerHTML =
    items.slice(0, limit).map(card).join("") +
      (items.length > limit
        ? btn("more", "Mostrar mais", "chevron-down")
        : "") ||
    (busy
      ? empty("Consultando as fontes…")
      : view === "track"
        ? empty(
            "Nenhuma vaga nesta etapa",
            "Use o marcador em uma vaga para acompanhar.",
          )
        : empty("Nenhum resultado", "Tente outro cargo ou amplie a região.") +
          btn("clear", "Limpar filtros", "rotate-ccw") +
          btn("manual", "Colar anúncio", "plus"));
}
function filters() {
  const p = {
    ...state.profile,
    ...Object.fromEntries(new FormData($("#search"))),
  };
  const checks = (label, items, key) =>
    `<fieldset><legend>${label}</legend><div class="actions" style="margin-top:0">${items.map((v) => check(key, v, p[key].includes(v), v)).join("")}</div></fieldset>`;
  modal(
    "Filtros da busca",
    `<form class="stack" id="filters">
 ${input("Cargos ou trechos do título, separados por vírgula", "roles", p.roles, "Desenvolvedor, Developer, QA")}
 ${input("Locais, separados por vírgula", "place", p.place, "Campinas, Salvador")}
 ${check("strict", "Limitar vagas remotas às localidades digitadas", p.strict)}
 <small>Com uma cidade, também incluímos trabalho remoto identificado como Brasil. Deixe o local vazio para buscar em todos os países.</small>
 ${checks("Modelo de trabalho", modes, "modes")}${checks("Nível", levels, "levels")}${checks("Contrato", kinds, "kinds")}
 <div class="grid">${input("Piso CLT mensal (R$)", "CLT", p.CLT, "Sem piso", "number", 'min="0"')}${input("Piso PJ mensal (R$)", "PJ", p.PJ, "Sem piso", "number", 'min="0"')}</div>
 ${check("paid", "Exigir salário divulgado e comparável", p.paid)}
 <small>Usamos o menor valor fixo identificado em reais. Com regime incerto vale o maior piso. Confira os valores no anúncio.</small>
 ${input("Excluir do título", "omit", p.omit, "Estágio, aprendiz")}${input("Exigir todos estes termos no anúncio", "required", p.required, "SQL, Excel")}${input("Termos extras para analisar", "extra", p.extra, "Auditoria, gestão de frota")}
 <div class="heading">${btn("clear", "Limpar filtros", "rotate-ccw")}<button class="primary">Aplicar filtros</button></div></form>`,
  );
}
async function applyFilters(profile) {
  await api("filters", { profile });
  dialog.close();
  limit = 16;
  await load();
  render();
}
function track() {
  return `<div class="heading"><div class="actions" style="margin:0">${["", ...stages].map((s) => btn("stage", s || "Todas", "", s === stage ? "primary" : "", s)).join("")}</div>${btn("manual", "Adicionar vaga", "plus")}</div><div id="list" class="joblist"></div>`;
}
function cv() {
  return `<section class="panel stack formpage"><h2>Currículo base</h2>
 <div class="file"><label>Importar PDF, DOCX ou TXT · até 6 MB<input id="file" type="file" accept=".pdf,.docx,.txt"></label></div>
 <label>Confira o texto extraído ou cole o currículo aqui<textarea id="cvText" maxlength="60000" rows="17" placeholder="Nome, contato, experiências, projetos, formação e habilidades…">${esc(state.resume)}</textarea></label>
 <small>O texto salvo fica neste PC. Confira a ordem, o nome e os contatos. Salvar alterações desativa os envios automáticos até nova autorização.</small>
 <div class="heading">${btn("saveCV", "Salvar currículo", "check", "primary")}${btn("previewCV", "Baixar PDF", "download")}${state.resume ? btn("clearCV", "Remover", "trash-2", "danger") : ""}</div>
 ${state.resume ? '<div class="chips">' + result.mine.map((t) => badge(t, "good")).join("") + "</div>" : ""}</section>`;
}
function market() {
  const gaps = result.market.filter(([t]) => !result.mine.includes(t));
  return `<div class="layout"><div class="panel"><h2>O que aparece nos anúncios</h2>
 <p>Amostra de ${result.items.length} vagas • ${esc(state.profile.roles || "Todos os cargos")} • ${esc(state.profile.place || "Todos os locais")}</p>
 ${result.items.length < 5 ? info("Amostra pequena. Amplie os filtros antes de tirar conclusões.") : ""}
 ${bars(30) || empty("Busque vagas para começar")}</div><div class="stack"><div class="panel"><h3>Currículo para a área</h3>
 <p>Destaca termos frequentes já encontrados no seu currículo, preservando o histórico. Defina o cargo na busca para focar a análise.</p>
 ${state.resume && result.items.length ? btn("area", "Preparar versão", "file-text", "primary") : btn("nav", state.resume ? "Explorar vagas" : "Adicionar currículo", "arrow-right", "", state.resume ? "explore" : "cv")}</div>
 <div class="panel"><h3>Para investigar</h3><p>Termos sem correspondência no currículo. Só inclua o que puder demonstrar.</p><div class="chips">${gaps
   .slice(0, 12)
   .map(([t]) => badge(t))
   .join("")}</div></div>
 <div class="panel"><h3>Como interpretar</h3><p>Uma menção conta uma vez por anúncio, inclusive em requisitos desejáveis. A amostra reflete suas fontes e filtros. Use termos extras para ampliar o vocabulário.</p></div></div></div>`;
}
async function detail(id) {
  const full = await api("job", { id });
  const item =
    (view === "track" ? tracked : result).items.find((j) => j.id === id) ||
    tracked.items.find((j) => j.id === id) ||
    result.items.find((j) => j.id === id);
  activeJob = { ...item, ...full };
  const j = activeJob;
  const company = state.boards.find((b) => b.id === j.source);
  modal(
    j.title,
    `<div class="stack"><div class="heading"><h3>${esc(j.company)}</h3>${badge(company?.name || "Importação manual")}</div>
 <div class="chips">${[j.location, j.mode, j.level, j.kind, j.pay ? price(j.pay) : "Salário a confirmar"].map((t) => badge(t)).join("")}</div>
 ${j.stale || !j.active ? info("O anúncio pode estar desatualizado. Confirme se a vaga continua aberta.") : ""}
 ${j.review ? info("Remuneração ambígua ou em outro período. Confira o anúncio.") : ""}
 <div class="actions" style="margin:0">${j.url ? link(j.url, "Abrir vaga") : ""}${btn("adapt", "Adaptar currículo", "file-text", "primary")}${btn("follow", "Acompanhar", "bookmark")}</div>
 <section class="panel"><h3>${j.score == null ? "Comparação de termos" : j.score + "% dos termos no currículo"}</h3>
 <p>${j.score == null ? "Adicione o currículo e verifique se há termos reconhecidos." : "Correspondência textual em " + j.common.length + " de " + (j.common.length + j.gaps.length) + " termos. Esse percentual não estima chances de contratação."}</p>
 <div class="chips">${(j.common || []).map((t) => badge(t, "good")).join("")}${(j.gaps || []).map((t) => badge(t)).join("")}</div></section>
 <div><h3>Primeiro contato</h3><p>${j.contacts.length ? "Contato citado no anúncio. Confira a finalidade antes de escrever." : "Nenhum contato de recrutamento identificado no texto."}</p>
 ${j.contacts.map((c) => (c.startsWith("https:") ? link(c, "Perfil citado") : "<strong>" + esc(c) + "</strong><br>")).join("")}
 <div class="actions">${btn("contact", "Preparar mensagem", "messages-square")}${link("https://www.linkedin.com/search/results/people/?keywords=" + encodeURIComponent(j.company + " recrutamento"), "Pesquisar equipe")}</div></div>
 <h3>Descrição da vaga</h3><div class="pre">${esc(j.text)}</div>
 ${j.source === "manual" ? btn("removeManual", "Remover da busca", "trash-2", "danger", id) : ""}</div>`,
  );
}
function follow() {
  const j = activeJob;
  modal(
    "Acompanhamento",
    `<form id="follow" class="stack"><h3>${esc(j.company)} · ${esc(j.title)}</h3>
 <label>Etapa<select name="status">${options(stages, j.status || "Salva")}</select></label>
 ${input("Data para retornar", "follow", j.follow, "", "date")}<label>Notas e contato profissional<textarea name="note" rows="5" maxlength="4000">${esc(j.note)}</textarea></label>
 <div class="heading"><button class="primary">Guardar alterações</button>${j.status ? btn("untrack", "Parar de acompanhar", "trash-2", "danger", j.id) : ""}</div></form>`,
  );
}
function contact() {
  const j = activeJob;
  const overlap = j.common?.slice(0, 3).join(", ");
  const text =
    "Olá! Vi a oportunidade de " +
    j.title +
    " na " +
    j.company +
    ". " +
    (overlap
      ? "Meu currículo inclui " +
        overlap +
        " e gostaria de entender como esses conhecimentos são usados na função. "
      : "") +
    "Qual é a principal entrega esperada de quem entrar na equipe nos primeiros meses? Agradeço pela atenção!";
  modal(
    "Primeiro contato",
    `<div class="stack"><p>Personalize com uma entrega real antes de falar com a equipe.</p>
 <textarea id="msg" rows="8">${esc(text)}</textarea><div class="row">${btn("copy", "Copiar mensagem", "copy", "primary")}${btn("detail", "Voltar", "", "", j.id)}</div></div>`,
  );
}
async function adapt(area) {
  if (!state.resume) return navigate("cv");
  const terms = area
    ? result.market.filter(([t]) => result.mine.includes(t)).map(([t]) => t)
    : activeJob.common || [];
  const target = area
    ? state.profile.roles || "Área de interesse"
    : activeJob.title;
  if (area && !state.profile.roles)
    return modal(
      "Escolha uma área",
      `<p>Digite o cargo na busca para que a versão use a amostra certa.</p>${btn("nav", "Explorar vagas", "search", "primary", "explore")}`,
    );
  const draft = await api("draft", { target, terms });
  modal(
    area ? "Versão para a área" : "Currículo para a vaga",
    `<div class="stack">
 ${info("A versão prioriza o objetivo, termos em comum e itens relevantes nas listas. Confira as quebras de linha, remova repetições e revise cada afirmação. O currículo base permanece salvo.")}
 <label>Versão editável<textarea id="draft" rows="17" maxlength="65000">${esc(draft.text)}</textarea></label>
 <div class="actions">${btn("pdf", "Baixar PDF", "download", "primary")}${btn("txt", "Baixar TXT", "file-text")}${btn("original", "Conferir original", "book-open")}</div>
 <div id="original" hidden class="pre">${esc(state.resume)}</div></div>`,
  );
}
function manual() {
  modal(
    "Adicionar vaga",
    `<form id="manual" class="grid">
 ${input("Cargo", "title", "", "", "text", "required")}${input("Empresa", "company", "", "", "text", "required")}
 ${input("Localidade", "location", "", "Cidade ou país")}<label>Modelo<select name="mode"><option value="">Detectar pelo texto</option>${options(modes)}</select></label>
 <div class="wide">${input("Link do anúncio", "url", "", "https://…", "url")}</div>
 <label class="wide">Descrição completa<textarea rows="9" name="text" maxlength="50000" required></textarea></label>
 <button class="primary">Analisar vaga</button></form>`,
  );
}
function sources() {
  return `<div class="stack formpage"><section class="panel"><div class="heading"><h2>Fontes conectadas</h2>${btn("manual", "Colar anúncio", "plus")}</div>
 <p>Para buscar no Sine, abra o <a href="https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/sistema-nacional-de-emprego-sine/portal-emprega-brasil" target="_blank" rel="noopener noreferrer">Portal Emprega Brasil</a> e cole aqui a vaga desejada.</p><p>Vagas públicas de empresas e comunidades brasileiras. Cada atualização substitui anúncios antigos das fontes que responderam. Verifique o anunciante antes de compartilhar seus dados.</p>
 ${state.boards
   .map(
     (
       b,
     ) => `<div class="rule"></div><div class="heading"><div><strong>${esc(b.name)}</strong><br><small>${esc(b.id)} · ${stamp(b.updated) || "Aguardando atualização"}</small></div>
 <div class="row">${badge(b.error || b.total + " vagas", b.error ? "warm" : "good")}${btn("remove", "Remover", "trash-2", "icon", b.id)}</div></div>`,
   )
   .join("")}</section>
 <form id="board" class="panel stack"><h2>Conectar outra empresa</h2><p>Use o identificador da página de carreiras. Em jobs.lever.co/ciandt, por exemplo, use ciandt. Para job-boards.greenhouse.io/vtex, use vtex.</p>
 <div class="grid"><label>Plataforma<select name="provider"><option value="greenhouse">Greenhouse</option><option value="lever">Lever</option></select></label>
 ${input("Identificador", "slug", "", "empresa", "text", "required")}${input("Nome da empresa", "name")}</div>
 <button class="primary">Conectar e atualizar</button></form></div>`;
}
function auto() {
  const p = state.plan,
    f = state.profile,
    s = state.subscribed;
  const saved = s.roles !== undefined ? s : f;
  const summary = (filter) =>
    [
      filter.roles || "Todos os cargos",
      filter.place || "Todos os locais",
      ...filter.modes,
      ...filter.levels,
      ...filter.kinds,
      filter.CLT ? "CLT " + price(filter.CLT) : "",
      filter.PJ ? "PJ " + price(filter.PJ) : "",
      filter.required ? "Exigir " + filter.required : "",
      filter.omit ? "Excluir " + filter.omit : "",
      filter.paid ? "Salário obrigatório" : "",
    ]
      .filter(Boolean)
      .join(" · ");
  return `<form class="stack formpage" id="plan" autocomplete="off">
 <div class="panel stack"><div class="heading"><h2>Busca recorrente</h2>${badge(p.cadence === "off" ? "Agenda desativada" : "Agenda ativa", p.cadence === "off" ? "" : "good")}</div>
 <div>Filtros da rotina salva<p>${esc(summary(saved))}</p>${JSON.stringify(f) !== JSON.stringify(saved) ? info("Ao salvar, os filtros atuais substituirão os anteriores. " + summary(f)) : ""}</div>
 <div class="grid"><label>Frequência<select id="cadence" name="cadence">${Object.entries(
   {
     off: "Somente manual",
     daily: "Todos os dias",
     weekly: "Uma vez por semana",
     hours: "A cada X horas",
   },
 )
   .map(
     ([k, v]) =>
       `<option value="${k}" ${p.cadence === k ? "selected" : ""}>${v}</option>`,
   )
   .join("")}</select></label>
 ${input("Horário local de início", "time", p.time, "", "time", "required")}
 <label id="week" ${p.cadence !== "weekly" ? "hidden" : ""}>Dia da semana<select name="day">${[
   "Segunda",
   "Terça",
   "Quarta",
   "Quinta",
   "Sexta",
   "Sábado",
   "Domingo",
 ]
   .map((d, i) => {
     const code = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"][i];
     return (
       '<option value="' +
       code +
       '" ' +
       (p.day === code ? "selected" : "") +
       ">" +
       d +
       "</option>"
     );
   })
   .join("")}</select></label>
 <div id="hours" ${p.cadence !== "hours" ? "hidden" : ""}>${input("Intervalo em horas", "interval", p.interval, "", "number", 'required min="1" max="23"')}</div></div>
 <small>O Windows executa a tarefa com o PC ligado e sua sessão aberta. Mantenha o programa no mesmo caminho. A agenda usa os filtros gravados ao salvar aqui.</small></div>
 <section class="panel stack"><h2>Envio por e-mail</h2>
 ${check("send", "Ativar envio automático de PDF por e-mail", p.send)}
 ${check("reorder", "Priorizar itens relevantes nas listas de cada experiência antes de enviar", p.reorder)}
 <small>Essa opção reorganiza listas de uma linha por item, preservando os textos. Simule a rotina salva e abra a prévia para conferir o resultado.</small>
 <small>Somente quando houver instrução explícita de envio, domínio autorizado e cobertura suficiente (pelo menos dois termos em comum). Formulários, instruções especiais e contatos ambíguos vão para revisão. Anúncios de comunidades podem ser publicados por terceiros.</small>
 <div class="grid">${input("Cobertura mínima de termos (%)", "threshold", p.threshold, "", "number", 'min="1" max="100" required')}${input("Limite diário de envios", "cap", p.cap, "", "number", 'min="1" max="50" required')}</div>
 ${input("Domínios autorizados, separados por vírgula", "domains", p.domains, "empresa.com.br, outra.com")}
 <div class="grid">${input("Nome da assinatura", "name", p.name)}${input("Seu e-mail", "sender", p.sender, "", "email")}${input("Servidor SMTP com TLS · porta 465", "host", p.host)}
 ${input("Senha de aplicativo", "password", "", state.hasSecret ? "Credencial salva no Windows" : "Senha específica de SMTP", "password", 'autocomplete="new-password"')}</div>
 <small>A senha é protegida pelo Windows para sua conta. A mensagem apresenta a vaga, anexa o PDF e usa sua assinatura. Confirme o arquivo em Currículo antes da ativação.</small>
 ${check("approved", "Autorizo os envios pelas regras acima ao executar a rotina ou no horário salvo.")}
 <div class="actions"><button class="primary">Salvar rotina</button>${btn("simulate", "Simular rotina salva", "telescope")}${btn("run", "Executar rotina salva", "send")}</div></section></form>`;
}
function reports() {
  return `<div class="stack formpage">${
    state.reports
      .map(
        (
          r,
          i,
        ) => `<div class="panel"><div class="heading"><h3>${esc({ sync: "Atualização", run: "Execução manual", simulate: "Simulação", scheduled: "Agendamento" }[r.mode])} · ${stamp(r.at)}</h3>${btn("report", "Detalhes", "chevron-right", "", i)}</div>
 <div class="chips">${badge(r.scanned + " lidas")}${badge(r.rows.length + " nos filtros")}${badge(r.sent + " aceitas pelo servidor", "good")}${r.errors.length ? badge(r.errors.length + " avisos", "warm") : ""}</div></div>`,
      )
      .join("") || empty("Nenhuma busca registrada")
  }</div>`;
}
function showReport(r) {
  if (!r) return;
  modal(
    "Relatório · " + stamp(r.at),
    `<div class="stack">${info(r.scanned + " vagas lidas, " + r.rows.length + " nos filtros, " + r.sent + " envios aceitos pelo servidor de e-mail. A confirmação de leitura depende da empresa.")}
 ${r.errors.map((x) => '<div class="error">' + esc(x) + "</div>").join("")}
 ${btn("export", "Exportar relatório", "download", "", r.id)}
 <div class="scroll"><table><thead><tr><th>Vaga</th><th>Termos</th><th>Resultado</th></tr></thead><tbody>${r.rows.map((j) => `<tr><td>${j.url ? '<a target="_blank" rel="noopener noreferrer" href="' + esc(j.url) + '">' + esc(j.title) + "</a>" : esc(j.title)}<br><small>${esc(j.company)}</small></td><td>${j.score === null ? "—" : j.score + "%"}</td><td>${esc(j.reason)}<br><small>${esc(j.recipient)}</small>${state.resume ? "<br>" + btn("preview", "Prévia atual", "file-text", "text", j.id) : ""}</td></tr>`).join("")}</tbody></table></div></div>`,
  );
}
function privacy() {
  return `<section class="panel formpage stack"><h2>Seus dados no computador</h2><p>Currículo, filtros, histórico e notas ficam no banco local do seu usuário. Só a senha SMTP recebe proteção adicional do Windows. O aplicativo não oferece acesso aos perfis para empresas.</p>
 ${info(state.folder)}<h3>Quando há conexão externa</h3><p>A busca consulta painéis públicos no Greenhouse e Lever e repositórios públicos de vagas no GitHub. O currículo é processado localmente. O envio por e-mail usa o servidor que você configurar. Abrir um link leva ao site do anúncio.</p>
 <h3>Segurança na busca</h3><p>Confira o domínio da empresa e a página original. Pedidos de depósitos, pagamentos para liberar tarefas ou dados bancários antes da contratação merecem atenção.</p><h3>Histórico</h3><p>Os últimos 50 relatórios ficam disponíveis. O registro de envios permanece para evitar duplicatas. Um envio incerto precisa ser verificado na sua caixa de saída.</p>
 <h3>Remover meus dados</h3><p>Apaga também as marcações de envio e a agenda do aplicativo. PDFs e relatórios que você baixou ficam na pasta de destino.</p>${btn("reset", "Apagar dados locais", "trash-2", "danger")}</section>`;
}
async function handle(action, id) {
  switch (action) {
    case "nav":
      navigate(id);
      break;
    case "menu":
      document.body.classList.toggle("open");
      break;
    case "exit":
      if (
        confirm(
          "Encerrar o JobPilot? As tarefas agendadas continuam no Windows.",
        )
      ) {
        await api("exit");
        document.body.innerHTML = empty(
          "JobPilot encerrado. Você pode fechar esta aba.",
        );
      }
      break;
    case "sync":
      await sync();
      break;
    case "close":
      dialog.close();
      break;
    case "filters":
      filters();
      break;
    case "suggest":
      await applyFilters({ ...state.profile, roles: id });
      break;
    case "clear":
      await applyFilters({
        roles: "",
        required: "",
        place: "",
        extra: "",
        omit: "",
        CLT: "",
        PJ: "",
        modes: [],
        levels: [],
        kinds: [],
        paid: false,
        strict: false,
      });
      break;
    case "detail":
      await detail(id);
      break;
    case "more":
      limit += 24;
      list();
      break;
    case "save":
      if (tracked.items.some((j) => j.id === id)) {
        await detail(id);
        follow();
        return;
      }
      await api("track", { id, status: "Salva" });
      await load();
      render();
      toast("Vaga salva em Minhas vagas.");
      break;
    case "stage":
      stage = id;
      limit = 16;
      render();
      break;
    case "follow":
      follow();
      break;
    case "untrack":
      if (confirm("Remover acompanhamento e notas?")) {
        await api("track", { id, status: "" });
        dialog.close();
        await load();
        render();
      }
      break;
    case "adapt":
      await adapt(false);
      break;
    case "area":
      await adapt(true);
      break;
    case "original":
      $("#original").hidden = !$("#original").hidden;
      break;
    case "contact":
      contact();
      break;
    case "copy":
      await navigator.clipboard.writeText($("#msg").value);
      dialog.close();
      toast("Mensagem copiada.");
      break;
    case "txt":
      download(
        new Blob([$("#draft").value], { type: "text/plain;charset=utf-8" }),
        "Curriculo.txt",
      );
      break;
    case "pdf":
    case "previewCV":
      download(
        await api("pdf", {
          text: $(action === "pdf" ? "#draft" : "#cvText").value,
        }),
        "Curriculo.pdf",
      );
      break;
    case "saveCV":
    case "clearCV": {
      const text = action === "clearCV" ? "" : $("#cvText").value.trim();
      if (!text && !confirm("Remover o texto do currículo?")) return;
      await api("resume", { text });
      await load();
      render();
      toast(
        text
          ? "Currículo salvo e vagas reclassificadas."
          : "Currículo removido.",
      );
      break;
    }
    case "manual":
      manual();
      break;
    case "removeManual":
      await api("delete", { id });
      dialog.close();
      await load();
      render();
      break;
    case "remove":
      if (confirm("Remover a fonte das próximas buscas?")) {
        await api("remove", { id });
        await load();
        render();
      }
      break;
    case "report":
      showReport(state.reports[Number(id)]);
      break;
    case "preview": {
      const sample = await api("preview", { id });
      modal(
        "Prévia com a configuração atual",
        `<div class="stack"><div class="info pre">${esc(sample.message)}</div><label>Currículo que a rotina usaria<textarea id="draft" readonly rows="14">${esc(sample.text)}</textarea></label>${btn("pdf", "Baixar PDF", "download", "primary")}</div>`,
      );
      break;
    }
    case "export": {
      const r = state.reports.find((r) => r.id === Number(id));
      const rows = [
        ["Empresa", "Vaga", "Cobertura (%)", "Resultado", "Endereço", "Link"],
        ...r.rows.map((j) => [
          j.company,
          j.title,
          j.score,
          j.reason,
          j.recipient,
          j.url,
        ]),
      ];
      const csv = rows
        .map((row) =>
          row
            .map(
              (v) =>
                '"' +
                String(v ?? "")
                  .replace(/^[\s]*[=+@-]/, "'$&")
                  .replaceAll('"', '""') +
                '"',
            )
            .join(";"),
        )
        .join("\r\n");
      download(
        new Blob(["\ufeff", csv], { type: "text/csv;charset=utf-8" }),
        "JobPilot-" + r.id + ".csv",
      );
      break;
    }
    case "simulate":
    case "run":
      if (
        action === "run" &&
        state.plan.send &&
        !confirm(
          "Enviar agora o currículo às vagas autorizadas da rotina salva?",
        )
      )
        return;
      await sync(action);
      break;
    case "reset":
      if (
        prompt(
          "Digite APAGAR para excluir o histórico, o currículo, as fontes, a agenda e as credenciais.",
        ) === "APAGAR"
      ) {
        await api("reset");
        await load();
        navigate("explore");
        toast("Dados removidos.");
      }
      break;
  }
}
document.addEventListener("click", async (event) => {
  const b = event.target.closest("[data-action]");
  if (!b && event.target.closest("[data-job]")) {
    detail(event.target.closest("[data-job]").dataset.job).catch(fail);
    return;
  }
  if (b?.dataset.action !== "menu") document.body.classList.remove("open");
  if (!b) return;
  b.disabled = true;
  try {
    await handle(b.dataset.action, b.dataset.id);
  } catch (e) {
    fail(e);
  } finally {
    b.disabled = false;
    busyLabel();
  }
});
document.addEventListener("change", async (e) => {
  const el = e.target;
  if (el.id === "sort") {
    sort = el.value;
    list();
  }
  if (el.id === "cadence") {
    $("#week").hidden = el.value !== "weekly";
    $("#hours").hidden = el.value !== "hours";
  }
  if (el.id === "file" && el.files.length) {
    const file = el.files[0];
    if (file.size > 6291456) return toast("Use um arquivo de até 6 MB.");
    const box = $("#cvText");
    try {
      box.value = (await api("upload", {}, file)).text;
      toast("Confira o texto e salve o currículo.");
    } catch (err) {
      fail(err);
    }
  }
});
document.addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target,
    f = new FormData(form),
    data = Object.fromEntries(f);
  const submit = form.querySelector('button:not([type="button"])');
  if (submit) submit.disabled = true;
  try {
    switch (form.id) {
      case "search":
        await applyFilters({ ...state.profile, ...data });
        break;
      case "filters":
        for (const k of ["modes", "kinds", "levels"]) data[k] = f.getAll(k);
        for (const k of ["strict", "paid"]) data[k] = f.has(k);
        await applyFilters(data);
        break;
      case "follow":
        await api("track", { ...data, id: activeJob.id });
        dialog.close();
        await load();
        render();
        toast("Acompanhamento salvo.");
        break;
      case "manual": {
        const job = await api("manual", data);
        await api("track", { id: job.id, status: "Salva" });
        await load();
        stage = "";
        navigate("track");
        await detail(job.id);
        break;
      }
      case "board":
        await api("board", data);
        await load();
        render();
        await sync();
        break;
      case "plan":
        data.send = f.has("send");
        data.reorder = f.has("reorder");
        data.approved = f.has("approved");
        await api("plan", data);
        await load();
        render();
        toast("Rotina salva. A agenda usa os filtros atuais.");
        break;
    }
  } catch (err) {
    fail(err);
  } finally {
    if (submit) submit.disabled = false;
  }
});
async function start() {
  document
    .querySelectorAll("[data-icon]")
    .forEach((i) =>
      i.style.setProperty("--icon", "url(/icons/" + i.dataset.icon + ".svg)"),
    );
  await load();
  render();
  setInterval(() => api("ping").catch(() => {}), 60000);
  if (state.boards.length && !state.reports.length) await sync();
}
start().catch((err) => {
  content.innerHTML = empty("Não foi possível abrir o aplicativo", err.message);
});
