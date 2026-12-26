// Controller for manual drafting, recipes, filters and frozen application settings.
const sourceName = (n) => (+n ? "#" + n : L("Main", "Principal"));
const strategies = () => ({
  auto: L("Automatic", "Automático"),
  max: L("Maximum focus", "Foco máximo"),
  equipped: L("Equipped only", "Só o equipado"),
  standard: L("Standard edit", "Edição padrão"),
});
const modesOfFit = () => ({
  equipped: L("Equipped + items", "Equipado + itens"),
  base: L("Main alone", "Principal sem itens"),
  best: L("Best · any language", "Melhor · qualquer idioma"),
  bestLanguage: L("Best · listing language", "Melhor · idioma da vaga"),
});
const choicesFor = (entries, active) =>
  Object.entries(entries)
    .map(
      ([k, v]) =>
        `<option value="${k}" ${active === k ? "selected" : ""}>${esc(v)}</option>`,
    )
    .join("");
function affinityFilters(p) {
  return `<div class="grid"><label>${L("Rate each listing against", "Comparar cada vaga com")}<select name="affinityMode">${choicesFor(modesOfFit(), p.affinityMode)}</select></label>
 ${input(L("Minimum affinity (%)", "Afinidade mínima (%)"), "minMatch", p.minMatch || "", "0", "number", 'min="0" max="100" step="1"')}</div>
 <small>${L("The minimum filters this search. Jobs without a score stay out when you set a minimum.", "O mínimo filtra esta busca. Vagas sem nota ficam de fora quando você define um mínimo.")}</small>`;
}
function affinityStrip() {
  if (!cards.length) return "";
  const p = state.profile;
  return btn(
    "opt-filter",
    L("Affinity", "Afinidade") +
      (Number(p.minMatch) > 0 ? " ≥ " + p.minMatch + "%" : "") +
      (p.affinityMode && p.affinityMode !== "equipped"
        ? " · " + modesOfFit()[p.affinityMode]
        : ""),
    "sliders-horizontal",
    "signalFilter",
  );
}
function filterAffinity() {
  const p = state.profile;
  modal(
    L("Filter by affinity", "Filtrar por afinidade"),
    `<div class="stack" id="affinityBox">${affinityFilters(p)}
 <div class="actions">${[0, 40, 60, 75, 90].map((n) => btn("opt-preset", n + "%", "", "", n)).join("")}</div>
 <div class="actions">${btn("opt-apply", t("Apply filters"), "search", "primary")}${btn("filters", t("Filters"), "sliders-horizontal")}</div></div>`,
  );
}
function optimizerScreen() {
  const p = state.optimization;
  modal(
    L("Resume optimizer", "Otimizador de currículo"),
    `<div class="stack" id="optPanel">
 <div class="signalLead"><span>${L("TARGET AFFINITY", "META DE AFINIDADE")}</span><output id="targetVal">${p.goal}%</output>
 <input type="range" aria-label="${L("Target affinity", "Meta de afinidade")}" id="optGoal" min="1" max="100" value="${p.goal}"></div>
 <label>${L("How to tailor new resumes", "Como adaptar novos currículos")}<select id="optStrategy">${choicesFor(strategies(), p.strategy)}</select></label>
 <div id="optHelp" aria-live="polite"></div>
 ${info(L("The target guides edits. Missing qualifications stay missing. Preview each PDF. Autopilot has a separate approval and target.", "A meta orienta a edição. Requisitos sem evidência ficam em aberto. Revise cada PDF. O piloto tem meta e autorização próprias."))}
 <div class="actions">${btn("opt-save", t("Save"), "bookmark", "primary")}${btn("lab-kit", L("Equipment", "Equipamento"), "star")}${btn("nav", t("Autopilot"), "send", "", "auto")}</div></div>`,
  );
  const help = () => {
    $("#targetVal").textContent = $("#optGoal").value + "%";
    $("#optHelp").textContent =
      {
        auto: L(
          "Use your profile and relevant projects. Try a second edit below the target or a 30-point gain.",
          "Use o perfil e os projetos relevantes. Teste outra edição se faltar atingir a meta ou ganhar 30 pontos.",
        ),
        max: L(
          "Always compare both edits. On ties, favor a tighter skills list and fewer repetitive examples.",
          "Sempre compare as duas edições. Em empates, priorize uma lista de competências mais enxuta e menos exemplos repetidos.",
        ),
        equipped: L(
          "Start with the equipped version and try a focused rewrite if needed.",
          "Parta da versão equipada e teste uma edição focada se necessário.",
        ),
        standard: L(
          "Use only the equipped source with a standard edit, independent of the target.",
          "Use apenas o currículo equipado com edição padrão, independentemente da meta.",
        ),
      }[$("#optStrategy").value] +
      " " +
      L(
        "The main resume can compete with five compatible sources. Equipping a specific version keeps that version as the starting point.",
        "O principal pode competir com cinco fontes compatíveis. Ao equipar uma versão específica, ela permanece como ponto de partida.",
      );
  };
  $("#optGoal").oninput = $("#optStrategy").onchange = help;
  help();
}
function recipePanel() {
  if (!activeJob || !cards.length) return navigate("cv");
  modal(
    L("Craft a resume", "Forjar currículo"),
    `<div id="recipe" class="stack">
 <h3>${esc(activeJob.title)}</h3><label>${L("Source document", "Currículo de origem")}<select id="recipeDoc">${cards.map((c) => `<option value="${c.num}" ${c.num === equipped ? "selected" : ""}>${esc(docTitle(c))}</option>`).join("")}</select></label><div id="recipeRemove">${removeDoc(equipped)}</div>
 ${input(L("Target affinity (%)", "Meta de afinidade (%)"), "craftGoal", state.optimization.goal, "", "number", 'min="1" max="100" required')}
 <small>${L("Pick up to eight items for this draft only. Only relevant entries can be included. Your loadout and plan stay unchanged.", "Use até oito itens só neste currículo. Apenas os relevantes podem entrar no texto. Seu equipamento e sua rotina permanecem iguais.")}</small>
 ${state.kit.map((i) => check("craftItem", gearTypes()[i.kind] + " · " + i.name, i.on, i.id)).join("") || btn("lab-kit", L("Add a project or credential", "Adicionar projeto ou certificado"), "plus")}
 <div class="actions">${btn("opt-create", L("Craft and review", "Forjar e revisar"), "sparkles", "primary")}${btn("detail", t("Back to job"), "arrow-left", "", activeJob.id)}</div></div>`,
  );
}
async function optAction(key, id) {
  if (key === "filter") return filterAffinity();
  if (key === "preset") {
    $("#affinityBox [name=minMatch]").value = Number(id) || 0;
    return;
  }
  if (key === "apply") {
    const threshold = $("#affinityBox [name=minMatch]");
    if (!threshold.reportValidity()) return;
    const typed = Object.fromEntries(new FormData($("#search")));
    return applyFilters({
      ...state.profile,
      ...typed,
      affinityMode: $("#affinityBox select").value,
      minMatch: threshold.value,
    });
  }
  if (key === "open") return optimizerScreen();
  if (key === "save") {
    state.optimization = await api("optimization", {
      strategy: $("#optStrategy").value,
      goal: $("#optGoal").value,
    });
    dialog.close();
    if (view === "explore") render();
    toast(L("Optimizer saved", "Otimizador salvo"));
    return;
  }
  if (key === "recipe") return recipePanel();
  if (key === "create") {
    if (!$("[name=craftGoal]").reportValidity()) return;
    return adapt(false, {
      hero: heroKey(),
      version: +$("#recipeDoc").value,
      items: [...dialog.querySelectorAll("[name=craftItem]:checked")].map(
        (x) => x.value,
      ),
      goal: $("[name=craftGoal]").value,
    });
  }
  if (key === "select") {
    for (const x of $("#approvedSources").querySelectorAll("input"))
      x.checked = id === "all";
    const languages = $("#plan [name=useLanguages]");
    if (languages) languages.checked = id === "all";
    return;
  }
}
// Two ways to attach a resume: the original, or one tailored to each job.
function attachmentPlan(p) {
  const docs = cards.filter((c) => c.num && c.compatible);
  return `<section class="optimizerPlan stack">
 <fieldset class="attachChoice"><legend>${L("Resume to attach", "Currículo a anexar")}</legend>
 <label class="check"><input type="radio" name="optimizer" value="" ${p.optimizer ? "" : "checked"}><span>${L("My original resume", "Meu currículo original")}</span></label>
 <label class="check"><input type="radio" name="optimizer" value="on" ${p.optimizer ? "checked" : ""}><span>${L("Tailored to each job", "Adaptado a cada vaga")}</span></label></fieldset>
 <div class="planPool stack">
 <small>${L("Tailored PDFs combine requested skills in one list. Review the preview before enabling delivery.", "Os PDFs adaptados reúnem as habilidades pedidas em uma lista única. Confira a prévia antes de ativar os envios.")}</small>
 <small>${L("Profile skills included on save", "Competências do perfil incluídas ao salvar")} · ${esc(state.expertise.join(", ") || "—")}</small>
 <div class="pilotSteps">${input(L("01   Base resume ≥ (%)", "01   Currículo base ≥ (%)"), "minimumBase", p.minimumBase ?? 30, "", "number", 'min="0" max="100" required')}
 ${icon("arrow-right")}${input(L("02   Final PDF ≥ (%)", "02   PDF final ≥ (%)"), "goal", p.optimizer ? p.threshold : 50, "", "number", 'min="1" max="100" required')}</div>
 <output id="pilotRule" aria-live="polite"></output>
 <label>${L("Edit strategy", "Estratégia de edição")}<select name="strategy">${choicesFor({ skills: L("Skills only", "Apenas habilidades"), auto: strategies().auto, max: strategies().max }, p.strategy || "skills")}</select></label>
 <small>${L("First score the main resume alone. Below the minimum, skip generation. Below the final target, hold for review. Saving freezes the main resume, profile skills, selected versions and equipped items. New drafts require another approval.", "Primeiro avaliamos só o currículo principal. Abaixo do mínimo, pulamos a geração. Abaixo da meta final, a vaga fica para revisão. Salvar fixa o principal, as competências do perfil, as versões marcadas e os itens equipados. Novas versões exigem outra autorização.")}</small>
 <details open><summary>${L("Sources for this plan", "Fontes desta rotina")} · ${docs.length} ${L("compatible", "compatíveis")}</summary>
 <div class="actions">${badge(L("Main included", "Principal incluído"), "good")}${removeDoc(0)}${btn("opt-select", L("Select all", "Selecionar todas"), "", "", "all")}${btn("opt-select", L("Main only", "Só o principal"), "", "", "base")}</div>
 ${planLanguages(p)}
 <div id="approvedSources">${docs.map((c) => '<div class="docRow">' + check("approvedSource", docTitle(c), p.approvedIds?.includes(c.num), c.num) + removeDoc(c.num) + "</div>").join("")}</div></details>
 <small>${L("Up to 100 selections. The best six distinct sources including the main resume reach PDF testing. Two matches and one contextual example are required.", "Selecione até 100 versões. Até seis fontes distintas, incluindo o principal, chegam ao teste de PDF. Exigimos dois termos em comum e um exemplo contextualizado.")}</small></div></section>`;
}
function syncOptimizerFields(form) {
  if (!form) return;
  const active = form.elements.optimizer.value === "on";
  for (const el of form.querySelectorAll(".planPool input,.planPool select"))
    el.disabled = !active;
  form.elements.threshold.disabled = active;
  updateRule(form);
}
function updateRule(form) {
  const slot = form.querySelector("#pilotRule");
  if (!slot) return;
  const a = form.elements.minimumBase.valueAsNumber,
    b = form.elements.goal.valueAsNumber;
  const valid =
    Number.isInteger(a) &&
    Number.isInteger(b) &&
    a >= 0 &&
    a <= b &&
    b <= 100 &&
    b >= 1;
  slot.classList.toggle("invalid", !valid);
  slot.textContent = valid
    ? L(
        "Adapt from " +
          a +
          "% base match. Eligible to send from " +
          b +
          "% after tailoring, subject to the other rules.",
        "Adapta a partir de " +
          a +
          "% na base. Pode enviar com " +
          b +
          "% ou mais no PDF, se cumprir as demais regras.",
      )
    : L(
        "Use whole percentages up to 100. The final minimum must be at least the base minimum.",
        "Use percentuais inteiros até 100. O mínimo final deve ser igual ou superior ao inicial.",
      );
}
document.addEventListener("input", (e) => {
  if (e.target.matches("#plan [name=minimumBase],#plan [name=goal]"))
    updateRule(e.target.form);
});
document.addEventListener("change", (e) => {
  if (e.target.name === "optimizer") syncOptimizerFields(e.target.form);
});
function pilotInputs(form, data) {
  data.optimizer = form.get("optimizer") === "on";
  data.approvedIds = form.getAll("approvedSource").map(Number);
  data.useLanguages = form.has("useLanguages");
  if (data.useLanguages)
    data.approvedIds = [
      ...new Set([
        ...data.approvedIds,
        ...Object.values(state.languageBases).filter(Boolean),
      ]),
    ];
  if (data.optimizer) {
    data.threshold = data.goal;
    if (Number(data.minimumBase) > Number(data.goal))
      throw Error(
        L(
          "Choose a target at or above the base minimum.",
          "Escolha uma meta igual ou superior ao mínimo inicial.",
        ),
      );
  }
}
function editSummary(data) {
  if (data.strategy === "skills") return "";
  const a = data.edits;
  if (!a || !data.after.total) return "";
  const notes = [];
  if (data.trace?.recovered)
    notes.push(
      L(
        "Restored a matching work example",
        "Exemplo recuperado do mesmo cargo e período",
      ),
    );
  if (data.trace?.rewritten)
    notes.push(
      data.trace.rewritten +
        " " +
        L("activities rewritten", "atividades reescritas"),
    );
  if (a.added || a.omitted)
    notes.push(
      L("Examples added / omitted", "Exemplos adicionados / omitidos") +
        " · " +
        a.added +
        " / " +
        a.omitted,
    );
  if (a.reordered) notes.push(L("Examples reordered", "Exemplos reordenados"));
  if (a.promoted.length)
    notes.push(
      L("Stronger evidence for ", "Mais destaque para ") +
        a.promoted.slice(0, 4).map(labelOf).join(", "),
    );
  if (!notes.length)
    notes.push(
      L(
        "No gains in individual criteria. Layout and the job title earn no points.",
        "Sem ganho nos critérios individuais. O layout e o título da vaga não dão pontos.",
      ),
    );
  return (
    '<p class="editDelta"><b>' +
    L("Generated draft", "Versão gerada") +
    "</b> · " +
    esc(notes.join(" · ")) +
    "</p>"
  );
}
function signalSummary(data) {
  if (!data.after.parts) return "";
  if (!data.after.total)
    return info(
      L(
        "No requirements recognized. Try adding field-specific terms to your filters.",
        "Nenhum requisito reconhecido. Adicione termos da sua área aos filtros.",
      ),
    );
  const parts = data.after.parts,
    labels = [
      L("Terms", "Termos"),
      L("In context", "Contexto"),
      L("Early examples", "Exemplos iniciais"),
      L("Focus", "Destaque"),
    ];
  const trials = data.trials || [];
  return `<div class="signals"><div class="signalParts">${Object.entries(parts)
    .map(
      ([key, value], i) =>
        `<div><small>${labels[i]}</small><strong>${value}%</strong><div class="fitRail"><i style="width:${value}%"></i></div></div>`,
    )
    .join("")}</div>
 ${gains(data)}${traceView(data)}${editSummary(data)}
 ${
   trials.length
     ? `<details class="trials"><summary>${L("Compared versions", "Versões comparadas")} · ${L("Source", "Fonte")} ${sourceName(data.version)} · ${data.focused ? L("Focused", "Focada") : L("Standard", "Padrão")} · ${trials.length} ${L("tests", "testes")}</summary>
 <p>${L("Main before tailoring", "Principal antes da adaptação")} ${displayScore(data.base)}${removeDoc(0)} · ${data.considered} ${L("sources", "fontes")} · ${data.distinct} ${L("distinct", "distintas")}</p>
 ${trials.map((trial) => `<div class="proofRow"><b>${sourceName(trial.version)}${removeDoc(trial.version)} · ${trial.repair ? L("Recheck", "Revisão") : trial.deep ? L("Focused", "Focada") : L("Standard", "Padrão")}</b><span>${trial.error ? esc(labelOf(trial.error)) : displayScore(trial.before) + " → " + displayScore(trial.score) + " · " + trial.proof + " " + L("with context", "com contexto")}</span></div>`).join("")}
 <small>${L("Tests reflect the generated files. The gauges reflect your current edits.", "Os testes usam os arquivos gerados. Os medidores acompanham sua edição atual.")}</small></details>`
     : ""
 }</div>`;
}
