const $ = (selector) => document.querySelector(selector);
const content = $("#content"),
  dialog = $("#dialog");
const token = location.hash.slice(1) || sessionStorage.getItem("session");
sessionStorage.setItem("session", token);
history.replaceState(null, "", "/");
const navigation = () => [
  ["explore", "compass", t("Find jobs")],
  ["track", "bookmark", t("My jobs")],
  ["cv", "file-text", t("Resume")],
  ["market", "chart-column", t("Market")],
  ["outreach", "messages-square", L("Outreach", "Contatos")],
  ["auto", "send", t("Autopilot")],
  ["setup", "list-checks", L("Application Profile Setup", "Perfil de candidatura"), L("Profile", "Perfil")],
  ["reports", "list-checks", t("Reports")],
  ["sources", "database", t("Job sources")],
  ["privacy", "shield-check", t("Privacy")],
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
  glyphs[name]
    ? glyph(name)
    : name
      ? '<i aria-hidden="true" style="--icon:url(/icons/' + name + '.svg)"></i>'
      : "";
const btn = (action, label, ico = "", cls = "", id = "") =>
  `<button type="button" class="${cls}" data-action="${action}" data-id="${esc(id)}">${icon(ico)}${esc(label)}</button>`;
const badge = (label, cls = "") =>
  `<span class="badge ${cls}">${esc(labelOf(label))}</span>`;
const options = (list, current) =>
  list
    .map(
      (item) =>
        `<option value="${esc(item)}" ${item === current ? "selected" : ""}>${esc(labelOf(item))}</option>`,
    )
    .join("");
const price = (n) =>
  Number(n).toLocaleString(lang === "pt" ? "pt-BR" : "en-US", {
    style: "currency",
    currency: "BRL",
    maximumFractionDigits: 0,
  });
const stamp = (value) =>
  value
    ? new Date(value).toLocaleString(lang === "pt" ? "pt-BR" : "en-US", {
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
  timer = setTimeout(() => (target.className = ""), 3400);
}
function fail(e) {
  if (dialog.open) {
    dialog.querySelector(".error")?.remove();
    const err = document.createElement("div");
    err.className = "error";
    err.setAttribute("role", "alert");
    err.textContent = e.message;
    dialog.querySelector(".inside").append(err);
    err.scrollIntoView({ block: "nearest" });
  } else toast(e.message);
}
async function api(cmd, data = {}, file = null) {
  if (cmd === "search" && data.profile?.signals && !data.tracked)
    data = { ...data, pageSize: 32 };
  const headers = { "X-JobHack": token };
  if (file) headers["X-Name"] = encodeURIComponent(file.name);
  const r = await fetch("/api/" + cmd, {
    method: "POST",
    headers,
    body: file || JSON.stringify(data),
  });
  if (["pdf", "archivePdf"].includes(cmd) && r.ok) return r.blob();
  const value = await r.json();
  if (!r.ok) {
    const error = new Error(
      labelOf(value.error) || t("Could not complete the operation."),
    );
    error.code = value.error;
    throw error;
  }
  if (["audit", "draft"].includes(cmd)) {
    const data = value.hud || (await api("progress"));
    state.progress = data.progress;
    state.roster = data.roster;
    refreshHud();
    setTimeout(progressFeedback, 80);
  }
  if (cmd === "search" && value.index) {
    for (const row of value.index) {
      const item = { deferred: true };
      for (let i = 0; i < value.columns.length; i++)
        item[value.columns[i]] = row[i];
      value.items.push(item);
    }
    delete value.index;
  }
  return value;
}
dialog.addEventListener("close", () => {
  if (!dialog.open) workspaceRoutes.exit();
  if (!dialog.open)
    for (const input of dialog.querySelectorAll("input[type=password]"))
      input.value = "";
});
function modal(title, html) {
  stopBookMotion();
  if (dialog.contains($("#reward"))) document.body.append($("#reward"));
  dialog.innerHTML = `<div class="top"><h2 id="dialogTitle">${esc(title)}</h2><button class="icon" aria-label="${t("Close")}" data-action="close">${icon("x")}</button></div><div class="inside">${html}</div>`;
  if (!dialog.open) {
    workspaceRoutes.focus(document.activeElement);
    dialog.showModal();
  }
  if (!dialog.querySelector(".brief,.draftDesk"))
    delete dialog.dataset.workspace;
  dialog.scrollTop = 0;
  if ($("#settings")) workflowMount();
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
    icon("refresh-cw") +
    (busy ? t("Refreshing…") : L("Sync sources", "Sincronizar fontes"));
}
async function load() {
  state = await api("state");
  lang = state.language;
  localizeShell();
  const profile = { affinityMode: "equipped", ...state.profile };
  await refreshDeck(false);
  [result, tracked] = await Promise.all([
    api("search", {
      profile: { ...profile, signals: true },
      version: equipped,
    }),
    api("search", { profile, tracked: true, version: equipped }),
  ]);
  refreshHud();
  progressFeedback();
  const latest = state.boards
    .map((b) => b.updated)
    .sort()
    .at(-1);
  $("#timestamp").textContent = latest ? t("Updated ") + stamp(latest) : "";
}
async function sync(mode = "sync") {
  if (busy) return toast(t("A search is in progress."));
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
    if (mode !== "sync")
      showReport(await api("report", { id: state.reports[0].id }));
    else
      toast(
        report.scanned +
          t(" listings checked. ") +
          report.rows.length +
          t(" match your filters.") +
          (report.errors.length ? t(" Check the sources that failed.") : ""),
      );
  } finally {
    busy = false;
    busyLabel();
    if ($(".gameStrip")) $(".gameStrip").outerHTML = gameStrip();
  }
}
function render() {
  const selected = navigation().find((n) => n[0] === view);
  $("#title").textContent = selected[2];
  document.title = "JobHack • " + selected[2];
  navBar();
  $(".subhead").append($("#syncLine"));
  content.innerHTML = {
    explore,
    cv,
    track,
    market,
    outreach,
    auto,
    setup,
    reports,
    sources,
    privacy,
  }[view]();
  document.body.classList.toggle("compactHome", !!state.resume);
  if (view === "explore") $("#heroSync").append($("#syncLine"));
  if (view === "cv") {
    showStyle(state.settings.style);
    refreshPaper("cvText", 0);
  }
  if (view === "explore" || view === "track") list();
  else readingOrder = [];
  if (view === "outreach") prospect().catch(fail);
  if (view === "auto") {
    syncOptimizerFields($("#plan"));
    mountCenter();
  }
  if (view === "setup") mountSetup().catch(fail);
  afterRender();
  workflowMount();
  mountScroll();
  document.documentElement.dataset.jobhackPilot = state.plan?.send
    ? "enabled"
    : "off";
}
function navigate(to) {
  if (
    view === "cv" &&
    $("#cvText")?.value !== state.resume &&
    !confirm(t("Discard unsaved resume changes?"))
  )
    return;
  dialog.close();
  view = to;
  limit = 16;
  render();
  window.scrollTo(0, 0);
  sceneTransition();
}
function stats() {
  const n = (s) => tracked.items.filter((j) => j.status === s).length;
  return `<section class="panel"><h3>${t("My progress")}</h3><div class="stats">${[
    [t("Saved"), n("Salva")],
    [t("Applications"), n("Candidatura")],
    [t("Interviews"), n("Entrevista")],
    [t("Offers"), n("Proposta")],
  ]
    .map(([k, v]) => `<div><b>${v}</b><small>${k}</small></div>`)
    .join("")}</div>
 <div class="rule"></div>${btn("nav", t("Track jobs"), "arrow-right", "text", "track")}</section>`;
}
function bars(n) {
  return result.market
    .slice(0, n)
    .map(
      ([term, num]) =>
        `<div class="barlabel"><strong>${esc(labelOf(term))}</strong><span>${num} ${L("of", "de")} ${result.items.length}</span></div><div class="bar"><div class="${result.mine.includes(term) ? "owned" : ""}" style="width:${(100 * num) / result.items.length}%"></div></div>`,
    )
    .join("");
}
function explore() {
  const p = state.profile;
  const count =
    [
      "omit",
      "extra",
      "required",
      "CLT",
      "PJ",
      "paid",
      "strict",
      "minMatch",
      "days",
      "equivalent",
      "companies",
      "newOnly",
      "untracked",
    ].filter((k) => p[k]).length +
    ["modes", "levels", "kinds"].filter((k) => p[k].length).length;
  const has = !!state.resume;
  return `<section class="scene"><div class="wrap"><div class="skycopy">
 ${sourceHealth()}
 <h1>${L("FIND YOUR NEXT", "SUA PRÓXIMA")} <em>${L("JOB", "VAGA")}.</em></h1>
 <div class="skyActions"><div id="heroSync"></div>${state.settings.game ? btn("map-open", L("Career map", "Mapa profissional"), "map-pin", "cityBtn mapCTA") + btn("city", L("Explore city", "Explorar cidade"), "compass", "cityBtn") : ""}</div>
 </div></div></section><div class="wrap board">
 <div class="quickNav">${btn("nav", L("Jobs", "Vagas"), "", "text", "explore")}${btn("nav", t("Resume"), "", "text", "cv")}${btn("nav", L("Pilot", "Piloto"), "", "text", "auto")}</div>
 <form id="search" class="search"><label>${icon("search")}<input aria-label="${t("Job titles")}" name="roles" placeholder="${t("Job titles or keywords, comma-separated")}" value="${esc(p.roles)}"></label><label>${icon("map-pin")}<input aria-label="${t("Location")}" name="place" placeholder="${t("City or country")}" value="${esc(p.place)}"></label>
 ${btn("filters", t("Filters") + (count ? " (" + count + ")" : ""), "sliders-horizontal")}<button class="primary">${t("Search")}</button></form>
 <div class="deckRow">${btn("manual", t("Add job"), "plus", "addListing")}${quickDeck()}${gamesButton()}
 <details class="moreTools"><summary>${icon("sliders-horizontal")}${L("Search tools", "Opções de busca")}${icon("chevron-down")}</summary>
 <div class="drawer">${btn("sectors", L("Search by profession", "Busca por profissão"), "compass")}${affinityStrip()}${atlasLink()}${searchTools()}${deckTools()}</div></details></div>
 ${contextBar(p)}${gameStrip()}${indexBar()}
 ${result.suggestions.length ? '<div class="actions" style="margin:-6px 0 22px"><small>' + L("Suggested fields", "Áreas com termos em comum") + "</small>" + result.suggestions.map((s) => btn("suggest", labelOf(s.name) + " · " + s.count, "", "", s.roles)).join("") + "</div>" : ""}
 ${state.boards.some((b) => b.error) ? '<p class="sourceError">' + L("Some sources failed. ", "Algumas fontes falharam. ") + btn("nav", t("Show details"), "", "text", "sources") + "</p>" : ""}
 <div class="layout"><section><div class="heading"><h2>${L("Job matches", "Vagas encontradas")} <span class="total">${result.items.length}</span></h2><select id="sort" class="sort" aria-label="${t("Sort")}">${options(["Relevância", "Afinidade", "Mais recentes", "Maior salário"], sort)}</select></div>
 <div class="joblist" id="list"></div></section>
 <div class="stack rail">${recommendations()}${state.settings.game ? focusQuest() : ""}${careerDock()}<details class="careerCenter"><summary>${L("Career & challenges", "Carreira e desafios")}</summary>${careerActions()}${missions()}${state.settings.game ? journeyUI() : ""}</details>${!has ? `<div class="panel"><h3>${t("Add resume")}</h3><p>${t("Add your resume to see which jobs match your experience.")}</p>${btn("nav", t("Add resume"), "upload", "primary", "cv")}</div>` : ""}${stats()}<section class="panel"><h3>${icon("chart-no-axes-column")}${t("Top skills")}</h3><p>${t("Mentions in filtered jobs")}</p>${bars(5) || "<small>" + L("No terms to compare.", "Sem termos para comparar.") + "</small>"}${btn("nav", t("Explore trends"), "arrow-right", "text", "market")}</section>
 <div class="panel"><h3>${icon("plus")}${t("Another opportunity")}</h3><p>${t("Compare a job you found on another site.")}</p>${btn("manual", t("Paste listing"), "file-text")}</div></div></div></div>`;
}
function card(j) {
  const palettes = [
    ["#393156", "#cfb7ff"],
    ["#1c3b46", "#77e1f9"],
    ["#492937", "#ff9fbe"],
    ["#1a413c", "#79f4be"],
    ["#48371f", "#ffd586"],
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
  const date = j.age ?? null;
  const age =
    date === null
      ? ""
      : date <= 0
        ? t("Today")
        : date === 1
          ? t("Yesterday")
          : L("", "Há ") + date + t(" days ago");
  const mark = j.status || j.delivery;
  return `<article class="card" data-job="${j.id}"><div class="entry">
 <div class="logo" style="--tint:${bg};--color:${fg}">${esc(initials)}</div>
 <div class="name"><button data-action="detail" data-id="${j.id}" aria-label="${esc([j.title, j.company].filter(Boolean).join(" · "))}">${esc(j.title)}</button><div class="company">${esc(j.company)}${age ? " &nbsp;·&nbsp; " + age : ""}</div></div>
 ${j.score !== null ? `<b title="${esc(matchSummary(j))}" class="match ${j.score >= 60 ? "positive" : ""}">${j.score}% <small>${L("text match", "aderência")}</small></b>` : ""}<button aria-label="${mark ? t("Track") : t("Save")} ${L("job", "vaga")} · ${esc([j.title, j.company].filter(Boolean).join(" · "))}" title="${mark ? t("Track") : t("Save")}" class="icon bookmark ${mark ? "on" : ""}" data-action="save" data-id="${j.id}">${icon(mark ? "circle-check" : "bookmark")}</button></div>
 <div class="meta"><span>${icon("map-pin")}${esc(labelOf(j.location))}</span><span>${icon("laptop")}${esc(labelOf(j.mode))}</span>${j.pay ? "<span>" + icon("banknote") + price(j.pay) + "</span>" : ""}</div>
 <div class="bottom"><div class="chips">${state.profile.affinityMode === "best" && j.score != null ? badge(L("Best", "Melhor") + " · " + sourceName(j.sourceNum), "good") + docMenu(j.sourceNum) : j.score != null && j.sourceNum != null ? `<span class="cardSource">${icon("file-text")}${sourceName(j.sourceNum)}${docMenu(j.sourceNum)}</span>` : ""}${j.gain ? badge("+" + j.gain + " pp · " + L("gear", "equipamento"), "good") : ""}${j.possibleDuplicate ? badge(L("Possible duplicate", "Possível duplicata"), "warm") : ""}${j.partialIndex ? badge(L("Open for requirements", "Abrir para ler requisitos"), "warm") : ""}${signalBadges(j)}${gameBadges(j)}${j.alternative ? badge(L("Related title", "Cargo equivalente")) : ""}${mark ? badge(mark, "good") : ""}${j.stale ? badge(t("Check listing"), "warm") : ""}${j.review ? badge(t("Check pay"), "warm") : ""}
 ${j.kind !== "A confirmar" ? badge(j.kind) : ""}${j.level !== "Não informado" ? badge(j.level) : ""}${[
   ...j.common,
   ...j.gaps,
 ]
   .slice(0, 3)
   .map((t) => badge(t, j.common.includes(t) ? "good" : ""))
   .join("")}</div>
 </div>${fitTip(j)}${view === "track" && j.follow ? " <p>" + L("Follow up ", "Retorno em ") + esc(j.follow.split("-").reverse().join("/")) + "</p>" : ""}</article>`;
}
function list() {
  let items = [...(view === "track" ? tracked : result).items];
  if (view === "track") {
    if (stage === "due") items = dueJobs();
    else if (stage) items = items.filter((x) => x.status === stage);
    items.sort((a, b) =>
      (a.follow || "9999").localeCompare(b.follow || "9999"),
    );
  } else if (sort === "Afinidade")
    items.sort((a, b) => (b.score ?? -1) - (a.score ?? -1));
  else if (sort === "Mais recentes")
    items.sort((a, b) => b.date.localeCompare(a.date));
  else if (sort === "Maior salário")
    items.sort((a, b) => (b.pay || 0) - (a.pay || 0));
  readingOrder = items.map((item) => item.id);
  const visible = items.slice(0, limit);
  if (visible.some((i) => i.deferred)) {
    const page = result,
      container = $("#list");
    container.setAttribute("aria-busy", "true");
    hydrateCards(page, visible)
      .then(() => {
        if (container.isConnected && page === result) list();
      })
      .catch(fail)
      .finally(() => container.removeAttribute("aria-busy"));
    return;
  }
  $("#list").innerHTML =
    items.slice(0, limit).map(card).join("") +
      (items.length > limit
        ? btn("more", t("Show more"), "chevron-down")
        : "") ||
    (busy
      ? empty(t("Checking sources…"))
      : view === "track"
        ? empty(
            t("No jobs at this stage"),
            t("Bookmark a job to track it here."),
          )
        : empty(
            t("No results"),
            t("Try another job title or a wider location."),
          ) +
          btn("clear", t("Clear filters"), "rotate-ccw") +
          btn("manual", t("Paste listing"), "plus"));
  revealListings();
}
function filters() {
  const p = {
    ...state.profile,
    ...Object.fromEntries(new FormData($("#search"))),
  };
  const checks = (label, items, key) =>
    `<fieldset><legend>${label}</legend><div class="actions" style="margin-top:0">${items.map((v) => check(key, labelOf(v), p[key].includes(v), v)).join("")}</div></fieldset>`;
  modal(
    t("Search filters"),
    `<form class="stack" id="filters">
 ${input(t("Titles or phrases, separated by commas"), "roles", p.roles, t("Game designer, Developer, QA"))}
 ${input(t("Locations, separated by commas"), "place", p.place, "Campinas, Salvador")}
 ${filterAdditions(p)}
 ${check("strict", t("Restrict remote jobs to the locations entered"), p.strict)}
 <small>${t("City searches also include remote jobs in Brazil. Leave the location blank to search worldwide.")}</small>
 ${checks(t("Work model"), modes, "modes")}${checks(t("Level"), levels, "levels")}${checks(t("Contract"), kinds, "kinds")}
 <div class="grid">${input(t("Monthly CLT minimum (R$)"), "CLT", p.CLT, t("No minimum"), "number", 'min="0"')}${input(t("Monthly PJ minimum (R$)"), "PJ", p.PJ, t("No minimum"), "number", 'min="0"')}</div>
 ${check("paid", t("Require a disclosed, comparable salary"), p.paid)}
 <small>${t("We use the lowest fixed amount identified in BRL. For unclear contracts, the higher minimum applies. Verify the listing.")}</small>
 ${input(t("Exclude from title"), "omit", p.omit, t("Intern, apprentice"))}${input(t("Require all of these terms"), "required", p.required, "SQL, Excel")}${input(t("Additional terms to match"), "extra", p.extra, t("Auditing, fleet management"))}
 <div class="heading">${btn("clear", t("Clear filters"), "rotate-ccw")}<button class="primary">${t("Apply filters")}</button></div></form>`,
  );
}
async function applyFilters(profile, forceStudios = false) {
  await api("filters", { profile });
  dialog.close();
  limit = 16;
  await load();
  if (!result.gaming) {
    panelsOpen = false;
    previousSearch = null;
  }
  render();
  const last = Date.parse(state.gameUpdate.at || "");
  if (
    gameCareer() &&
    result.gaming &&
    (forceStudios || !last || Date.now() - last > 6 * 3600 * 1000)
  )
    await refreshStudios();
}
function track() {
  return `<div class="trackStats">${atlasLink()}${outcomesButton()}</div><div class="heading"><div class="actions" style="margin:0">${dueJobs().length ? btn("stage", L("Follow-ups due", "Retornos pendentes"), "calendar-days", stage === "due" ? "primary" : "", "due") : ""}${["", ...stages].map((s) => btn("stage", labelOf(s) || t("All"), "", s === stage ? "primary" : "", s)).join("")}</div>${btn("manual", t("Add job"), "plus")}</div><div id="list" class="joblist"></div>`;
}
function cv() {
  const base = `<section class="panel stack formpage"><h2>${t("Base resume")}</h2>${mainLanguage()}${input(L("Name on exported filenames (optional)", "Nome nos arquivos exportados (opcional)"), "displayName", state.displayName || "", "", "text", 'maxlength="80"')}
 <div class="file"><label>${t("Import PDF, DOCX or TXT · up to 6 MB")}<input id="file" type="file" accept=".pdf,.docx,.txt"></label></div>
 ${splitEditor(`<label>${t("Check the extracted text or paste your resume here")}<textarea id="cvText" maxlength="60000" rows="17" placeholder="${t("Name, contact, experience, projects, education and skills…")}">${esc(state.resume)}</textarea></label>`, "cvText")}
 <small>${t("Text stays on this PC. Check the order, name and contact details. Saving turns off automatic applications until you authorize them again.")}</small>
 ${auditPanel("cvText")}
 <div class="heading">${btn("saveCV", t("Save resume"), "check", "primary")}${btn("previewCV", t("Download PDF"), "download")}${state.resume ? btn("clearCV", t("Remove"), "trash-2", "danger") : ""}</div>
 ${state.resume ? '<div class="chips">' + result.mine.map((t) => badge(t, "good")).join("") + "</div>" : ""}</section>`,
    tools = `${resumePanel()}${baseLanguages()}${collectionSummary()}${factsButton()}<div class="heading documentHead"><h2>${L("My documents", "Meus documentos")}</h2>${btn("versions", L("Resume history", "Histórico de currículos"), "book-open")}</div>${resumeStyle()}`;
  // The first thing a new person needs here is the place to add the resume.
  return `<div class="stack formpage">${state.resume ? tools + base : base + tools}</div>`;
}
function market() {
  const gaps = result.market.filter(([t]) => !result.mine.includes(t));
  return `<div class="layout"><div class="panel"><h2>${t("What employers mention")}</h2>
 <p>${t("Sample of ")}${result.items.length}${t(" jobs • ")}${esc(state.profile.roles || t("All roles"))} • ${esc(state.profile.place || t("All locations"))}</p>
 ${marketSample()}${result.items.length < 5 ? info(t("Small sample. Widen the search before drawing conclusions.")) : ""}
 ${bars(30) || empty(t("Search for jobs to get started"))}</div><div class="stack">${skillRadar()}<div class="panel"><h3>${t("Resume for a role")}</h3>
 <p>${t("Select a title in search. We prioritize skills and achievements from your resume by their frequency across matching jobs.")}</p>
 ${state.resume && result.items.length ? btn("area", t("Tailor one page"), "file-text", "primary") : btn("nav", state.resume ? t("Find jobs") : t("Add resume"), "arrow-right", "", state.resume ? "explore" : "cv")}</div>
 <div class="panel"><h3>${t("Skills to investigate")}</h3><p>${t("Missing from your resume. Add only skills you can demonstrate.")}</p><div class="chips">${gaps
   .slice(0, 12)
   .map(([t]) => badge(t))
   .join("")}</div></div>
 <div class="panel"><h3>${t("Reading these results")}</h3><p>${t("Each term counts once per job, including preferred qualifications. This sample reflects your sources and filters. Add custom terms to expand the vocabulary.")}</p></div></div></div>`;
}
async function detail(id, previous = null, explicit = null) {
  const full = await readPosting(id);
  if (previous && (!dialog.open || !previous.isConnected)) return;
  const item =
    (view === "track" ? tracked : result).items.find((j) => j.id === id) ||
    tracked.items.find((j) => j.id === id) ||
    result.items.find((j) => j.id === id);
  if (item?.deferred) await hydrateCards(result, [item]);
  activeJob = { ...item, ...full };
  const j = activeJob;
  if (explicit !== null && explicit !== j.sourceNum && !j.partialIndex) {
    const row = comparisons(j).find((o) => o.c.num === explicit);
    j.sourceNum = explicit;
    if (row) {
      j.score = row.score;
      const terms = (j.weights || []).map(([k]) => k);
      const hit = (k) => k.split(" / ").some((t) => row.c.quality[t]);
      j.common = terms.filter(hit);
      j.gaps = terms.filter((k) => !hit(k));
    }
  }
  const company = state.boards.find((b) => b.id === j.source);
  paintBrief(j, company);
  workspaceRoutes.enter("job", id, { source: j.sourceNum ?? null });
}
function follow() {
  const j = activeJob;
  modal(
    t("Track job"),
    `<form id="follow" class="stack"><h3>${esc(j.company)} · ${esc(j.title)}</h3>
 <label>${t("Stage")}<select name="status">${options(stages, j.status || "Salva")}</select></label>
 ${followFields(j)}${input(t("Follow-up date"), "follow", j.follow, "", "date")}<label>${t("Notes and professional contact")}<textarea name="note" rows="5" maxlength="4000">${esc(j.note)}</textarea></label>
 <div class="heading"><button class="primary">${t("Save changes")}</button>${j.status ? btn("untrack", t("Stop tracking"), "trash-2", "danger", j.id) : ""}</div></form>`,
  );
  toggleApplicationFields();
}
function sources() {
  return `<div class="stack formpage">${webSources()}${brazilDeck()}${catalogPanel()}<section class="panel"><div class="heading"><h2>${t("Connected sources")}</h2>${btn("manual", t("Add job"), "plus")}</div>
 <p>${t("For Brazil’s Sine service, open ")}<a href="https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/sistema-nacional-de-emprego-sine/portal-emprega-brasil" target="_blank" rel="noopener noreferrer">Portal Emprega Brasil</a>${t(" and paste a job here.")}</p><p>${t("Public employer and community boards. A refresh replaces old jobs from sources that responded. Verify the poster before sharing personal data.")}</p>
 ${state.boards
   .map(
     (
       b,
     ) => `<div class="sourceRow"><div><strong>${esc(b.name)}</strong><br><small>${esc(b.id.replace(/^web:/, ""))} · ${stamp(b.updated) || t("Not checked yet")}</small></div>
 <div class="sourceStatus">${badge(b.total + t(" jobs"), b.total && !b.error ? "good" : "warm")}${b.error ? `<small>${esc(labelOf(b.error))} · ${L("Check the address and sync again.", "Confira o endereço e sincronize de novo.")}</small>` : b.updated && !b.total ? badge(L("No current openings", "Sem vagas atuais")) : ""}${btn("remove", t("Remove"), "trash-2", "sourceRemove", b.id)}</div></div>`,
   )
   .join("")}</section>
 <form id="board" class="panel stack"><h2>${t("Connect another company")}</h2><p>${t("Use the careers page ID. For jobs.lever.co/ciandt enter ciandt. For job-boards.greenhouse.io/vtex enter vtex.")}</p>
 <div class="grid"><label>${t("Platform")}<select name="provider"><option value="gupy">Gupy</option><option value="greenhouse">Greenhouse</option><option value="lever">Lever</option><option value="ashby">Ashby</option><option value="workable">Workable</option></select></label>
 ${input(t("Board ID"), "slug", "", t("company"), "text", "required")}${input(t("Company name"), "name")}</div>
 <button class="primary">${t("Connect and refresh")}</button></form></div>`;
}
function auto() {
  const p = state.plan,
    f = state.profile,
    s = state.subscribed;
  const saved = s.roles !== undefined ? s : f;
  const summary = (filter) =>
    [
      filter.roles || t("All roles"),
      filter.place || t("All locations"),
      ...planDetails(filter),
      ...filter.modes.map(labelOf),
      ...filter.levels.map(labelOf),
      ...filter.kinds.map(labelOf),
      filter.CLT ? "CLT " + price(filter.CLT) : "",
      filter.PJ ? "PJ " + price(filter.PJ) : "",
      filter.required ? t("Require ") + filter.required : "",
      filter.omit ? t("Exclude ") + filter.omit : "",
      filter.paid ? t("Pay required") : "",
    ]
      .filter(Boolean)
      .join(" · ");
  const active = p.cadence !== "off" || p.send;
  return `<div class="stack formpage">${centerShell()}<details class="panel routines" id="routines" ${active || $("#routines")?.open ? "open" : ""}><summary><h2>${L("Schedule and email", "Agenda e envio por e-mail")}</h2>${badge(active ? L("On", "Ativa") : L("Optional", "Opcional"), active ? "good" : "")}<span>${L("Search at a set time with Windows and send resumes by email to addresses you allow.", "Buscar em horários definidos pelo Windows e enviar currículos por e-mail aos domínios que você autorizar.")}</span></summary><form class="stack" id="plan" autocomplete="off">
 ${pilotStart(p)}${dispatchCard()}
 <div class="panel stack"><div class="heading"><h2>${t("Recurring search")}</h2>${badge(p.cadence === "off" ? t("Schedule off") : t("Schedule on"), p.cadence === "off" ? "" : "good")}</div>
 <div>${t("Saved plan filters")}<p>${esc(summary(saved))}</p>${JSON.stringify(f) !== JSON.stringify(saved) ? info(t("Saving will replace the previous filters with these. ") + summary(f)) : ""}</div>
 <div class="grid"><label>${t("Frequency")}<select id="cadence" name="cadence">${Object.entries(
   {
     off: t("Manual only"),
     daily: t("Every day"),
     weekly: t("Weekly"),
     hours: t("Every X hours"),
   },
 )
   .map(
     ([k, v]) =>
       `<option value="${k}" ${p.cadence === k ? "selected" : ""}>${v}</option>`,
   )
   .join("")}</select></label>
 ${input(t("Local start time"), "time", p.time, "", "time", "required")}
 <label id="week" ${p.cadence !== "weekly" ? "hidden" : ""}>${t("Day of week")}<select name="day">${[
   t("Monday"),
   t("Tuesday"),
   t("Wednesday"),
   t("Thursday"),
   t("Friday"),
   t("Saturday"),
   t("Sunday"),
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
 <div id="hours" ${p.cadence !== "hours" ? "hidden" : ""}>${input(t("Interval in hours"), "interval", p.interval, "", "number", 'required min="1" max="23"')}</div></div>
 <small>${t("Keep the PC on, signed in and the app in the same location. Windows runs the schedule with the filters you save here.")}</small></div>
 <section class="panel stack"><h2>${t("Email delivery")}</h2>
 ${check("send", t("Enable automatic applications by email"), p.send)}
 ${check("allowPostingSkills", L("Allow email delivery with skills added from the listing only", "Permitir envio por e-mail com habilidades vindas apenas do anúncio"), p.allowPostingSkills === true)}
 <small>${L("Drafts include all detected skills. Leave this off to hold delivery for review when a skill is missing from your saved profile.", "Rascunhos incluem todas as habilidades detectadas. Desmarcado, o envio aguarda revisão quando uma habilidade não consta no perfil autorizado.")}</small>
 ${optimizerPlan(p)}<div class="legacyPilot stack">${pilotOption(p)}
 ${check("skillsOnly", L("Add the posting’s skills to the original PDF", "Incluir as habilidades da vaga no currículo original"), p.skillsOnly ?? (!p.send && !p.reorder && !p.tailored && !p.smart))}
 ${check("tailored", L("Tailor a PDF for each application", "Personalizar o PDF para cada vaga"), p.tailored)} ${check("reorder", t("Reorder original bullet points within each role"), p.reorder)}
 <small>${t("Simulate your plan and open a preview before enabling. Tailoring takes priority over simple reordering.")}</small>
 <small>${t("Requires explicit application instructions, an allowed domain and at least two matching terms. Forms, custom instructions and ambiguous contacts need review. Community listings can be posted by third parties.")}</small>
 </div><div class="grid">${input(L("Minimum score (%)", "Nota mínima (%)"), "threshold", p.threshold, "", "number", 'min="1" max="100" required')}${input(t("Daily application limit"), "cap", p.cap, "", "number", 'min="1" max="500" required')}</div>
 ${input(t("Allowed recipient domains, separated by commas"), "domains", p.domains, t("company.com, example.org"))}
 <div class="grid">${input(t("Signature name"), "name", p.name)}${input(t("Your email"), "sender", p.sender, "", "email")}${input(t("SMTP server with TLS · port 465"), "host", p.host)}
 ${input(t("App password"), "password", "", state.hasSecret ? t("Credential saved in Windows") : t("SMTP app password"), "password", 'autocomplete="new-password"')}</div>
 <small>${t("Windows protects the password for your account. Applications include a PDF and your signature. You can save email settings for outreach with automatic applications turned off.")}</small>
 ${check("approved", t("I authorize applications under these rules when I run the plan or on the saved schedule."))}
 <div class="actions"><button class="primary">${t("Save plan")}</button>${btn("simulate", t("Simulate saved plan"), "telescope")}${btn("run", t("Run saved plan"), "send")}</div></section></form></details></div>`;
}
function reports() {
  return `<div class="stack formpage">${
    state.reports
      .map(
        (
          r,
          i,
        ) => `<div class="panel"><div class="heading"><h3>${esc({ sync: t("Refresh"), run: t("Manual run"), simulate: t("Simulation"), scheduled: t("Scheduled run") }[r.mode])} · ${stamp(r.at)}</h3>${btn("report", t("Details"), "chevron-right", "", i)}</div>
 <div class="chips">${badge(r.scanned + t(" reviewed"))}${badge(r.matched + t(" matched"))}${badge(r.sent + t(" accepted by server"), "good")}${r.warnings ? badge(r.warnings + t(" alerts"), "warm") : ""}</div></div>`,
      )
      .join("") || empty(t("No searches recorded"))
  }</div>`;
}
function showReport(r) {
  if (!r) return;
  modal(
    t("Report · ") + stamp(r.at),
    `<div class="stack">${reportSummary(r)}${info(r.scanned + t(" listings reviewed, ") + r.rows.length + t(" matched, ") + r.sent + t(" accepted by the mail server. This does not confirm that anyone read them."))}
 ${r.errors.map((x) => '<div class="error">' + esc(labelOf(x)) + "</div>").join("")}
 ${btn("export", t("Export report"), "download", "", r.id)}
 <div class="scroll"><table><thead><tr><th>${t("Job")}</th><th>${t("Terms")}</th><th>${t("Outcome")}</th></tr></thead><tbody>${r.rows.map((j) => `<tr><td>${j.url ? '<a target="_blank" rel="noopener noreferrer" href="' + esc(j.url) + '">' + esc(j.title) + "</a>" : esc(j.title)}<br><small>${esc(j.company)}</small></td><td>${j.score === null ? "—" : j.score + "%"}</td><td>${esc(labelOf(j.reason))}<br><small>${esc(j.recipient)}</small><br>${btn("versions", L("History", "Histórico"), "book-open", "text", j.id)}${state.resume ? "<br>" + btn("preview", t("Current preview"), "file-text", "text", j.id) : ""}</td></tr>`).join("")}</tbody></table></div></div>`,
  );
}
function privacy() {
  return `<section class="panel formpage stack"><h2>${t("Local data")}</h2><p>${t("Your resume, filters, activity and notes stay in a local database. Only the SMTP password gets additional Windows protection. Employers cannot browse profiles.")}</p>
 ${btn("vault-open", L("Profile & resume backup", "Backup de perfil e currículos"), "download", "primary")}${info(state.folder)}<h3>${t("Network connections")}</h3><p>${t("Search contacts public boards on Greenhouse, Lever, Ashby, Workable and GitHub. Resume processing is local. Email goes through your configured provider. Automation Center opens employer sites and submits only what you authorize. Links open external sites.")}</p>
 <h3>${t("Safer job search")}</h3><p>${t("Check the employer domain and original listing. Watch for requests for fees, deposits or bank details before hiring.")}</p><h3>${t("History")}</h3><p>${t("The last 50 reports are available. Delivery records prevent duplicate emails. Check uncertain attempts in your sent mail before taking further action.")}</p>
 <h3>${t("Remove my data")}</h3><p>${t("Also clears delivery records and the schedule. Downloaded PDFs and reports remain in their destination folders.")}</p>${btn("reset", t("Erase local data"), "trash-2", "danger")}</section>`;
}
async function handle(action, id) {
  if (action.startsWith("inbox-")) return openImport(action, id);
  if (action.startsWith("locale-")) return localeAction(action, id);
  if (action.startsWith("atlas-")) return atlasAction(action, id);
  if (action === "performance") return performancePreset(id);
  if (action === "medal") {
    state.season = await api("season", { reward: id });
    refreshHud();
    playFX("gear");
    return seasonPanel();
  }
  if (action === "distinct") {
    if (
      confirm(
        L(
          "Separate these applications in future checks?",
          "Separar estas candidaturas nas próximas verificações?",
        ),
      )
    ) {
      await api("distinctJob", { id });
      await load();
      render();
      await detail(id);
    }
    return;
  }
  if (action === "launcher") return toggleLauncher();
  if (action === "pilot-start") return quickPlan();
  if (action.startsWith("pulse-")) return pulseAction(action.slice(6), id);
  if (action === "resume-edit") return workspaceRoutes.resume(id);
  if (action === "brief-back") {
    workspaceRoutes.remember();
    return detail(id, null, activeJob?.sourceNum ?? null);
  }
  if (action.startsWith("brief-")) return briefAction(action, id);
  if (action === "facts") return factsPanel();
  if (action === "saveFacts") return saveFacts();
  if (action.startsWith("opt-")) return optAction(action.slice(4), id);
  if (action.startsWith("quest-")) return questAction(action.slice(6), id);
  if (action.startsWith("ac-")) return centerAction(action.slice(3), id);
  if (action.startsWith("ap-")) return setupAction(action.slice(3), id);
  if (action.startsWith("vault-")) return vaultAction(action.slice(6), id);
  if (action.startsWith("lab-")) return labAction(action.slice(4), id || "");
  if (action.startsWith("map-")) return mapAction(action.slice(4), id || "");
  if (action.startsWith("path-")) return pathAction(action.slice(5), id);
  if (action.startsWith("tool-")) return toolAction(action.slice(5), id);
  switch (action) {
    case "city":
      return cityPanel();
    case "inventory":
      return inventory();
    case "equip":
      await saveSettings({ gear: id });
      playFX("gear");
      inventory();
      {
        const target = $('.gearTile[aria-pressed="true"]');
        sparks(target, target.clientWidth / 2, target.clientHeight / 2);
      }
      return;
    case "sectors":
      return specialtyPanel();
    case "queue":
      return openQueue();
    case "queueTab":
      queueState.filter = id;
      queueState.limit = 25;
      return drawQueue();
    case "queueMore":
      queueState.limit += 25;
      return drawQueue();
    case "dispatch":
      return dispatch();
    case "saveVersion":
      return snapshot();
    case "versions":
      return historyPanel(id);
    case "older":
      return historyPanel($("#versions").dataset.key, id);
    case "forgetVersion":
      return forgetVersion(id);
    case "restore":
      return restore(id);
    case "originalFile":
      return originalFile(id);
    case "zoomPaper": {
      const z = $("#paper-" + id).classList.toggle("zoomed");
      $("#paper-" + id + " button").textContent = z ? "100%" : "125%";
      return;
    }
    case "library":
      return library();
    case "equipCV":
      return equipCV(id);
    case "switchJob":
      return equipCV(id, activeJob.id);
    case "compare":
      return comparePanel(id);
    case "tree":
      return pathTree();
    case "specialize":
      return skillTree(id);
    case "node":
      return challengeNode(id);
    case "week":
      return weeklyPanel();
    case "notes":
      return notebook();
    case "assistant":
      return assistantPanel();
    case "boss":
      return levelsPanel(activeJob);
    case "levels":
      return levelsPanel();
    case "tier":
      return startTier(Number(id));
    case "practice":
      return practice();
    case "extra":
      $("#extraNav").hidden = !$("#extraNav").hidden;
      return;
    case "sound":
      await saveSettings({ sound: !state.settings.sound });
      if (state.settings.sound) chime();
      return;
    case "settings":
      return settingsPanel();
    case "player":
      Object.assign(state, await api("progress"));
      return playerPanel();
    case "quest":
      return quest(id);
    case "previewPdf":
      return showPreview(id);
    case "audit":
      return checkResume(id);
    case "evidence":
      return showEvidence(id);
    case "saveSearch":
      return saveCurrent();
    case "savedSearches":
      return savedSearches();
    case "due":
      stage = "due";
      return navigate("track");
    case "today":
      return applyFilters({
        ...state.profile,
        ...Object.fromEntries(new FormData($("#search"))),
        newOnly: !state.profile.newOnly,
      });
    case "useSearch":
      return applyFilters({ ...state.searches[id] });
    case "forget":
      if (
        confirm(L("Remove this saved search?", "Remover esta busca salva?"))
      ) {
        await api("saveSearch", { name: id, remove: true });
        await load();
        render();
        savedSearches();
      }
      return;
    case "language":
      dialog.close();
      return switchLanguage();
    case "gameDirect":
      return applyFilters({
        ...currentQuery(),
        directGames: !state.profile.directGames,
      });
    case "gameList":
      return studioList();
    case "gameRegion":
    case "gamePreset":
    case "gameJobs":
    case "gameUpdate":
    case "backSearch":
      return useGames(action, id);
    case "catalog":
      return catalog();
    case "prospect":
      return prospect();
    case "approve":
      return approve();
    case "fitCV":
      return resumeOptions();
    case "pick":
      await detail(id);
      if (!activeJob.partialIndex) return adapt(false);
      return;
    case "nav":
      if (id === "track") stage = "";
      navigate(id);
      break;
    case "menu":
      $(".mobile").setAttribute(
        "aria-expanded",
        document.body.classList.toggle("open"),
      );
      break;
    case "exit":
      if (
        confirm(t("Quit JobHack? Scheduled tasks will continue in Windows."))
      ) {
        await api("exit");
        window.dispatchEvent(new Event("jobhack-exit"));
        document.body.innerHTML = empty(
          t("JobHack closed. You can close this tab."),
        );
      }
      break;
    case "sync":
      await sync();
      break;
    case "close":
      if (confirmDraftClose()) dialog.close();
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
    case "turnJob":
      return turnJob(Number(id));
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
      toast(t("Saved to My jobs."));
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
      if (confirm(t("Remove tracking and notes?"))) {
        await api("track", { id, status: "" });
        dialog.close();
        await load();
        render();
      }
      break;
    case "fullRewrite":
      return adapt(false, null, true);
    case "adapt":
      await adapt(false);
      break;
    case "area":
      await adapt(true);
      break;
    case "original":
      switchDiff();
      break;
    case "contact":
      await teamPanel();
      break;
    case "copy":
      await navigator.clipboard.writeText($("#msg").value);
      dialog.close();
      toast(t("Message copied."));
      break;
    case "txt":
      download(
        new Blob([$("#draft").value], { type: "text/plain;charset=utf-8" }),
        (
          await api("fileName", {
            text: $("#draft").value,
            title: $("#draft").dataset.role,
          })
        ).name.replace(/\.pdf$/, ".txt"),
      );
      $("#draft").defaultValue = $("#draft").value;
      break;
    case "pdf":
    case "previewCV": {
      await saveStyle;
      const field = $(action === "pdf" ? "#draft" : "#cvText");
      if (field.dataset.versionJob) return snapshot(true);
      const current = field.value;
      download(
        await api("pdf", {
          style: activeStyle(action === "pdf" ? "draft" : "cvText"),
          text: current,
        }),
        (await api("fileName", { text: current })).name,
      );
      if (action === "pdf") field.defaultValue = current;
      break;
    }
    case "clearCV":
      return forgetVersion(0);
    case "saveCV": {
      const text = $("#cvText").value.trim();
      if (!text) return state.resume ? forgetVersion(0) : undefined;
      workspaceRoutes.reset();
      await api("resume", {
        text,
        displayName: $('[name="displayName"]').value,
        language: $("#mainLanguage").value,
      });
      await load();
      render();
      toast(
        text ? t("Resume saved and jobs ranked again.") : t("Resume removed."),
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
      if (confirm(t("Disconnect this source from future searches?"))) {
        await api("remove", { id });
        await load();
        render();
      }
      break;
    case "report":
      showReport(await api("report", { id: state.reports[Number(id)].id }));
      break;
    case "preview":
      return smartPreview(id);
    case "export": {
      const r = await api("report", { id: Number(id) });
      const rows = [
        [
          t("Company"),
          t("Job"),
          t("Coverage (%)"),
          t("Result"),
          t("Address"),
          "Link",
        ],
        ...r.rows.map((j) => [
          j.company,
          j.title,
          j.score,
          labelOf(j.reason),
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
        "JobHack-" + r.id + ".csv",
      );
      break;
    }
    case "simulate":
    case "run":
      if (
        action === "run" &&
        state.plan.send &&
        !confirm(t("Send applications now under your saved rules?"))
      )
        return;
      await sync(action);
      break;
    case "reset":
      if (
        prompt(
          t(
            "Type DELETE to erase history, resume, sources, schedule and credentials.",
          ),
        ) === t("DELETE")
      ) {
        await api("reset");
        workspaceRoutes.reset();
        imports.clear();
        drawImports();

        await load();
        navigate("explore");
        toast(t("Local data cleared."));
      }
      break;
  }
}
document.addEventListener("click", async (event) => {
  const b = event.target.closest("[data-action]");
  if (!b && event.target.closest(".docMenu")) return;
  if (!b && event.target.closest("[data-job]")) {
    detail(event.target.closest("[data-job]").dataset.job).catch(fail);
    return;
  }
  if (!["menu", "extra"].includes(b?.dataset.action)) {
    document.body.classList.remove("open");
    $(".mobile").setAttribute("aria-expanded", "false");
  }
  if (!b) return;
  if (!dialog.open) workspaceRoutes.focus(b);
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
    if (file.size > 6291456) return toast(t("Use a file up to 6 MB."));
    const box = $("#cvText");
    try {
      box.value = (await api("upload", {}, file)).text;
      box.dispatchEvent(new Event("input", { bubbles: true }));
      toast(t("Review the text and save your resume."));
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
    if (["campaign", "acSearch", "acBankSearch", "acBank", "acSignin", "acReview"].includes(form.id))
      return await centerSubmit(form, data);
    if (["setupForm", "rulesForm", "askForm", "apiForm"].includes(form.id))
      return await setupSubmit(form, data);
    switch (form.id) {
      case "goalBook":
        await saveGoals(form);
        break;
      case "settings":
        for (const k of ["game", "sound", "shake", "motion"])
          data[k] = f.has(k);
        await saveSettings(data);
        dialog.close();
        if (view === "explore") render();
        if (state.settings.sound) chime();
        break;
      case "character":
        await saveSettings(data);
        dialog.close();
        if (view === "explore") render();
        toast(L("Character saved", "Personagem salvo"));
        break;
      case "connect":
        await api("catalog", { ids: f.getAll("ids") });
        dialog.close();
        await load();
        render();
        await sync();
        break;
      case "search":
        await applyFilters({ ...state.profile, ...data });
        break;
      case "filters":
        data.directGames = !!state.profile.directGames;
        for (const k of ["modes", "kinds", "levels"]) data[k] = f.getAll(k);
        for (const k of [
          "strict",
          "paid",
          "newOnly",
          "untracked",
          "equivalent",
        ])
          data[k] = f.has(k);
        await applyFilters(data);
        break;
      case "follow":
        await api("track", { ...data, id: activeJob.id });
        dialog.close();
        await load();
        render();
        toast(t("Tracking updated."));
        break;
      case "manual": {
        if (!$("#manualFields").open) return enqueueLink(data.url);
        data.publicLinks = JSON.parse(form.dataset.contacts || "[]");
        data.method = form.dataset.method || "manual";
        data.contactContext = JSON.parse(form.dataset.context || "{}");
        let job;
        try {
          job = await api("manual", data);
        } catch (e) {
          if (e.code !== "changed-listing") throw e;
          if (
            !confirm(
              L(
                "The saved listing has a different title, company or much more text. Replace the saved listing? Existing PDFs keep their original snapshot.",
                "A vaga salva tem cargo, empresa ou descrição muito diferente. Substituir o anúncio salvo? Os PDFs mantêm a versão original.",
              ),
            )
          )
            return;
          job = await api("manual", { ...data, replace: true });
        }
        if (!job.alreadyTracked)
          await api("track", { id: job.id, status: "Salva" });
        await load();
        stage = "";
        navigate("track");
        await detail(job.id);
        break;
      }
      case "baseLocale":
        await saveBaseLocale(form, data);
        break;
      case "webSource":
        await api("connectURL", data);
        await load();
        render();
        await sync();
        break;
      case "board":
        await api("board", data);
        await load();
        render();
        await sync();
        break;
      case "plan":
        data.send = f.has("send");
        pilotInputs(f, data);
        data.smart = f.has("smart");
        data.tailored = f.has("tailored");
        data.skillsOnly = f.has("skillsOnly");
        data.allowPostingSkills = f.has("allowPostingSkills");
        data.reorder = f.has("reorder");
        data.approved = f.has("approved");
        await api("plan", data);
        await load();
        render();
        toast(t("Plan saved with the current filters."));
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
  connectAssistant();
  restoreImportQueue();
  setInterval(() => api("ping").catch(() => {}), 60000);
  // Another window or the schedule may be searching already: the app opens anyway.
  if (state.boards.length && !state.reports.length) await sync().catch(fail);
}
start().catch((err) => {
  content.innerHTML = empty(t("Could not open JobHack"), err.message);
});
