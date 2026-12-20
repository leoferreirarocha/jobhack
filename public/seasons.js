// Monthly objectives measure days of practice rather than volume of sends.
const worlds = () => [
  ["city", 1, L("Afterglow", "Crepúsculo")],
  ["tide", 2, L("Blue hour", "Hora azul")],
  ["ember", 3, L("Solar flare", "Chama solar")],
  ["bloom", 5, L("Aurora", "Aurora")],
];
function updateWorld() {
  const { settings, progress } = state;
  const unlocked = worlds().find(
    ([id, lv]) => id === settings.scene && progress.level >= lv,
  );
  document.body.dataset.specialty = settings.game
    ? state.season?.equipped?.split("/")[1] || ""
    : "";
  document.body.dataset.world =
    settings.game && unlocked ? unlocked[0] : "city";
  document.body.dataset.phase = settings.game
    ? String(Math.min(4, Math.floor(progress.level / 2)))
    : "0";
}
function seasonLink() {
  return btn(
    "pulse-season",
    L("Season & city themes", "Temporada e cenários"),
    "star",
    "seasonLink",
  );
}
async function seasonPanel() {
  const data = await api("season");
  state.season = data;
  const labels = {
    search: L("Search jobs", "Buscar vagas"),
    draft: L("Tailor a resume", "Adaptar currículo"),
    practice: L("Practice interviews", "Treinar entrevistas"),
    follow: L("Plan a follow-up", "Agendar um retorno"),
  };
  const month = new Date(data.month + "-01T12:00:00").toLocaleDateString(
    lang === "pt" ? "pt-BR" : "en-US",
    { month: "long", year: "numeric" },
  );
  modal(
    L("Season & city themes", "Temporada e cenários"),
    `<div class="stack seasons">
 <div class="historyHero"><small>${esc(month)}</small><h2>${data.completed}/4 · ${data.completed === 4 ? L("Season complete", "Temporada concluída") : L("Monthly objectives", "Objetivos do mês")}</h2>
 <p>${L("Each activity counts once a day. Your goals carry over when a new month starts.", "Cada atividade conta uma vez por dia. Suas metas continuam valendo no próximo mês.")}</p></div>
 ${seasonGear(data)}
 <form id="goalBook" class="stack">
 <label>${L("Specialization", "Especialização")}<select name="specialty">${choicesFor(specialtyTitles(), data.specialty)}</select></label>
 ${Object.entries(data.goals)
   .map(([key, n]) => {
     const done = data.done[key] || 0;
     return `<div class="goalRow"><div><strong>${labels[key]}</strong><progress data-goal="${key}" max="${n}" value="${done}"></progress><small>${done} ${done === 1 ? L("day this month", "dia neste mês") : L("days this month", "dias neste mês")}</small></div>${input(L("Goal · days", "Meta · dias"), key, n, "", "number", 'required min="1" max="28"')}</div>`;
   })
   .join("")}
 <button class="primary">${L("Save my goals", "Salvar minhas metas")}</button></form>
 <div class="heading"><h3>${L("City themes", "Cenários da cidade")}</h3>${badge("LV " + state.progress.level)}</div>
 <small>${L("Unlock new palettes with your account level. The skyline gains lights as you advance.", "Desbloqueie novas paletas ao subir de nível. A cidade ganha luzes conforme você avança.")}</small>
 <div class="cityChoices">${worlds()
   .map(([id, lv, label]) => {
     const lock = state.progress.level < lv;
     return `<button type="button" data-action="pulse-look" data-id="${id}" aria-pressed="${state.settings.scene === id}" ${lock ? "disabled" : ""}><span class="swatchCity" data-palette="${id}"></span><b>${label}</b><small>${lock ? "LV " + lv : state.settings.scene === id ? L("Selected", "Selecionado") : L("Equip", "Usar")}</small></button>`;
   })
   .join("")}</div></div>`,
  );
}
async function saveGoals(form) {
  const goals = Object.fromEntries(
    [...new FormData(form)].map(([k, v]) => [k, +v]),
  );
  delete goals.specialty;
  state.season = await api("season", {
    goals,
    specialty: form.elements.specialty.value,
  });
  await seasonPanel();
  toast(L("Monthly goals saved.", "Metas do mês salvas."));
}
function sceneTransition() {
  if (!motionOK() || !state.settings.game) return;
  const stripe = document.createElement("div");
  stripe.className = "sceneCut";
  stripe.setAttribute("aria-hidden", "true");
  document.body.append(stripe);
  const anim = stripe.animate(
    [{ translate: "-130% 0" }, { translate: "130% 0" }],
    { duration: 540, easing: "cubic-bezier(.42,.05,.24,1)" },
  );
  anim.onfinish = anim.oncancel = () => stripe.remove();
  content.animate(
    [
      { clipPath: "inset(0 95% 0 0)", opacity: 0.35 },
      { clipPath: "inset(0 0 0 0)", opacity: 1 },
    ],
    { duration: 370, easing: "ease-out" },
  );
}
function cityLights(container) {
  if (!state.settings.game) return;
  const lights = document.createElement("div");
  lights.className = "districtGlow";
  lights.setAttribute("aria-hidden", "true");
  for (let i = 0; i < 4; i++) {
    const band = document.createElement("span");
    for (let j = 0; j < 7; j++) {
      const beacon = document.createElement("i");
      beacon.style.left = 40 + ((j * 23 + i * 9) % 58) + "%";
      beacon.style.top = 37 + ((j * 17 + i * 33) % 49) + "%";
      beacon.style.animationDelay = -i - j * 0.7 + "s";
      band.append(beacon);
    }
    lights.append(band);
  }
  container.append(lights);
}
