// First use in one sequence: resume, profile, rules and pilot. Every step uses the same
// data as the full screens, so it can be left at any point and continued there.
const GUIDE = { step: "" };
const guideFields = ["fullName", "email", "phone", "city", "country", "linkedin", "workAuthorization", "sponsorship", "consentPrivacy", "consentTruth", "salary", "startMode"];
const guideSteps = () => [
  ["resume", t("Resume")],
  ["profile", L("Profile", "Perfil")],
  ["rules", L("Rules", "Regras")],
  ["pilot", L("Pilot", "Piloto")],
];
const guideDone = () => {
  const r = SETUP.data?.ready || {};
  return { resume: !!state.resume, profile: !!r.contact, rules: !!r.authorized, pilot: false };
};
const guideNext = () => guideSteps().find(([k]) => !guideDone()[k])[0];
function guide() {
  return `<div class="stack formpage guide" id="guideRoot">${icon("loader-circle")}</div>`;
}
async function mountGuide(step = "") {
  if (!SETUP.data) SETUP.data = await api("applyProfile", { sync: !!state.resume });
  GUIDE.step = step || GUIDE.step || guideNext();
  drawGuide();
}
function drawGuide() {
  const root = $("#guideRoot");
  if (!root) return;
  const done = guideDone(),
    list = guideSteps(),
    at = list.findIndex(([k]) => k === GUIDE.step);
  root.innerHTML = `<ol class="guideSteps">${list
    .map(([k, name], i) => {
      const open = list.slice(0, i).every(([x]) => done[x]);
      return `<li class="${done[k] ? "done" : ""}"><button type="button" data-action="guide-step" data-id="${k}" ${k === GUIDE.step ? 'aria-current="step"' : ""} ${open ? "" : "disabled"}><b>${done[k] ? icon("check") : i + 1}</b>${name}</button></li>`;
    })
    .join("")}</ol><div id="guidePane">${{ resume: guideResume, profile: guideProfile, rules: guideRules, pilot: guidePilot }[GUIDE.step]()}</div>
 <div class="actions">${at ? btn("guide-step", L("Back", "Voltar"), "arrow-left", "", list[at - 1][0]) : ""}${btn("guide-leave", L("Leave the guide and look around", "Sair do guia e explorar"), "", "text")}</div>`;
  if (GUIDE.step === "pilot") guideCount();
}
function guideResume() {
  return `<form id="guideResume" class="panel stack"><h2>${L("Start with your resume", "Comece pelo seu currículo")}</h2><p>${L("JobHack reads it on this PC to find matching jobs and to fill in your profile.", "O JobHack lê o arquivo neste PC para encontrar vagas compatíveis e preencher seu perfil.")}</p>
 <label class="guideFile">${icon("upload")}<span>${L("Choose a PDF, DOCX or TXT file", "Escolher um arquivo PDF, DOCX ou TXT")}</span><input id="guideFile" type="file" accept=".pdf,.docx,.txt"></label>
 <label>${L("Or paste the text. Check it before you continue.", "Ou cole o texto. Confira antes de continuar.")}<textarea id="guideText" rows="12" maxlength="60000" required>${esc(state.resume)}</textarea></label>
 <div class="actions"><button class="primary">${L("Continue", "Continuar")}</button></div></form>`;
}
function guideProfile() {
  const d = SETUP.data;
  return `<form id="guideProfile" class="panel stack" autocomplete="off"><h2>${L("What every form asks", "O que todo formulário pergunta")}</h2><p>${L("We filled in what your resume says. Only name and email are required: whatever stays blank, JobHack asks you when a form needs it.", "Já preenchemos o que está no seu currículo. Só nome e e-mail são obrigatórios: o que ficar em branco, o JobHack pergunta quando um formulário pedir.")}</p>
 ${d.fields
   .filter((f) => guideFields.includes(f.key))
   .sort((a, b) => guideFields.indexOf(a.key) - guideFields.indexOf(b.key))
   .map((f) => (f.key === "workAuthorization" ? `<p>${L("Only you can provide the next answers. JobHack never deduces them.", "Só você pode informar as próximas respostas. O JobHack nunca as deduz.")}</p>` : f.key === "salary" ? `<h3>${L("Compensation", "Remuneração")}</h3>` : "") + setupField(f))
   .join("")}<div class="actions"><button class="primary">${L("Continue", "Continuar")}</button></div></form>`;
}
function guideRules() {
  return rulesPane();
}
function guidePilot() {
  const p = state.profile;
  return `<form id="guidePilot" class="panel stack"><h2>${L("Try it with a small pilot", "Experimente com um piloto pequeno")}</h2><p>${L("JobHack fills in the forms, one at a time, and stops before each one is sent. You read the answers and authorize each application.", "O JobHack preenche os formulários, um por vez, e para antes de cada envio. Você lê as respostas e autoriza cada candidatura.")}</p>
 <div class="grid">${input(t("Job titles"), "roles", p.roles, t("Job titles or keywords, comma-separated"))}${input(t("Location"), "place", p.place, t("City or country"))}
 ${input(L("Applications in the pilot (1 to 50)", "Candidaturas no piloto (1 a 50)"), "size", 10, "", "number", 'min="1" max="50" required')}</div>
 <p id="guideCount" class="acCount" role="status"></p>
 ${check("confirm", L("I authorize JobHack to submit these applications with my profile and my answer rules.", "Autorizo o JobHack a enviar estas candidaturas com meu perfil e minhas regras de resposta."), false)}
 <div class="actions"><button class="primary">${icon("send")}${L("Start the pilot", "Iniciar o piloto")}</button></div></form>`;
}
let guideTurn = 0;
async function guideCount() {
  const slot = $("#guideCount"),
    turn = ++guideTurn;
  if (!slot) return;
  slot.textContent = L("Counting jobs…", "Contando vagas…");
  const r = await api("applyPreview", { options: { portals: true, pilot: 50 } });
  if (turn !== guideTurn || !slot.isConnected) return;
  slot.textContent = r.found
    ? amount(r.found) + L(" jobs match", " vagas combinam") + " · " + Object.entries(r.platforms).sort((a, b) => b[1] - a[1]).map(([k, v]) => platformName(k) + " " + amount(v)).join(", ")
    : busy
      ? L("Looking for jobs in your sources. This can take a few minutes.", "Buscando vagas nas suas fontes. Pode levar alguns minutos.")
      : L("No job matches yet. Try another title or leave the location blank.", "Nenhuma vaga combina ainda. Tente outro cargo ou deixe o local em branco.");
}
async function guideSubmit(form) {
  const f = new FormData(form);
  if (form.id === "guideResume") {
    await api("resume", { text: $("#guideText").value.trim(), displayName: state.displayName || "", language: "" });
    await load();
    SETUP.data = await api("applyProfile", { sync: true });
    GUIDE.step = "profile";
  } else if (form.id === "guideProfile") {
    const fields = collectSetup(form, SETUP.data.fields.filter((x) => guideFields.includes(x.key)));
    await api("applySaveProfile", { fields });
    SETUP.data = await api("applyProfile", { sync: false });
    if (!SETUP.data.ready.contact) return toast(L("Enter your name and email.", "Preencha seu nome e seu e-mail."));
    GUIDE.step = "rules";
  } else {
    if (!f.has("confirm")) return toast(L("Mark the authorization to submit.", "Marque a autorização de envio."));
    await guideSearch(form);
    await api("applyStart", { options: { portals: true, pilot: Number(f.get("size")) }, confirm: true });
    await saveSettings({ guide: false });
    CENTER.form = null;
    CENTER.camp = 0;
    navigate("auto");
    return toast(L("Pilot started. Each application waits for you in Pending.", "Piloto iniciado. Cada candidatura aguarda você em Pendências."));
  }
  drawGuide();
  window.scrollTo(0, 0);
}
async function guideSearch(form) {
  const roles = form.elements.roles.value,
    place = form.elements.place.value;
  if (roles === state.profile.roles && place === state.profile.place) return;
  await api("filters", { profile: { ...state.profile, roles, place } });
  await load();
}
async function guideAction(key, id) {
  if (key === "open") {
    GUIDE.step = "";
    SETUP.data = null;
    return navigate("guide");
  }
  if (key === "step") {
    GUIDE.step = id;
    return drawGuide();
  }
  await saveSettings({ guide: false });
  navigate("explore");
}
document.addEventListener("change", async (e) => {
  if (e.target.id === "guideFile" && e.target.files.length) {
    const file = e.target.files[0];
    if (file.size > 6291456) return toast(t("Use a file up to 6 MB."));
    try {
      $("#guideText").value = (await api("upload", {}, file)).text;
      toast(L("Check the text and continue.", "Confira o texto e continue."));
    } catch (err) {
      fail(err);
    }
  } else if (["roles", "place"].includes(e.target.name) && e.target.closest("#guidePilot")) {
    try {
      await guideSearch(e.target.form);
      await guideCount();
    } catch (err) {
      fail(err);
    }
  }
});
