// Outcome tracking stays separate from the resume scorer and the delivery gate.
function followFields(j) {
  const o = j.outcome || {},
    chosen = o.version;
  const docs = cards.filter((c) => c.num !== 0 || state.resume);
  const option = (n, label) =>
    `<option value="${n}" ${chosen === n ? "selected" : ""}>${esc(label)}</option>`;
  const label = L("Resume used", "Currículo enviado");
  return `<div id="applicationFields" class="stack">
 ${o.accepted ? `<small>${label} · ${sourceName(chosen)} · ${L("Accepted by mail server", "Aceito pelo servidor de e-mail")}</small>` : `<label>${label}<select name="usedResume"><option value="">${L("Not recorded", "Não informado")}</option>${chosen != null && !docs.some((x) => x.num === chosen) ? option(chosen, sourceName(chosen) + L(" · archived reference", " · referência antiga")) : ""}${docs.map((c) => option(c.num, docTitle(c))).join("")}</select></label>`}
 ${input(L("Profession for reports", "Profissão para relatórios"), "profession", o.role || "", j.title, "text", 'maxlength="160"')}
 </div>`;
}
function toggleApplicationFields() {
  const form = $("#follow");
  if (!form) return;
  $("#applicationFields").hidden =
    !stages.slice(1, 4).includes(form.elements.status.value) &&
    !activeJob.outcome?.job;
}
document.addEventListener("change", (e) => {
  if (e.target.matches("#follow [name=status]")) toggleApplicationFields();
});
function outcomesButton() {
  return btn(
    "pulse-history",
    L("Application performance", "Desempenho das candidaturas"),
    "chart-column",
    "text",
  );
}
async function outcomePanel() {
  const rows = await api("outcomes");
  const tabs = {
    version: L("Resume", "Currículo"),
    company: L("Company", "Empresa"),
    role: L("Profession", "Profissão"),
  };
  modal(
    L("Application performance", "Desempenho das candidaturas"),
    `<div class="stack historyPane">
 <div class="historyHero"><small>${L("My jobs", "Minhas vagas")}</small>
 <div class="metrics"></div></div>
 <div class="pulseFilter"><label>${L("Group by", "Agrupar por")}<select id="historyGroup">${choicesFor(tabs, "version")}</select></label>
 <label>${L("First recorded", "Primeiro registro")}<select id="historyPeriod">${choicesFor({ all: L("All dates", "Todas as datas"), 30: L("Last 30 days", "Últimos 30 dias"), 90: L("Last 90 days", "Últimos 90 dias") }, "all")}</select></label></div>
 <small>${L("One application per job. Interview rates use recorded interviews only. Prior records with unknown dates appear under All dates.", "Uma candidatura por vaga. A taxa considera só entrevistas registradas. Registros sem data aparecem em Todas as datas.")}</small>
 <div class="histRows"></div></div>`,
  );
  const count = (batch) => [
    batch.length,
    batch.filter((r) => r.interview_at).length,
    batch.filter((r) => r.offer_at).length,
  ];
  const paint = () => {
    const key = $("#historyGroup").value,
      n = Number($("#historyPeriod").value);
    const start = new Date(state.progress.day + "T12:00:00");
    if (n) start.setDate(start.getDate() - n + 1);
    const selection = rows.filter(
      (r) =>
        !n ||
        (r.first_at &&
          new Date(r.first_at.slice(0, 10) + "T12:00:00") >= start),
    );
    const labels = [
      L("Applications", "Candidaturas"),
      L("Interviews", "Entrevistas"),
      L("Offers", "Propostas"),
    ];
    $(".historyPane .metrics").innerHTML = count(selection)
      .map((number, i) => `<div><b>${number}</b>${labels[i]}</div>`)
      .join("");
    const groups = new Map();
    for (const r of selection) {
      const v =
        key === "version"
          ? r.version == null
            ? L("Not recorded", "Não informado")
            : r.version === 0
              ? L("Main resume", "Currículo principal")
              : r.available
                ? docTitle(
                    cards.find((c) => c.num === r.version) || {
                      num: r.version,
                      title: r.title,
                    },
                  )
                : "#" + r.version + L(" · deleted", " · excluído")
          : r[key];
      const id = v.toLowerCase().trim();
      if (!groups.has(id)) groups.set(id, { v, list: [] });
      groups.get(id).list.push(r);
    }
    $(".histRows").innerHTML =
      [...groups.values()]
        .sort((a, b) => b.list.length - a.list.length)
        .map(({ v, list }) => {
          const c = count(list),
            rate = Math.round((100 * c[1]) / c[0]);
          return `<details class="outcomeGroup"><summary><strong>${esc(v)}</strong><b>${rate}% ${L("interviewed", "com entrevista")}</b><span>${c.map((x, i) => labels[i] + " " + x).join(" · ")}</span><progress max="100" value="${rate}"></progress></summary>
      ${list.map((r) => `<div class="noticeItem"><div><strong>${esc(r.title)}</strong><small>${esc(r.company)} · ${esc(r.first_at?.slice(0, 10) || "—")} · ${esc(labelOf(r.status || ""))}</small></div>${btn("detail", L("View job", "Ver vaga"), "arrow-right", "text", r.job)}</div>`).join("")}
    </details>`;
        })
        .join("") ||
      empty(
        L(
          "No applications recorded here yet",
          "Nenhuma candidatura neste período",
        ),
        L(
          "Track a job and set its stage to Applied, Interview or Offer.",
          "Acompanhe uma vaga e marque Candidatura, Entrevista ou Proposta.",
        ),
      );
  };
  $("#historyGroup").onchange = $("#historyPeriod").onchange = paint;
  paint();
}

