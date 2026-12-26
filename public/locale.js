// A language base points at an existing immutable resume number. Zero denotes the main file.
const localeNames = () => ({
  pt: L("Portuguese", "Português"),
  en: L("English", "Inglês"),
  es: L("Spanish", "Espanhol"),
  fr: L("French", "Francês"),
  de: L("German", "Alemão"),
});
function languageOf(n) {
  return (
    Object.entries(state.languageBases).find(([, num]) => num === n)?.[0] ||
    cards.find((c) => c.num === n)?.docLang
  );
}
function languageHint(code, doc) {
  if (!code)
    return `<small class="localeHint">${L("Listing language uncertain", "Idioma da vaga incerto")}</small>`;
  if (!doc)
    return `<small class="localeHint different">${L("Resume language uncertain", "Idioma do currículo incerto")} · ${localeNames()[code]}</small>`;
  const other = doc && code !== doc;
  return `<small class="localeHint ${other ? "different" : ""}">${icon("globe")}${L("Listing", "Vaga")} · ${localeNames()[code]}${other ? L(". Your resume stays in ", ". O currículo continua em ") + localeNames()[doc] + "." : ""}</small>`;
}
function duplicateNote(d) {
  return d
    ? info(
        (d.exact
          ? L(
              "This application is already recorded",
              "Candidatura já registrada",
            )
          : L(
              "Possible application on another board",
              "Possível candidatura em outra plataforma",
            )) +
          " · " +
          labelOf(d.status),
      )
    : "";
}
function mainLanguage() {
  return `<label>${L("Document language", "Idioma do currículo")}<select id="mainLanguage">${choicesFor({ "": L("Auto-detect", "Detectar automaticamente"), ...localeNames() }, languageOf(0) || "")}</select></label>`;
}
function baseLanguages() {
  if (!state.resume) return "";
  return `<section class="panel stack"><div class="heading"><h2>${L("Base resumes by language", "Currículos base por idioma")}</h2>${btn("locale-new", L("Add language", "Adicionar idioma"), "plus")}</div>
 <small>${L("With the main resume equipped, a matching version is selected for each listing. Selecting another document takes priority. No automatic translation.", "Com o principal equipado, cada vaga usa a versão no idioma correspondente. Uma escolha manual tem prioridade. Não fazemos tradução automática.")}</small>
 ${Object.entries(state.languageBases)
   .map(
     ([code, n]) =>
       `<div class="localeLine"><strong>${localeNames()[code]}</strong><span>${esc(docTitle(cards.find((c) => c.num === n)))}</span>${n ? btn("originalFile", "PDF", "download", "text", n) + btn("locale-remove", L("Unlink", "Desvincular"), "", "text", code) + removeDoc(n) : btn("locale-main", L("Edit", "Editar"), "", "text")}</div>`,
   )
   .join("")}
 </section>`;
}
function planLanguages(p) {
  const bases = Object.entries(state.languageBases).filter(([, n]) => n);
  if (!bases.length) return "";
  return check(
    "useLanguages",
    L("Authorize matching language bases", "Autorizar bases por idioma") +
      " · " +
      bases.map(([k, n]) => k.toUpperCase() + " #" + n).join(", "),
    p.useLanguages,
  );
}
async function localeAction(action, code) {
  if (action === "locale-main") return $("#mainLanguage").focus();
  if ($("#cvText").value !== state.resume)
    return toast(
      L("Save your main resume first.", "Salve o principal primeiro."),
    );
  if (action === "locale-remove") {
    await api("setBaseLanguage", { language: code, num: null });
    await load();
    render();
    return;
  }
  const languages = localeNames();
  const available = cards.filter((c) => c.num);
  const first = Object.keys(languages).find((k) => !(k in state.languageBases));
  modal(
    L("Add language", "Adicionar idioma"),
    `<form id="baseLocale" class="stack">
 <label>${L("Language", "Idioma")}<select name="language">${choicesFor(languages, first)}</select></label>
 <label>${L("Document", "Documento")}<select name="num"><option value="">${L("New document", "Novo documento")}</option>${available.map((c) => `<option value="${c.num}">${esc(docTitle(c))}</option>`).join("")}</select></label>
 <div id="baseFile" class="stack"><input type="file" accept=".pdf,.docx,.txt" id="localeFile">
 <label>${L("Paste or check extracted text", "Cole ou confira o texto extraído")}<textarea name="text" required rows="9" maxlength="60000"></textarea></label></div>
 <label><input type="checkbox" name="sameOwner" value="yes"> ${L("I confirm both documents are mine, even if the headers differ.", "Confirmo que os dois documentos são meus, mesmo que os cabeçalhos sejam diferentes.")}</label>
 <small>${L("Use the same name and email as the main resume. Replacing a base preserves its history. Autopilot needs separate approval.", "Use o mesmo nome e e-mail do principal. A troca mantém o histórico. O piloto exige autorização separada.")}</small>
 <button class="primary">${t("Save resume")}</button></form>`,
  );
  const f = $("#baseLocale").elements;
  f.num.onchange = () => {
    $("#baseFile").hidden = f.text.disabled = !!f.num.value;
  };
  $("#localeFile").onchange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const go = $("#baseLocale button");
    go.disabled = true;
    try {
      if (file.size > 6291456) throw Error(t("Use a file up to 6 MB."));
      f.text.value = (await api("upload", {}, file)).text;
    } catch (err) {
      fail(err);
    } finally {
      go.disabled = false;
    }
  };
}
async function saveBaseLocale(form, data) {
  if (!data.num && !data.text?.trim()) return;
  await api("setBaseLanguage", {
    language: data.language,
    num: data.num ? Number(data.num) : null,
    sameOwner: data.sameOwner === "yes",
    text: data.text || "",
  });
  dialog.close();
  await load();
  render();
  toast(L("Language base saved", "Base por idioma salva"));
}
function performanceControls() {
  return `<div class="presetRow"><small>${L("Performance presets · apply now", "Desempenho · aplicar agora")}</small>
 ${btn("performance", L("Lightweight", "Leve"), "", "", "lite")}${btn("performance", L("Balanced", "Equilibrado"), "", "", "mid")}${btn("performance", L("Full effects", "Completo"), "", "", "full")}${btn("performance", L("Undo", "Desfazer"), "", "", "undo")}</div>`;
}
async function performancePreset(id) {
  const old = state.settings.performance;
  if (id === "undo") id = performancePreset.last || old;
  performancePreset.last = old;
  const preferences = { performance: id };
  await saveSettings(preferences);
  if (view === "explore") {
    const inputs = Object.fromEntries(new FormData($("#search")));
    render();
    for (const k of ["roles", "place"])
      $("#search").elements[k].value = inputs[k];
  }
  for (const button of dialog.querySelectorAll('[data-action="performance"]'))
    button.setAttribute("aria-pressed", button.dataset.id === id);
}
function pilotStart(p) {
  return `${pilotSummary()}<section class="pilotStart"><div><small>${L("AUTOPILOT", "PILOTO AUTOMÁTICO")} · ${p.send ? L("Delivery on", "Envios ativos") : L("Delivery off", "Envios inativos")}</small>
 <h2>${L("Find, tailor, review", "Buscar, adaptar e revisar")}</h2>
 <p>${L("Start with a daily search and a 30% → 50% resume target. Review the settings and save to schedule it.", "Comece com busca diária e meta de 30% → 50% de afinidade. Confira os ajustes e salve para agendar.")}</p></div>
 ${btn("pilot-start", L("Prepare a review plan", "Preparar rotina de revisão"), "bolt", "primary")}</section>`;
}
function quickPlan() {
  const form = $("#plan"),
    f = form.elements;
  $("#routines").open = true;
  f.cadence.value = "daily";
  f.cadence.dispatchEvent(new Event("change", { bubbles: true }));
  f.send.checked = false;
  f.approved.checked = false;
  f.optimizer.checked = true;
  f.minimumBase.value = 30;
  f.goal.value = 50;
  f.strategy.value = "skills";
  syncOptimizerFields(form);
  f.cadence.focus();
  form.dispatchEvent(new Event("input", { bubbles: true }));
  toast(
    L(
      "Review mode ready. Save to apply.",
      "Revisão configurada. Salve para aplicar.",
    ),
  );
}
