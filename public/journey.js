// Account progression lives in milestones. Unlocks are cosmetic and never affect hiring scores.
const chapterNames = () => [
  L("Find your direction", "Escolha sua direção"),
  L("Make the shortlist", "Monte sua seleção"),
  L("Ready for review", "Pronto para revisão"),
  L("The next conversation", "A próxima conversa"),
];
const chaptersDone = () =>
  state.progress.chapters.filter((c) => c.claimed).length;
function campaignLink() {
  const n = chaptersDone(),
    all = state.progress.chapters;
  return `<button class="campaignLink" data-action="quest-story">${glyph("trophy")} ${L("Campaign", "Campanha")} · ${n}/${all.length} ${all[n]?.ready ? badge("+" + all[n].xp + " XP", "good") : ""}</button>`;
}
function campaign() {
  const all = state.progress.chapters,
    done = chaptersDone();
  modal(
    L("Career campaign", "Campanha profissional"),
    `<div class="stack">
 <div class="campaignVista" style="--route:${(done / all.length) * 100}%">
 <div class="chapterSky">${all.map((c, i) => `<span class="${c.claimed ? "won" : c.available ? "current" : ""}">${c.claimed ? "✓" : "0" + (i + 1)}</span>`).join("")}</div>
 <h3>${esc(chapterNames()[done] || L("Skyline complete", "Horizonte completo"))}</h3>
 <small>${L("Progress carries across days. Every two chapters add a stage to the city, up to stage five.", "O progresso continua entre dias. A cada dois capítulos, a cidade cresce um estágio, até o quinto.")}</small></div>
 ${all
   .map(
     (
       c,
       i,
     ) => `<section class="panel stack chapter ${c.available ? "open" : ""}"><div class="heading"><b>0${i + 1} · ${chapterNames()[i]}</b>${badge((c.claimed ? "✓ " : "+") + c.xp + " XP", c.claimed ? "good" : "")}</div>
 ${
   c.available && !c.claimed
     ? `<div class="actions">${c.tasks.map((k) => (state.progress.paths[k] ? badge("✓ " + quests()[k][0], "good") : btn("quest", quests()[k][0], "arrow-right", "", k))).join("")}</div>
 ${c.ready ? btn("quest-claim", L("Claim reward", "Coletar recompensa"), "trophy", "primary", i) : ""}`
     : !c.claimed
       ? `<small>${L("Complete the previous chapter", "Conclua o capítulo anterior")}</small>`
       : ""
 }</section>`,
   )
   .join("")}
 <div class="actions">${btn("city", L("Explore city", "Explorar cidade"), "compass")}${btn("map-open", L("Career map", "Mapa profissional"), "map-pin")}</div></div>`,
  );
}
function skillRadar() {
  const rows = result.insights || [];
  if (!rows.length) return "";
  return `<section class="panel stack skillRadar"><h3>${L("Skills worth exploring", "Competências para explorar")}</h3><p>${L("Missing from the resume used for each job. Ranked by mentions in titles and required qualifications, then by total openings. Verify the actual wording.", "Ausentes no currículo usado para cada vaga. Ordenadas por menções no cargo e nos requisitos, depois pelo total de vagas. Confira o texto original.")}</p>
 ${rows
   .map(
     (
       r,
     ) => `<details><summary>${esc(labelOf(r.term))} · ${r.core} ${L("priority", "prioritárias")} / ${r.jobs}</summary>
 <div class="actions">${r.examples
   .map((id) => result.items.find((j) => j.id === id))
   .filter(Boolean)
   .map((j) =>
     btn("detail", j.company + " · " + j.title, "arrow-right", "text", j.id),
   )
   .join("")}</div></details>`,
   )
   .join("")}</section>`;
}
const eventNames = () => ({
  intro: L("Introduction sent", "Apresentação enviada"),
  reply: L("Reply received", "Resposta recebida"),
  call: L("Conversation", "Conversa"),
  next: L("Follow-up", "Retorno"),
  closed: L("Closed", "Encerrado"),
});
function contactOverview(items) {
  const due = items.filter((x) => x.due && x.due <= state.progress.day);
  return `<section class="panel stack"><div class="heading"><h3>${L("Contact desk", "Central de contatos")}</h3>${badge(items.length + " · " + due.length + " " + L("due", "pendentes"), due.length ? "warm" : "")}</div>
 <div class="actions">${due
   .slice(0, 4)
   .map((x) => btn("quest-log", x.name, "calendar-days", "", x.id))
   .join(
     "",
   )}${btn("tool-person", L("All contacts", "Todos os contatos"), "bookmark")}${btn("tool-edit", L("New contact", "Novo contato"), "plus", "", "person")}</div></section>`;
}
function contactLog(id) {
  const x = toolCards("person").find((x) => x.id === id),
    history = x.history || [],
    latest = history.at(-1)?.kind;
  const tip =
    latest === "closed"
      ? L(
          "Keep this entry for your records.",
          "Mantenha este registro para consulta.",
        )
      : latest === "reply"
        ? L(
            "Check the reply for the next step and record the agreed date.",
            "Confira a resposta e registre a data combinada.",
          )
        : x.due && x.due <= state.progress.day
          ? L(
              "Review the last exchange before following up.",
              "Revise a última conversa antes de retomar o contato.",
            )
          : x.due
            ? L("Next follow-up · ", "Próximo contato · ") + x.due
            : L(
                "Record a next step if you agreed on one.",
                "Registre um próximo passo se ele foi combinado.",
              );
  modal(
    x.name,
    `<div class="stack" id="logDesk"><h3>${esc(x.company)}</h3>${info(tip)}${companyTrail(x.company)}
 <div class="actions">${x.company ? teamLinks(x) : ""}</div>
 <div class="grid"><label>${L("Activity", "Atividade")}<select id="eventKind">${choicesFor(eventNames(), latest ? "next" : "intro")}</select></label>${input(L("Next follow-up", "Próximo contato"), "logDue", x.due || "", "", "date")}</div>
 <label>${L("Private notes", "Notas privadas")}<textarea id="logNote" maxlength="600" rows="3"></textarea></label>
 <small>${L("Manual log only. This never sends a message.", "Registro manual. Nenhuma mensagem será enviada.")}</small>
 <div class="actions">${btn("quest-record", L("Record activity", "Registrar atividade"), "plus", "primary", id)}${btn("tool-person", L("All contacts", "Todos os contatos"), "arrow-left")}</div>
 ${[...history]
   .reverse()
   .map(
     (e) =>
       `<div class="logRow"><small>${esc(e.day)}</small><p><b>${eventNames()[e.kind]}</b><br>${esc(e.note)}</p></div>`,
   )
   .join("")}</div>`,
  );
}
async function questAction(key, id) {
  if (key === "story") return campaign();
  if (key === "claim") {
    Object.assign(state, await api("chapter", { number: Number(id) }));
    refreshHud();
    campaign();
    progressFeedback();
    playFX("gear");
    return;
  }
  if (key === "log") return contactLog(id);
  if (key === "record") {
    const kind = $("#eventKind").value;
    await commitTool({
      op: "log",
      id,
      kind,
      note: $("#logNote").value.trim(),
      due: kind === "closed" ? "" : $("[name=logDue]").value,
    });
    if (view === "outreach") render();
    contactLog(id);
  }
}