function upcoming() {
  const today = new Date(),
    key = (d) =>
      [
        d.getFullYear(),
        String(d.getMonth() + 1).padStart(2, "0"),
        String(d.getDate()).padStart(2, "0"),
      ].join("-");
  const now = key(today);
  today.setDate(today.getDate() + 7);
  const tasks = [
    ...toolCards("person")
      .filter((c) => c.history?.at(-1)?.kind !== "closed")
      .map((c) => ({
        due: c.due,
        name: c.name,
        sub: c.company,
        id: c.id,
        action: "quest-log",
      })),
    ...tracked.items
      .filter((j) => !["Oculta", "Encerrada"].includes(j.status))
      .map((j) => ({
        due: j.follow,
        name: j.company,
        sub: j.title,
        id: j.id,
        action: "detail",
      })),
  ]
    .filter((x) => x.due && x.due <= key(today))
    .sort((a, b) => a.due.localeCompare(b.due));
  return {
    now,
    tasks,
    updates: visibleAlerts().filter((x) => x.n > state.tools.read),
  };
}
function refreshBell() {
  if (!state?.tools || !tracked || !result) return;
  const { now, tasks, updates } = upcoming();
  const count = tasks.filter((t) => t.due <= now).length + updates.length;
  const button = $("#inbox");
  const label =
    L("Notifications", "Notificações") + (count ? " · " + count : "");
  button.setAttribute("aria-label", label);
  button.title = label;
  button.dataset.count = count ? String(Math.min(count, 99)) : "";
}
function notifications() {
  const { now, tasks, updates } = upcoming();
  const section = (list, title) =>
    list.length
      ? `<section><h3>${title}</h3>${list.map((x) => `<div class="noticeItem"><div><strong>${esc(x.name)}</strong><small>${x.sub ? esc(x.sub) + " · " : ""}${esc(new Date(x.due + "T12:00:00").toLocaleDateString(lang === "pt" ? "pt-BR" : "en-US"))}</small></div>${btn(x.action, x.action === "detail" ? L("View job", "Ver vaga") : L("Log contact", "Registrar contato"), "arrow-right", "text", x.id)}</div>`).join("")}</section>`
      : "";
  modal(
    L("Notifications", "Notificações"),
    `<div class="stack inboxPane"><div class="actions">${btn("tool-person", L("Contacts", "Contatos"), "messages-square")}${btn("tool-edit", L("Add reminder", "Criar lembrete"), "plus", "text", "person")}</div>
 ${tasks.length ? "" : info(L("No follow-ups due in the next week.", "Nenhum retorno previsto nos próximos sete dias."))}
 ${section(
   tasks.filter((x) => x.due <= now),
   L("Due today or overdue", "Hoje ou em atraso"),
 )}
 ${section(
   tasks.filter((x) => x.due > now),
   L("Next seven days", "Próximos sete dias"),
 )}
 <div class="heading"><h3>${L("Listing updates", "Atualizações de vagas")} · ${updates.length}</h3>${btn("tool-alerts", L("All alerts", "Todos os alertas"), "arrow-right", "text")}</div>
 ${updates
   .slice(0, 6)
   .map(
     (x) =>
       `<div class="noticeItem"><div><strong>${esc(x.title)}</strong><small>${esc(x.company)} · ${stamp(x.at)}</small></div>${btn("detail", L("View job", "Ver vaga"), "arrow-right", "text", x.id)}</div>`,
   )
   .join("")}</div>`,
  );
}
async function pulseAction(command, id) {
  if (command === "history") return outcomePanel();
  if (command === "inbox") return notifications();
  if (command === "season") return seasonPanel();
  if (command === "look") {
    await saveSettings({ scene: id });
    updateWorld();
    playFX("gear");
    return seasonPanel();
  }
}
