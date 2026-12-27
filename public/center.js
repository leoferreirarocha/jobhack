// Automation Center. The queue is the only source: this file never keeps counts of its own.
const CENTER = { data: null, timer: 0, at: 0, form: null, painted: {}, camp: 0 };
const two = (pair) => (pair ? L(pair[0], pair[1]) : "");
const amount = (n) =>
  Number(n || 0).toLocaleString(lang === "pt" ? "pt-BR" : "en-US");
const centerStates = {
  draft: ["Draft", "Rascunho"],
  running: ["Running", "Em execução"],
  paused: ["Paused", "Pausada"],
  cancelled: ["Cancelled", "Cancelada"],
  finished: ["Finished", "Concluída"],
};
const centerSpeeds = {
  conservative: ["Conservative", "Conservador"],
  balanced: ["Balanced", "Equilibrado"],
  intensive: ["Intensive", "Intensivo"],
  custom: ["Custom", "Personalizado"],
};
const centerPlatforms = {
  greenhouse: "Greenhouse",
  lever: "Lever",
  ashby: "Ashby",
  workable: "Workable",
  gupy: "Gupy",
};
const platformName = (key) =>
  centerPlatforms[key] ||
  { generic: L("Employer site", "Site da empresa"), email: "E-mail" }[key] ||
  key;
const signinReasons = ["login", "login-refused", "account"];
const stateName = (key, reason = "login") =>
  key === "auth" && !signinReasons.includes(reason)
    ? L("Needs your check", "Precisa da sua verificação")
    : two(CENTER.data?.states?.[key]) || key;
const fileSize = (n) => (n < 1048576 ? amount(Math.max(1, Math.round(n / 1024))) + " KB" : (n / 1048576).toLocaleString(lang === "pt" ? "pt-BR" : "en-US", { maximumFractionDigits: 1 }) + " MB");
const cleanups = {
  light: ["Keep the ones sent, delete the others", "Guardar os enviados e apagar os outros"],
  all: ["Delete all of them", "Apagar todos"],
  keep: ["Keep all of them", "Guardar todos"],
};
const stateTone = (key) =>
  ["confirmed", "smtp"].includes(key)
    ? "good"
    : ["review", "auth", "blocked", "uncertain", "retry", "failed"].includes(
          key,
        )
      ? "warm"
      : "";
