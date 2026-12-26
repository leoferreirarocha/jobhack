const tint = {
  pink: "#ff52ad",
  cyan: "#64e4f6",
  lime: "#c6ed6b",
  gold: "#ffc962",
  violet: "#b099ff",
};
const faceNames = ["pilot", "cat", "bot", "fox", "owl", "ghost"];
const faceStyles = [
  [
    ".....aaaaaa.....",
    "...aahhhhhaaa...",
    "..ahhaaaaaaada..",
    "..ahaaaaaaaada..",
    ".ahaaaaaaaaddda.",
    ".aaaoooooooodda.",
    ".aaoooooooooood.",
    ".adoohhoooohhod.",
    ".ddoohhoooohhod.",
    ".ddoooooooooood.",
    "..ddoooooooood..",
    "...aaaadddddd...",
    "..hhaaaaaaaddd..",
    ".haaoaaaaaooddd.",
    "aaaooooooooooddd",
  ],
  [
    "..a..........a..",
    "..aa........aa..",
    "..aha......aha..",
    "..ahhaaaaahhda..",
    "..haaaaaaaaadd..",
    ".ahaaaaaaaaadda.",
    ".aaaaaaaaaaaadd.",
    ".aaooaaaaaaooad.",
    ".aaooaaaaaaooad.",
    ".aahhaaooaahhad.",
    ".haaaaoaaoaaadh.",
    "..aaaaaaaadddd..",
    "....dddddddd....",
    "..ddahhaaaaddd..",
    ".daaaaaaaaaaadd.",
  ],
  [
    ".......hh.......",
    ".......aa.......",
    ".......oo.......",
    "...aaaaaaaaaa...",
    "..ahhhhhhhhhda..",
    ".aaoooooooooodd.",
    "daooohhooohhoodd",
    "daooohhooohhoodd",
    "daoooooooooooodd",
    ".aaoooooooooodd.",
    "..aaaaaaaaaadd..",
    "...dddddddddd...",
    "......aaaa......",
    "...hhhaaaaadd...",
    "..aahaooooaadd..",
  ],
  [
    ".aa..........aa.",
    ".aha........aha.",
    ".ahaa......aaha.",
    ".ahhaaahhaaahha.",
    "..aaaaahhaaaaa..",
    "..aooaahhaaooa..",
    ".aaooaaaaaaooaa.",
    ".ahhhaaaaaahhha.",
    "..hhhhaaaahhhh..",
    "...hhhhoohhhh...",
    "....hhhoohhh....",
    "......hhhh......",
    "....daahhaad....",
    "...daahhhhaad...",
    "..ddaahhhhaadd..",
  ],
  [
    ".aa..........aa.",
    ".aaaaaaaaaaaaaa.",
    "..haaaaaaaaadd..",
    ".ahhhhaaaahhhhd.",
    "ahhooohddhooohhd",
    "ahhohohddhohohhd",
    "ahhooohddhooohhd",
    ".ahhhhaaaahhhhd.",
    "..aaaaddddaaaa..",
    "..aaaaaooaaaad..",
    "..ahaaaaaaaadd..",
    "..daahhaahhaad..",
    "..dahhaahhaadd..",
    "...dahhaahhad...",
    "....dddddddd....",
  ],
  [
    ".....aaaaaa.....",
    "....ahhhhhaa....",
    "...ahaaaaaada...",
    "..ahaaaaaaaada..",
    "..aaooaaaaooad..",
    "..aaooaaaaooad..",
    "..aaooaaaaooad..",
    "..aaaaaaaaaaad..",
    "..aaaaaooaaaad..",
    ".aaaaaaaaaaaadd.",
    ".aahaaaaaaaaddd.",
    ".aaaaaaaaaaaadd.",
    ".aaaadddaaadddd.",
    ".aad..dda..ddd..",
    ".ad....d....d...",
  ],
];
function avatar(opts = state.settings) {
  const c = tint[opts.tint] || tint.pink,
    face = faceStyles[faceNames.indexOf(opts.avatar)] || faceStyles[0];
  let p = "";
  face.forEach((row, y) =>
    [...row].forEach((ch, x) => {
      if (ch !== ".")
        p += `<rect x="${x + 2}" y="${y + 3}" width="1" height="1" fill="${{ a: c, h: "#fff6f2", d: "#7561aa", o: "#171226" }[ch]}"/>`;
    }),
  );
  return `<svg aria-hidden="true" viewBox="0 0 20 20" shape-rendering="crispEdges" class="face">${p}${relic(opts.gear)}</svg>`;
}
const glyphs = {
  search:
    "M4 1h7v1H4zM2 3h2v8H2zM4 11h7v2H4zM11 3h2v8h-2zM4 2h7v1H4zM11 11h2v2h2v2h2v2h-3v-2h-2v-2h-1z",
  "map-pin":
    "M6 1h6v1h2v2h1v7h-2v2h-2v2h-1v2H8v-2H7v-2H5v-2H3V4h1V2h2zM7 5v4h4V5z",
  bookmark: "M3 1h12v16h-2v-2h-2v-1H7v1H5v2H3zM5 3v10h2v-1h4v1h2V3z",
  "circle-check": "M3 1h12v16h-2v-2h-2v-1H7v1H5v2H3z",
  "sliders-horizontal":
    "M1 3h5V1h2v6H6V5H1zm8 0h8v2H9zM1 9h9V7h2v6h-2v-2H1zm12 0h4v2h-4zM1 15h4v-2h2v5H5v-1H1zm7 0h9v2H8z",
  trophy:
    "M4 1h10v2h4v6h-2v2h-3V9h2V5h-1v3h-1v3h-2v1h-1v3h4v2H4v-2h4v-3H7v-1H5V8H4V5H3v4h2v2H2V9H0V3h4z",
  bolt: "M9 0h6l-5 7h5L5 18l2-8H3z",
  sound:
    "M1 6h4V4h2V2h2v14H7v-2H5v-2H1zm10-1h2v8h-2zm3-3h2v3h1v8h-1v3h-2v-4h1V6h-1z",
  mute: "M1 6h4V4h2V2h2v14H7v-2H5v-2H1zm10-1h2v2h2V5h2v3h-2v2h2v3h-2v-2h-2v2h-2v-3h2V8h-2z",
  star: "M7 1h4v4h2v2h4v3h-3v2h-2v4H9v-2H7v2H4v-4H3v-2H1V7h4V5h2z",
};
function glyph(name) {
  return `<svg viewBox="0 0 18 18" aria-hidden="true" class="glyph"><path fill="currentColor" fill-rule="evenodd" d="${glyphs[name]}"/></svg>`;
}
function navBar() {
  const more = ["reports", "sources", "privacy"];
  const tab = ([k, i, n, short]) =>
    btn("nav", short || n, k === "auto" ? "send" : "", k === view ? "active" : "", k);
  const menu = navigation();
  $("#nav").innerHTML =
    menu
      .filter((x) => !more.includes(x[0]))
      .map(tab)
      .join("") +
    `<div class="extra">${btn("extra", L("More", "Mais"), "chevron-down", more.includes(view) ? "active" : "")}<div id="extraNav" hidden>${menu
      .filter((x) => more.includes(x[0]))
      .map(tab)
      .join("")}</div></div>`;
  document.body.dataset.view = view;
  const active = $('#nav [data-id="' + view + '"]');
  if (active) active.setAttribute("aria-current", "page");
  $(".mobile").setAttribute("aria-expanded", "false");
  document.body.classList.remove("open");
  refreshHud();
}
function refreshHud() {
  const o = state.settings,
    p = state.progress;
  updateWorld();
  refreshBell();
  document.documentElement.dataset.theme = o.theme;
  document.body.classList.toggle(
    "quiet",
    !o.motion || o.performance !== "full",
  );
  document.body.dataset.performance = o.performance;
  document.body.classList.toggle("focusMode", !o.game);
  $("#player").innerHTML = o.game
    ? `${avatar()}<b>LV ${p.level}</b>`
    : L("Profile", "Perfil");
  $("#player").title = L("Player profile", "Perfil de jogador");
  $("#player").setAttribute("aria-label", $("#player").title);
  $("#gear").title = L("Settings", "Preferências");
  $("#gear").setAttribute("aria-label", $("#gear").title);
  $("#audio").innerHTML = glyph(o.sound ? "sound" : "mute");
  $("#audio").setAttribute("aria-pressed", o.sound);
  $("#audio").title = o.sound
    ? L("Mute", "Silenciar")
    : L("Enable sound", "Ativar som");
  $("#audio").setAttribute("aria-label", $("#audio").title);
  $("#localData").textContent = L(
    "Local storage · JobHack ",
    "Dados locais · JobHack ",
  ) + state.app.version;
  if ($(".pathDock") && result) $(".pathDock").outerHTML = careerDock();
  if ($(".routeStrip") && state.settings.game)
    $(".routeStrip").outerHTML = journeyUI();
  for (const link of document.querySelectorAll(".campaignLink"))
    link.outerHTML = campaignLink();
  if ($("#missions")) $("#missions").innerHTML = missionBody();
  if ($(".missions .playerCard"))
    $(".missions .playerCard").innerHTML = experienceBar();
  if ($(".missions .dojoBar"))
    $(".missions .dojoBar").outerHTML = trainingBar();
}
let context, prevXP, rewardTimer;
function chime(big = false) {
  if (!state.settings.sound || !window.AudioContext) return;
  try {
    context ??= new AudioContext();
    context.resume();
    (big ? [440, 659, 880, 1318] : [659, 880]).forEach((freq, i) => {
      const osc = context.createOscillator(),
        g = context.createGain(),
        s = context.currentTime + i * 0.075;
      osc.frequency.value = freq;
      osc.type = "triangle";
      g.gain.setValueAtTime(0.0001, s);
      g.gain.exponentialRampToValueAtTime(0.052, s + 0.012);
      g.gain.exponentialRampToValueAtTime(0.0001, s + 0.2);
      osc.connect(g);
      g.connect(context.destination);
      osc.start(s);
      osc.stop(s + 0.22);
    });
  } catch {}
}
function progressFeedback() {
  const p = state.progress,
    o = state.settings;
  if (prevXP !== undefined && p.xp > prevXP && o.game) {
    const big = Math.floor(prevXP / 100) < Math.floor(p.xp / 100);
    const r = $("#reward") || document.createElement("div");
    r.id = "reward";
    r.setAttribute("role", "status");
    r.textContent = `+${p.xp - prevXP} XP   ${big ? L("Level up!", "Subiu de nível!") + "  " + p.level : L("Quest complete", "Missão concluída")}`;
    const host = dialog.open ? dialog : document.body;
    host.append(r);
    r.className = "show";
    chime(big);
    if (
      o.shake &&
      o.motion &&
      !matchMedia("(prefers-reduced-motion: reduce)").matches
    )
      (dialog.open ? dialog : $("#player")).animate(
        [
          { translate: "0" },
          { translate: "-2px 0" },
          { translate: "2px 1px" },
          { translate: "0" },
        ],
        { duration: 190 },
      );
    clearTimeout(rewardTimer);
    rewardTimer = setTimeout(() => {
      r.className = "";
      document.body.append(r);
    }, 2700);
  }
  prevXP = p.xp;
}
const quests = () => ({
  archive: [L("Save a job version", "Salve uma versão por vaga"), "cv"],
  practice: [
    L("Win the interview challenge", "Vença o desafio de entrevista"),
    "practice",
  ],
  resume: [L("Save your resume", "Salve o currículo"), "cv"],
  search: [L("Save a search", "Salve uma busca"), "explore"],
  save: [L("Bookmark a job", "Salve uma vaga"), "explore"],
  draft: [L("Tailor a resume", "Adapte o currículo"), "cv"],
  audit: [L("Check the PDF", "Confira o PDF"), "cv"],
  follow: [L("Set a follow-up", "Agende um retorno"), "track"],
  apply: [L("Track an application", "Registre uma candidatura"), "track"],
  message: [
    L("Send a reviewed introduction", "Envie uma apresentação revisada"),
    "outreach",
  ],
  interview: [L("Record an interview", "Registre uma entrevista"), "track"],
  offer: [L("Record an offer", "Registre uma proposta"), "track"],
});
function questRow(k) {
  const p = state.progress,
    done = p.today.includes(k);
  return `<button class="quest ${done ? "done" : ""}" data-action="quest" data-id="${k}"><span>${done ? "✓" : ""}</span>${esc(quests()[k][0])}<b>+${p.points[k]} XP</b></button>`;
}
function experienceBar() {
  const p = state.progress;
  return `<div class="xpUser">${avatar()}<div><div class="heading"><strong>${esc(state.settings.nickname || L("Player One", "Jogador 1"))}</strong><b class="lv">LV ${p.level}</b></div>
 <div class="xpBar"><div style="width:${p.xp % 100}%"></div></div><small>${p.xp % 100} / 100 XP</small></div></div>`;
}
function missionBody() {
  const keys = state.resume
    ? ["search", "save", "draft", "audit", "practice"]
    : ["resume", "search", "save", "practice"];
  return `<div class="heading"><h3>${glyph("trophy")}${L("Daily quests", "Missões diárias")}</h3><small>${keys.filter((k) => state.progress.today.includes(k)).length}/${keys.length}</small></div>${keys.map(questRow).join("")}
 ${btn("player", L("All quests & rewards", "Missões e prêmios"), "arrow-right", "text")}`;
}
function missions() {
  if (!state.settings.game) return "";
  return `<section class="panel missions"><button class="playerCard" data-action="player">${experienceBar()}</button><div class="miniPlay">${btn("practice", L("Duel", "Duelo"), "trophy")}${btn("inventory", L("Inventory", "Inventário"), "star")}</div>${trainingBar()}${campaignLink()}<div class="rule"></div><div id="missions">${missionBody()}</div></section>`;
}
function playerPanel() {
  const o = state.settings,
    p = state.progress;
  modal(
    L("Player profile", "Perfil de jogador"),
    `<div class="stack">${experienceBar()}
 ${pathSummary()}${seasonLink()}${campaignLink()}${medals()}<div class="actions">${btn("map-open", L("Career map", "Mapa profissional"), "compass")}${btn("lab-kit", L("Equipment", "Equipamentos"), "star")}${btn("vault-open", L("Backup & restore", "Backup e restauração"), "download")}</div>${collectionSummary()}${factsButton()}${trainingBar()}<div class="actions playTools">${btn("inventory", L("Inventory", "Inventário"), "star")}${btn("city", L("Career city", "Cidade das carreiras"), "compass")}${btn("practice", L("Interview duel", "Duelo de entrevista"), "trophy", "primary")}</div><form id="character" class="stack">${input(L("Nickname · stays on this PC", "Apelido · fica apenas neste PC"), "nickname", o.nickname, L("Player One", "Jogador 1"), "text", 'maxlength="22"')}
 <div class="faces">${faceNames.map((x, i) => `<label><input name="avatar" type="radio" aria-label="${x}" value="${x}" ${o.avatar === x ? "checked" : ""}>${avatar({ ...o, avatar: x })}</label>`).join("")}</div>
 <div class="swatches">${Object.entries(tint)
   .map(
     ([k, c], i) =>
       `<label style="--c:${c}"><input type="radio" name="tint" aria-label="${k}" value="${k}" ${o.tint === k ? "checked" : ""} ${i >= 3 && p.level < i - 1 ? "disabled" : ""}><span>${i >= 3 && p.level < i - 1 ? "LV " + (i - 1) : ""}</span></label>`,
   )
   .join("")}</div>
 <button class="primary">${L("Save character", "Salvar personagem")}</button></form>
 <h3>${L("Skills in practice", "Habilidades em prática")}</h3><small>${L("Completed quests by category. This is private progress, not a certification.", "Missões concluídas por categoria. Progresso privado, sem certificação.")}</small>
 <div>${[
   [L("Research", "Pesquisa"), ["save", "search"]],
   [L("Writing", "Escrita"), ["audit", "draft", "archive"]],
   [L("Communication", "Comunicação"), ["message", "practice", "interview"]],
 ]
   .map(([label, keys]) => {
     const n = keys.reduce((v, k) => v + (p.paths[k] || 0), 0);
     return `<div class="barlabel">${label}<span>${n} / ${Math.max(10, n)}</span></div><div class="bar"><div style="width:${Math.min(100, n * 10)}%"></div></div>`;
   })
   .join("")}</div>
 <h3>${L("All quests", "Todas as missões")}</h3>
 <small>${L("Each quest pays once per day. Every 100 XP unlocks a level. Gold and violet unlock at levels 2 and 3. Your progress stays local and never appears on a resume.", "Cada missão vale pontos uma vez por dia. A cada 100 XP você sobe de nível. Dourado e violeta nos níveis 2 e 3. Seu progresso é local e não aparece no currículo.")}</small>
 <div>${Object.keys(quests()).map(questRow).join("")}</div>${btn("settings", L("Preferences", "Preferências"), "settings")}</div>`,
  );
  $("#character").onchange = () => {
    const c = $("#character").elements.tint.value;
    dialog.querySelectorAll(".faces label").forEach(
      (el, i) =>
        (el.querySelector("svg").outerHTML = avatar({
          tint: c,
          avatar: faceNames[i],
        })),
    );
  };
}
function settingsPanel() {
  const o = state.settings;
  modal(
    L("Preferences", "Preferências"),
    `<form class="stack" id="settings">
 ${performanceControls()}<label>${L("Appearance", "Aparência")}<select name="theme"><option value="dark">${L("Dark", "Escuro")}</option><option value="light" ${o.theme === "light" ? "selected" : ""}>${L("Light", "Claro")}</option></select></label>
 ${check("game", L("Show levels, avatar and quests", "Mostrar níveis, personagem e missões"), o.game)}
 ${check("sound", L("Interface and game sounds", "Sons da interface e do jogo"), o.sound)}
 ${check("motion", L("Interface animations", "Animações de interface"), o.motion)}
 ${check("shake", L("Impact and reward shake", "Tremor em impactos e recompensas"), o.shake)}
 <small>${L("Reduced motion on your device takes priority.", "A opção do sistema de reduzir movimentos tem prioridade.")}</small>
 <button class="primary">${L("Save preferences", "Salvar preferências")}</button>
 ${updateControls()}${launcherControl()}${btn("language", L("Mudar para português", "Switch to English"), "globe")}${btn("nav", t("Privacy"), "shield-check", "", "privacy")}${btn("exit", L("Quit JobHack", "Encerrar JobHack"), "log-out")}</form>`,
  );
}
async function saveSettings(values) {
  const r = await api("settings", values);
  Object.assign(state, r);
  refreshHud();
}
async function quest(k) {
  if (k === "practice") return practice();
  const dest = quests()[k][1];
  if (dest === "track") stage = "";
  if (dest !== view) navigate(dest);
  else dialog.close();
  if (view !== dest) return;
  if (k === "search") {
    if (!$("#search").elements.roles.value.trim()) {
      $("#search").elements.roles.focus();
      return toast(
        L(
          "Choose a title, then save the search.",
          "Informe um cargo e salve a busca.",
        ),
      );
    }
    return saveCurrent();
  }
  if (k === "save") {
    document.querySelector("#list .bookmark")?.focus();
    toast(
      L(
        "Use a bookmark on a job you want to revisit.",
        "Marque uma vaga que deseja rever.",
      ),
    );
  }
  if ((k === "draft" || k === "archive") && state.resume)
    return resumeOptions();
  if (k === "audit" && state.resume) return checkResume("cvText");
  if (dest === "track")
    toast(
      L(
        "Open a saved job and choose Track to update it.",
        "Abra uma vaga e clique em Acompanhar para atualizar a etapa.",
      ),
    );
}
dialog.addEventListener("close", () => {
  if (dialog.contains($("#reward"))) document.body.append($("#reward"));
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    document.body.classList.remove("open");
    if ($("#extraNav")) $("#extraNav").hidden = true;
    $(".mobile").setAttribute("aria-expanded", "false");
  }
});
document.addEventListener("click", (e) => {
  if (!e.target.closest(".extra") && $("#extraNav"))
    $("#extraNav").hidden = true;
});
