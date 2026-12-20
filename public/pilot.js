// Dispatch preview and private batch drafting. Sending remains in dispatch.js.
function pilotOption(p) {
  return `<div class="pilotOption">
 ${check("smart", L("Use the final PDF and its evidence for screening", "Avaliar o PDF final pelas evidências"), p.smart)}
 <p>${L("Saving this mode freezes a copy of your equipped resume and items. It generates a new PDF for every eligible email application and checks its weighted score, two shared terms and one supporting example before delivery.", "Salvar este modo fixa uma cópia do currículo e dos itens equipados. Cada candidatura elegível por e-mail recebe um PDF próprio. Antes do envio, a rotina verifica a nota ponderada, dois termos em comum e uma evidência com contexto.")}</p>
 <div class="chips">${badge(L("Current selection", "Seleção atual") + " · " + (equipped ? "#" + equipped : L("Base", "Base")) + " + " + state.kit.filter((x) => x.on).length)}${removeDoc(equipped)}${p.smart ? badge(L("Saved", "Salvo") + " · " + (p.sourceVersion ? "#" + p.sourceVersion : "Base") + " + " + p.itemCount, "good") + removeDoc(p.sourceVersion ?? 0) : ""}</div>
 <small>${L("This mode takes priority over the options below. Portal applications require manual review.", "Esse modo prevalece sobre as opções abaixo. Portais exigem revisão manual.")}</small></div>`;
}
async function smartPreview(id) {
  const j = await api("job", { id });
  if (j.partialIndex) await api("posting", { id });
  const sample = await api("preview", { id });
  modal(
    t("Preview with current settings"),
    `<div class="stack workbench">${languageHint(sample.postingLang, sample.docLang)}${sample.screening ? info(labelOf(sample.screening)) : ""}${sample.analysis ? fitDisplay(sample.analysis) : removeDoc(state.plan.sourceVersion ?? 0)}<div class="info pre">${esc(sample.message)}</div>
 ${splitEditor(`<label>${t("Resume the plan would use")}<textarea id="draft" data-auto-skills="${esc(JSON.stringify(sample.autoSkills || []))}" data-version-job="${esc(id)}" data-style="${esc(JSON.stringify(sample.style || {}))}" readonly rows="14">${esc(sample.text)}</textarea></label>`, "draft")}
 <div class="actions">${btn("pdf", t("Download PDF"), "download", "primary")}${btn("queue", L("Review queue", "Revisar fila"), "arrow-left")}</div></div>`,
  );
  refreshPaper("draft", 0);
}
function pilotHUD(q) {
  const n = q.rows.length,
    ready = q.rows.filter((r) => q.key(r) === "ready").length,
    portal = q.rows.filter((r) => q.key(r) === "portal").length;
  return `<div class="pilotHud"><div class="heading"><b>${L("Flight check", "Prévia da rotina")} · ${n}</b>${badge(q.enabled ? L("Authorized", "Autorizado") : L("Preview", "Prévia"))}</div>
 <div class="radarBar"><span style="flex:${ready}"></span><span style="flex:${portal}"></span><span style="flex:${n - ready - portal}"></span></div>
 <div class="heading"><small>${ready} ${L("eligible", "aptas")}</small><small>${portal} ${L("portals", "portais")}</small><small>${n - ready - portal} ${L("to review", "em revisão")}</small></div>
 ${state.resume && q.rows.some((x) => x.ticket || q.key(x) === "portal") ? btn("lab-batch", L("Prepare a set of PDFs", "Preparar lote de PDFs"), "file-text") : ""}</div>`;
}
function batchPanel() {
  const jobs = queueState.rows.filter(
    (x) => x.ticket || queueState.key(x) === "portal",
  );
  modal(
    L("Prepare applications", "Preparar candidaturas"),
    `<div class="stack">${info(L("Choose up to five listings. This creates private PDF drafts with your current equipment. No application or message is sent.", "Selecione até cinco vagas. Serão criados PDFs privados com os equipamentos atuais. Nenhuma candidatura ou mensagem será enviada."))}
 <div id="batchSelect">${jobs
   .slice(0, 100)
   .map((j) => check("batchEntry", j.company + " · " + j.title, false, j.id))
   .join("")}</div>
 ${btn("lab-craft", L("Create drafts", "Criar versões"), "sparkles", "primary")}<div class="stack" role="status" id="batchDone"></div>${btn("queue", L("Back to queue", "Voltar para a fila"), "arrow-left")}</div>`,
  );
}
async function craftBatch() {
  const entries = [...dialog.querySelectorAll("[name=batchEntry]:checked")],
    panel = $("#batchDone");
  if (!entries.length || entries.length > 5)
    throw Error(
      L("Select one to five jobs.", "Selecione de uma a cinco vagas."),
    );
  panel.replaceChildren();
  for (const [n, input] of entries.entries()) {
    if (!panel.isConnected || !dialog.open) break;
    const id = input.value,
      r = queueState.rows.find((x) => x.id === id),
      node = document.createElement("div");
    node.textContent = n + 1 + "/" + entries.length + " · " + r.company;
    panel.append(node);
    try {
      const j = await api("job", { id });
      if (j.partialIndex) await api("posting", { id });
      const d = await api("draft", { id, skillsOnly: true });
      node.innerHTML = `<div class="record"><div><b>${esc(r.title)}</b>${esc(r.company)} · ${displayScore(d.analysis.after.score)}</div>${btn("originalFile", "PDF #" + d.version, "download", "", d.version)}${removeDoc(d.version)}${btn("versions", L("Review", "Revisar"), "book-open", "", id)}</div>`;
      playFX("book");
    } catch (e) {
      node.textContent = r.company + " · " + e.message;
    }
  }
  await refreshDeck();
}
