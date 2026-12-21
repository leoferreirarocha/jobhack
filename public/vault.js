// The passphrase only lives in this dialog and the current loopback request.
function vaultPanel() {
  modal(
    L(
      "Profile & resumes · encrypted backup",
      "Perfil e currículos · backup criptografado",
    ),
    `<div class="stack">
 <label><input type="checkbox" id="workspaceBackup"> ${L("Include the local job workspace", "Incluir todo o histórico local de vagas")}</label>
 <small>${L("Also include listings, tracked applications, outcomes, alerts and reports. Source connections, passwords, Fill answers and schedules stay on this PC.", "Essa opção acrescenta anúncios, candidaturas, resultados, alertas e relatórios. Conexões de fontes, senhas, respostas do Fill e agenda ficam neste computador.")}</small><div class="pathBanner"><h3>${L("Keep your characters", "Guarde seus personagens")}</h3>
 <small>${L("Includes characters, skill trees, equipment, resumes, saved searches, projects, contacts and duplicate protection.", "Inclui personagens, trilhas, equipamentos, currículos, buscas salvas, projetos, contatos e proteção contra duplicatas.")}</small></div>
 ${input(L("Passphrase · 12 or more characters", "Frase secreta · 12 caracteres ou mais"), "savePass", "", "", "password", 'minlength="12" maxlength="256" autocomplete="new-password"')}
 <small>${L("There is no recovery if you lose it. Only open backups you created yourself.", "Não há recuperação da senha. Abra somente arquivos que você mesmo criou.")}</small>
 <details class="medalBook" open><summary>${L("Create an encrypted file", "Criar arquivo protegido")}</summary><div class="stack">${input(L("Repeat passphrase", "Repita a frase secreta"), "confirmPass", "", "", "password", 'maxlength="256" autocomplete="new-password"')}${btn("vault-save", L("Download backup", "Baixar backup"), "download", "primary")}</div></details>
 <label>${L("Restore a .jhs file", "Restaurar arquivo .jhs")}<input id="saveFile" type="file" accept=".jhs"></label>
 ${btn("vault-check", L("Check file first", "Verificar antes de restaurar"), "upload")}
 <div id="vaultStatus" role="status"></div></div>`,
  );
}
async function vaultAction(cmd, id) {
  if (cmd === "open") return vaultPanel();
  const password = $("[name=savePass]").value;
  if (password.length < 12)
    throw Error(
      L("Use at least 12 characters.", "Use pelo menos 12 caracteres."),
    );
  const status = $("#vaultStatus"),
    backup = cmd === "save",
    file = $("#saveFile").files[0];
  if (backup && password !== $("[name=confirmPass]").value)
    throw Error(L("Passphrases do not match.", "As frases não coincidem."));
  if (!backup && (!file || file.size > 134217728))
    throw Error(
      L(
        "Choose a .jhs backup up to 128 MiB.",
        "Escolha um backup .jhs de até 128 MiB.",
      ),
    );
  const body = backup
    ? JSON.stringify({ password, workspace: $("#workspaceBackup").checked })
    : new Blob([
        JSON.stringify({ password, confirm: cmd === "apply" ? id : "" }) + "\n",
        file,
      ]);
  status.textContent = L("Checking…", "Verificando…");
  const response = await fetch(
    "/api/" + (backup ? "backupVault" : "restoreVault"),
    {
      method: "POST",
      headers: { "X-JobHack": token },
      body,
      cache: "no-store",
    },
  );
  if (!status.isConnected) return;
  if (!response.ok) {
    status.textContent = L(
      "Check the file and passphrase. No changes were applied.",
      "Confira o arquivo e a frase secreta. Nenhuma alteração foi aplicada.",
    );
    return;
  }
  if (backup) {
    download(await response.blob(), "JobHack-" + state.progress.day + ".jhs");
    status.textContent = L(
      "Encrypted backup ready.",
      "Backup criptografado gerado.",
    );
    $("[name=confirmPass]").value = "";
    $("[name=savePass]").value = "";
    return;
  }
  const r = await response.json();
  if (cmd === "check") {
    status.innerHTML = `<div class="stack"><h3>${esc(stamp(r.at))} · ${r.characters} ${L("careers", "carreiras")} · ${r.versions} PDFs · ${r.xp} XP</h3>
 ${r.workspace ? info(L("This also replaces job history, outcomes and reports.", "Também substitui histórico de vagas, resultados e relatórios.") + " " + r.jobs + " " + L("jobs", "vagas") + " · " + r.tracked + " " + L("tracked", "acompanhadas")) : ""}
 ${info(L("This replaces character data and the resume collection, pauses email sending and keeps an encrypted undo file in local data using this passphrase. Close other copies first.", "A restauração substitui os personagens e a coleção de currículos e desliga os envios. Uma cópia do estado anterior ficará nos dados locais com a mesma frase secreta. Feche outras instâncias antes."))}
 ${btn("vault-apply", L("Replace my current collection", "Substituir minha coleção atual"), "rotate-ccw", "danger", r.digest)}</div>`;
    return;
  }
  workspaceRoutes.reset();
  dialog.close();
  await load();
  render();
  modal(
    L("Restored", "Restauração concluída"),
    info(
      L(
        "Previous save in your local data folder",
        "Cópia anterior na pasta de dados locais",
      ) +
        " · " +
        r.safety,
    ),
  );
}
