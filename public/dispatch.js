function dispatchCard() {
  const p = state.plan;
  return `<section class="panel stack deliveryDeck"><div class="heading"><h2>${L("Application queue", "Fila de candidaturas")}</h2>${badge(p.send ? L("Authorized", "Autorizado") : L("Preview only", "Só prévia"), p.send ? "good" : "")}</div>
 <p>${L("See which jobs accept a resume by email. Review a batch now or save a schedule below. Application portals run in the Automation Center above.", "Veja quais vagas aceitam currículo por e-mail. Revise um lote agora ou salve uma agenda abaixo. Os portais de candidatura são executados no Automation Center acima.")}</p>
 <div class="steps">${[
   [!!state.resume, L("Resume", "Currículo")],
   [
     !!(state.subscribed.roles && state.subscribed.place),
     L("Saved filters", "Filtros salvos"),
   ],
   [
     !!(p.sender && p.domains && state.hasSecret),
     L("Email & domains", "E-mail e domínios"),
   ],
   [p.send, L("Permission", "Permissão")],
 ]
   .map(
     ([ok, k], i) =>
       `<span>${badge((ok ? "✓ " : "0" + (i + 1) + " ") + k, ok ? "good" : "")}</span>`,
   )
   .join("")}</div>
 <div class="actions">${btn("queue", L("Review queue", "Revisar fila"), "send", "primary")}${btn("simulate", t("Simulate saved plan"), "telescope")}</div></section>`;
}
let queueState;
let queueRequest;
function loadQueue() {
  return (queueRequest ||= api("queue").finally(() => {
    queueRequest = null;
  }));
}
const queueKey = (r) =>
  !r.reason
    ? "ready"
    : r.reason === "Portal ou instruções manuais"
      ? "portal"
      : "review";
async function openQueue() {
  const result = await loadQueue();
  const key = queueKey;
  queueState = {
    ...result,
    filter: "ready",
    chosen: new Set(),
    key,
    limit: 25,
  };
  if (!result.rows.some((r) => !r.reason))
    queueState.filter = result.rows.some((r) => key(r) === "portal")
      ? "portal"
      : "review";
  drawQueue();
}
function drawQueue() {
  const q = queueState;
  const rows = q.rows.filter((r) => q.key(r) === q.filter);
  modal(
    L("Application queue", "Fila de candidaturas"),
    `<div class="stack" id="queue">${pilotHUD(q)}
 <p>${L("Based on the saved plan. We refresh and recheck the listing before any email. Changed listings are skipped.", "Com base no plano salvo. Conferimos o anúncio de novo antes de enviar. Vagas alteradas ficam de fora.")}</p>
 <div class="actions">${Object.entries({
   ready: L("Eligible by email", "Aptas por e-mail"),
   portal: L("Open manually", "Abrir manualmente"),
   review: L("Other results", "Outros resultados"),
 })
   .map(([k, v]) =>
     btn(
       "queueTab",
       v + " · " + q.rows.filter((r) => q.key(r) === k).length,
       "",
       q.filter === k ? "primary" : "",
       k,
     ),
   )
   .join("")}</div>
 ${!q.enabled ? info(L("Sending is off. Configure email, allowed domains and permission under Autopilot to enable delivery.", "Envio desligado. Configure e-mail, domínios e permissão na rotina para liberar os envios.")) : ""}
 ${q.enabled && q.filter === "ready" ? `<div class="heading"><strong id="selectedCount">${q.chosen.size} / ${q.remaining}</strong>${btn("dispatch", L("Send selected", "Enviar selecionadas"), "send", "primary")}</div>` : ""}
 ${
   rows
     .slice(0, q.limit)
     .map(
       (
         r,
       ) => `<div class="panel stack"><b>${esc(r.title)}</b><small>${esc(r.company)} · ${r.analysis?.goal ? esc(sourceName(r.analysis.selected)) + " · " + L("Main", "Principal") + " " + displayScore(r.analysis.base) + " · " + L("Goal", "Meta") + " " + r.analysis.goal + "% · " : ""}${r.analysis ? displayScore(r.analysis.before) + " → " + displayScore(r.score) + " · " + r.analysis.proof + " " + L("with context", "com contexto") : displayScore(r.score)}</small>
 ${removeDoc(r.analysis?.selected ?? state.plan.sourceVersion ?? 0)}${r.reason ? info(labelOf(r.reason)) : q.enabled ? check("ticket", r.recipient, q.chosen.has(r.ticket), r.ticket) : `<span>${esc(r.recipient)}</span>`}
 <div class="actions">${r.url ? link(r.url, t("View original")) : ""}${state.resume && r.reason === "Portal ou instruções manuais" ? btn("pick", t("Tailor resume"), "file-text", "primary", r.id) : ""}${state.resume ? btn("preview", t("Current preview"), "file-text", "", r.id) : ""}${btn("versions", L("History", "Histórico"), "book-open", "", r.id)}</div></div>`,
     )
     .join("") || empty(L("No jobs in this group", "Nenhuma vaga neste grupo"))
 }
 ${rows.length > q.limit ? btn("queueMore", L("Show more", "Ver mais")) : ""}</div>`,
  );
}
document.addEventListener("change", (e) => {
  if (e.target.name !== "ticket") return;
  const q = queueState;
  if (e.target.checked && q.chosen.size >= q.remaining) {
    e.target.checked = false;
    return fail(new Error(t("Daily limit")));
  }
  e.target.checked
    ? q.chosen.add(e.target.value)
    : q.chosen.delete(e.target.value);
  $("#selectedCount").textContent = q.chosen.size + " / " + q.remaining;
});
async function dispatch() {
  const tickets = [...queueState.chosen];
  if (!tickets.length)
    throw new Error(
      L("Select an email address first.", "Selecione um destinatário."),
    );
  if (
    busy ||
    !confirm(
      L(
        "Send resume applications to these recipients using the saved plan?",
        "Enviar os currículos a estes destinatários usando o plano salvo?",
      ) +
        "\n\n" +
        queueState.rows
          .filter((r) => tickets.includes(r.ticket))
          .map((r) => r.company + " · " + r.recipient)
          .join("\n"),
    )
  )
    return;
  busy = true;
  busyLabel();
  try {
    modal(
      L("Checking listings…", "Verificando vagas…"),
      info(
        L(
          "Please wait. Check Reports before trying again.",
          "Aguarde. Confira os relatórios antes de tentar novamente.",
        ),
      ),
    );
    await api("dispatch", { tickets, confirm: true });
    await load();
    showReport(await api("report", { id: state.reports[0].id }));
  } finally {
    busy = false;
    busyLabel();
  }
}
