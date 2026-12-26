// JobHack Fill in the browser: how to add it once and what it does.
function assistantPanel() {
  const folder = state.app?.extension || "",
    active = document.documentElement.dataset.jobhackFill;
  modal(
    L("JobHack Fill", "JobHack Fill no navegador"),
    `<div class="stack">
 <div class="pathHeader">${glyph("bolt")}<div><span>JOBHACK FILL</span><h2>${active ? L("Connected", "Conectado") + " · " + esc(active) : L("Fill forms with your profile", "Preencha formulários com seu perfil")}</h2></div></div>
 <ol class="fillSteps"><li>${L("In Edge or Chrome, open Extensions and turn on developer mode.", "No Edge ou Chrome, abra Extensões e ative o modo do desenvolvedor.")}</li>
 <li>${L("Choose Load unpacked and pick this folder:", "Clique em Carregar sem compactação e escolha esta pasta:")}<br><code id="fillFolder">${esc(folder || L("extension, beside JobHack.exe", "extension, ao lado de JobHack.exe"))}</code>${folder ? " " + btn("copyFolder", L("Copy", "Copiar"), "", "text") : ""}</li>
 <li>${L("On this tab press Alt+Shift+K and choose Connect tab. It is needed only once.", "Nesta aba, pressione Alt+Shift+K e escolha Conectar aba. Só é preciso uma vez.")}</li>
 <li>${L("On a job form, press Alt+Shift+K and choose Answer with my JobHack profile. Review and submit on the employer site.", "No formulário da vaga, pressione Alt+Shift+K e escolha Responder com meu perfil do JobHack. Confira e envie pelo site da empresa.")}</li></ol>
 <small>${L("Answers come from your application profile and are not stored in the browser. When JobHack is updated, the extension updates with it.", "As respostas vêm do seu perfil de candidatura e não ficam guardadas no navegador. Quando o JobHack é atualizado, a extensão acompanha.")}</small>
 <div class="actions">${btn("nav", L("Open my application profile", "Abrir meu perfil de candidatura"), "user-round", "primary", "setup")}</div></div>`,
  );
}

// Only expose navigation and a draft form. Never take authorization or mail commands.
function connectAssistant() {
  document.documentElement.dataset.jobhackVersion = "0.21";
  document.documentElement.dataset.jobhackDesk = crypto.randomUUID();
  listenCompanion();
  connectFillLink();
  document.addEventListener("jobhack-desk", (event) => {
    if (!event.cancelable || typeof event.detail !== "string" || dialog.open)
      return;
    let request;
    try {
      request = JSON.parse(event.detail);
    } catch {
      return;
    }
    if (request?.action === "pilot") {
      if (view === "cv" && $("#cvText")?.value !== state.resume) return;
      if (view !== "auto") navigate("auto");
    } else if (request?.action === "clip") {
      const { url, text, title } = request;
      if (
        typeof text !== "string" ||
        !text.trim() ||
        text.length > 50000 ||
        typeof title !== "string" ||
        typeof url !== "string" ||
        !URL.canParse(url) ||
        new URL(url).protocol !== "https:"
      )
        return;
      manual();
      $("#manualFields").open = true;
      const fields = $("#manual").elements;
      fields.title.value = title.slice(0, 260);
      fields.text.value = text;
      fields.url.value = url;
      if (request.method) {
        $("#manual").dataset.method = request.method;
        $("#manual").dataset.context = JSON.stringify(
          request.contactContext || {},
        );
        $("#manual").dataset.contacts = JSON.stringify(
          request.publicLinks || [],
        );
        fields.company.value = String(request.company || "").slice(0, 130);
        fields.location.value = String(request.location || "").slice(0, 300);
        if (modes.includes(request.mode)) fields.mode.value = request.mode;
        const note = document.createElement("div");
        note.className = "wide importNote";
        note.textContent =
          (request.closed ? L("Closed · ", "Encerrada · ") : "") +
          (request.method === "structured"
            ? L("Structured job data", "Dados estruturados da vaga")
            : L("Job page", "Página da vaga")) +
          " · " +
          new URL(url).hostname +
          " · " +
          (request.truncated
            ? L(
                "First 50,000 characters only. ",
                "Somente os primeiros 50 mil caracteres. ",
              )
            : "") +
          L(
            "Review details and link before saving.",
            "Confira os dados e o link antes de salvar.",
          );
        $("#manual").prepend(note);
      }
      fields.company.focus();
    } else return;
    event.preventDefault();
  });
}
