// These searches use the local game index. They do not enroll new mail sources.
let panelsOpen = false,
  previousSearch = null;
const gameRoles = () => [
  [L("All games", "Todas"), L("Games", "Jogos")],
  [
    L("Programming", "Programação"),
    L("Game Developer", "Desenvolvedor de jogos"),
  ],
  ["Unity", L("Unity Developer", "Desenvolvedor Unity")],
  ["Godot", L("Godot Developer", "Desenvolvedor Godot")],
  ["Unreal", L("Unreal Developer", "Desenvolvedor Unreal")],
  ["Design", L("Game Designer", "Designer de jogos")],
  ["QA", L("Game QA", "QA de jogos")],
  [L("Art & audio", "Arte e áudio"), L("Game Art", "Arte de jogos")],
];
const gameRegion = "Brazil, Worldwide, Anywhere, Latin America, LATAM";
const gamingIcon = () =>
  `<svg viewBox="0 0 24 18" width="20" height="16" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M6 2h12q2 0 3 5l1 6q0 5-4 2l-3-3H9l-3 3q-4 3-4-2L3 7q1-5 3-5Z"/><path d="M7 5v6M4 8h6m5 1h2m0-3h2"/></svg>`;
function gamesButton() {
  if (!gameCareer()) return "";
  return `<button data-action="gameJobs" class="gameJobs" aria-expanded="${panelsOpen || result.gaming}">${gamingIcon()}${L("Game jobs", "Vagas de jogos")}${icon("chevron-down")}</button>${btn("tool-studios", L("Brazil studios", "Estúdios BR"), "compass", "text")}`;
}
function gameStrip() {
  if (!gameCareer()) return "";
  if (!result.gaming && !panelsOpen) return "";
  const r = state.gameUpdate,
    roles = state.profile.roles,
    place = state.profile.place;
  const errors = r.errors || [];
  const n = Object.keys(state.studios).length;
  const sources = r.at
    ? L("Checked ", "Consultadas ") +
      (r.total - errors.length) +
      "/" +
      r.total +
      " · " +
      stamp(r.at)
    : n + L(" sources ready", " fontes disponíveis");
  return `<section class="gameStrip" aria-label="${L("Game jobs", "Vagas de jogos")}">
 <div class="gameTop"><div><span class="arcadeLabel">${gamingIcon()}${L("Game studios", "Estúdios de jogos")}</span><small role="status" id="studioStatus">${busy ? L("Searching studios…", "Buscando nos estúdios…") : sources}</small></div>
 <div>${btn("gameUpdate", L("Refresh studios", "Atualizar estúdios"), "refresh-cw", "text")}${btn("gameList", L("Sources", "Fontes"), "database", "text")}
 ${previousSearch ? btn("backSearch", L("Previous search", "Busca anterior"), "rotate-ccw", "text") : ""}</div></div>
 <div class="gamePicks">${gameRoles()
   .map(([label, value]) =>
     btn(
       "gamePreset",
       label,
       "",
       roles.toLowerCase() === value.toLowerCase() ? "primary" : "",
       value,
     ),
   )
   .join("")}</div>
 <div class="gameScope"><span>${icon("map-pin")}${L("Location", "Local")}</span>${[
   ["Brazil", L("Brazil", "Brasil")],
   [
     gameRegion,
     L("Brazil + LATAM + worldwide remote", "Brasil + LATAM + remoto global"),
   ],
   ["", L("All countries", "Todos os países")],
 ]
   .map(([val, label]) =>
     btn(
       "gameRegion",
       label,
       "",
       val === place || (val === "Brazil" && /^(brasil|brazil)$/i.test(place))
         ? "chosen"
         : "",
       val,
     ),
   )
   .join("")}
 </div>
 ${errors.length ? `<details><summary>${errors.length} ${L("sources need review", "fontes para conferir")}</summary>${errors.map(esc).join("<br>")}</details>` : ""}
 <div class="gameScope"><button type="button" class="${state.profile.directGames ? "chosen" : ""}" data-action="gameDirect" aria-pressed="${!!state.profile.directGames}">${state.profile.directGames ? "✓ " : ""}${L("Title or description only", "Só no título ou descrição")}</button><small>${L("Hide matches based only on the studio or a feed hint.", "Oculta resultados baseados apenas no estúdio ou no filtro da fonte.")}</small></div>
 <small>${L("Role shortcuts keep your other filters. Check work eligibility on the original posting.", "Os atalhos de cargo mantêm os outros filtros. Confira a elegibilidade no anúncio original.")}</small>
 </section>`;
}
function studioList() {
  const groups = Object.entries(state.studios);
  const sources = groups.filter(([k]) => k.startsWith("feed:"));
  const studios = groups.filter(([k]) => !k.startsWith("feed:"));
  const show = (a) =>
    `<div class="chips">${a.map(([, n]) => badge(n)).join("")}</div>`;
  modal(
    L("Game job sources", "Fontes de vagas de jogos"),
    `<div class="stack"><p>${L("Game searches check these sources separately. They do not extend your email permissions. Feed previews may be incomplete.", "A busca de jogos consulta estas fontes separadamente. As permissões de envio continuam iguais. Prévias de feeds podem estar incompletas.")}</p><h3>${L("Studios & employers", "Estúdios e empresas")} · ${studios.length}</h3>${show(studios)}<h3>RSS / Atom · ${sources.length}</h3>${show(sources)}</div>`,
  );
}
function gameBadges(j) {
  const [name, why] = j.gameMatch || [];
  const explanation = {
    title: L("Title", "Título"),
    description: L("Description", "Descrição"),
    studio: L("Studio role", "Cargo no estúdio"),
    feed: L("Feed hint", "Pista do feed"),
  }[why];
  return (
    (explanation
      ? badge(
          (name === "Games" ? "" : name + " · ") + explanation,
          why === "feed" ? "warm" : "",
        )
      : "") +
    (j.pool
      ? badge(L("Freelance pool", "Banco freelance"), "warm")
      : j.teaser
        ? badge(L("Preview", "Prévia"))
        : "")
  );
}
function listingCaveat(j) {
  if (!j.teaser) return "";
  const explanation = j.pool
    ? L(
        "This is a contractor pool for future projects. Check the project fee and terms.",
        "Banco de prestadores para futuros projetos. Confira o valor por projeto e as condições.",
      )
    : j.gameMatch?.[1] === "feed"
      ? L(
          "The board returned this job for the engine query. Verify the actual requirement on the original page.",
          "A fonte retornou a vaga na busca pelo motor. Verifique no original se a tecnologia é exigida.",
        )
      : L(
          "Limited preview. Check the current status, location and requirements at the source.",
          "Prévia parcial. Confira se a vaga está aberta, o local e os requisitos no original.",
        );
  return info(
    explanation +
      (j.updatedAt
        ? L(" Source update · ", " Atualização da fonte · ") + esc(j.updatedAt)
        : ""),
  );
}
function currentQuery() {
  return {
    ...state.profile,
    ...Object.fromEntries(new FormData($("#search"))),
  };
}
async function useGames(action, id) {
  if (busy) return toast(t("A search is in progress."));
  if (action === "backSearch" && previousSearch) {
    const profile = previousSearch;
    previousSearch = null;
    panelsOpen = false;
    return applyFilters(profile);
  }
  if (action === "gameJobs" && (panelsOpen || result.gaming)) {
    if (previousSearch) return useGames("backSearch", "");
    panelsOpen = false;
    if (result.gaming) return applyFilters({ ...currentQuery(), roles: "" });
    render();
    return;
  }
  const profile = currentQuery();
  if (!previousSearch && action !== "gameUpdate")
    previousSearch = { ...profile };
  panelsOpen = true;
  if (action === "gameRegion") profile.place = id;
  if (action === "gamePreset") profile.roles = id;
  else if (action === "gameJobs" || !result.gaming)
    profile.roles = gameRoles()[0][1];
  await applyFilters(profile, action === "gameUpdate");
}
async function refreshStudios() {
  if (busy) return;
  busy = true;
  busyLabel();
  const el = $("#studioStatus");
  if (el) el.textContent = L("Searching studios…", "Buscando nos estúdios…");
  try {
    const report = await api("syncGames");
    const typed = view === "explore" ? currentQuery() : null;
    await load();
    if (view === "explore") {
      render();
      if (typed)
        for (const key of ["roles", "place"])
          $("#search").elements[key].value = typed[key];
    }
    toast(
      report.total -
        report.errors.length +
        "/" +
        report.total +
        L(" sources checked", " fontes consultadas"),
    );
  } finally {
    busy = false;
    busyLabel();
    if ($(".gameStrip")) $(".gameStrip").outerHTML = gameStrip();
  }
}
