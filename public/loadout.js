// Affinity and raw term coverage are separate signals. Reusing a document never changes an authorized mail plan.
let cards = [],
  equipped = 0,
  loadoutBusy = false;
const currentCV = () => cards.find((c) => c.num === equipped);
function docTitle(c) {
  return !c?.num
    ? L("Main resume", "Currículo principal")
    : "#" + c.num + " · " + c.title + (c.company ? " · " + c.company : "");
}
async function refreshDeck(draw = true, supplied = null) {
  const r = supplied || (await api("deck"));
  cards = r.cards.map((c) => ({
    ...c,
    skills: new Set([...c.keys, ...(r.gearKeys || [])]),
  }));
  equipped = cards.some((c) => c.num === state.equipped) ? state.equipped : 0;
  if (!draw) return;
  const bar = $("#loadout");
  if (bar) bar.outerHTML = quickDeck();
  const vault = $(".vaultWrap");
  if (vault) vault.outerHTML = collectionSummary();
  if (view === "explore" && $("#list")) {
    if (state.profile.affinityMode === "best") {
      const fields = Object.fromEntries(new FormData($("#search")));
      [result, tracked] = await Promise.all([
        api("search", {
          profile: { ...state.profile, signals: true },
          version: equipped,
        }),
        api("search", {
          profile: state.profile,
          tracked: true,
          version: equipped,
        }),
      ]);
      if (view !== "explore") return;
      render();
      for (const k of ["roles", "place"])
        $("#search").elements[k].value = fields[k];
    } else list();
  }
}
function quickDeck() {
  return `<div id="loadout"><div class="kitLogo">${glyph("bolt")}</div>
 <label>${L("Search with", "Buscar com")}<select id="docChoice" ${cards.length ? "" : "disabled"}>
 ${cards.length && !cards.some((c) => !c.num) ? '<option value="0">' + L("No resume", "Sem currículo") + "</option>" : ""}
 ${cards.length ? cards.map((c) => `<option value="${c.num}" ${c.num === equipped ? "selected" : ""}>${esc(docTitle(c))}</option>`).join("") : `<option>${L("Add a resume", "Adicione um currículo")}</option>`}</select></label>${currentCV() ? removeDoc(equipped) : ""}
 ${btn("library", L("Collection", "Coleção") + " · " + cards.length, "book-open", "openKit")}</div>`;
}
function deckTools() {
  return `<div class="deckExtras">${btn("lab-kit", L("Equipment", "Equipamento") + " · " + state.kit.filter((i) => i.on).length, "star", "gearJump")}
 ${btn("assistant", L("Form assistant", "Assistente de formulários"), "bolt", "kitAssist")}</div>`;
}
document.addEventListener("change", (e) => {
  if (e.target.id === "docChoice") equipCV(e.target.value).catch(fail);
});
async function equipCV(num, job = "") {
  if (loadoutBusy) return;
  if (
    view === "cv" &&
    $("#cvText")?.value !== state.resume &&
    !confirm(t("Discard unsaved resume changes?"))
  )
    return;
  loadoutBusy = true;
  const inputs =
    view === "explore" ? Object.fromEntries(new FormData($("#search"))) : null;
  try {
    await api("equipResume", { num: Number(num) });
    if (state.profile.affinityMode && state.profile.affinityMode !== "equipped")
      await api("filters", {
        profile: { ...state.profile, affinityMode: "equipped" },
      });
    await load();
    if (dialog.open) dialog.close();
    render();
    if (inputs)
      for (const k of ["roles", "place"])
        $("#search").elements[k].value = inputs[k];
    playFX("gear");
    if (job) await detail(job, null, Number(num));
    else
      toast(
        L(
          "Search updated. Autopilot is unchanged.",
          "Busca atualizada. A rotina continua igual.",
        ),
      );
  } finally {
    loadoutBusy = false;
  }
}
function roundedCoverage(n, total) {
  const q = (100 * n) / total;
  return q % 1 === 0.5 ? Math.floor(q) + (Math.floor(q) % 2) : Math.round(q);
}
function comparisons(j) {
  if (j.partialIndex || (j.teaser && !j.score && j.score !== 0)) return [];
  const market =
    j.weights ||
    [
      ...new Set([...(j.common || []), ...(j.gaps || []), ...(j.tags || [])]),
    ].map((k) => [k, 1]);
  if (!market.length) return [];
  const keys = market.map(([k]) => k),
    total = market.reduce((v, [, w]) => v + w, 0),
    base = cards.find((c) => !c.num);
  const evidence = (c, k) => {
    const quality = c?.job === j.id && c?.postingQuality ? c.postingQuality : c?.quality;
    return Math.max(...k.split(" / ").map((t) => quality?.[t] || 0));
  };
  const score = (c) =>
    roundedCoverage(
      market.reduce((v, [k, w]) => v + w * evidence(c, k), 0),
      total * 100,
    );
  const count = (c) =>
    roundedCoverage(keys.filter((k) => evidence(c, k)).length, keys.length);
  return cards
    .map((c) => ({
      c,
      score: score(c),
      delta: base ? score(c) - score(base) : null,
      terms: count(c),
      coverageDelta: base ? count(c) - count(base) : null,
      added: keys.filter((k) => evidence(c, k) > evidence(base, k)),
      missing: keys.filter((k) => evidence(base, k) > evidence(c, k)),
    }))
    .sort(
      (a, b) =>
        b.score - a.score ||
        Number(b.c.num === equipped) - Number(a.c.num === equipped) ||
        a.c.num - b.c.num,
    );
}
const diffLabel = (n) => (n == null ? "" : (n > 0 ? "+" : "") + n + " pp");
function fitTip(j) {
  if ((state.profile.affinityMode || "equipped") !== "equipped")
    return cards.length > 1
      ? btn(
          "compare",
          L("Compare resumes", "Comparar currículos"),
          "file-text",
          "text",
          j.id,
        )
      : "";
  if (cards.length < 2) return "";
  const options = comparisons(j),
    best = options[0],
    current = options.find((v) => v.c.num === equipped);
  if (!current) return "";
  const improvement = best.score - current.score;
  return `<div class="fitTip">${equipped && current.delta != null ? badge(diffLabel(current.delta) + L(" vs main", " vs. principal"), current.delta >= 0 ? "good" : "warm") : ""}
 ${improvement ? btn("equipCV", L("Switch to ", "Usar ") + (best.c.num ? "#" + best.c.num : L("main", "principal")) + " · +" + improvement + " pp", "bolt", "text", best.c.num) + removeDoc(best.c.num) : ""}
 ${btn("compare", L("Compare resumes", "Comparar currículos"), "file-text", "text", j.id)}</div>`;
}
function comparisonUI(job) {
  if (!cards.length) return "";
  const choices = comparisons(job);
  return `<section class="panel stack compareCV"><div class="heading"><h3>${L("Resume comparison", "Comparar currículos")}</h3>${badge(choices.length + " CV")}</div>
 <small>${L("Affinity weighs terms, examples, and what appears first. Coverage counts unique terms. All rows include equipped items. Differences are in percentage points vs. main.", "Afinidade considera termos, exemplos e o que aparece primeiro. Cobertura conta os termos únicos. Todas as linhas incluem os itens equipados. Diferenças em pontos percentuais frente ao principal.")}</small>
 ${choices.length > 1 && choices[0].score === choices.at(-1).score ? info(L("Tied on the evidence this posting asks for. Add a relevant example or try a different listing.", "Empate nos critérios deste anúncio. Inclua um exemplo relevante ou compare outra vaga.")) : ""}
 ${
   choices.length
     ? choices
         .map(
           ({
             c,
             score,
             delta,
             terms,
             coverageDelta,
             added,
             missing,
           }) => `<div class="ranked">
 <div><b>${esc(docTitle(c))}</b>${removeDoc(c.num)}<div class="fitRail"><i style="width:${score}%"></i></div>
 <small>${L("Coverage", "Cobertura")} ${terms}% ${c.num && coverageDelta ? "(" + diffLabel(coverageDelta) + ")" : ""}</small> <small>${added.length ? "＋ " + esc(added.join(", ")) : ""} ${missing.length ? "− " + esc(missing.join(", ")) : ""}</small></div>
 <div class="rankScore">${score}%<small>${c.num ? diffLabel(delta) : L("Base", "Base")}</small></div>
 ${c.num === equipped ? badge(L("Active", "Ativo"), "good") : btn("switchJob", L("Use", "Usar"), "", "", c.num)}</div>`,
         )
         .join("")
     : info(L("No comparable terms.", "Não há termos comparáveis."))
 }
 </section>`;
}
function collectionSummary() {
  const c = cards.find((c) => !c.num);
  return `<div class="vaultWrap"><button data-action="library" class="vaultEntry">${glyph("bolt")}<span><strong>${L("Resume collection", "Coleção de currículos")}</strong><small>${c ? L("Main resume", "Currículo principal") + " · " + c.keys.length + L(" terms", " termos") : L("Open your collection", "Abrir coleção")}</small></span><b>${cards.length}</b></button>${c ? removeDoc(0) : ""}</div>`;
}
async function library() {
  await refreshDeck();
  modal(
    L("Resume collection", "Coleção de currículos"),
    `<div class="stack">
 <small>${L("Tailored drafts are collected automatically. Equip a version for search and new drafts. Your base resume and scheduled emails stay unchanged.", "Versões adaptadas entram automaticamente na coleção. Equipe uma para buscar vagas e criar novas versões. Seu currículo principal e seus envios agendados continuam iguais.")}</small>
 <div class="shelfSearch">${factsButton()}<input id="documentFilter" type="search" aria-label="${L("Find a version", "Buscar versão")}" placeholder="${L("Job, company or #", "Cargo, empresa ou nº")}"/><small id="documentCount" aria-live="polite"></small></div>
 <div class="libraryGrid" id="docShelf">
 ${
   cards
     .map(
       (
         c,
       ) => `<article class="documentCard ${c.num ? "" : "featured"} ${c.num === equipped ? "picked" : ""}">
 <div class="heading">${glyph(c.num ? "bolt" : "star")}<span>${c.num ? "#" + c.num : L("MAIN", "PRINCIPAL")}</span></div>
 <h3>${esc(c.title || L("Main resume", "Currículo principal"))}</h3>
 <small>${c.num ? esc(c.company || L("Target role", "Área")) + " · " + esc(originLabel(c.origin)) + " · " + stamp(c.created) : L("Source for new drafts", "Origem das novas versões")}</small>
 <div class="chips">${c.keys
   .slice(0, 5)
   .map((k) => badge(k))
   .join(
     "",
   )}${c.keys.length > 5 ? badge("+" + (c.keys.length - 5)) : ""}</div><div class="actions">${c.num === equipped ? badge(L("Equipped", "Equipado"), "good") : btn("equipCV", L("Equip", "Equipar"), "bolt", "primary", c.num)}
 ${c.num ? btn("originalFile", "PDF", "download", "", c.num) + btn("restore", L("Edit copy", "Editar cópia"), "file-text", "", c.num) + removeDoc(c.num, true) : btn("nav", L("Edit main", "Editar principal"), "file-text", "", "cv") + removeDoc(0, true)}</div></article>`,
     )
     .join("") || btn("nav", t("Add resume"), "upload", "primary", "cv")
 }</div>
 ${btn("versions", L("All versions & deletion", "Versões e exclusão"), "book-open")}</div>`,
  );
  $("#documentFilter").addEventListener("input", filterDocuments);
  filterDocuments();
}
async function comparePanel(id) {
  activeJob =
    result.items.find((j) => j.id === id) ||
    tracked.items.find((j) => j.id === id);
  if (activeJob?.deferred) await hydrateCards(result, [activeJob]);
  if (activeJob) modal(activeJob.title, comparisonUI(activeJob));
}
