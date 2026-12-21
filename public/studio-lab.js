// Resume evidence panel. The score always describes the text in the editor.
const displayScore = (n) => (n == null ? "—" : n + "%");
function fitDisplay(data) {
  const report = data.after,
    delta =
      data.before == null || report.score == null
        ? 0
        : report.score - data.before;
  const hits = report.reasons.filter((r) => r.evidence);
  const strong = hits.filter((r) => r.proof);
  const gaps = report.reasons.filter((r) => !r.evidence);
  const instructions = report.parts
    ? L(
        "55% matched terms, 25% contextual examples, 10% evidence in the first three examples or documented credentials, 10% in the summary or leading skills. These are job-weighted checks, not hiring odds.",
        "55% termos, 25% evidências com contexto, 10% nos três primeiros exemplos ou credenciais documentadas, 10% no resumo ou nas competências em destaque. São critérios ponderados pela vaga. A nota não prevê contratação.",
      )
    : L(
        "Weights favor titles and required skills. 80% for supported terms, 20% for details in examples, languages or credentials. This cannot predict selection.",
        "O peso favorece o cargo e os requisitos. 80% pelos termos encontrados, 20% por detalhes nos exemplos, idiomas ou credenciais. A nota não prevê a seleção.",
      );
  if (data.strategy === "skills") {
    const terms = data.trace.addedSkills || [];
    return `<div class="contextFilters"><strong>${L("Textual fit", "Aderência textual")} · ${sourceName(data.reference ?? data.version)} · ${displayScore(data.before)} → ${displayScore(report.score)} (${delta > 0 ? "+" : ""}${delta} pp)</strong></div>
    <details class="skillsTail" ${terms.length && terms.length <= 7 && !data.manual ? "open" : ""}>
    <summary>${data.manual ? L("Initial changes", "Alterações iniciais") : L("Skills added", "Habilidades incluídas")} · ${terms.length}</summary>
    <div class="chips">${terms.map((x) => badge(x, "good")).join("") || L("No new skills to add.", "Nenhuma habilidade nova para incluir.")}</div>
    <p>${esc(instructions)}</p>${gaps.length ? `<p>${L("Missing terms", "Termos ausentes")} · ${esc(gaps.map((g) => g.skill).join(", "))}</p>` : ""}</details>`;
  }
  return `<div class="fitMeter"><div class="dial" style="--amount:${Number(report.score) || 0}%"><strong>${displayScore(report.score)}</strong></div>
 <div class="fitCopy"><small>${L("EVIDENCE SCORE", "NOTA DE EVIDÊNCIAS")} · ${sourceName(data.reference ?? data.version)}${removeDoc(data.reference ?? data.version)}</small>
 <b>${displayScore(data.before)} → ${displayScore(report.score)} ${delta ? badge((delta > 0 ? "+" : "") + delta + " pp", delta > 0 ? "good" : "warm") : ""}</b>
 <span>${report.total ? `${report.count}/${report.total} ${L("terms", "termos")} · ${strong.length} ${L("with context", "com contexto")}` : L("No recognizable requirements", "Sem requisitos reconhecidos")}</span></div>
 <div class="fitCopy nextMove"><small>${L("NEXT EDIT", "PRÓXIMO AJUSTE")}</small>
 ${esc(gaps.length ? L("If true, give an example of ", "Se tiver experiência, dê um exemplo de ") + labelOf(gaps[0].skill) : hits.length > strong.length ? L("Show how you used ", "Mostre como você usou ") + labelOf(hits.find((x) => !x.proof).skill) : L("Check dates, names and links.", "Confira datas, nomes e links."))}
 </div></div>
 ${signalSummary(data)}<details class="readout"><summary>${L("How the score works", "Como a nota é calculada")} · ${gaps.length} ${gaps.length === 1 ? L("gap", "lacuna") : L("gaps", "lacunas")}</summary>
 <p>${instructions} ${L("Across a search, terms weigh as much as the number of listings mentioning them.", "Na análise de uma área, o peso de cada termo é a quantidade de anúncios em que aparece.")}</p>
 ${data.items.length ? info(L("Equipped in the initial draft", "Equipados na versão inicial") + " · " + data.items.join(" · ")) : ""}
 ${report.reasons.map((r) => `<div class="proofRow">${badge("×" + r.weight + " " + labelOf(r.skill), r.proof ? "good" : r.evidence ? "" : "warm")}<div>${esc(r.evidence || L("No evidence in this text", "Sem evidência neste texto"))}</div></div>`).join("")}</details>`;
}
function liveFit(data) {
  const root = $("#fitResult"),
    field = $("#draft");
  if (!data || !root || !field) return;
  const analysis = data.analysis;
  if (!analysis) return;
  let timer,
    revision = 0;
  field.addEventListener("input", () => {
    const rev = ++revision;
    clearTimeout(timer);
    root.classList.add("pendingFit");
    timer = setTimeout(async () => {
      try {
        const { after, summary, edits } = await api("evaluate", {
          ...analysis,
          text: field.value,
          referenceText: data.referenceText || "",
          refreshTrace: true,
        });
        if (rev !== revision || !field.isConnected) return;
        const open = [...root.querySelectorAll("details")].map((d) => d.open);
        root.innerHTML = fitDisplay({
          ...analysis,
          after,
          edits,
          trace: { ...analysis.trace, ...summary, rewritten: 0 },
          manual: true,
        });
        root
          .querySelectorAll("details")
          .forEach((d, i) => (d.open = !!open[i]));
      } catch (e) {
        if (field.isConnected && rev === revision) root.textContent = e.message;
      } finally {
        if (rev === revision) root.classList.remove("pendingFit");
      }
    }, 390);
  });
}