function span(seconds) {
  if (seconds < 90) return L("about a minute", "cerca de um minuto");
  const minutes = Math.round(seconds / 60);
  if (minutes < 90) return minutes + " min";
  const hours = seconds / 3600;
  if (hours < 36)
    return (
      amount(hours < 10 ? Math.round(hours * 2) / 2 : Math.round(hours)) + " h"
    );
  return amount(Math.round(hours / 24)) + L(" days", " dias");
}
function etaText(eta) {
  if (!eta) return "";
  if (eta.state === "paused")
    return L(
      "Paused. The estimate returns when you resume.",
      "Pausada. A estimativa volta quando você retomar.",
    );
  if (eta.state === "blocked")
    return L(
      "Blocked: every remaining portal is paused.",
      "Bloqueada: todos os portais restantes estão pausados.",
    );
  if (eta.state === "help")
    return L(
      "Nothing left to run without you.",
      "Nada mais avança sem a sua ação.",
    );
  if (eta.state === "watching")
    return L("Everything found so far is done.", "Tudo o que foi encontrado até agora está concluído.");
  if (eta.state === "done") return "";
  const low = span(eta.low),
    high = span(eta.high);
  const range = low === high ? low : low + " – " + high;
  const basis =
    eta.samples < 3
      ? L("first estimate, few samples", "estimativa inicial, poucos dados")
      : L("based on the last ", "com base nas últimas ") +
        eta.samples +
        L(" attempts", " tentativas");
  return L("Time left: ", "Tempo restante: ") + range + " · " + basis;
}
function followText(f) {
  const time = (value) =>
    new Date(value).toLocaleString([], { weekday: "short", hour: "2-digit", minute: "2-digit" });
  return (
    L("Looking for new jobs every 6 hours", "Buscando vagas novas a cada 6 horas") +
    (f.at ? " · " + L("last ", "última ") + time(f.at) + ", " + amount(f.added) + L(" added so far", " incluídas até agora") : "") +
    (f.next ? " · " + L("next ", "próxima ") + time(f.next * 1000) : "")
  );
}
function centerShell() {
  return `<section class="panel stack automation" id="automation" aria-label="Automation Center"><div class="heading"><h2>AUTOMATION CENTER</h2><span id="acBadge"></span></div><div id="acBody" class="stack">${icon("loader-circle")}</div></section>`;
}
function paint(id, html) {
  const node = document.getElementById(id);
  if (!node) return;
  if (CENTER.painted[id] === html && node.childNodes.length) return;
  CENTER.painted[id] = html;
  const focus = node.contains(document.activeElement)
    ? [document.activeElement.dataset.action, document.activeElement.dataset.id]
    : null;
  node.innerHTML = html;
  if (focus?.[0])
    node
      .querySelector(
        `[data-action="${focus[0]}"][data-id="${CSS.escape(focus[1] || "")}"]`,
      )
      ?.focus();
}
function centerCounters(c) {
  const row = (key, en, pt, group = "") => {
    const text = `<b>${amount(c[key])}</b><span>${esc(L(en, pt))}</span>`;
    return group && c[key]
      ? `<button type="button" data-action="${group === "pending" ? "ac-pending" : "ac-list"}" data-id="${group}">${text}</button>`
      : `<div>${text}</div>`;
  };
  return (
    row("found", "Jobs found", "Vagas encontradas", "all") +
    row("eligible", "Eligible", "Elegíveis") +
    row("documents", "Resumes prepared", "Currículos preparados") +
    row("confirmed", "Confirmed", "Candidaturas confirmadas", "confirmed") +
    row("smtp", "Accepted by SMTP", "E-mails aceitos pelo SMTP", "smtp") +
    row("waiting", "Waiting to run", "Aguardando execução", "waiting") +
    row("help", "Need your action", "Aguardando intervenção", "pending") +
    row("uncertain", "Uncertain results", "Resultados incertos", "uncertain") +
    row("duplicates", "Skipped as duplicates", "Ignoradas por duplicidade", "duplicate") +
    row("closed", "Closed", "Encerradas") +
    row("ineligible", "Not eligible", "Inelegíveis", "ineligible") +
    row("failed", "Failed", "Falhas definitivas", "failed") +
    row("questions", "Questions answered", "Perguntas interpretadas") +
    row("bank", "From the answer bank", "Respostas do banco") +
    row("composed", "Contextual answers", "Respostas contextuais") +
    row("inferred", "Inferred answers", "Respostas inferidas") +
    row("fallback", "By authorized fallback", "Respostas com fallback")
  );
}
function centerCurrent(item) {
  if (!item) return "";
  const step = Math.min(item.step || 1, item.steps);
  return `<div class="acCurrent"><div class="heading"><div><small>${L("Now", "Agora")}</small><h3>${esc(item.title)}</h3><p>${esc(item.company)} · ${esc(platformName(item.platform))}</p></div>${badge(stateName(item.state), "good")}</div>
 <dl><div><dt>${L("Step", "Etapa")}</dt><dd>${step} ${L("of", "de")} ${item.steps}${item.page > 1 ? " · " + L("page ", "página ") + item.page : ""}</dd></div>
 <div><dt>${L("Resume", "Currículo")}</dt><dd>${item.version ? "#" + item.version + " · " + esc(item.document) : "–"}</dd></div>
 <div><dt>${L("Question", "Pergunta")}</dt><dd>${esc(item.question || "–")}</dd></div>
 <div><dt>${L("Answer source", "Origem da resposta")}</dt><dd>${esc(two(item.rule) || "–")}</dd></div>
 <div><dt>${L("Updated", "Atualizado")}</dt><dd>${esc(item.updated)}</dd></div></dl>
 <div class="actions">${btn("ac-task", L("Details", "Detalhes"), "file-text", "", item.id)}${item.url ? link(item.url, L("Open posting", "Abrir vaga")) : ""}</div></div>`;
}
function centerRecent(rows) {
  if (!rows.length) return "";
  return `<h3>${L("Recent activity", "Atividade recente")}</h3><ul class="acFeed">${rows
    .map(
      (r) =>
        `<li><time>${esc(r.at.slice(11, 16))}</time><button type="button" class="text" data-action="ac-task" data-id="${r.task}">${esc(r.company)} · ${esc(r.title)}</button>${badge(stateName(r.state, r.note), stateTone(r.state))}<small>${esc(r.note ? two(r.text) : "")}</small></li>`,
    )
    .join("")}</ul>`;
}
function centerControls(c) {
  const id = c.id;
  const out = [];
  if (c.status === "running")
    out.push(btn("ac-pause", L("Pause", "Pausar"), "clock-3", "primary", id));
  if (c.status === "paused")
    out.push(btn("ac-resume", L("Resume", "Continuar"), "send", "primary", id));
  if (["cancelled", "finished"].includes(c.status))
    out.push(btn("ac-new", L("New campaign", "Nova campanha"), "plus", "primary"));
  if (c.ready && ["running", "paused"].includes(c.status))
    out.push(btn("ac-approveall", L("Authorize all that are ready", "Autorizar todas as prontas") + " · " + amount(c.ready), "send", "primary", id));
  if (CENTER.data.pending)
    out.push(btn("ac-pending", L("Pending", "Pendências") + " · " + amount(CENTER.data.pending), "circle-alert"));
  out.push(btn("ac-list", L("History", "Histórico"), "list-checks", "", "all"));
  out.push(btn("ac-bank", L("Answer bank", "Banco de respostas"), "database"));
  out.push(btn("ac-accounts", L("Portal accounts", "Contas dos portais"), "lock-keyhole"));
  if (["running", "paused"].includes(c.status)) {
    const retry = (c.states.blocked || 0) + (c.states.failed || 0) + (c.states.retry || 0);
    if (retry)
      out.push(btn("ac-requeue", L("Try again", "Tentar de novo") + " · " + amount(retry), "rotate-ccw", "", id));
  }
  out.push(btn("ac-export", L("Report", "Relatório"), "download", "", id));
  if (c.follow)
    out.push(btn("ac-unfollow", L("Stop looking for new jobs", "Parar de buscar vagas novas"), "search", "", id));
  if (["running", "paused"].includes(c.status))
    out.push(btn("ac-cancel", L("Cancel campaign", "Cancelar campanha"), "x", "danger", id));
  return out.join("");
}
function centerDraw() {
  const d = CENTER.data,
    c = d?.campaign,
    body = $("#acBody");
  if (!body || !d) return;
  if (!c || CENTER.form) {
    paint("acBadge", "");
    if (!$("#campaign")) {
      CENTER.painted = {};
      body.innerHTML = campaignForm(d);
      campaignCount();
    }
    return;
  }
  if (!$("#acNumber")) {
    CENTER.painted = {};
    body.innerHTML = `<div class="acHead"><div id="acNumber" aria-live="off"></div><div class="acBar" id="acBar" role="progressbar" aria-valuemin="0" aria-valuemax="100"><i></i></div><div id="acEta" class="acEta" role="status"></div></div>
 <div id="acNote"></div><div class="actions" id="acControls"></div><div id="acCurrent"></div><div id="acCounters" class="acCounters"></div><div id="acPaused"></div><div id="acRecent"></div><div id="acStorage"></div><div id="acStartup"></div>`;
  }
  paint("acBadge", badge(two(centerStates[c.status]), c.status === "running" ? "good" : ""));
  const percent = c.percent.toLocaleString(lang === "pt" ? "pt-BR" : "en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  paint(
    "acNumber",
    `<strong>${amount(c.done)} / ${amount(c.total)}</strong><span>${percent}%</span><small>${L("completed", "concluídas")} · ${amount(c.touched)} ${L("started and not completed", "iniciadas e não concluídas")}</small>`,
  );
  const bar = $("#acBar");
  bar.setAttribute("aria-valuenow", c.percent);
  bar.setAttribute("aria-label", L("Completed applications", "Candidaturas concluídas"));
  bar.firstElementChild.style.width = c.percent + "%";
  paint("acEta", esc(etaText(c.eta)));
  paint(
    "acNote",
    [c.reason ? two(c.note) : "", two(d.worker)]
      .filter(Boolean)
      .map(info)
      .join("") +
      (c.follow ? `<small>${esc(followText(c.follow))}</small>` : "") +
      (d.assist.url || d.assist.task
        ? `<div class="info">${L("The JobHack window is open for you. Sign in there and come back.", "A janela do JobHack está aberta para você. Entre por lá e volte.")} ${btn("ac-close", L("I am done", "Concluí"), "check")}</div>`
        : ""),
  );
  paint("acControls", centerControls(c));
  paint("acCurrent", centerCurrent(c.current));
  paint("acCounters", centerCounters(c.counters));
  paint(
    "acPaused",
    c.paused.length
      ? `<h3>${L("Paused portals", "Portais pausados")}</h3>${c.paused.map((p) => `<div class="record"><div><b>${esc(platformName(p.domain.slice(2)))}</b> ${esc(two(p.text))}${p.forever ? "" : " " + L("Until ", "Até ") + new Date(p.blocked * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</div>${btn("ac-release", L("Release", "Liberar"), "rotate-ccw", "", p.domain)}</div>`).join("")}`
      : "",
  );
  paint("acRecent", centerRecent(c.recent));
  paint(
    "acStorage",
    d.storage.count
      ? `<small>${L("Resumes written for applications: ", "Currículos feitos para candidaturas: ")}${amount(d.storage.count)} · ${fileSize(d.storage.bytes)}</small> ${btn("ac-tidy", L("Free up space", "Liberar espaço"), "trash-2")}`
      : "",
  );
  paint(
    "acStartup",
    d.startup === "unsupported"
      ? ""
      : `<small>${L("The queue is saved after every step and continues when JobHack opens.", "A fila é salva a cada etapa e continua quando o JobHack abre.")}</small> ${btn("ac-startup", d.startup === "on" ? L("Stop opening with Windows", "Não abrir mais com o Windows") : L("Open with Windows", "Abrir com o Windows"), "laptop", "", d.startup === "on" ? "off" : "on")}`,
  );
}
async function centerPoll() {
  clearTimeout(CENTER.timer);
  if (view !== "auto" || !$("#automation")) return;
  const live = CENTER.data?.campaign?.status === "running";
  if (!document.hidden) {
    try {
      CENTER.data = await api("applyCenter", { id: CENTER.camp });
      if (state.pending !== CENTER.data.pending) {
        state.pending = CENTER.data.pending;
        navBar();
      }
      centerDraw();
    } catch (err) {
      paint("acEta", esc(err.message));
    }
  }
  clearTimeout(CENTER.timer);
  CENTER.timer = setTimeout(centerPoll, live ? 1000 : 4000);
}
function mountCenter() {
  CENTER.painted = {};
  CENTER.form = null;
  centerPoll();
}
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && view === "auto") centerPoll();
});

