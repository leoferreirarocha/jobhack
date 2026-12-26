// Shared presentation contracts for a selected listing, document and review queue.
function sourceHealth() {
  const all = state.boards,
    good = all.filter((b) => b.updated && !b.error).length;
  return `<button class="sourceCount ${good === all.length && good ? "" : "degraded"}" data-action="nav" data-id="sources"><span></span>${good}/${all.length} ${L("sources up to date", "fontes atualizadas")}${icon("chevron-right")}</button>`;
}
function contextBar(p) {
  const terms = [
    p.days ? p.days + L(" days", " dias") : "",
    p.companies ? "− " + p.companies : "",
    p.strict ? L("Strict location", "Local exato") : "",
    p.newOnly ? L("Today", "Hoje") : "",
    p.untracked ? L("Untracked", "Sem acompanhamento") : "",
    p.affinityMode && p.affinityMode !== "equipped"
      ? modesOfFit()[p.affinityMode]
      : "",
    ...p.kinds,
    ...p.modes,
    ...p.levels,
    p.required,
    p.minMatch ? ">= " + p.minMatch + "%" : "",
    p.paid ? t("Pay disclosed") : "",
    p.omit ? "− " + p.omit : "",
    p.CLT ? "CLT " + p.CLT : "",
    p.PJ ? "PJ " + p.PJ : "",
  ].filter(Boolean);
  return terms.length
    ? `<div class="contextFilters">${terms.map((s) => badge(labelOf(s))).join("")}${btn("filters", t("Filters"), "", "text")}${btn("clear", t("Clear filters"), "", "text")}${cutSummary(result)}</div>`
    : "";
}
function matchSummary(j) {
  const n = j.sourceNum ?? equipped;
  const selected = j.languageMissing
    ? L("No base in listing language", "Sem base no idioma da vaga")
    : modesOfFit()[state.profile.affinityMode || "equipped"];
  return [
    selected,
    sourceName(n),
    languageOf(n)?.toUpperCase(),
    (j.common || []).length +
      "/" +
      ((j.common || []).length + (j.gaps || []).length) +
      " " +
      L("terms", "termos"),
  ]
    .filter(Boolean)
    .join(" · ");
}
function duplicateComparison(j) {
  const d = j.duplicate;
  if (!d || d.exact) return "";
  return `<section class="inlineReview"><b>${L("Compare processes", "Compare os processos")}</b>
 <p>${esc([d.company, d.title, d.location, d.status, d.recorded?.slice(0, 10)].filter(Boolean).join(" · "))}</p>
 <p>${esc([j.company, j.title, j.location].filter(Boolean).join(" · "))}</p>
 ${d.url ? link(d.url, L("Previous listing", "Anúncio anterior")) : ""} ${btn("distinct", L("Different hiring processes", "São processos diferentes"), "", "", "" + j.id)}</section>`;
}
function cvReview(d) {
  const labels = d.reviewSkills || [];
  if (!labels.length) return "";
  return `<details class="inlineReview"><summary>${L("In the PDF · review before sending", "No PDF · revise antes de enviar")} · ${labels.length}</summary>
 <p>${L("These skills came from the listing. Remove any that do not apply in the editor. Confirm only the ones you want to keep in your local profile.", "Estas habilidades vieram da vaga. Remova no editor as que não se aplicam. Confirme apenas as que deseja guardar no perfil local.")}</p>
 <div class="chips">${labels.map((s, i) => `<label><input type="checkbox" data-skill="${i}"> ${esc(s)}</label>`).join("")}</div>
 <button id="confirmSkills" type="button">${L("Confirm selected skills", "Confirmar selecionadas")}</button></details>`;
}
function setupEditor(d) {
  const editor = $(".draftDesk"),
    field = $("#draft"),
    button = $("#confirmSkills");
  const equipment = state.kit.filter((i) => i.on);
  if (equipment.length) {
    const region = document.createElement("details");
    region.className = "inlineReview";
    const refresh = () => {
      const text = normalizeWords(field.value);
      region.innerHTML = `<summary>${L("Equipment in PDF text", "Equipamentos no texto do PDF")}</summary>${equipment.map((i) => `<p>${esc(i.name)} · ${text.includes(normalizeWords(i.name)) ? L("Name included", "Nome incluído") : L("Name absent", "Nome ausente")}</p>`).join("")}`;
    };
    field.addEventListener("input", refresh);
    refresh();
    editor.querySelector(".downloadName").after(region);
  }
  if (button)
    button.onclick = async () => {
      const nodes = [...editor.querySelectorAll("[data-skill]:checked")];
      if (!nodes.length) return;
      try {
        const names = nodes.map(
          (el) => d.reviewSkills[Number(el.dataset.skill)],
        );
        const updated = await api("confirmSkills", {
          skills: names,
          text: field.value,
          language: d.docLang,
        });
        state.expertise = updated.profile;
        if (!field.isConnected) return;
        field.value = updated.text;
        d.autoSkills = (d.autoSkills || []).filter((k) => !names.includes(k));
        field.dataset.autoSkills = JSON.stringify(d.autoSkills);
        if (d.analysis?.trace)
          d.analysis.trace.postingSkills = (
            d.analysis.trace.postingSkills || []
          ).filter((k) => !names.includes(k));
        field.dispatchEvent(new Event("input", { bubbles: true }));
        for (const el of nodes) el.closest("label").remove();
        const count = editor.querySelectorAll("[data-skill]").length;
        if (!count) button.closest("details").remove();
        else
          button.closest("details").querySelector("summary").textContent =
            L(
              "In the PDF · review before sending",
              "No PDF · revise antes de enviar",
            ) +
            " · " +
            count;
        toast(
          L(
            "Skills confirmed. Save the revised version.",
            "Competências confirmadas. Salve a versão revisada.",
          ),
        );
      } catch (e) {
        fail(e);
      }
    };
  for (const tab of editor.querySelectorAll("[data-pane]")) {
    tab.onclick = () => {
      const mode = tab.dataset.pane;
      editor.dataset.layout = mode;
      if ($("#original").hidden === (mode === "compare")) switchDiff();
      for (const other of editor.querySelectorAll("[data-pane]"))
        other.setAttribute("aria-pressed", other === tab);
      if (mode !== "compare") {
        const panel = mode === "pdf" ? $("#paper-draft") : field;
        panel.scrollIntoView({ block: "center" });
        if (panel === field) field.focus({ preventScroll: true });
      }
    };
  }
}
function cutSummary(r) {
  const labels = {
    role: L("Role", "Cargo"),
    tracked: L("Already tracked", "Acompanhadas"),
    company: L("Employer", "Empresa"),
    age: L("Posting date", "Data da vaga"),
    location: L("Location", "Local"),
    type: L("Level or contract", "Nível ou contrato"),
    salary: L("Salary", "Remuneração"),
    terms: L("Required terms", "Termos exigidos"),
    duplicate: L("Duplicates", "Duplicatas"),
    match: L("Minimum fit", "Aderência mínima"),
  };
  const cuts = Object.entries(r.cuts || {});
  if (!cuts.length) return "";
  const accepted = r.eligible ?? r.items?.length ?? 0;
  let left = cuts.reduce((n, [, x]) => n + x.count, accepted);
  const total = left;
  const rows = cuts.map(([k, x]) => {
    return `<details><summary>${labels[k]} · −${x.count}</summary>${x.examples.map(([id, title, company]) => btn("detail", company + " · " + title, "", "text", id)).join("")}</details>`;
  });
  return `<details class="cutSummary"><summary>${L("First exclusion per listing", "Primeiro motivo de exclusão")} · ${total} → ${accepted}</summary>${rows.join("")}</details>`;
}
function reportSummary(r) {
  const counts = new Map();
  for (const row of r.rows) {
    const reason = row.reason || L("Ready", "Pronta");
    counts.set(reason, (counts.get(reason) || 0) + 1);
  }
  return `<div class="inlineReview"><h3>${L("Application funnel", "Funil de candidaturas")}</h3>
 ${cutSummary(r)}<p>${r.scanned} ${L("checked", "examinadas")} · ${r.errors?.length || 0} ${L("errors", "erros")} · ${r.rows.filter((x) => /duplicata|registrad/i.test(x.reason || "")).length} ${L("duplicates or prior records", "duplicatas ou registros prévios")} · ${r.rows.filter((x) => x.analysis).length} ${L("document checks", "análises de documento")}</p>
 <p>${Math.max(0, r.scanned - (r.eligible ?? r.rows.length))} ${L("outside the filters", "fora dos filtros")} · ${r.eligible ?? r.rows.length} ${L("matched", "compatíveis")} · ${r.sent} ${L("accepted by server", "aceitas pelo servidor")}</p>
 ${[...counts]
   .sort((a, b) => b[1] - a[1])
   .map(
     ([reason, n]) =>
       `<details><summary>${n} · ${esc(labelOf(reason))}</summary>${r.rows
         .filter((x) => (x.reason || L("Ready", "Pronta")) === reason)
         .map((x) =>
           btn("detail", x.company + " · " + x.title, "", "text", x.id),
         )
         .join("")}</details>`,
   )
   .join("")}
 ${btn("queue", L("Review outstanding jobs", "Revisar pendências"), "send")}</div>`;
}
function pilotSummary() {
  const plan = state.plan;
  const count = tracked.items.filter((j) => j.status === "Salva").length;
  return `<section class="inlineReview pilotSummary"><b>${L("LinkedIn requires your submission. Application portals run in the Automation Center.", "O LinkedIn exige que você conclua o envio. Os portais são executados no Automation Center.")}</b>
 <p>${L("This plan sends only to approved email addresses.", "Esta rotina envia somente para e-mails autorizados.")} · ${count} ${L("saved", "salvas")}</p>
 <p>${esc(state.subscribed.roles || t("All roles"))} · ${esc(state.subscribed.place || t("All locations"))} · ${plan.cadence === "off" ? L("Schedule off", "Agenda desativada") : esc(labelOf(plan.cadence) + " " + plan.time)} · ${plan.send ? esc(plan.domains) : L("Sending off", "Envio inativo")}</p>
 <small>${state.boards.length} ${L("sources", "fontes")} · ${sourceName(plan.sourceVersion || 0)} · ${L("Next planned run", "Próxima execução prevista")} · ${esc(nextRun(plan))}</small>
 <div id="queueCounts" aria-live="polite">${L("Checking local queue…", "Conferindo fila local…")}</div>
 <p id="planChanges" role="status" hidden>${L("Unsaved changes. Simulation and execution still use the saved settings.", "Alterações não salvas. A simulação e a execução ainda usam o plano salvo.")}</p></section>`;
}
function marketSample() {
  const a = result.items,
    byId = new Map(a.map((j) => [j.id, j]));
  const dates = a
    .map((j) => j.date || j.firstSeen)
    .filter(Boolean)
    .sort();
  const active = a.filter((j) => j.company && j.company !== "—");
  const sectors = new Map(),
    dictionary = sectorDictionary();
  for (const job of a) {
    const group = sectorOf(job, dictionary);
    sectors.set(group, (sectors.get(group) || 0) + 1);
  }
  const reg = professions();
  return `<div class="contextFilters">${badge(new Set(active.map((j) => j.company)).size + L(" employers", " empresas"))}${badge(byId.size + L(" unique listings", " vagas distintas"))}${badge(state.boards.filter((b) => b.error).length + L(" source failures", " fontes com erro"))}${dates.length ? badge(dates[0].slice(0, 10) + " – " + dates.at(-1).slice(0, 10)) : ""}</div>
 <details class="inlineReview"><summary>${L("Estimated fields and sample jobs", "Áreas estimadas e exemplos da amostra")}</summary>
 <div class="chips">${[...sectors].map(([s, n]) => badge((reg[s]?.name || L("Other", "Outras")) + " · " + n)).join("")}</div>
 <small>${L("Classification uses wording in the listing. Titles and ambiguous mentions are counted separately.", "Classificação pela redação do anúncio. Títulos e menções ambíguas entram em outros contextos.")}</small>
 ${Object.entries(result.sample || {})
   .map(
     ([k, s]) =>
       `<details><summary>${esc(k)} · ${s.required} ${L("required", "obrigatório")} · ${s.preferred} ${L("preferred", "diferencial")} · ${s.other} ${L("other", "outros")}</summary>${
         s.examples
           .map((id) => byId.get(id))
           .filter(Boolean)
           .map((j) =>
             btn("detail", j.company + " · " + j.title, "", "text", j.id),
           )
           .join("") || "—"
       }</details>`,
   )
   .join("")}</details>`;
}
function focusQuest() {
  const next = journey().find(([k]) => !state.progress.today.includes(k));
  return `<section class="focusQuest"><small>${L("Next action", "Próxima ação")}</small>${next ? btn("map-step", next[1], "arrow-right", "text", next[0]) : btn("player", L("Day complete", "Dia concluído"), "star", "text")}</section>`;
}
function rememberImportQueue() {
  try {
    sessionStorage.setItem(
      "jobhack-imports",
      JSON.stringify([...imports.values()].slice(-16)),
    );
  } catch {}
}
function restoreImportQueue() {
  try {
    for (const item of JSON.parse(
      sessionStorage.getItem("jobhack-imports") || "[]",
    )) {
      if (item.state === "wait") {
        const saved = tracked.items.find((j) => j.url === item.url);
        Object.assign(
          item,
          saved
            ? { state: "done", job: saved }
            : {
                state: "failed",
                error: L(
                  "Interrupted. Check My jobs before retrying.",
                  "Importação interrompida. Verifique Minhas vagas antes de repetir.",
                ),
              },
        );
      }
      imports.set(item.id, item);
    }
    if (imports.size) drawImports();
  } catch {}
}
function reviewFilename(d) {
  return `<details class="downloadName"><summary>${L("PDF filename", "Nome do PDF")}</summary><input id="filename" maxlength="140" aria-label="${L("PDF filename", "Nome do PDF")}"></details>`;
}
function workflowMount() {
  const form = $("#plan");
  if (form && !form.dataset.monitor) {
    form.dataset.monitor = "yes";
    const box = $("#queueCounts");
    form.addEventListener("input", (e) => {
      $("#planChanges").hidden = false;
      if (e.target.name !== "approved") form.elements.approved.checked = false;
    });
    if (box)
      loadQueue()
        .then((q) => {
          if (!box.isConnected) return;
          const manual = q.rows.filter((r) => queueKey(r) === "portal").length;
          const ready = q.rows.filter((r) => queueKey(r) === "ready").length;
          box.innerHTML = `<div class="chips">${badge(manual + L(" manual", " manuais"))}${badge(ready + L(" eligible for email", " aptas por e-mail"))}${badge(q.rows.length - ready - manual + L(" blocked", " bloqueadas"))}</div>`;
        })
        .catch(
          () =>
            (box.textContent = L(
              "Open the queue to retry.",
              "Abra a fila para tentar novamente.",
            )),
        );
  }
  document
    .querySelectorAll(".presetRow [data-action=performance]")
    .forEach((el) =>
      el.setAttribute(
        "aria-pressed",
        el.dataset.id === state.settings.performance,
      ),
    );
}

