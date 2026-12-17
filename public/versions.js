// PDF images only live in memory. Render after typing pauses and reject stale replies.
const renders = new WeakMap();
function splitEditor(field, id) {
  return `<div class="sheetEdit"><div class="writing">${field}<div class="editingBar"><span id="words-${id}"></span>${id === "draft" ? '<span id="savedNote" role="status"></span>' : ""}</div></div>
 <div class="paper" id="paper-${id}"><div class="heading"><strong>${L("Live PDF", "PDF ao vivo")}</strong>${btn("zoomPaper", "125%", "search", "text", id)}</div><div class="sheet"><img hidden alt="${L("Preview of the exported page", "Prévia da página exportada")}"></div>
 <small role="status"></small></div></div>`;
}
function refreshPaper(id, delay = 310) {
  const field = $("#" + id),
    panel = $("#paper-" + id);
  if (!field || !panel) return;
  const old = renders.get(field);
  clearTimeout(old?.timer);
  old?.controller.abort();
  const task = { controller: new AbortController() };
  renders.set(field, task);
  const message = panel.querySelector("small"),
    img = panel.querySelector("img"),
    value = field.value.trim();
  $("#words-" + id).textContent =
    (value ? value.split(/\s+/).length : 0) + L(" words", " palavras");
  if (id === "draft") $("#savedNote").textContent = "";
  panel.dataset.state = value ? "working" : "empty";
  img.hidden = true;
  message.textContent = value
    ? L("Rendering…", "Renderizando…")
    : L("Add text to see the page.", "Digite para ver a página.");
  if (!value) return;
  task.timer = setTimeout(async () => {
    const fresh = () => field.isConnected && renders.get(field) === task;
    try {
      await saveStyle;
      if (!fresh()) return;
      const response = await fetch("/api/raster", {
        method: "POST",
        headers: { "X-JobHack": token },
        body: JSON.stringify({ text: value, style: activeStyle(id) }),
        signal: task.controller.signal,
      });
      if (!response.ok) throw new Error(labelOf((await response.json()).error));
      const blob = await response.blob();
      if (!fresh()) return;
      const src = URL.createObjectURL(blob);
      try {
        img.src = src;
        await img.decode();
      } finally {
        URL.revokeObjectURL(src);
      }
      if (!fresh()) return;
      img.hidden = false;
      panel.dataset.state = "ok";
      message.textContent = L(
        "A4 · 1 page · text verified",
        "A4 · 1 página · texto verificado",
      );
    } catch (err) {
      if (!fresh()) return;
      panel.dataset.state = "error";
      message.textContent = err.message;
    }
  }, delay);
}
document.addEventListener("input", (e) => {
  if (["cvText", "draft"].includes(e.target.id)) refreshPaper(e.target.id);
});
function editorDraft(d, job, title, notes = "") {
  modal(
    title,
    `<div class="stack workbench">
 ${notes}
 ${d.analysis ? `<section id="fitResult">${fitDisplay(d.analysis)}</section>` : ""}
 ${splitEditor(`<label>${L("Review and edit", "Revise e edite")}<textarea id="draft" data-version-job="${esc(job)}" data-style="${esc(JSON.stringify(d.style))}" rows="18" maxlength="65000">${esc(d.text)}</textarea></label>`, "draft")}
 <div class="actions mainTools">${job ? btn("saveVersion", L("Save version", "Salvar versão"), "bookmark", "primary") : ""}${btn("pdf", t("Download PDF"), "download", job ? "" : "primary")}${btn("txt", L("Download TXT", "Baixar TXT"), "file-text")}${job ? btn("versions", L("History", "Histórico"), "book-open", "", job) : ""}${btn("original", L("Compare base", "Ver currículo base"), "book-open")}</div>
 <small>${job ? L("PDF downloads also save a private copy for this job. Autopilot follows its saved plan.", "Baixar o PDF também guarda uma cópia privada para esta vaga. A rotina usa o plano salvo.") : ""}</small>
 <div id="original" hidden class="pre">${esc(state.resume)}</div>${auditPanel("draft")}
 </div>`,
  );
  refreshPaper("draft", 0);
  if (d.analysis) {
    liveFit(d);
    playFX("book");
  }
}
async function snapshot(exporting = false) {
  const field = $("#draft"),
    text = field.value;
  const out = await api("saveVersion", {
    id: field.dataset.versionJob,
    style: activeStyle("draft"),
    text,
    download: exporting,
  });
  if (exporting) await originalFile(out.num);
  await refreshDeck();
  if (!field.isConnected) return;
  field.defaultValue = text;
  if ($("#savedNote") && field.value === text)
    $("#savedNote").textContent =
      L("Saved locally · #", "Salvo neste PC · #") + out.num;
  state.progress = (await api("progress")).progress;
  refreshHud();
  progressFeedback();
}
async function originalFile(num) {
  download(await api("archivePdf", { num }), "JobHack-" + num + ".pdf");
}
function originLabel(v) {
  return {
    pending: L("Check delivery", "Verifique o envio"),
    uncertain: L("Uncertain · check email", "Incerto · confira o e-mail"),
    accepted: L("Mail server accepted", "Aceito pelo servidor"),
    crafted: L("Crafted", "Criado"),
    save: L("Saved", "Salvo"),
    download: L("Exported", "Exportado"),
  }[v];
}
async function historyPanel(id = "", before = null) {
  if (!confirmDraftClose()) return;
  const r = await api("versions", { id, before });
  modal(
    L("Resume history", "Histórico de currículos"),
    `<div class="stack" id="versions" data-key="${esc(id)}">
 <small>${L("Saved versions, PDF downloads and application emails. Deleting a file keeps delivery records intact.", "Versões salvas, PDFs baixados e candidaturas por e-mail. Apagar o arquivo preserva o registro de envio.")}</small>
 ${id ? btn("versions", L("Show all roles", "Ver todas as vagas"), "file-text") : ""}
 ${
   r.items
     .map(
       (
         v,
       ) => `<article class="panel stack versionRow"><div class="heading"><b>${esc(v.title)}</b>${badge(originLabel(v.origin), v.origin === "accepted" ? "good" : "")}</div>
 <small>${esc(v.company)} · ${esc(new Date(v.created).toLocaleString(lang === "pt" ? "pt-BR" : "en-US"))} · #${v.num}</small>
 <div class="actions">${btn("originalFile", L("Original PDF", "PDF original"), "download", "primary", v.num)}${btn("restore", L("Edit a copy", "Editar cópia"), "file-text", "", v.num)}${!id ? btn("versions", L("Only this job", "Só esta vaga"), "bookmark", "", v.job) : ""}${btn("forgetVersion", t("Remove"), "trash-2", "danger", v.num)}</div></article>`,
     )
     .join("") ||
   empty(
     L("No saved versions yet", "Sem versões salvas"),
     L(
       "Open a listing and choose Tailor resume, then save a version.",
       "Abra uma vaga, adapte o currículo e salve uma versão.",
     ),
   )
 }
 ${r.more ? btn("older", L("Older versions", "Versões anteriores"), "chevron-down", "", r.items.at(-1).num) : ""}${before ? btn("versions", L("Most recent", "Mais recentes"), "", "", id) : ""}</div>`,
  );
}
async function restore(num) {
  const v = await api("version", { num });
  editorDraft(
    { text: v.body, style: v.style },
    v.job,
    v.title,
    `<small>${esc(v.company)} · ${L("Editing a copy of", "Editando cópia de")} #${v.num}</small>`,
  );
}
async function forgetVersion(num) {
  const fromHistory = $("#versions");
  const key = fromHistory?.dataset.key || "";
  const filter = $("#documentFilter")?.value || "";
  const record =
    cards.find((c) => c.num === Number(num)) || (await api("version", { num }));
  const approved =
    state.plan.smart &&
    [state.plan.sourceVersion, ...(state.plan.approvedIds || [])].includes(
      Number(num),
    );
  const note = approved
    ? L(
        "This pauses the plan that uses it. ",
        "Isso pausa os envios da rotina que usa esta versão. ",
      )
    : "";
  const title = docTitle(record) + " · " + stamp(record.created);
  if (
    !confirm(
      title +
        "\n\n" +
        L(
          "Permanently delete this version's PDF and text? ",
          "Excluir definitivamente o PDF e o texto desta versão? ",
        ) +
        note +
        L(
          "Your main resume and delivery history will stay intact.",
          "O currículo principal e o histórico de envios serão mantidos.",
        ),
    )
  )
    return;
  await api("forgetVersion", { num });
  await load();
  if (
    view === "explore" ||
    view === "track" ||
    view === "auto" ||
    (view === "cv" && $("#cvText")?.value === state.resume)
  )
    render();
  if (fromHistory) await historyPanel(key);
  else {
    await library();
    if ($("#documentFilter")) {
      $("#documentFilter").value = filter;
      filterDocuments();
    }
  }
}
