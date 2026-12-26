// What JobHack looks at by itself: the mailbox, the portals and the daily summary.
const watchText = {
  "Enter a valid email address.": "Informe um e-mail válido.",
  "Enter the app password.": "Informe a senha de aplicativo.",
  "Enter the IMAP server of your provider.": "Informe o servidor IMAP do seu provedor.",
  "Outlook.com no longer accepts app passwords for reading. Use another provider or forward the messages.": "O Outlook.com não aceita mais senha de aplicativo para leitura. Use outro provedor ou encaminhe as mensagens.",
  "The email provider refused the address or the app password.": "O provedor recusou o e-mail ou a senha de aplicativo.",
  "The email server did not answer. Check the address of the IMAP server.": "O servidor de e-mail não respondeu. Confira o endereço do servidor IMAP.",
  "The mailbox could not be opened.": "Não foi possível abrir a caixa de entrada.",
  "Available only in the installed Windows app.": "Disponível só no aplicativo instalado no Windows.",
  "Refresh jobs first: there is no open job in a known portal.": "Atualize as vagas primeiro: não há vaga aberta em um portal conhecido.",
  "This message was already handled.": "Esta mensagem já foi tratada.",
  "Choose the time.": "Escolha o horário.",
};
const mailKinds = {
  confirmation: ["Confirmation", "Confirmação", "good"],
  interview: ["Interview", "Entrevista", "good"],
  rejection: ["Not selected", "Recusa", ""],
};
const portalStates = {
  ok: ["Form recognized", "Formulário reconhecido", "good"],
  changed: ["Form changed", "Formulário mudou", "warm"],
  login: ["Asks to sign in", "Pede acesso à conta", ""],
  person: ["Asks for a check by you", "Pede uma verificação sua", ""],
  closed: ["Only closed jobs found", "Só vagas encerradas", ""],
  unavailable: ["Did not answer", "Não respondeu", ""],
};
const day = (at) => (at ? new Date(at).toLocaleDateString(lang === "pt" ? "pt-BR" : "en-US") : "");
async function watchCall(data) {
  try {
    const r = await api("watch", data);
    state.watch = r;
    if (state.pending !== r.pending) {
      state.pending = r.pending;
      navBar();
    }
    return r;
  } catch (err) {
    throw new Error(state.language === "pt" ? watchText[err.message] || err.message : err.message);
  }
}
function drawWatch() {
  const box = $("#watch");
  if (box) box.outerHTML = watchPanel(true);
}
function mailBox() {
  const m = state.watch.mail;
  if (m.on)
    return `<p>${esc(m.user)} · ${m.error ? (m.error === "password" ? L("the provider refused the password", "o provedor recusou a senha") : L("the server did not answer", "o servidor não respondeu")) : m.read ? L("last read on ", "última leitura em ") + stamp(m.read) : L("not read yet", "ainda não lido")}</p><div class="actions">${btn("watch-read", L("Read now", "Ler agora"), "refresh-cw")}${btn("watch-mail-off", L("Stop and delete the password", "Parar e apagar a senha"), "trash-2", "danger")}</div>`;
  return `<form id="watchMail" class="stack" autocomplete="off"><div class="grid">${input(L("Email", "E-mail"), "user", state.plan.sender || "", "", "email", 'required maxlength="200"')}${input(L("App password", "Senha de aplicativo"), "password", "", "", "password", 'required maxlength="200" autocomplete="new-password"')}
 ${input(L("IMAP server (empty: found by the address)", "Servidor IMAP (vazio: definido pelo e-mail)"), "host", "", "imap.gmail.com", "text", 'maxlength="200"')}</div>
 <small>${L("Create an app password in the security page of your email account. It is protected by your Windows account.", "Crie uma senha de aplicativo na página de segurança da sua conta de e-mail. Ela fica protegida pela sua conta do Windows.")}</small><div class="actions"><button class="primary">${L("Turn on", "Ativar")}</button></div></form>`;
}
function portalBox() {
  const p = state.watch.portals;
  return `${p.portals.length ? `<div>${p.portals.map((r) => `<div class="record"><div><b>${esc(platformName(r.platform))}</b><small>${r.state === "changed" && r.ok ? L("Last recognized on ", "Reconhecido pela última vez em ") + day(r.ok) : day(r.at)}</small></div>${badge(two(portalStates[r.state]), portalStates[r.state][2])}</div>`).join("")}</div>` : ""}
 ${p.portals.some((r) => r.state === "changed") ? info(L("Applications in a portal whose form changed may stop and ask for you. Leave it out of the campaign, or start with a small pilot.", "Candidaturas em um portal cujo formulário mudou podem parar e pedir a sua ajuda. Deixe esse portal fora da campanha ou comece com um piloto pequeno.")) : ""}
 <div class="actions">${p.run ? `<span role="status">${L("Checking the portals…", "Testando os portais…")}</span>` : btn("watch-portals", L("Check the portals now", "Testar os portais agora"), "shield-check")}</div>`;
}
function watchPanel(open = false) {
  const w = state.watch;
  if (!w) return "";
  if (w.portals.run) followPortals();
  const on = w.on || w.mail.on;
  return `<details class="panel routines" id="watch" ${open || $("#watch")?.open || w.portals.portals.some((p) => p.state === "changed") ? "open" : ""}><summary><h2>${L("Summary, email and portals", "Resumo, e-mail e portais")}</h2>${badge(on ? L("On", "Ativo") : L("Optional", "Opcional"), on ? "good" : "")}<span>${L("A Windows notification a day, answers from employers recognized in your email, and a check of the forms.", "Um aviso do Windows por dia, respostas das empresas reconhecidas no seu e-mail e um teste dos formulários.")}</span></summary>
 <div class="stack">
 <section class="stack"><h3>${L("Daily summary", "Resumo diário")}</h3><p>${L("Sent, pending and interviews, in one Windows notification. The same run reads the email and, once a week, checks the portals.", "Enviadas, pendentes e entrevistas, em um aviso do Windows. A mesma execução lê o e-mail e, uma vez por semana, testa os portais.")}</p>
 ${w.supported ? `<form id="watchDaily" class="pilotRow">${check("on", L("Show it every day at", "Mostrar todos os dias às"), w.on)}<input type="time" name="time" value="${esc(w.time)}" required aria-label="${L("Time", "Horário")}"><button>${t("Save")}</button>${btn("watch-show", L("Show one now", "Mostrar um agora"), "bell", "text")}</form>` : info(L("Available in the installed Windows app.", "Disponível no aplicativo instalado no Windows."))}</section>
 <section class="stack"><h3>${L("Answers in your email", "Respostas no seu e-mail")}</h3><p>${L("Recognizes confirmations, interviews and refusals of the jobs you applied to. Messages are only read: nothing is marked, answered or deleted. JobHack keeps the subject, the date and the domain of the sender.", "Reconhece confirmações, entrevistas e recusas das vagas a que você se candidatou. As mensagens são só lidas: nada é marcado, respondido ou apagado. O JobHack guarda só o assunto, a data e o domínio de quem enviou.")}</p>${mailBox()}</section>
 <section class="stack"><h3>${L("Portal check", "Teste dos portais")}</h3><p>${L("Opens a job of each portal and checks that the form is still the one JobHack knows. It fills and sends nothing.", "Abre uma vaga de cada portal e confere se o formulário ainda é o que o JobHack conhece. Não preenche nem envia nada.")}</p><div id="portalBox">${portalBox()}</div></section></div></details>`;
}
let portalTimer;
function followPortals() {
  clearTimeout(portalTimer);
  portalTimer = setTimeout(async () => {
    try {
      await watchCall({ op: "state" });
    } catch {
      return;
    }
    if ($("#portalBox")) $("#portalBox").innerHTML = portalBox();
    if (state.watch.portals.run) followPortals();
    else if ($("#campaign")) campaignCount();
  }, 1500);
}
function mailRow(r, act) {
  return `<div class="record"><div><b>${esc(r.title)}</b>${esc(r.company)}<small>${badge(two(mailKinds[r.said || r.kind]), mailKinds[r.said || r.kind][2])} ${stamp(r.at)} · ${esc(r.sender)} · ${esc(r.subject)}</small></div><div class="actions">${act}</div></div>`;
}
const mailAsk = (r) =>
  mailRow(r, btn("watch-confirm", L("Confirm", "Confirmar"), "check", "primary", r.id) + btn("watch-dismiss", L("Not this", "Não é isso"), "", "text", r.id));
