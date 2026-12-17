function localizeShell() {
  document.documentElement.lang = L("en", "pt-BR");
  $("#lang span").textContent = L("Português", "English");
  $("#localData").innerHTML = L(
    "Local data<small>On this PC</small>",
    "Dados locais<small>Neste computador</small>",
  );
  $('[data-action="exit"] span').textContent = L("Quit", "Encerrar");
  busyLabel();
}
async function switchLanguage() {
  const old = view === "cv" ? $("#cvText").value : null;
  if (
    ["auto", "outreach"].includes(view) &&
    !confirm(
      L(
        "Switch language and discard unsaved edits?",
        "Mudar de idioma e descartar alterações não salvas?",
      ),
    )
  )
    return;
  const next = L("pt", "en");
  await api("language", { lang: next });
  state.language = next;
  lang = next;
  localizeShell();
  render();
  if (old !== null) $("#cvText").value = old;
}
function resumePanel() {
  return `<section class="studio panel"><div><span class="eyebrow">${L("RESUME STUDIO", "ESTÚDIO DE CURRÍCULO")} · A4</span><h2>${L("One page, tailored to your next role", "Uma página para o seu próximo cargo")}</h2>
  <p>${L("Choose a posting or use the most frequent requirements in your search. Review the edits before exporting.", "Escolha uma vaga ou use os requisitos mais frequentes da busca. Revise as alterações antes de exportar.")}</p>
  <div class="actions">${state.resume ? btn("fitCV", L("Create a version", "Criar versão"), "sparkles", "primary") : info(L("Start by saving your resume below.", "Comece salvando o currículo abaixo."))}${btn("manual", t("Paste listing"), "plus")}${btn("lab-kit", L("Equipment", "Equipamento"), "star")}${btn("opt-open", L("Optimizer", "Otimizador"), "sparkles")}</div></div>
  <div aria-hidden="true" class="paper"><b></b><i></i><i></i><b></b><i></i><i></i><i></i><b></b><i></i><i></i></div></section>`;
}
function resumeOptions() {
  if ($("#cvText")?.value !== state.resume)
    return toast(
      L("Save the base resume first.", "Salve o currículo base primeiro."),
    );
  modal(
    L("Choose a target", "Escolha o objetivo"),
    `<div class="stack"><section class="panel"><h3>${L("Across your search", "Para sua área")}</h3><p>${esc(state.profile.roles || L("Set a job title in Find jobs first.", "Defina um cargo em Explorar vagas primeiro."))} · ${result.items.length} ${L("listings", "vagas")}</p>${state.profile.roles && result.items.length ? btn("area", t("Tailor one page"), "chart-column", "primary") : btn("nav", t("Find jobs"), "search", "", "explore")}</section>
  <h3>${L("For one listing", "Para uma vaga")}</h3>${btn("manual", t("Paste listing"), "plus")}
  <input id="chooseJob" placeholder="${L("Filter by company or role", "Filtrar por empresa ou cargo")}"><div id="choices" class="stack"></div></div>`,
  );
  const box = $("#chooseJob");
  const show = () =>
    ($("#choices").innerHTML =
      result.items
        .filter((j) =>
          (j.title + " " + j.company)
            .toLowerCase()
            .includes(box.value.toLowerCase()),
        )
        .slice(0, 40)
        .map((j) =>
          btn("pick", j.title + " · " + j.company, "file-text", "", j.id),
        )
        .join("") || empty(L("No listings here yet", "Sem vagas nesta busca")));
  box.oninput = show;
  show();
}
async function adapt(area, recipe = null, rewrite = false) {
  if (
    !state.resume &&
    !(area ? equipped : (recipe?.version ?? activeJob?.sourceNum ?? equipped))
  )
    return navigate("cv");
  if (area && !state.profile.roles)
    return modal(
      L("Choose a role", "Escolha o cargo"),
      btn("nav", t("Find jobs"), "search", "primary", "explore"),
    );
  await saveStyle;
  const trigger = dialog.querySelector("button:disabled");
  if (trigger) trigger.setAttribute("aria-busy", "true");
  let d;
  try {
    d = await api(
      "draft",
      area
        ? { editor: true }
        : {
            id: activeJob.id,
            recipe,
            skillsOnly: !recipe && !rewrite,
            editor: true,
            sourceNum: activeJob.sourceNum ?? equipped,
          },
    );
  } finally {
    trigger?.removeAttribute("aria-busy");
  }
  const collectionUpdate = refreshDeck(true, d.deck);
  editorDraft(
    d,
    d.job,
    area ? L("Role-based resume", "Currículo para a área") : activeJob.title,
    `<div class="heading">${d.version ? badge(L("Collected #", "Coletado #") + d.version, "good") : info(L("All terms kept. Shorten the draft to fit one page before saving.", "Todos os termos foram mantidos. Encurte o texto para caber em uma página antes de salvar."))}${removeDoc(d.version)}<small>${area ? d.sample + L(" listings", " vagas") : esc(activeJob.company)}</small>${!area && activeJob.url ? link(activeJob.url, t("View original")) : ""}<details class="checks"><summary>${L("Matches & omissions", "Termos e cortes")}</summary><div><h3>${L("Terms with resume evidence", "Termos com evidência no currículo")}</h3><div class="chips">${d.matched.map((k) => badge(k, "good")).join("") || L("No common terms detected.", "Nenhum termo em comum.")}</div></div>
 <details><summary>${L("Requirements to verify", "Requisitos a verificar")} (${d.gaps.length})</summary><p>${d.gaps.map((x) => esc(labelOf(x))).join(", ")}</p></details>
 <details><summary>${L("Original lines replaced or omitted", "Linhas substituídas ou removidas")} (${d.omitted.length})</summary><div class="pre">${esc(d.omitted.join("\n"))}</div></details></details></div>${area && d.sample < 5 ? info(t("Small sample. Widen the search before drawing conclusions.")) : ""}`,
  );
  await collectionUpdate;
}
function catalogPanel() {
  return `<div class="panel"><span class="eyebrow">${L("SOURCE LIBRARY", "CATÁLOGO")}</span><h2>${Object.keys(state.catalog).length} ${L("public job boards", "fontes públicas")}</h2>
  <p>${L("Pick individual companies or add a group. Connecting sources pauses automatic applications until reauthorized.", "Escolha empresas ou adicione um grupo. Conectar fontes pausa as candidaturas até nova autorização.")}</p>
  ${btn("catalog", L("Browse sources", "Ver catálogo"), "database", "primary")}</div>`;
}
function catalog(initial = "all") {
  const current = new Set(state.boards.map((b) => b.id));
  const entries = Object.entries(state.catalog)
    .filter(([k]) => !current.has(k))
    .sort((a, b) => a[1].localeCompare(b[1]));
  if (!entries.length)
    return toast(
      L(
        "All catalog sources are connected.",
        "Todas as fontes do catálogo estão conectadas.",
      ),
    );
  modal(
    L("Connect more sources", "Conectar mais fontes"),
    `<form id="connect" class="stack">
 <div class="row"><select id="pack"><option value="all">${L("All sources", "Todas as fontes")}</option><option value="gupy">Gupy · Brasil</option>${Object.keys(
   state.brazil,
 )
   .map((k) => `<option value="${k}">${sectorName(k)}</option>`)
   .join(
     "",
   )}<option value="games">Games</option><option value="br">${L("Brazil", "Brasil")}</option><option value="feed">RSS / Atom</option><option value="workable">Workable</option><option value="ashby">Ashby</option><option value="greenhouse">Greenhouse</option><option value="lever">Lever</option></select>
 <input id="boardQuery" placeholder="${t("Company")}"></div>
 <div class="row"><button type="button" id="visible">${L("Select visible", "Marcar visíveis")}</button><button type="button" id="clearBoards">${L("Clear", "Limpar")}</button>
 <button class="primary" id="applyBoards"></button></div>
 <div class="grid" id="catalog">${entries.map(([k, v]) => check("ids", v + " · " + k.split(":")[0], false, k)).join("")}</div></form>`,
  );
  const picks = [...dialog.querySelectorAll('[name="ids"]')];
  const packs = {
    games: { test: (key) => Object.hasOwn(state.studios, key) },
    br: /gupy:|studio:67bits|feed:brazil|lever:fanatee|community:|ciandt|quintoandar|gympass|vtex|stone|inter$|wildlife|xpinc|jusbrasil|c6bank|bees|agibank|ebanx|bancopan|ifoodcarreiras|doordashinternational|sumup|brex/i,
  };
  function update() {
    const pack = $("#pack").value,
      q = $("#boardQuery").value.toLowerCase();
    for (const box of picks)
      box.parentElement.hidden = !(
        (pack === "all" ||
          (state.brazil[pack]
            ? state.brazil[pack].includes(box.value)
            : packs[pack]
              ? packs[pack].test(box.value)
              : box.value.startsWith(pack + ":"))) &&
        box.parentElement.textContent.toLowerCase().includes(q)
      );
    const n = picks.filter((x) => x.checked).length;
    $("#applyBoards").disabled = !n;
    $("#applyBoards").textContent = L("Connect", "Conectar") + " (" + n + ")";
  }
  $("#pack").value = initial;
  $("#pack").onchange = update;
  $("#boardQuery").oninput = update;
  $("#catalog").onchange = update;
  $("#visible").onclick = () => {
    picks
      .filter((x) => !x.parentElement.hidden)
      .forEach((x) => (x.checked = true));
    update();
  };
  $("#clearBoards").onclick = () => {
    picks.forEach((x) => (x.checked = false));
    update();
  };
  update();
}
function introduction(j) {
  const common = j.common?.slice(0, 3).map(labelOf).join(", ");
  const signature = state.plan.name || "";
  const body = L(
    `Hello,\n\nI saw the ${j.title} opening at ${j.company}. ${common ? "My background includes " + common + ". " : ""}What would you like the person joining the team to achieve in the first few months?\n\nThank you,\n${signature}`,
    `Olá!\n\nVi a oportunidade de ${j.title} na ${j.company}. ${common ? "Minha experiência inclui " + common + ". " : ""}Qual seria a principal entrega esperada de quem entrar na equipe nos primeiros meses?\n\nAgradeço pela atenção,\n${signature}`,
  );
  return {
    subject: L("Question about ", "Uma pergunta sobre ") + j.title,
    body,
  };
}
function outreach() {
  return `<div class="stack formpage"><section class="panel"><h2>${L("Reach hiring teams", "Fale com as equipes de recrutamento")}</h2>
 <p>${L("We look for public recruiting addresses in matching listings and on the same employer board. Review each source. Introductions use separate emails without attachments.", "Buscamos endereços públicos de recrutamento nas vagas compatíveis e no painel da mesma empresa. Confira cada fonte. As apresentações usam e-mails individuais, sem anexos.")}</p>
 ${info(L("Save SMTP settings and allowed domains in Autopilot. Automatic applications can stay off. Requires at least two shared terms.", "Salve SMTP e domínios autorizados em Piloto automático. As candidaturas automáticas podem ficar desligadas. Exige pelo menos dois termos em comum."))}
 <div class="actions">${btn("nav", t("Autopilot"), "settings", "", "auto")}${btn("prospect", L("Find contacts", "Buscar contatos"), "search")}</div>
 <small>${L("Minimum match", "Cobertura mínima")} ${state.plan.threshold}% · ${L("Daily outreach cap", "Limite diário de contatos")} ${Math.min(10, state.plan.cap)}</small></section>${contactOverview(toolCards("person"))}<div class="stack" id="prospects">${L("Looking for contacts…", "Buscando contatos…")}</div>
 <section class="panel"><h3>${L("Outreach history", "Histórico de contatos")}</h3>${state.introductions.map((r) => `<p>${esc(r.company)} · ${esc(r.address)} · ${stamp(r.at)} · ${esc(labelOf(r.status))}</p>`).join("") || "—"}</section></div>`;
}
async function prospect() {
  const root = $("#prospects");
  if (!root) return;
  const { items } = await api("contacts");
  root.innerHTML =
    items
      .map((j, i) => {
        const m = introduction(j);
        return `<section class="panel stack" data-mail="${esc(j.id)}" data-address="${esc(j.address)}">
   <div class="heading"><h3>${esc(j.company)}</h3>${badge(j.score + "%", "good")}</div><div>${esc(j.title)}<br><strong>${esc(j.address)}</strong></div>
   <small>${esc(j.proof)}</small><div class="actions">${link(j.url, L("Contact source", "Origem do contato"))}${j.url !== j.jobUrl ? link(j.jobUrl, t("View original")) : ""}</div>
   ${input(L("Subject", "Assunto"), "subject", m.subject, "", "text", 'maxlength="180"')}
   <textarea aria-label="${L("Message", "Mensagem")}" rows="6" maxlength="1500">${esc(m.body)}</textarea>
   ${j.allowed ? check("approved", L("Include this email in the review", "Incluir este e-mail na revisão")) : info(L("Authorize the verified domain in Autopilot first.", "Autorize primeiro o domínio verificado em Piloto automático."))}</section>`;
      })
      .join("") ||
    empty(
      L("No new recruiting addresses", "Nenhum novo contato"),
      L(
        "Check your search, match threshold and resume. You can also use Find the team in a listing.",
        "Confira busca, cobertura e currículo. Você também pode usar Pesquisar equipe em uma vaga.",
      ),
    );
  if (items.length)
    root.innerHTML += btn(
      "approve",
      L("Review selected emails", "Revisar e-mails selecionados"),
      "send",
      "primary",
    );
}
async function approve() {
  const items = [...document.querySelectorAll("[data-mail]")]
    .filter((el) => el.querySelector("[name=approved]")?.checked)
    .map((el) => ({
      id: el.dataset.mail,
      address: el.dataset.address,
      subject: el.querySelector("input[name=subject]").value,
      body: el.querySelector("textarea").value,
    }));
  if (!items.length)
    return toast(
      L("Select at least one message.", "Selecione ao menos uma mensagem."),
    );
  modal(
    L("Approve individual messages", "Aprovar mensagens individuais"),
    `<div class="stack">${items.map((i) => `<div class="panel"><strong>${esc(i.address)}</strong><h3>${esc(i.subject)}</h3><div class="pre">${esc(i.body)}</div></div>`).join("")}
 <button id="sendReviewed" class="primary">${L("Approve and send", "Aprovar e enviar")} (${items.length})</button></div>`,
  );
  $("#sendReviewed").onclick = async (e) => {
    const button = e.currentTarget;
    button.disabled = true;
    try {
      const { receipts } = await api("introduce", { items, approved: true });
      modal(
        L("Delivery status", "Estado dos envios"),
        `<div class="stack">${receipts.map(([addr, status]) => `<p>${esc(addr)} · ${esc(labelOf(status))}</p>`).join("")}
     ${receipts.some((r) => r[1] !== "Accepted by server") ? info(L("Stopped at the first error. Check your sent mail. Remaining messages were not sent.", "Interrompido no primeiro erro. Verifique sua caixa de saída. Os demais e-mails não foram enviados.")) : ""}</div>`,
      );
      await load();
      if (view === "outreach") render();
    } catch (err) {
      fail(err);
    } finally {
      button.disabled = false;
    }
  };
}
