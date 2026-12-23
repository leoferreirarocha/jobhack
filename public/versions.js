// PDF images only live in memory. Render after typing pauses and reject stale replies.
const renders = new WeakMap();
function splitEditor(field, id) {
  return `<div class="sheetEdit"><div class="writing">${field}<div class="editingBar"><span id="words-${id}"></span>${id === "draft" ? '<span id="savedNote" role="status"></span>' : ""}</div></div>
 <div class="paper" id="paper-${id}"><div class="heading"><strong>${L("Live PDF", "PDF ao vivo")}</strong>${btn("zoomPaper", "125%", "search", "text", id)}</div><div class="sheet" tabindex="0" role="region" aria-label="${L("PDF pages", "Páginas do PDF")}"></div>
 <div class="pageInfo"><small role="status"></small><span class="pageTip" hidden>${L("Consider a shorter version", "Considere encurtar o texto")}</span></div></div></div>`;
}
function paperStatus(count) {
  const unit = count === 1 ? L("page", "página") : L("pages", "páginas");
  return `A4 · ${count} ${unit} · ${L("text verified", "texto verificado")}`;
}
function refreshPaper(id, delay = 310) {
  const field = $("#" + id),
    panel = $("#paper-" + id);
  if (!field || !panel) return;
  const old = renders.get(field);
  clearTimeout(old?.timer);
  old?.controller.abort();
  old?.observer?.disconnect();
  const task = { controller: new AbortController() };
  renders.set(field, task);
  const message = panel.querySelector("small"),
    sheet = panel.querySelector(".sheet"),
    tip = panel.querySelector(".pageTip"),
    value = field.value.trim();
  $("#words-" + id).textContent =
    (value ? value.split(/\s+/).length : 0) + L(" words", " palavras");
  if (id === "draft") {
    $("#savedNote").textContent = "";
    if ($("#editReceipt")) $("#editReceipt").textContent = "";
  }
  panel.dataset.state = value ? "working" : "empty";
  tip.hidden = true;
  message.textContent = value
    ? L("Rendering…", "Renderizando…")
    : L("Add text to see the page.", "Digite para ver a página.");
  if (!value) {
    sheet.replaceChildren();
    delete panel.dataset.pages;
    return;
  }
  task.timer = setTimeout(async () => {
    const fresh = () => field.isConnected && renders.get(field) === task;
    let style;
    async function renderBatch(start) {
      const response = await fetch("/api/pages", {
        method: "POST",
        headers: { "X-JobHack": token },
        body: JSON.stringify({ text: value, style, start }),
        signal: task.controller.signal,
      });
      if (!response.ok) throw new Error(labelOf((await response.json()).error));
      const { images, count } = await response.json();
      if (!fresh()) return;
      const pages = await Promise.all(
        images.map(async (data, i) => {
          const img = new Image();
          img.alt =
            L("PDF page ", "Página do PDF ") +
            (start + i + 1) +
            L(" of ", " de ") +
            count;
          const bytes = Uint8Array.from(atob(data), (c) => c.charCodeAt(0));
          const url = URL.createObjectURL(
            new Blob([bytes], { type: "image/png" }),
          );
          try {
            img.src = url;
            await img.decode();
          } finally {
            URL.revokeObjectURL(url);
          }
          return img;
        }),
      );
      if (!fresh()) return;
      if (!start) {
        const y = sheet.scrollTop,
          x = sheet.scrollLeft;
        const slots = Array.from({ length: count }, (_, i) => {
          const slot = document.createElement("div");
          slot.className = "pdfPage";
          slot.dataset.page = i + 1;
          if (pages[i]) slot.append(pages[i]);
          return slot;
        });
        sheet.replaceChildren(...slots);
        sheet.scrollTop = y;
        sheet.scrollLeft = x;
        panel.dataset.pages = count;
        panel.dataset.state = "ok";
        message.textContent = paperStatus(count);
        tip.hidden = count === 1;
        if (count > pages.length) {
          // Page images are fetched in small windows, including after a jump to the end.
          const requested = new Set();
          task.observer = new IntersectionObserver(
            (entries) => {
              for (const e of entries) {
                if (!fresh() || !e.isIntersecting) continue;
                task.observer.unobserve(e.target);
                const offset =
                  Math.floor(
                    (Number(e.target.dataset.page) - 1) / pages.length,
                  ) * pages.length;
                if (requested.has(offset)) continue;
                requested.add(offset);
                renderBatch(offset).catch((err) => {
                  if (fresh()) message.textContent = err.message;
                });
              }
            },
            { root: sheet, rootMargin: "150px" },
          );
          slots
            .slice(pages.length)
            .forEach((slot) => task.observer.observe(slot));
        }
      } else {
        pages.forEach((img, i) =>
          sheet.children[start + i].replaceChildren(img),
        );
      }
    }
    try {
      await saveStyle;
      if (!fresh()) return;
      style = activeStyle(id);
      await renderBatch(0);
    } catch (err) {
      if (!fresh()) return;
      panel.dataset.state = "error";
      sheet.replaceChildren();
      delete panel.dataset.pages;
      message.textContent = err.message;
    }
  }, delay);
}
document.addEventListener("input", (e) => {
  if (["cvText", "draft"].includes(e.target.id)) refreshPaper(e.target.id);
});
function editorDraft(d, job, title, notes = "") {
  const sourceJob = activeJob?.id === job;
  const compact = d.analysis?.strategy === "skills";
  const breakdown = d.analysis
    ? `<section id="fitResult">${fitDisplay(d.analysis)}</section>`
    : "";
  modal(
    title,
    `<div class="stack workbench draftDesk">${languageHint(d.postingLang, d.docLang)}
    <div class="deskTools">
      ${sourceJob ? btn("brief-back", L("Back to job", "Voltar à vaga"), "arrow-left", "text", job) : ""}
      <button type="button" data-pane="split" aria-pressed="true">${L("Edit", "Editar")}</button>
     <button type="button" data-pane="compare">${L("Compare", "Comparar")}</button>
     <button type="button" data-pane="pdf">PDF</button>

      ${job ? btn("saveVersion", L("Save version", "Salvar versão"), "bookmark") : ""}
      ${btn("pdf", t("Download PDF"), "download", "primary")}
    </div>
    <small role="status" id="editReceipt"></small>${notes}${reviewFilename(d)}${cvReview(d)}
    ${compact ? breakdown : ""}
 ${splitEditor(`<label>${L("Review and edit", "Revise e edite")}<textarea id="draft" data-role="${esc(title)}" data-auto-skills="${esc(JSON.stringify(d.autoSkills || []))}" data-version-job="${esc(job)}" data-style="${esc(JSON.stringify(d.style))}" rows="18" maxlength="65000">${esc(d.text)}</textarea></label>`, "draft")}
 <div class="actions mainTools">
  ${btn("audit", L("Check PDF", "Verificar PDF"), "list-checks", "text", "draft")}
  ${job ? btn("versions", L("History", "Histórico"), "calendar-days", "text", job) : ""}
  ${btn("previewPdf", L("Open PDF", "Abrir PDF"), "file-text", "text", "draft")}
  ${btn("txt", L("Download TXT", "Baixar TXT"), "download", "text")}
 </div>
 <section id="original" hidden class="difference">
 <div class="heading"><b class="diffCount" role="status"></b><label><input type="checkbox" checked> ${L("Changes only", "Só alterações")}</label></div>
 <div class="splitRow splitHeader"><div>${L("Source", "Origem")} · ${sourceName(d.analysis?.reference ?? 0)} ${removeDoc(d.analysis?.reference ?? 0)}</div><div>${L("Current draft", "Versão atual")}</div></div>
 <div class="splitRows" tabindex="0"></div>
 <details><summary>${L("Original text", "Texto de origem")}</summary><div class="rawSource pre">${esc(d.referenceText ?? state.resume)}</div></details>
 </section>
 <div id="audit-draft"></div>
 ${!compact ? breakdown : ""}
 <small>${job ? L("PDF downloads also save a private copy. Autopilot uses your saved plan.", "Baixar o PDF também guarda uma cópia privada. O piloto usa a rotina salva.") : ""}</small>
 </div>`,
  );
  workspaceRoutes.enter("edit", job, { d, title, notes });
  setupEditor(d);
  const nameInput = $("#filename");
  api("fileName", { text: d.text, title })
    .then((r) => {
      if (!nameInput.value) nameInput.value = r.name;
    })
    .catch(() => {});
  const toolbar = $(".deskTools");
  const topBar = dialog.querySelector(".top");
  const alignToolbar = () =>
    toolbar.style.setProperty(
      "--editor-head",
      Math.ceil(topBar.getBoundingClientRect().height) + "px",
    );
  const sizing = new ResizeObserver(alignToolbar);
  sizing.observe(topBar);
  alignToolbar();
  stopBookMotion = () => {
    sizing.disconnect();
    stopBookMotion = () => {};
  };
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
    autoSkills: JSON.parse(field.dataset.autoSkills || "[]"),
  });
  if (exporting) await originalFile(out.num, $("#filename")?.value);
  await refreshDeck();
  if (!field.isConnected) return;
  field.defaultValue = text;
  workspaceRoutes.saved(field.dataset.versionJob);
  const receipt = $("#editReceipt");
  if (receipt)
    receipt.textContent =
      L("Saved locally", "Salvo neste PC") + " · #" + out.num;
  if ($("#savedNote") && field.value === text)
    $("#savedNote").innerHTML =
      L("Saved locally · #", "Salvo neste PC · #") +
      out.num +
      removeDoc(out.num);
  state.progress = (await api("progress")).progress;
  refreshHud();
  progressFeedback();
}
async function originalFile(num, override = "") {
  const [blob, file] = await Promise.all([
    api("archivePdf", { num }),
    api("fileName", { num }),
  ]);
  const clean = override
    .trim()
    .replace(/[\\/:*?"<>|\x00-\x1f\u202a-\u202e\u2066-\u2069]/g, " ")
    .replace(/\.pdf$/i, "")
    .replace(/[ .]+$/g, "");
  download(blob, clean ? clean + ".pdf" : file.name);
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
  workspaceRoutes.remember();
  const r = await api("versions", { id, before });
  modal(
    L("Resume history", "Histórico de currículos"),
    `<div class="stack" id="versions" data-key="${esc(id)}">${workspaceRoutes.restore(id)}
 <small>${L("Saved versions, PDF downloads and application emails. Deleting a file keeps delivery records intact.", "Versões salvas, PDFs baixados e candidaturas por e-mail. Apagar o arquivo preserva o registro de envio.")}</small>
 ${id ? btn("versions", L("Show all roles", "Ver todas as vagas"), "file-text") : ""}
 ${
   r.items
     .map(
       (
         v,
       ) => `<article class="panel stack versionRow"><div class="heading"><b>${esc(v.title)}</b>${badge(originLabel(v.origin), v.origin === "accepted" ? "good" : "")}</div>
 <small>${esc(v.company)} · ${esc(languageOf(v.num)?.toUpperCase() || "—")} · ${esc(new Date(v.created).toLocaleString(lang === "pt" ? "pt-BR" : "en-US"))} · #${v.num}</small>
 <div class="actions">${btn("originalFile", L("Original PDF", "PDF original"), "download", "primary", v.num)}${btn("restore", L("Edit a copy", "Editar cópia"), "file-text", "", v.num)}${!id ? btn("versions", L("Only this job", "Só esta vaga"), "bookmark", "", v.job) : ""}${removeDoc(v.num, true)}</div></article>`,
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
  const v = await api("version", { num, editCopy: true });
  editorDraft(
    {
      text: v.body,
      style: v.style,
      autoSkills: v.autoSkills,
      reviewSkills: v.autoSkills,
    },
    v.job,
    v.title,
    `<small>${esc(v.company)} · ${v.postingSnapshot ? `<details><summary>${L("Original posting", "Vaga na criação")}</summary><p class="pre">${esc(v.postingSnapshot.text)}</p></details>` : ""}${L("Editing a copy of", "Editando cópia de")} #${v.num}${removeDoc(v.num)}</small>`,
  );
}