function mailSignals() {
  const rows = state.watch?.mail.recent || [];
  if (!rows.length) return "";
  return `<details class="panel mailSignals" ${rows.some((r) => r.status === "suggested") ? "open" : ""}><summary>${L("Recognized in your email", "Reconhecido no seu e-mail")} · ${rows.length}</summary>${rows.map((r) => (r.status === "suggested" ? mailAsk(r) : mailRow(r, btn("watch-undo", L("Undo", "Desfazer"), "rotate-ccw", "text", r.id)))).join("")}</details>`;
}
async function showSignals() {
  await load();
  // A form being filled in is left as it is.
  if (view === "track" || view === "reports") render();
  else navBar();
}
async function mailChanged(count) {
  if (!count) return;
  await showSignals();
  toast(L("New answers recognized in your email", "Novas respostas reconhecidas no seu e-mail"));
}
async function startWatch() {
  if (state.watch?.mail.on) await mailChanged((await watchCall({ op: "open" })).count);
}
async function watchAction(key, id) {
  if (key === "portals") {
    try {
      state.watch.portals = await api("applyHealth");
    } catch (err) {
      throw new Error(state.language === "pt" ? watchText[err.message] || err.message : err.message);
    }
    drawWatch();
  } else if (key === "show") {
    const r = await watchCall({ op: "show" });
    toast(r.shown.shown ? L("Look at the corner of the screen.", "Veja o canto da tela.") : L("Windows did not show the notification. Check the notification settings.", "O Windows não mostrou o aviso. Confira as configurações de notificação."));
  } else if (key === "read") {
    const r = await watchCall({ op: "read" });
    drawWatch();
    if (r.count) await mailChanged(r.count);
    else if (!r.mail.error) toast(L("Nothing new", "Nada novo"));
  } else if (key === "mail-off") {
    await watchCall({ op: "mail", on: false });
    drawWatch();
  } else {
    const listed = !!$("#acPending");
    await watchCall({ op: "signal", id: Number(id), choice: key });
    await showSignals();
    if (listed) await pendingPanel();
  }
}
async function watchSubmit(form) {
  const f = new FormData(form);
  if (form.id === "watchDaily") {
    await watchCall({ op: "summary", on: f.has("on"), time: f.get("time") });
    drawWatch();
    toast(state.watch.on ? L("Daily summary on", "Resumo diário ativo") : L("Daily summary off", "Resumo diário desligado"));
    return;
  }
  const r = await watchCall({ op: "mail", on: true, user: f.get("user"), password: f.get("password"), host: f.get("host") });
  drawWatch();
  toast(L("Email reading on", "Leitura do e-mail ativa"));
  await mailChanged(r.count);
}