// ------------------------------------------------------------- new campaign
function readyRow(done, label, action, id, text) {
  return `<li class="${done ? "done" : ""}">${icon(done ? "check" : "circle-alert")}<span>${esc(label)}</span>${done ? "" : btn(action, text, "", "text", id)}</li>`;
}
function campaignForm(d) {
  const r = d.ready,
    speed = "balanced";
  return `<form id="campaign" class="stack"><p>${L("Runs applications for the jobs of your current search, one at a time, in a browser window of its own. A page that needs you stays open there while the others go on.", "Executa candidaturas para as vagas da sua busca atual, uma por vez, numa janela própria do navegador. A página que precisar de você fica aberta ali enquanto as outras seguem.")}</p>
 ${r.resume && r.contact && r.authorized ? "" : `<div class="heading"><b>${L("Before the first campaign", "Antes da primeira campanha")}</b>${btn("guide-open", L("Step by step", "Passo a passo"), "list-checks")}</div>`}<ul class="acReady">${readyRow(r.resume, L("Main resume saved", "Currículo principal salvo"), "nav", "cv", L("Add", "Adicionar"))}${readyRow(r.contact, L("Name and email in the application profile", "Nome e e-mail no perfil de candidatura"), "nav", "setup", L("Complete", "Preencher"))}${readyRow(r.authorized, L("Answer rules authorized", "Regras de resposta autorizadas"), "ap-tab", "rules", L("Review and authorize", "Revisar e autorizar"))}</ul>${r.legal >= 4 && r.salary && !r.common.length ? "" : `<b>${L("Recommended: without these, forms that ask for them wait for you", "Recomendado: sem estes dados, os formulários que perguntarem por eles esperam por você")}</b>`}<ul class="acReady">${readyRow(r.legal >= 4, L("Work authorization, visa and consents", "Autorização de trabalho, visto e consentimentos"), "ap-tab", "legal", L("Complete", "Preencher"))}${readyRow(r.salary, L("Compensation", "Remuneração"), "ap-tab", "salary", L("Complete", "Preencher"))}${readyRow(!r.common.length, L("Statements that many forms ask", "Declarações que muitos formulários pedem") + (r.common.length ? ": " + r.common.slice(0, 4).map(two).join("; ") + (r.common.length > 4 ? L(" and # more", " e mais #").replace("#", r.common.length - 4) : "") : ""), "ap-tab", "legal", L("Complete", "Preencher"))}${readyRow(d.accounts.some((a) => a.site === "gupy.io" && !a.refused), L("Gupy account, so JobHack signs in for you", "Conta da Gupy, para o JobHack entrar por você"), "ac-accounts", "gupy.io", L("Add", "Adicionar"))}</ul>
 <p id="acCount" role="status" class="acCount"></p><div id="acChanged"></div>
 <fieldset><legend>${L("Channels", "Canais")}</legend>${check("portals", L("Application portals", "Portais de candidatura"), true)}${check("emails", L("Email, only when the posting asks for resumes there", "E-mail, só quando a vaga pede currículo por lá"), false)}</fieldset>
 <div class="grid"><label>${L("Speed", "Velocidade")}<select name="speed">${Object.entries(centerSpeeds).map(([k, v]) => `<option value="${k}" ${k === speed ? "selected" : ""}>${esc(two(v))}${d.speeds[k] ? " · " + d.speeds[k][0] + " s " + L("per site", "por site") : ""}</option>`).join("")}</select></label>
 <label>${L("Resume to attach", "Currículo a anexar")}<select name="document"><option value="adapted">${L("Tailored to each job", "Adaptado a cada vaga")}</option><option value="base">${L("My original resume", "Meu currículo original")}</option></select></label>
 ${input(L("Minimum match (%)", "Compatibilidade mínima (%)"), "minScore", 0, "", "number", 'min="0" max="100"')}
 ${input(L("Maximum applications (0 = all)", "Máximo de candidaturas (0 = todas)"), "limit", 0, "", "number", 'min="0" max="100000"')}</div>
 <div class="grid" id="acCustom" hidden>${input(L("Seconds between applications on the same site", "Segundos entre candidaturas no mesmo site"), "gapSite", 90, "", "number", `min="${d.floor[0]}" max="86400"`)}${input(L("On the same platform", "Na mesma plataforma"), "gapPlatform", 40, "", "number", `min="${d.floor[1]}" max="86400"`)}${input(L("Between any two", "Entre quaisquer duas"), "gapAny", 15, "", "number", `min="${d.floor[2]}" max="86400"`)}</div>
 <details><summary>${L("More options", "Mais opções")}</summary><div class="stack"><fieldset><legend>${L("Platforms", "Plataformas")}</legend><small>${L("None selected: all of them.", "Nenhuma selecionada: todas.")}</small><div>${[...Object.keys(centerPlatforms), "generic"].map((k) => check("platforms", platformName(k), false, k)).join("")}</div></fieldset><div class="grid">${input(L("Applications per day (0 = no limit)", "Candidaturas por dia (0 = sem limite)"), "daily", 0, "", "number", 'min="0" max="5000"')}${input(L("Attempts per job", "Tentativas por vaga"), "attempts", 3, "", "number", 'min="1" max="8"')}${input(L("Campaign name", "Nome da campanha"), "name")}<label>${L("Tailored resumes, at the end of the round", "Currículos adaptados, ao fim da rodada")}<select name="cleanup">${Object.entries(cleanups).map(([k, v]) => `<option value="${k}">${esc(two(v))}</option>`).join("")}</select></label></div>
 ${check("letters", L("Send cover letters when the form has a field for them", "Enviar carta de apresentação quando o formulário tiver o campo"), false)}${check("screenshots", L("Keep a masked screenshot of each confirmation", "Guardar uma captura mascarada de cada confirmação"), false)}${check("visible", L("Show the browser while it works", "Mostrar o navegador durante a execução"), true)}</div></details>
 ${check("follow", L("Keep looking: every 6 hours, search again and apply to new jobs that match the filters you have now", "Continuar procurando: a cada 6 horas, buscar de novo e enviar candidaturas às vagas novas que combinem com os filtros de agora"), false)}
 <fieldset class="pilotRow"><legend>${L("Before sending", "Antes de enviar")}</legend><label class="check"><input type="radio" name="review" value="" ${r.mode === "conservative" ? "" : "checked"}>${L("Send by itself when the form is complete", "Enviar sozinho quando o formulário estiver completo")}</label><label class="check"><input type="radio" name="review" value="pilot" ${r.mode === "conservative" ? "checked" : ""}>${L("Pilot: fill in and wait until I authorize each one", "Piloto: preencher e esperar eu autorizar cada uma")}</label><label id="pilotSize">${L("Applications in the pilot (1 to 50, from different portals)", "Candidaturas no piloto (1 a 50, de portais diferentes)")}<input type="number" name="pilotSize" min="1" max="50" value="10" required></label></fieldset>
 ${check("confirm", L("I authorize JobHack to submit these applications with my profile and my answer rules.", "Autorizo o JobHack a enviar estas candidaturas com meu perfil e minhas regras de resposta."), false)}
 <div class="actions"><button class="primary">${icon("send")}${L("Start", "Iniciar")}</button>${btn("ac-signin", L("Sign in to a portal", "Entrar num portal"), "external-link")}${d.campaign ? btn("ac-back", L("Back", "Voltar"), "arrow-left") : ""}</div></form>`;
}
function campaignOptions(form) {
  const f = new FormData(form),
    n = (k) => Number(f.get(k) || 0);
  return {
    portals: f.has("portals"),
    emails: f.has("emails"),
    platforms: f.getAll("platforms"),
    follow: f.has("follow") && f.get("review") !== "pilot",
    cleanup: f.get("cleanup"),
    speed: f.get("speed"),
    interval: [n("gapSite"), n("gapPlatform"), n("gapAny")],
    document: f.get("document"),
    minScore: n("minScore"),
    limit: n("limit"),
    daily: n("daily"),
    attempts: n("attempts"),
    letters: f.has("letters"),
    screenshots: f.has("screenshots"),
    visible: f.has("visible"),
    pilot: f.get("review") === "pilot" ? n("pilotSize") : 0,
  };
}
let countRun = 0;
async function campaignCount() {
  const form = $("#campaign"),
    slot = $("#acCount");
  if (!form) return;
  $("#acCustom").hidden = form.elements.speed.value !== "custom";
  // The pilot has a fixed size, so it never looks for more jobs.
  const pilot = form.elements.review.value === "pilot";
  $("#pilotSize").hidden = form.elements.pilotSize.disabled = !pilot;
  form.elements.limit.disabled = form.elements.follow.disabled = pilot;
  if (pilot) form.elements.follow.checked = false;
  const turn = ++countRun;
  slot.textContent = L("Counting jobs…", "Contando vagas…");
  try {
    const r = await api("applyPreview", { options: campaignOptions(form) });
    if (turn !== countRun || !slot.isConnected) return;
    const parts = Object.entries(r.platforms)
      .sort((a, b) => b[1] - a[1])
      .map(([k, v]) => platformName(k) + " " + amount(v));
    slot.textContent =
      (r.total < r.found ? amount(r.total) + L(" of ", " de ") : "") +
      amount(r.found) +
      L(" jobs from your current search", " vagas da sua busca atual") +
      (parts.length ? " · " + parts.join(", ") : "");
    $("#acChanged").innerHTML = r.changed.length ? info(L("The form changed in: ", "O formulário mudou em: ") + r.changed.map(platformName).join(", ") + ". " + L("Applications there may stop and ask for you.", "Candidaturas nesse portal podem parar e pedir a sua ajuda.")) : "";
  } catch (err) {
    if (turn === countRun) slot.textContent = err.message;
  }
}
document.addEventListener("change", (e) => {
  if (e.target.closest?.("#campaign") && e.target.name !== "confirm")
    campaignCount();
});
async function campaignStart(form) {
  const f = new FormData(form);
  await api("applyStart", {
    options: campaignOptions(form),
    name: f.get("name"),
    confirm: f.has("confirm"),
  });
  CENTER.form = null;
  CENTER.camp = 0;
  $("#acBody").innerHTML = "";
  toast(L("Campaign started.", "Campanha iniciada."));
  await centerPoll();
}

