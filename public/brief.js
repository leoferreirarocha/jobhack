// The review surface reads existing search results. No second scoring model.
function reviewStages() {
  return [
    L("Requirements", "Requisitos"),
    L("Description", "Descrição"),
    L("Next steps", "Próximos passos"),
  ];
}
function briefDescription(job) {
  const text =
    job.text ||
    L(
      "See the original posting for details.",
      "Consulte os detalhes no anúncio original.",
    );
  const heading =
    /^(?:description|what you.ll do|qualifications|responsibilities|about (?:the role|us)|requirements|preferred qualifications|benefits|must.haves?|nice.to.haves?|requisitos|requisitos e qualificações|diferenciais|responsabilidades(?: e atribuições)?|descrição da vaga|sobre a vaga|benefícios|o que buscamos|informações adicionais|atribuições|atividades|o que você vai fazer)\s*:?$/i;
  const terms = [...new Set([...(job.common || []), ...(job.gaps || [])])]
    .filter((s) => s && s.length < 65)
    .sort((a, b) => b.length - a.length)
    .slice(0, 60);
  const pattern = terms.length
    ? new RegExp(
        "(?<![\\p{L}\\d])(" +
          terms.map((s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") +
          ")(?![\\p{L}\\d])",
        "giu",
      )
    : null;
  const lines = text.replace(
    /(^|[.!?]\s+|\n)(responsibilities|requirements|qualifications|preferred qualifications|benefits|requisitos(?: e qualificações)?|responsabilidades(?: e atribuições)?|diferenciais|benefícios|atribuições|atividades):[ \t]+/giu,
    "$1\n$2:\n",
  );
  return lines
    .split(/\r?\n/)
    .filter((line) => line.trim())
    .map((line) => {
      if (heading.test(line.trim())) return `<h4>${esc(line)}</h4>`;
      const parts = pattern ? line.split(pattern) : [line];
      return `<p>${parts.map((s, i) => (i % 2 ? `<mark>${esc(s)}</mark>` : esc(s))).join("")}</p>`;
    })
    .join("");
}
function termGroup(list, label, match) {
  if (!list?.length) return "";
  return `<div class="termGroup ${match ? "known" : ""}"><h4>${label}<small>${list.length}</small></h4><div class="chips">${list.map((s, i) => `<span style="--step:${Math.min(i, 10)}">${esc(labelOf(s))}</span>`).join("")}</div></div>`;
}
function briefFit(j) {
  const ready = j.score != null;
  const count = (j.common?.length || 0) + (j.gaps?.length || 0);
  const summary = ready
    ? L("Matched ", "Encontrados ") +
      (j.common?.length || 0) +
      L(" of ", " de ") +
      count +
      L(" terms on this resume.", " termos neste currículo.")
    : cards.length
      ? L("No comparable terms found.", "Nenhum termo comparável encontrado.")
      : t("Add a resume to compare recognized terms.");
  return `<div class="briefScore">
   ${ready ? `<div class="arcScore" style="--fit:${Number(j.score)}%"><b>${j.score}%</b></div>` : ""}
   <div><h3>${ready ? L("Text match", "Aderência textual") : t("Keyword comparison")}</h3><p>${summary}</p><small>${esc(matchSummary(j))}</small></div>
   </div>
   ${termGroup(
     (j.weights || [])
       .filter(([k, w]) => w === 4 && j.gaps?.includes(k))
       .map(([k]) => k),
     L("Required and missing", "Exigências não encontradas"),
     false,
   )}
   ${termGroup(j.common, L("On your resume", "No seu currículo"), true)}
   ${termGroup(j.gaps, L("Not found in this version", "Não encontrados nesta versão"), false)}
   <div class="readingActions">${state.resume ? btn("evidence", L("Compare excerpts", "Comparar trechos"), "book-open", "text", j.id) : ""}
   ${cards.length ? btn("brief-compare", cards.length > 1 ? L("Compare resumes", "Comparar currículos") : L("Score details", "Detalhes da nota"), "file-text", "text") : ""}</div>
   ${cards.length ? `<div id="compareSheet" hidden>${comparisonUI(j)}</div>` : ""}
   ${ready ? `<small>${L("Match reflects evidence in this version. It doesn’t predict hiring.", "A afinidade mede o que consta nesta versão. Não prevê a contratação.")}</small>` : ""}`;
}
function briefSource(j) {
  const current = j.sourceNum ?? equipped;
  const options = cards
    .map(
      (c) =>
        `<option value="${c.num}" ${c.num === current ? "selected" : ""}>${esc(docTitle(c))}</option>`,
    )
    .join("");
  return `<aside class="briefDock">
    <div class="dockLabel"><span>${L("Your resume", "Seu currículo")}</span>${btn("versions", L("History", "Histórico"), "book-open", "text", j.id)}</div>
    ${cards.length ? `<div class="dockChoice"><select id="briefCV" aria-label="${L("Source resume", "Currículo de origem")}">${options}</select>${removeDoc(current)}</div>` : ""}
    ${languageHint(j.postingLang, languageOf(current))}
    ${j.partialIndex ? "" : btn("adapt", cards.length ? L("Adjust skills", "Ajustar habilidades") : t("Add resume"), "file-text", "primary")}
    ${cards.length && !j.partialIndex ? btn("fullRewrite", L("Reorganize resume", "Reorganizar currículo"), "sparkles") : ""}
    ${cards.length && !j.partialIndex ? `<small>${L("Adjust updates the skills list. Reorganize also revises the summary, experience and projects.", "Ajustar muda a lista de habilidades. Reorganizar também revisa o resumo, as experiências e os projetos.")}</small>` : ""}
    ${workspaceRoutes.restore(j.id)}<div class="dockLinks">${j.url ? link(j.url, t("View original")) : ""}${btn("follow", t("Track"), "bookmark")}</div>
    ${
      !j.partialIndex && cards.length
        ? `<details class="foldout"><summary>${L("More resume options", "Mais opções de currículo")}</summary>

    ${btn("opt-recipe", L("Craft", "Forjar"), "star", "text")}
    ${current ? btn("originalFile", L("Source PDF", "PDF de origem"), "download", "text", current) : ""}</details>`
        : ""
    }
  </aside>`;
}
function briefNext(j) {
  return `<div class="firstContact"><h3>${t("First contact")}</h3>
  <p>${j.contacts.length ? t("This contact is in the listing. Check its purpose before writing.") : t("No recruiting contact was identified in the posting.")}</p>
  ${contactContext(j)}${companyTrail(j.company)}
  <div class="actions">${btn("contact", t("Draft message"), "messages-square")}${link("https://www.linkedin.com/search/results/people/?keywords=" + encodeURIComponent(j.company + t(" recruiting")), t("Find the team"))}</div></div>
  ${state.settings.game ? btn("boss", L("Train for this interview", "Treinar para esta entrevista"), "trophy", "bossBtn", j.id) : ""}
  ${j.partialIndex ? "" : jobTools(j)}
  ${j.source === "manual" ? btn("removeManual", t("Remove from search"), "trash-2", "danger", j.id) : ""}`;
}
function jobLead(job) {
  const text = (job.text || "").trim();
  const lines = text
    .split(/\n+/)
    .map((x) => x.trim())
    .filter(Boolean);
  const duty = lines.findIndex((x) =>
    /^(?:responsabilidades|atividades|atribuiç|what you.ll do|what you will do|responsibilities|key duties|the role)\b/i.test(
      x,
    ),
  );
  const lead = (
    duty >= 0 ? lines.slice(duty, duty + 4).join(" ") : text
  ).replace(/\s+/g, " ");
  const cut =
    lead.length > 250 ? lead.slice(0, 250).replace(/\s+\S*$/, "") + "…" : lead;
  const deadline = lines.find((x) =>
    /inscriç.*até|apply by|deadline|closing date|prazo de inscri/i.test(x),
  );
  return `<p class="jobLead">${esc(cut)}</p>${deadline ? `<small>${esc(deadline.slice(0, 170))}</small>` : ""}`;
}
function paintBrief(j, company) {
  const metadata = [
    j.location,
    j.mode,
    j.level,
    j.kind,
    j.pay ? price(j.pay) : t("Pay not confirmed"),
  ].filter((v) => v && !["Não informado", "A confirmar"].includes(v));
  const names = reviewStages();
  const chapters = [
    briefFit(j),
    `<div class="postingCopy">${briefDescription(j)}</div>`,
    briefNext(j),
  ];
  modal(
    j.title,
    `<div class="brief">
    <div class="briefBanner"><div class="briefSky" aria-hidden="true"></div>
      <small>${esc(company?.name || state.studios[j.source] || t("Pasted listing"))}</small>
      <h3>${esc(j.company)}</h3><div class="briefMeta">${metadata.map((s) => `<span>${esc(labelOf(s))}</span>`).join("")}</div>
    </div>
    <div class="briefTabs" role="group" aria-label="${L("Job sections", "Seções da vaga")}">
      ${names.map((n, i) => `<button type="button" data-action="brief-jump" data-id="${i}"><b>0${i + 1}</b> ${n}</button>`).join("")}
      <i aria-hidden="true"></i>
    </div>
    <div class="reader">${briefSource(j)}
    <div class="briefTabsBody">
      <div class="briefNotices">
      ${j.capturedAt ? `<small>${esc(stamp(j.capturedAt))} · ${esc({ manual: L("Manual", "Manual"), clip: L("Selection", "Seleção"), page: L("Page", "Página"), structured: L("Structured", "Estruturado") }[j.importMethod] || "")} · ${esc(j.platform || "")} · ${L("Advertiser", "Anunciante")} ${esc(j.advertiser || j.company)} · ${L("Employer", "Contratante")} ${esc(j.employer || L("Unconfirmed", "Não informado"))}</small>` : ""}
      ${jobLead(j)}
      ${duplicateNote(j.duplicate)}${duplicateComparison(j)}${gameBadges(j)}${listingCaveat(j)}
      ${j.partialIndex ? info(L("Full details unavailable. Check the employer site.", "Descrição indisponível. Consulte o site da empresa.")) : ""}
      ${j.alternative ? info(L("Related title matched via ", "Cargo equivalente encontrado por ") + j.titleHit) : ""}
      ${j.stale || !j.active ? info(t("This listing may be outdated. Check that the role is still open.")) : ""}
      ${j.review ? info(t("Pay is unclear or on another time basis. Check the listing.")) : ""}
      </div>
      ${chapters.map((section, i) => `<section id="brief-${i}" tabindex="-1" class="chapter"><div class="chapterTitle"><b>0${i + 1}</b>${names[i]}</div>${section}</section>`).join("")}
    </div></div>
    ${!j.partialIndex && cards.length ? `<div class="mobileTailor" hidden>${btn("adapt", L("Adjust skills", "Ajustar habilidades"), "file-text", "primary")}</div>` : ""}
    </div>`,
  );
  pageControls(j);
  bookMotion();
}
function briefAction(key, id) {
  if (key === "brief-compare") {
    const sheet = $("#compareSheet");
    sheet.hidden = !sheet.hidden;
    if (!sheet.hidden)
      sheet.scrollIntoView({
        behavior: motionOK() ? "smooth" : "instant",
        block: "nearest",
      });
    return;
  }
  const target = $("#brief-" + id);
  if (!target) return;
  target.focus({ preventScroll: true });
  dialog.dispatchEvent(new Event("scroll"));
  target.scrollIntoView({
    behavior: motionOK() ? "smooth" : "instant",
    block: "start",
  });
}
document.addEventListener("change", (e) => {
  if (e.target.id === "briefCV")
    equipCV(e.target.value, activeJob.id).catch(fail);
});