async function hydrateCards(page, items) {
  const list = items.filter((j) => j.deferred);
  for (let i = 0; i < list.length; i += 96) {
    const batch = list.slice(i, i + 96);
    const more = await api("searchPage", {
      cursor: page.cursor,
      ids: batch.map((j) => j.id),
    });
    if (more.expired || more.items.length !== batch.length)
      throw Error(
        L(
          "Results changed. Run this search again.",
          "Os resultados mudaram. Repita a busca.",
        ),
      );
    more.items.forEach((j, n) => {
      if (batch[n].id !== j.id)
        throw Error(t("Could not complete the operation."));
      Object.assign(batch[n], j, { deferred: false });
    });
  }
}

function careerActions() {
  if (!state.settings.game) return "";
  return `<div class="actions">${btn("map-open", L("Career map", "Mapa profissional"), "map-pin")}${btn("city", L("Explore city", "Explorar cidade"), "compass")}${btn("tree", L("Skills", "Habilidades"), "star", "treeBtn")}${btn("practice", L("Practice", "Praticar"), "trophy")}${btn("tool-edit", L("Record project", "Registrar projeto"), "plus", "", "project")}</div><small>${L("XP measures activity. Skills need your confirmation. Check the PDF to see the evidence included.", "XP mede atividade. Competências dependem da sua confirmação. Confira no PDF as evidências incluídas.")}</small>`;
}
function sectorDictionary() {
  return Object.values(professions())
    .filter((p) => p.id !== "general")
    .map((p) => ({
      ...p,
      keys: [p.roles, p.hints]
        .join(",")
        .split(",")
        .map(normalizeWords)
        .filter((k) => k.length > 2),
    }));
}
function sectorOf(j, dictionary) {
  const title = " " + normalizeWords(j.title) + " ";
  let hit = 0,
    key = "general";
  for (const p of dictionary) {
    const n = p.keys.reduce(
      (a, k) => a + (title.includes(" " + k + " ") ? k.length : 0),
      0,
    );
    if (n > hit) {
      key = p.id;
      hit = n;
    }
  }
  return key === "general" ? fieldCase(j) || key : key;
}
function specialtyPanel() {
  const active = activePack(),
    dict = sectorDictionary(),
    groups = new Map();
  for (const j of result.items) {
    const key = sectorOf(j, dict);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(j);
  }
  const entries =
    heroKey() && !dict.some((x) => x.id === active.id)
      ? [active, ...dict]
      : dict;
  modal(
    L("Search by profession", "Busca por profissão"),
    `<div class="stack"><p>${L("Coverage in this search, estimated from job titles. Verify formal credentials in each listing.", "Cobertura estimada pelos títulos da busca atual. Confira os requisitos formais em cada anúncio.")}</p>${entries
      .sort((a, b) => Number(b.id === active.id) - Number(a.id === active.id))
      .map((p) => {
        const jobs = groups.get(p.id) || [],
          sources = new Set(jobs.filter((j) => !j.stale).map((j) => j.source));
        return `<details class="inlineReview" ${p.id === active.id ? "open" : ""}><summary>${esc(p.name)} · ${jobs.length} ${L("jobs", "vagas")} · ${sources.size} ${L("active sources", "fontes ativas")}</summary>
   <p>${esc(p.roles)}</p><small>${esc(p.hints || "")}</small><p>${esc([...sources].slice(0, 12).join(", "))}</p>
   ${
     jobs.some((j) => j.credentialMention)
       ? `<p>${L("Credentials mentioned in listings", "Formação e registros mencionados em anúncios")}</p>${jobs
           .filter((j) => j.credentialMention)
           .slice(0, 6)
           .map((j) =>
             btn(
               "detail",
               j.credentialMention + " · " + j.company,
               "",
               "text",
               j.id,
             ),
           )
           .join("")}`
       : ""
   }
   ${btn("suggest", L("Search these roles", "Buscar estes cargos"), "search", "primary", p.roles)}
   ${p.units.map((u) => btn("suggest", u.title, "", "text", u.title)).join("")}</details>`;
      })
      .join("")}</div>`,
  );
}
function contactContext(j) {
  if (!j.contacts?.length) return "";
  return `<div class="inlineReview">${j.contacts
    .map((c) => {
      const ref =
        (j.text || "").split(/\r?\n/).find((s) => s.includes(c)) ||
        j.contactContext?.[c] ||
        "";
      const index = Math.max(0, ref.indexOf(c) - 90);
      const role =
        /recruiter|talent acquisition|recrutador|hiring manager/i.test(ref)
          ? L("Recruiting mentioned", "Recrutamento citado")
          : c.includes("@")
            ? L("Public channel", "Canal público")
            : L("Person mentioned", "Pessoa citada");
      return `<p>${esc(role)} · ${c.startsWith("https:") ? link(c, t("Listed profile")) : esc(c)}</p><small>${ref ? esc(ref.slice(index, index + 210)) : L("Connection unverified", "Vínculo não verificado")}</small>`;
    })
    .join(
      "",
    )}${j.url ? link(j.url, L("Check original source", "Conferir anúncio original")) : ""}</div>`;
}
function companyTrail(company) {
  const same = (x) =>
    company &&
    company !== "—" &&
    normalizeWords(x.company) === normalizeWords(company);
  return `<details class="inlineReview"><summary>${L("Company timeline and next steps", "Histórico e próximos passos na empresa")}</summary>${tracked.items
    .filter(same)
    .map((j) =>
      btn(
        "detail",
        [j.title, labelOf(j.status), j.follow].filter(Boolean).join(" · "),
        "",
        "text",
        j.id,
      ),
    )
    .join("")}
 ${toolCards("person")
   .filter(same)
   .map(
     (c) =>
       `<p>${btn("quest-log", c.name, "calendar-days", "", c.id)} ${esc(c.due || "")}</p>${(
         c.history || []
       )
         .slice(-4)
         .reverse()
         .map(
           (h) =>
             `<small>${esc(h.day + " · " + eventNames()[h.kind] + " · " + h.note)}</small>`,
         )
         .join("")}`,
   )
   .join("")}</details>`;
}

function nextRun(plan) {
  if (!plan.cadence || plan.cadence === "off")
    return L("Manual only", "Somente manual");
  const clock = new Date(),
    dt = new Date(),
    [h, m] = plan.time.split(":").map(Number);
  dt.setHours(h, m, 0, 0);
  if (plan.cadence === "weekly") {
    const idx = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"].indexOf(
      plan.day,
    );
    dt.setDate(dt.getDate() + ((idx - dt.getDay() + 7) % 7));
    if (dt <= clock) dt.setDate(dt.getDate() + 7);
  } else if (plan.cadence === "hours") {
    const step = Math.max(1, +plan.interval || 1);
    while (dt <= clock) dt.setHours(dt.getHours() + step);
  } else if (dt <= clock) dt.setDate(dt.getDate() + 1);
  return dt.toLocaleString(lang === "pt" ? "pt-BR" : "en-US", {
    dateStyle: "short",
    timeStyle: "short",
  });
}