// -------------------------------------------------------------- task panels
async function taskList(group, before = 0, text = "") {
  const id = CENTER.data.campaign.id;
  const r = await api("applyTasks", {
    id,
    group: group === "all" ? "" : group,
    before,
    text,
  });
  const rows = r.items
    .map(
      (x) =>
        `<div class="record"><div><b>${esc(x.title)}</b>${esc(x.company)} · ${esc(platformName(x.platform))}<small>${esc(x.reason ? two(x.text) : "")}</small></div>${badge(stateName(x.state, x.reason), stateTone(x.state))}${btn("ac-task", L("Details", "Detalhes"), "chevron-right", "", x.id)}</div>`,
    )
    .join("");
  const more = r.more
    ? btn("ac-more", L("Show more", "Mostrar mais"), "chevron-down", "", group + ":" + r.items.at(-1).id)
    : "";
  if (before) {
    dialog.querySelector('[data-action="ac-more"]')?.remove();
    $("#acRows").insertAdjacentHTML("beforeend", rows);
    $("#acRows").insertAdjacentHTML("afterend", more);
    return;
  }
  const names = {
    all: L("Campaign history", "Histórico da campanha"),
    waiting: L("Waiting to run", "Aguardando execução"),
  };
  modal(
    names[group] || stateName(group),
    `<div class="stack"><form id="acSearch" data-group="${esc(group)}">${input(L("Company or role", "Empresa ou cargo"), "text", text)}</form><div id="acRows" class="stack">${rows || empty(L("Nothing here", "Nada por aqui"))}</div>${more}</div>`,
  );
}
function answerRow(a) {
  const value =
    a.answer === null || a.answer === undefined
      ? "–"
      : Array.isArray(a.answer)
        ? a.answer.join(", ")
        : String(a.answer);
  return `<li class="${a.nature}"><b>${esc(a.question)}</b><p>${a.private ? `<details><summary>${L("Protected answer", "Resposta protegida")}</summary>${esc(value)}</details>` : esc(value)}</p><small>${esc(two(a.source))}${a.nature === "assumption" ? " · " + L("not from your history", "não vem do seu histórico") : ""}</small></li>`;
}
async function taskPanel(id) {
  const back = !!$("#acPending") || !!dialog.querySelector("[data-action=ac-pending]");
  const r = await api("applyTask", { id: Number(id) });
  const line = (label, value) =>
    value ? `<div><dt>${label}</dt><dd>${esc(value)}</dd></div>` : "";
  const acts = [];
  if (r.reason === "pilot-approval")
    acts.push(btn("ac-approve", L("Authorize this submission", "Autorizar este envio"), "send", "primary", r.id));
  if (["auth", "blocked", "review", "retry", "failed"].includes(r.state) && r.channel !== "email" && !r.submitted)
    acts.push(btn("ac-open", L("Open the page and continue", "Abrir a página e continuar"), "external-link", r.state === "auth" ? "primary" : "", r.id));
  if (["auth", "blocked", "review", "retry", "failed"].includes(r.state) && r.reason !== "pilot-approval")
    acts.push(btn("ac-retry", L("Put back in the queue", "Voltar para a fila"), "rotate-ccw", "", r.campaign + ":" + r.id));
  if (r.state === "uncertain")
    acts.push(
      btn("ac-applied", L("The portal shows it was received", "O portal mostra que foi recebida"), "check", "primary", r.id),
      btn("ac-missing", L("Nothing was received, try again", "Nada foi recebido, tentar de novo"), "rotate-ccw", "", r.id),
    );
  if (["auth", "blocked", "review", "failed"].includes(r.state) && !r.submitted)
    acts.push(btn("ac-applied", L("I already sent it", "Já enviei"), "check", "", r.id));
  if (r.blocking)
    acts.unshift(btn("ac-accept", L("My answers are right, continue", "Minhas respostas estão certas, continuar"), "check", "primary", r.id));
  modal(
    r.title,
    `<div class="stack receipt"><div class="heading"><b>${esc(r.company)}</b>${badge(stateName(r.state, r.reason), stateTone(r.state))}</div>
 ${r.reason ? info(two(r.note) + (r.portalMessage ? " “" + r.portalMessage + "”" : "")) : ""}
 ${r.clash.length ? `<ul class="acAnswers">${r.clash.map((x) => `<li class="assumption"><b>${esc(x.question)}</b><p>${L("Form: ", "Formulário: ")}${esc(x.answer)}</p><p>${L("Attached resume: ", "Currículo anexado: ")}${esc(x.resume)}</p></li>`).join("")}</ul><small>${!r.blocking ? L("The form and the resume differ here. JobHack followed your profile.", "O formulário e o currículo diferem aqui. O JobHack seguiu o seu perfil.") : L("If the answer or the resume is wrong, correct it in Profile or Resume and put the job back in the queue.", "Se a resposta ou o currículo estiver errado, corrija em Perfil ou Currículo e devolva a vaga à fila.")}</small>` : ""}
 <div class="actions">${acts.join("")}${back ? btn("ac-pending", L("Pending", "Pendências"), "arrow-left") : ""}${r.url ? link(r.url, L("Open posting", "Abrir vaga")) : ""}</div>
 <dl class="facts">${line("ID", "#" + r.id)}${line(L("Platform", "Plataforma"), platformName(r.platform))}${line(L("Date", "Data"), stamp(r.date))}${line(L("Channel", "Canal"), { portal: L("Browser", "Navegador"), email: "E-mail", api: L("Official API", "API oficial") }[r.channel])}${line(L("Resume", "Currículo"), r.resume ? "#" + r.resume + " · " + r.document : "")}${line("SHA-256", r.digest)}${line(L("Confirmation", "Confirmação"), two(r.confirmationText))}${line(L("Message", "Mensagem"), r.message)}${line(L("Reference", "Referência"), r.reference)}${line(L("Attempts", "Tentativas"), String(r.attempts || ""))}</dl>
 ${r.resume ? `<div class="actions">${btn("originalFile", "PDF #" + r.resume, "download", "", r.resume)}</div>` : ""}
 <h3>${L("Answers", "Respostas")} · ${r.answers.length}${r.inferences ? " · " + r.inferences + L(" inferred", " inferidas") : ""}</h3><ul class="acAnswers">${r.answers.map(answerRow).join("")}</ul>
 <details><summary>${L("Steps", "Etapas")}</summary><ul class="acFeed">${r.events.map((e) => `<li><time>${esc(e.at.replace("T", " "))}</time>${badge(stateName(e.state, e.note), stateTone(e.state))}<small>${esc(e.note ? two(e.text) : "")}</small></li>`).join("")}</ul></details></div>`,
  );
}
// Everything that waits for the candidate, most urgent first.
const waitingFor = (n) => amount(n) + " " + (n === 1 ? L("application waiting", "candidatura aguardando") : L("applications waiting", "candidaturas aguardando"));
function questionForm(r) {
  const field =
    r.field === "multi"
      ? r.options.map((o) => check("answer", o, false, o)).join("")
      : r.options.length
        ? `<select name="answer" aria-label="${esc(r.question)}"><option value=""></option>${r.options
            .filter((o) => o.trim())
            .map((o) => `<option ${o === r.draft ? "selected" : ""}>${esc(o)}</option>`)
            .join("")}</select>`
        : r.field === "check"
          ? check("answer", L("Agree", "Concordo"), false)
          : `<textarea name="answer" rows="${r.field === "area" ? 5 : 1}" aria-label="${esc(r.question)}">${esc(r.draft)}</textarea>`;
  return `<form class="record stack acReview" id="acReview" data-id="${r.id}" data-kind="${r.field}"><div><b>${esc(r.question)}</b><small>${esc(two(r.note))} · ${esc(r.company || "")} · ${waitingFor(r.tasks)}</small></div>${field}
 <label>${L("Use this answer for", "Usar esta resposta em")}<select name="scope"><option value="">${L("Every application", "Todas as candidaturas")}</option><option value="company">${L("This company", "Esta empresa")}</option><option value="platform">${L("This platform", "Esta plataforma")}</option><option value="family">${L("This professional area", "Esta área profissional")}</option></select></label><div class="actions"><button class="primary">${L("Save answer", "Salvar resposta")}</button></div></form>`;
}
function accountForm(site = "") {
  return `<form id="acAccount" class="stack" autocomplete="off"><div class="grid">${site ? `<input type="hidden" name="site" value="${esc(site)}">` : input(L("Portal address", "Endereço do portal"), "site", "", "gupy.io", "text", "required")}${input(L("Email or CPF of the account", "E-mail ou CPF da conta"), "user", "", "", "text", 'required maxlength="200" autocomplete="off"')}${input(L("Password", "Senha"), "password", "", "", "password", 'required maxlength="300" autocomplete="new-password"')}</div><div class="actions"><button class="primary">${icon("lock-keyhole")}${site ? L("Save the account of ", "Salvar a conta de ") + esc(site) : L("Save account", "Salvar conta")}</button></div></form>`;
}
function accountsPanel(site = "") {
  const rows = CENTER.data.accounts;
  modal(
    L("Portal accounts", "Contas dos portais"),
    `<div class="stack" id="acAccounts"><p>${L("For portals that sign you out, like Gupy. The password is encrypted with your Windows account, stays on this computer and is typed only on pages of that site. A code or a CAPTCHA still waits for you.", "Para portais que encerram a sessão, como a Gupy. A senha é criptografada com a sua conta do Windows, fica neste computador e é digitada só em páginas daquele site. Código ou CAPTCHA ainda aguardam você.")}</p>
 ${rows.map((a) => `<div class="record"><div><b>${esc(a.site)}</b>${esc(a.user)}${a.refused ? `<small>${L("Refused by the portal. Save it again with the right password.", "Recusada pelo portal. Salve de novo com a senha certa.")}</small>` : ""}</div>${btn("ac-unaccount", L("Delete", "Excluir"), "trash-2", "danger", a.site)}</div>`).join("")}
 ${accountForm(rows.some((a) => a.site === site && !a.refused) ? "" : site)}<div class="actions">${btn("ac-signin", L("Sign in by hand instead", "Prefiro entrar manualmente"), "external-link")}</div></div>`,
  );
}
const pendingRow = {
  signin: (r) =>
    `<div class="record stack"><div><b>${L("Sign in: ", "Entrar: ")}${esc(r.platform === "generic" ? r.domain : platformName(r.platform))}</b><small>${esc(two(r.text))} ${waitingFor(r.tasks)}</small></div>${accountForm(r.site)}<div class="actions">${btn("ac-open", L("Or open the page and sign in there", "Ou abrir a página e entrar por lá"), "external-link", "", r.task)}</div></div>`,
  check: (r) =>
    `<div class="record"><div><b>${L("Check: ", "Verificação: ")}${esc(r.platform === "generic" ? r.domain : platformName(r.platform))}</b><small>${esc(two(r.text))} ${waitingFor(r.tasks)}</small></div>${btn("ac-open", L("Open the page", "Abrir a página"), "external-link", "primary", r.task)}</div>`,
  approve: (r) =>
    `<div class="record"><div><b>${esc(r.title)}</b>${esc(r.company)}<small>${esc(two(r.text))}</small></div>${btn("ac-task", L("Review and authorize", "Revisar e autorizar"), "send", "primary", r.task)}</div>`,
  uncertain: (r) =>
    `<div class="record"><div><b>${esc(r.title)}</b>${esc(r.company)}<small>${esc(two(r.text))}</small></div>${btn("ac-task", L("Check", "Conferir"), "circle-help", "", r.task)}</div>`,
  look: (r) =>
    `<div class="record"><div><b>${esc(r.title)}</b>${esc(r.company)} · ${esc(platformName(r.platform))}<small>${esc(two(r.text))}</small></div>${btn("ac-task", L("Resolve", "Resolver"), "chevron-right", "", r.task)}</div>`,
  question: questionForm,
  mail: (r) => mailAsk(r),
};
async function pendingPanel() {
  const r = await api("applyPending", { id: CENTER.camp });
  modal(
    L("Pending", "Pendências") + (r.total ? " · " + amount(r.total) : ""),
    `<div class="stack" id="acPending"><p>${L("Most urgent first. An answer or a sign-in releases every application that was waiting for it.", "Da mais urgente para a menos urgente. Uma resposta ou um acesso libera todas as candidaturas que aguardavam.")}</p>${r.items.filter((x) => x.kind === "approve").length > 1 ? `<div class="actions">${btn("ac-approveall", L("Authorize all that are ready", "Autorizar todas as prontas") + " · " + amount(CENTER.data.campaign.ready), "send", "primary", CENTER.data.campaign.id)}</div>` : ""}${r.items.map((x) => pendingRow[x.kind](x)).join("") || empty(L("Nothing waits for you", "Nada aguarda por você"))}${r.total > r.items.length ? info(L("Resolve these to see the others.", "Resolva estas para ver as demais.")) : ""}</div>`,
  );
}
async function bankPanel(before = 0, text = "") {
  const r = await api("applyBank", { before, text });
  const rows = r.items
    .map((x) => {
      const value = Array.isArray(x.answer) ? x.answer.join(", ") : x.answer === true ? L("Yes", "Sim") : x.answer === false ? L("No", "Não") : x.answer;
      const scope = Object.values(x.scope).join(", ");
      return `<details class="panel"><summary><b>${esc(x.question)}</b> ${badge(x.approved ? L("Approved", "Aprovada") : L("Record only", "Só registro"), x.approved ? "good" : "")}</summary><div class="stack"><form id="acBank" data-id="${x.id}" class="stack"><textarea name="answer" rows="3" aria-label="${esc(x.question)}">${esc(value)}</textarea><small>${L("Category", "Categoria")} ${x.category} · ${x.uses} ${L("uses", "usos")}${scope ? " · " + esc(scope) : ""}${x.expires ? " · " + L("valid until ", "válida até ") + esc(x.expires) : ""}${x.corrections.length ? " · " + x.corrections.length + L(" corrections", " correções") : ""}</small><div class="actions"><button>${L("Save and approve", "Salvar e aprovar")}</button>${btn("ac-forget", L("Delete", "Excluir"), "trash-2", "danger", x.id)}</div></form></div></details>`;
    })
    .join("");
  modal(
    L("Answer bank", "Banco de respostas"),
    `<div class="stack"><form id="acBankSearch">${input(L("Search questions", "Buscar perguntas"), "text", text)}</form>${rows || empty(L("No answers yet", "Nenhuma resposta ainda"))}${r.more ? btn("ac-bankmore", L("Show more", "Mostrar mais"), "chevron-down", "", r.items.at(-1).id) : ""}</div>`,
  );
}
async function reportPanel(id) {
  const r = await api("applyReport", { id: Number(id) });
  const row = (label, value) =>
    `<tr><th scope="row">${label}</th><td>${typeof value === "number" ? amount(value) : esc(value)}</td></tr>`;
  modal(
    r.title,
    `<div class="stack"><p>${L("Campaign", "Campanha")} ${esc(r.campaign)} · ${esc(two(centerStates[r.status]))}</p><table class="acReport"><tbody>${row(L("Total analyzed", "Total analisado"), r.total)}${row(L("Applications confirmed", "Candidaturas confirmadas"), r.confirmed)}${row(L("Emails accepted by SMTP", "E-mails aceitos pelo SMTP"), r.smtp)}${row(L("Waiting to run", "Aguardando execução"), r.waiting)}${row(L("Waiting for you", "Aguardando intervenção"), r.help)}${row(L("Duplicates", "Duplicadas"), r.duplicates)}${row(L("Closed", "Encerradas"), r.closed)}${row(L("Not eligible", "Inelegíveis"), r.ineligible)}${row(L("Failed", "Falhas definitivas"), r.failed)}${row(L("Uncertain results", "Resultados incertos"), r.uncertain)}</tbody></table>
 ${check("acPrivate", L("Include protected answers in the JSON file", "Incluir respostas protegidas no arquivo JSON"), false)}<div class="actions">${btn("ac-file", "CSV", "download", "primary", id + ":csv")}${btn("ac-file", "JSON", "download", "", id + ":json")}</div><small>${L("“Accepted by SMTP” means your mail server took the message. It does not confirm delivery.", "“Aceitos pelo SMTP” significa que o seu servidor recebeu a mensagem. Isso não confirma a entrega.")}</small></div>`,
  );
}
async function centerAction(action, id) {
  const control = async (name) => {
    await api("applyControl", { id: Number(id), action: name });
    return centerPoll();
  };
  switch (action) {
    case "pause":
    case "resume":
      return control(action);
    case "cancel":
      if (confirm(L("Cancel this campaign? Applications already sent are kept in the history.", "Cancelar esta campanha? As candidaturas já enviadas continuam no histórico.")))
        return control("cancel");
      return;
    case "new":
      CENTER.form = true;
      return centerDraw();
    case "back":
      CENTER.form = null;
      $("#acBody").innerHTML = "";
      return centerDraw();
    case "list":
      return taskList(id);
    case "more": {
      const [group, before] = id.split(":");
      return taskList(group, Number(before), $("#acSearch")?.elements.text.value || "");
    }
    case "task":
      return taskPanel(id);
    case "pending":
      return pendingPanel();
    case "bank":
      return bankPanel();
    case "bankmore":
      return bankPanel(Number(id), $("#acBankSearch")?.elements.text.value || "");
    case "forget":
      await api("applyBankEdit", { id: Number(id), delete: true });
      return bankPanel();
    case "requeue":
      await api("applyRequeue", { id: Number(id) });
      return centerPoll();
    case "retry": {
      const [camp, task] = id.split(":").map(Number);
      await api("applyRequeue", { id: camp, task });
      dialog.close();
      return centerPoll();
    }
    case "approve":
      await api("applyApprove", { task: Number(id) });
      dialog.close();
      toast(L("Authorized. It will be sent now.", "Autorizada. Será enviada agora."));
      return centerPoll();
    case "approveall": {
      if (!confirm(L("Send every application that is ready, with the answers and files prepared?", "Enviar todas as candidaturas prontas, com as respostas e os arquivos preparados?"))) return;
      const r = await api("applyApproveAll", { id: Number(id) });
      dialog.close();
      toast(amount(r.released) + L(" applications released.", " candidaturas liberadas."));
      return centerPoll();
    }
    case "accounts":
      return accountsPanel(id);
    case "unaccount":
      CENTER.data.accounts = (await api("applyLogin", { remove: id })).accounts;
      return accountsPanel();
    case "tidy":
      return modal(
        L("Free up space", "Liberar espaço"),
        `<form id="acTidy" class="stack"><p>${L("Applications already sent keep their history, answers and the name of the file. Your own resumes are never touched.", "As candidaturas enviadas mantêm histórico, respostas e o nome do arquivo. Os seus próprios currículos nunca são tocados.")}</p><label class="check"><input type="radio" name="mode" value="light" checked>${L("Delete the ones not sent and keep only the text of the ones sent", "Apagar os não enviados e guardar só o texto dos enviados")}</label><label class="check"><input type="radio" name="mode" value="all">${L("Delete all of them", "Apagar todos")}</label><button class="primary">${icon("trash-2")}${L("Free up space", "Liberar espaço")}</button></form>`,
      );
    case "accept":
      await api("applyAccept", { task: Number(id) });
      dialog.close();
      return centerPoll();
    case "unfollow":
      await api("applyFollow", { id: Number(id) });
      toast(L("The campaign will end with the jobs it already has.", "A campanha termina com as vagas que já tem."));
      return centerPoll();
    case "open":
      await api("applyOpen", { task: Number(id) });
      dialog.close();
      toast(L("Opening the page in the JobHack window. You can finish and send it there: it is recognized.", "Abrindo a página na janela do JobHack. Você pode concluir e enviar por lá: o envio é reconhecido."));
      return centerPoll();
    case "applied":
    case "missing":
      await api("applyReconcile", { task: Number(id), result: action });
      dialog.close();
      return centerPoll();
    case "release":
      await api("applyRelease", { domain: id });
      return centerPoll();
    case "close":
      await api("applyCloseBrowser");
      return centerPoll();
    case "export":
      return reportPanel(id);
    case "file": {
      const [camp, kind] = id.split(":");
      const r = await api("applyExport", {
        id: Number(camp),
        kind,
        private: !!dialog.querySelector("[name=acPrivate]")?.checked,
      });
      return download(new Blob([r.body], { type: kind === "csv" ? "text/csv" : "application/json" }), r.name);
    }
    case "startup":
      await api("applyStartup", { enable: id === "on" });
      return centerPoll();
    case "signin":
      return modal(
        L("Sign in to a portal", "Entrar num portal"),
        `<form id="acSignin" class="stack"><p>${L("JobHack opens the address in its own window, which has a separate profile: Chrome does not let another program use yours. The session stays saved on this computer.", "O JobHack abre o endereço na janela dele, que tem um perfil separado: o Chrome não deixa outro programa usar o seu. A sessão fica salva neste computador.")}</p>${input(L("Portal address", "Endereço do portal"), "url", "https://login.gupy.io/", "", "url", "required")}<button class="primary">${L("Open", "Abrir")}</button></form>`,
      );
  }
}
async function centerSubmit(form, data) {
  switch (form.id) {
    case "campaign":
      return campaignStart(form);
    case "acSearch":
      return taskList(form.dataset.group, 0, data.text);
    case "acBankSearch":
      return bankPanel(0, data.text);
    case "acBank":
      await api("applyBankEdit", { id: Number(form.dataset.id), answer: data.answer });
      return toast(L("Answer saved.", "Resposta salva."));
    case "acAccount": {
      const r = await api("applyLogin", { site: data.site, user: data.user, password: data.password });
      CENTER.data.accounts = r.accounts;
      toast(L("Account saved. ", "Conta salva. ") + (r.released ? amount(r.released) + L(" applications go back to the queue.", " candidaturas voltam para a fila.") : ""));
      if ($("#acPending")) await pendingPanel();
      else accountsPanel();
      return centerPoll();
    }
    case "acTidy": {
      const r = await api("applyTidy", { mode: data.mode });
      dialog.close();
      toast(fileSize(r.bytes) + L(" freed.", " liberados."));
      return centerPoll();
    }
    case "acSignin":
      await api("applyOpen", { url: data.url });
      dialog.close();
      return centerPoll();
    case "acReview": {
      const kind = form.dataset.kind;
      const answer =
        kind === "multi"
          ? new FormData(form).getAll("answer")
          : kind === "check"
            ? form.elements.answer.checked
            : data.answer;
      const r = await api("applyAnswer", { id: Number(form.dataset.id), answer, scope: data.scope });
      toast(
        r.released
          ? amount(r.released) + L(" applications released.", " candidaturas liberadas.")
          : L("Answer saved.", "Resposta salva."),
      );
      await pendingPanel();
      return centerPoll();
    }
  }
}
