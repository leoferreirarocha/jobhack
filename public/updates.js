// New versions: a quiet line at the top, one click to install, and nothing else to do.
let updateTimer;
const updateText = {
  "The download was interrupted. Try again.": "O download foi interrompido. Tente de novo.",
  "The download does not match the published version. Try again.": "O arquivo baixado não confere com a versão publicada. Tente de novo.",
  "The download has the wrong size.": "O arquivo baixado tem o tamanho errado.",
  "The update came from an unexpected address.": "A atualização veio de um endereço inesperado.",
  "The update is not signed by the same publisher. It was not installed.": "A atualização não tem a assinatura do mesmo editor. Ela não foi instalada.",
  "Windows could not check the signature of the update.": "O Windows não conseguiu conferir a assinatura da atualização.",
  "The update could not start. The current version keeps working.": "A atualização não começou. A versão atual continua funcionando.",
  "No update to install.": "Não há atualização para instalar.",
  "Available only in the installed Windows app.": "Disponível só no aplicativo instalado no Windows.",
};
const updateNote = (text) => (state.language === "pt" ? updateText[text] || text : text);
async function updateCall(data) {
  state.app = await api("update", data);
  paintUpdate();
  return state.app;
}
function paintUpdate() {
  const bar = $("#updateBar"),
    app = state.app;
  if (!bar || !app) return;
  const found = app.found,
    run = app.progress;
  const working = run && ["downloading", "ready", "installing"].includes(run.state);
  bar.hidden = !found || (app.hidden && !run);
  if (bar.hidden) return;
  const share = working && run.size ? Math.round((run.done / run.size) * 100) : 0;
  bar.innerHTML = working
    ? `<b>${run.state === "downloading" ? L("Downloading JobHack ", "Baixando o JobHack ") + esc(found.version) + " · " + share + "%" : L("Installing. JobHack opens again in a moment.", "Instalando. O JobHack abre de novo em instantes.")}</b><progress max="100" value="${run.state === "downloading" ? share : 100}"></progress>`
    : `<b>JobHack ${esc(found.version)} ${L("is available", "está disponível")}</b>${run?.error ? `<span>${esc(updateNote(run.error))}</span>` : ""}<div class="actions">${found.ready && app.place !== "source" ? btn("update-install", L("Update now", "Atualizar agora"), "download", "primary") : ""}${btn("update-notes", L("What changed", "O que mudou"), "", "text")}${btn("update-hide", L("Later", "Depois"), "", "text")}</div>`;
  if (working) watchUpdate();
}
function watchUpdate() {
  clearTimeout(updateTimer);
  updateTimer = setTimeout(async () => {
    try {
      await updateCall({ op: "state" });
    } catch {
      // The app closed for the installer. The new one opens in its own tab.
      document.body.innerHTML = `<main class="wrap closedApp"><h1>${L("JobHack was updated", "O JobHack foi atualizado")}</h1><p>${L("It opens again in a new tab. You can close this one.", "Ele abre de novo em outra aba. Pode fechar esta.")}</p></main>`;
    }
  }, 700);
}
async function startUpdates() {
  await updateCall({ op: "check" });
  refreshHud();
  const last = localStorage.appVersion;
  localStorage.appVersion = state.app.version;
  if (last && last !== state.app.version)
    toast(L("JobHack updated to ", "JobHack atualizado para a versão ") + state.app.version);
}
function updateControls() {
  const app = state.app;
  if (!app) return "";
  return `<fieldset class="stack" id="updateBox"><legend>${L("Version ", "Versão ")}${esc(app.version)}</legend>
 <label class="check"><input type="checkbox" id="updateAuto" ${app.auto ? "checked" : ""}><span>${L("Look for new versions once a day", "Procurar novas versões uma vez por dia")}</span></label>
 <small>${L("Reads the public release page on GitHub. Nothing about you is sent.", "Lê a página pública de versões no GitHub. Nada sobre você é enviado.")}</small>
 <span role="status">${app.found ? "JobHack " + esc(app.found.version) + " " + L("is available", "está disponível") : app.error ? L("The last check did not finish.", "A última consulta não terminou.") : app.checked ? L("You have the latest version.", "Você tem a versão mais recente.") : ""}</span>
 <div class="actions">${btn("update-check", L("Check now", "Procurar agora"), "refresh-cw")}${app.found?.ready && app.place !== "source" ? btn("update-install", L("Update now", "Atualizar agora"), "download", "primary") : ""}</div></fieldset>`;
}
async function updateAction(key) {
  if (key === "check") {
    await updateCall({ op: "check", force: true });
    if ($("#updateBox")) $("#updateBox").outerHTML = updateControls();
  } else if (key === "hide")
    await updateCall({ op: "hide", version: state.app.found.version });
  else if (key === "notes") {
    const f = state.app.found;
    modal(
      "JobHack " + f.version,
      `<div class="stack"><p class="pre">${esc(f.notes) || L("No notes for this version.", "Sem notas para esta versão.")}</p>${f.page ? link(f.page, L("Open on GitHub", "Abrir no GitHub")) : ""}</div>`,
    );
  } else if (key === "install") {
    if (
      state.app.place === "portable" &&
      !confirm(
        L(
          "JobHack will be installed for your Windows user and open from there. Your data stays the same. The browser extension needs to be added again, once, from the new folder.",
          "O JobHack será instalado para o seu usuário do Windows e passará a abrir de lá. Seus dados continuam os mesmos. A extensão do navegador precisa ser adicionada de novo, uma única vez, pela pasta nova.",
        ),
      )
    )
      return;
    if (dialog.open) dialog.close();
    await updateCall({ op: "install" });
    watchUpdate();
  }
}
document.addEventListener("change", (e) => {
  if (e.target.id === "updateAuto")
    updateCall({ op: "auto", on: e.target.checked }).catch(fail);
});
