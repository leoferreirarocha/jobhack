// One scene, keyboard-operable stations and a persistent travel marker.
const journey = () => [
  ["save", L("Save a job", "Salvar vaga"), "explore"],
  ["draft", L("Tailor", "Adaptar"), "cv"],
  ["audit", L("Check PDF", "Conferir PDF"), "cv"],
  ["practice", L("Win a duel", "Vencer duelo"), "practice"],
];
function journeyUI() {
  const today = state.progress.today,
    count = journey().filter(([key]) => today.includes(key)).length;
  return `<div class="routeStrip"><div><span>${L("DAILY ROUTE", "ROTA DIÁRIA")}</span><b>${count} / 4 · ${count === 4 ? "✓" : ""} +35 XP</b></div>
 ${journey()
   .map(
     ([key, label], i) =>
       `<button data-action="map-step" data-id="${key}" class="${today.includes(key) ? "passed" : ""}"><span>${today.includes(key) ? "✓" : "0" + (i + 1)}</span>${label}</button>`,
   )
   .join("")}</div>`;
}
function mapScenery(places) {
  const route = places
    .concat(places[0])
    .map((d) => d.x * 10 + "," + d.y * 4)
    .join(" ");
  const terrain = Array.from({ length: 110 }, (_, i) => {
    const x = (i * 337) % 1000,
      y = (i * 197) % 396,
      h = 6 + ((i * 13) % 24);
    return `<path transform="translate(${x} ${y})" fill="${i % 2 ? "#312462" : "#1f2e5d"}" d="M-${h} 0L0 -${h} ${h} 0 0 5Z"/><path transform="translate(${x} ${y})" fill="#503577" d="M0 -${h} ${h} 0 0 5Z"/>`;
  }).join("");
  return `<svg class="regionLandmarks" viewBox="0 0 1000 400" preserveAspectRatio="none" aria-hidden="true">
 <defs>
 <linearGradient id="sea" x1="0" y1="0" x2=".9" y2="1"><stop stop-color="#17133a"/><stop offset=".5" stop-color="#312057"/><stop offset="1" stop-color="#07172c"/></linearGradient>
 <pattern id="mesh" width="80" height="40" patternUnits="userSpaceOnUse"><path d="M0 20L40 0L80 20L40 40Z" fill="none" stroke="#b9a2ff" stroke-opacity=".13"/></pattern>
 </defs><path fill="url(#sea)" d="M0 0H1000V400H0Z"/><path fill="url(#mesh)" d="M0 0H1000V400H0Z"/>
 <g opacity=".7">${terrain}</g><polyline points="${route}" fill="none" stroke="#120e31" stroke-width="12"/>
 <polyline class="travel" points="${route}" fill="none" stroke="#bda2ff" stroke-width="4" stroke-dasharray="9 8"/>
 <path class="travel" d="M420 92L530 288M170 156L530 288 750 116" fill="none" stroke="#fba5ff" stroke-opacity=".6" stroke-width="3" stroke-dasharray="5 10"/>
 ${places
   .map(
     (p) => `<g transform="translate(${p.x * 10} ${p.y * 4})" color="${p.tint}">
 <path fill="#121731" stroke="#493672" stroke-width="3" d="M-93 0L0-39 93 0V18L0 59-93 18Z"/>
 <path fill="#28234a" stroke="currentColor" stroke-width="2" d="M-93 0L0-39 93 0 0 39Z"/>
 <path fill="currentColor" fill-opacity=".23" d="M-78 0L0-33 78 0 0 33Z"/>
 <path fill="none" stroke="currentColor" stroke-dasharray="5 6" stroke-width="4" d="M-74 18L0 50 74 18"/>
 ${landmarks[p.landmark]}</g>`,
   )
   .join("")}
 </svg>`;
}
function zoneList() {
  const list = districts(),
    covered = new Set(list.flatMap((d) => d.fields));
  list
    .at(-1)
    .fields.push(
      ...[...Object.keys(professions()), ...Object.keys(state.roster.profiles)]
        .filter((k) => !covered.has(k))
        .filter((x, i, all) => i === all.indexOf(x)),
    );
  return list;
}
function atlas() {
  const places = zoneList();
  const here = places.find((p) => p.fields.includes(heroKey())) || places[0];
  modal(
    L("Career map", "Mapa profissional"),
    `<div class="stack atlasView">
 <div class="overworld">${mapScenery(places)}
 ${places.map((p, i) => `<button class="district" data-action="map-zone" data-id="${p.id}" style="left:${p.x}%;top:${p.y}%;--tone:${p.tint}"><span>${p.name}</span></button>`).join("")}
 <div class="traveler">${avatar()}</div></div>
 <div id="station" aria-live="polite"></div>
 ${journeyUI()}<div class="actions">${btn("quest-story", L("Campaign", "Campanha"), "trophy")}${btn("city", L("City view", "Ver cidade"), "compass")}${btn("path-create", L("Mix specialties", "Combinar especializações"), "plus")}${btn("lab-kit", L("Equipment", "Equipamentos"), "star")}</div></div>`,
  );
  visit(here.id, heroKey());
}
function visit(id, field) {
  const place = zoneList().find((p) => p.id === id);
  const chosen =
    field && place.fields.includes(field)
      ? field
      : place.fields.includes(heroKey())
        ? heroKey()
        : place.fields[0];
  const marker = $(".traveler");
  marker.style.left = place.x + "%";
  marker.style.top = place.y + "%";
  for (const el of dialog.querySelectorAll(".district"))
    el.setAttribute("aria-pressed", String(el.dataset.id === id));
  const pack = activePack(chosen),
    xp = state.roster.profiles[chosen]?.xp || 0;
  $("#station").innerHTML =
    `<div class="stationBox" style="--tone:${place.tint}">
 <div class="stationTabs">${place.fields.map((k) => btn("map-field", activePack(k).name, "", k === chosen ? "selected" : "", k)).join("")}</div>
 <div class="stationInfo"><div><small>${place.name.toUpperCase()} · LV ${careerLevel(xp)} · ${xp} XP</small><h3>${esc(pack.name)}</h3></div>
 <div class="mapSkills">${pack.units
   .map((u, n) => {
     const levels = [0, 1, 2].map(
       (k) => state.progress.paths["path_" + chosen + "_" + n + "_" + k],
     );
     return `<div><small>${esc(u.title)}</small><div>${levels.map((v) => `<span class="${v ? "earned" : ""}"></span>`).join("")}</div></div>`;
   })
   .join(
     "",
   )}</div></div><div class="actions">${heroKey() === chosen ? btn("tree", L("Train here", "Treinar aqui"), "star", "primary") + btn("map-find", L("Search this career", "Buscar nesta área"), "search") : btn("path-switch", L("Enter career", "Entrar na carreira"), "arrow-right", "primary", chosen)}
 ${btn("lab-sources", L("Brazilian boards", "Fontes brasileiras"), "compass", "", chosen === "care" || chosen === "science" ? "health" : chosen === "service" ? "services" : place.sector || "gupy")}</div></div>`;
  playFX("zone");
}
async function mapAction(cmd, key) {
  if (cmd === "open") return atlas();
  if (cmd === "zone") return visit(key);
  if (cmd === "field")
    return visit(zoneList().find((p) => p.fields.includes(key)).id, key);
  if (cmd === "find") {
    navigate("explore");
    if (view === "explore") return pathAction("roles", "");
    return;
  }
  if (cmd === "step") {
    if (key === "practice") return practice();
    if (key === "save") {
      navigate("explore");
      $("#list")?.scrollIntoView({ block: "start" });
      return;
    }
    navigate("cv");
    if (view !== "cv" || !state.resume) return;
    if (key === "draft") return resumeOptions();
    if (key === "audit") return checkResume("cvText");
  }
}
