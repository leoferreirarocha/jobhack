function assistantPanel() {
  const s = state.resume || "";
  const site = (domain) =>
    (s.match(
      new RegExp(
        "(?:https?://)?(?:www\\.)?" + domain + "\\.com/[\\w./-]+",
        "i",
      ),
    ) || [""])[0];
  const name =
    s.trim().split("\n")[0]?.split(/[|•]/)[0].trim().slice(0, 90) || "";
  const parts = name.split(/\s+/);
  const summary = s.match(
    /^(?:resumo(?: profissional)?|(?:professional )?summary|perfil profissional)[: \t]*\r?\n\s*([^\n]+)/im,
  )?.[1];
  const intro = s.split(/\n/).slice(0, 5).join("\n");
  const phone = intro.match(
    /(?:^|[^\d])((?:\+\d{1,3}[ .-]?)?(?:\(\d{2,4}\)|\d{2,4})[ .-]\d{3,5}[ .-]\d{4})(?!\d)/m,
  )?.[1];
  const portfolio = intro.match(
    /(?:portfolio|portfólio|website|site)\s*[:|]\s*(https:\/\/[^\s|]+)/i,
  )?.[1];
  const values = {
    full: [L("Full name", "Nome completo"), name],
    first: [L("First name", "Primeiro nome"), parts[0]],
    last: [L("Last name", "Sobrenome"), parts.slice(1).join(" ")],
    email: ["Email", s.match(/[\w.+-]+@[\w.-]+\.[a-z]{2,}/i)?.[0]],
    phone: [L("Phone", "Telefone"), phone],
    city: [L("City", "Cidade")],
    country: [L("Country", "País")],
    region: [L("State or province", "Estado ou província")],
    school: [L("School or university", "Instituição de ensino")],
    field: [L("Field of study", "Área de formação")],
    linkedin: ["LinkedIn", site("linkedin")],
    github: ["GitHub", site("github")],
    portfolio: ["Portfolio", portfolio],
  };
  modal(
    L("Form assistant", "Assistente de formulários"),
    `<div class="stack">
 <div class="pathHeader">${glyph("bolt")}<div><span>JOBHACK FILL</span><h2>${L("Your contact card", "Seu cartão de contato")}</h2></div></div>
 <ol class="fillSteps"><li>${L("In Edge or Chrome, open Extensions, enable developer mode and choose Load unpacked. Pick the extension folder beside JobHack.exe.", "No Edge ou Chrome, abra Extensões, ative o modo do desenvolvedor e clique em Carregar sem compactação. Escolha a pasta extension ao lado de JobHack.exe.")}</li>
 <li>${L("Review these details. In JobHack Fill, connect this tab and use Read card, or copy and paste the card into My answers.", "Confira os dados. No JobHack Fill, conecte esta aba e use Ler cartão ou copie e cole o cartão em Minhas respostas.")}</li>
 <li>${L("On an HTTPS posting, choose Import full job to create a local draft. Review the company, description and link before saving.", "Em um anúncio HTTPS, clique em Importar vaga completa para criar um rascunho local. Confira a empresa, a descrição e o link antes de salvar.")}</li>
 <li>${L("Open the job form, scan it and check only the fields you want filled. Review and submit on the employer site.", "Abra o formulário, analise a página e marque só os campos desejados. Confira e envie pelo site da empresa.")}</li></ol>
 <div class="grid" id="transferFields">${Object.entries(values)
   .map(([k, [label, v]]) =>
     input(label, k, v || "", "", "text", 'maxlength="250"'),
   )
   .join(
     "",
   )}<label class="wide">${L("Professional summary", "Resumo profissional")}<textarea name="pitch" rows="3" maxlength="1800">${esc(summary?.trim().slice(0, 1800) || "")}</textarea></label></div>
 <small>${L("Copying places these details on your system clipboard. The optional extension saves answers locally only if you choose Save. It never submits or attaches files.", "A cópia coloca esses dados na área de transferência. A extensão só guarda respostas neste navegador se você clicar em Salvar. Ela não envia o formulário nem anexa arquivos.")}</small>
 <button class="primary" id="shareCard">${L("Copy reviewed card", "Copiar cartão revisado")}</button>
 <small role="status" id="copied"></small></div>`,
  );
  $("#shareCard").onclick = async () => {
    try {
      const fields = Object.fromEntries(
        [...dialog.querySelectorAll("#transferFields :is(input,textarea)")].map(
          (el) => [el.name, el.value.trim()],
        ),
      );
      await navigator.clipboard.writeText(
        JSON.stringify({ format: "JobHack Fill 1", fields }),
      );
      $("#copied").textContent = L(
        "Copied. Paste it into JobHack Fill only.",
        "Copiado. Cole somente no JobHack Fill.",
      );
    } catch {
      fail(
        new Error(
          L("Clipboard unavailable.", "Área de transferência indisponível."),
        ),
      );
    }
  };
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
    } else if (request?.action === "assistant") assistantPanel();
    else if (request?.action === "clip") {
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
