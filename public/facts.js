// Reusable declarations stay independent of search keywords and game progress.
function factsButton() {
  return btn(
    "facts",
    L("Profile skills", "Competências do perfil") +
      " · " +
      state.expertise.length,
    "star",
    "profileFacts",
  );
}
function factsPanel() {
  modal(
    L("Profile skills", "Competências do perfil"),
    `<section class="stack profileData">
 <p>${L("Record skills you actually have once. JobHack will pick relevant ones when you tailor a resume, even if the current PDF leaves them out.", "Registre uma vez as competências que você tem. Ao adaptar um currículo, o JobHack recupera as relevantes para a vaga, mesmo que não apareçam no PDF de origem.")}</p>
 <label>${L("One skill per line, or separate with commas", "Uma competência por linha ou separada por vírgulas")}
 <textarea id="skillLedger" rows="8" maxlength="9800" placeholder="${L("Example · Excel, technical writing, basic SQL", "Exemplo · Excel, redação técnica, SQL básico")}">${esc(state.expertise.join("\n"))}</textarea></label>
 <small>${L("Keep levels when relevant. Omit contacts, employers and private notes. Remove a line to stop using it in future drafts. Previously saved files and approved schedules keep their own copies.", "Mantenha os níveis quando forem relevantes. Deixe de fora contatos, empresas e notas privadas. Remova uma linha para deixar de usá-la nas próximas versões. Arquivos salvos e rotinas aprovadas mantêm suas próprias cópias.")}</small>
 <div id="skillCount" class="chips" aria-live="polite"></div>
 <div class="actions">${btn("saveFacts", t("Save"), "check", "primary")}${btn("close", t("Cancel"))}</div></section>`,
  );
  const count = () =>
    ($("#skillCount").innerHTML = badge(factLines().length + " / 150"));
  $("#skillLedger").addEventListener("input", count);
  count();
}
function factLines() {
  return [
    ...new Set(
      $("#skillLedger")
        .value.split(/[,;\n]/)
        .map((s) => s.trim())
        .filter(Boolean),
    ),
  ];
}
async function saveFacts() {
  const skills = factLines();
  await api("expertise", { skills });
  dialog.close();
  await load();
  render();
  toast(
    L(
      "Skills saved for future drafts.",
      "Competências salvas para os próximos currículos.",
    ),
  );
}
function traceView(data) {
  const trace = data.trace;
  if (!trace) return "";
  const list = trace.imported || [];
  const active = list.filter((entry) =>
    data.after.reasons.some(
      (r) =>
        r.supported === entry.skill ||
        (r.points && r.skill.split(" / ").includes(entry.skill)),
    ),
  );
  const warning = trace.checks.includes("enrollment")
    ? `<p class="reviewFlag">${L("Enrollment required. Confirm student status before applying. No enrollment was added.", "A vaga exige matrícula ativa. Confira esse requisito antes de se candidatar. O texto não presume vínculo estudantil.")}</p>`
    : "";
  const details = active
    .map(
      (x) =>
        `<span>${esc(labelOf(x.skill))} <b>${x.origin === "profile" ? L("Profile", "Perfil") : sourceName(x.origin)}</b></span>`,
    )
    .join("");
  const related = trace.related
    .map(
      ([a, b]) =>
        `<small>${esc(a + " → " + b + " · " + L("related tool only, no direct match", "ferramenta relacionada, sem correspondência direta"))}</small>`,
    )
    .join("");
  return `${details ? `<div class="recovered"><strong>${L("Recovered for this role", "Recuperado para esta vaga")}</strong>${details}</div>` : ""}${related}${warning}`;
}
function filterDocuments() {
  const host = $("#docShelf");
  if (!host) return;
  const needle = $("#documentFilter").value.trim().toLocaleLowerCase();
  let shown = 0;
  for (const el of host.querySelectorAll(".documentCard:not(.featured)")) {
    const match = el.textContent.toLocaleLowerCase().includes(needle);
    el.hidden = !match;
    shown += Number(match);
  }
  $("#documentCount").textContent = shown + " " + L("versions", "versões");
}
function gains(data) {
  const a = data.before,
    b = data.after.score;
  if (a == null || b == null || a >= 100) return "";
  const relative = a > 0 ? Math.round(((b - a) * 100) / a) : null;
  const target = Math.min(100, a + 30);
  const label = L("Improvement target", "Meta de melhoria");
  return `<div class="gainTrack"><div>${badge(label + " " + target + "%", b >= target ? "good" : "")}${relative == null ? "" : `<span>${relative > 0 ? "+" : ""}${relative}% ${L("relative", "relativo")}</span>`}</div><div class="gainRail" aria-hidden="true"><i style="width:${Math.min(a, b)}%"></i><em style="left:${Math.min(a, b)}%;width:${Math.abs(b - a)}%" class="${b < a ? "down" : ""}"></em><b style="left:${target}%"></b></div></div>`;
}
