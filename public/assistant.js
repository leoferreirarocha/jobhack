function assistantPanel() {
  const s = state.resume || "";
  const site = (domain) =>
    (s.match(
      new RegExp(
        "(?:https?://)?(?:www\\.)?" + domain + "\\.com/[\\w./-]+",
        "i",
      ),
    ) || [""])[0];
  const values = {
    full: [L("Full name", "Nome completo"), s.split("\n")[0]?.slice(0, 90)],
    email: ["Email", s.match(/[\w.+-]+@[\w.-]+\.[a-z]{2,}/i)?.[0]],
    phone: [L("Phone", "Telefone")],
    city: [L("City", "Cidade")],
    country: [L("Country", "País")],
    region: [L("State or province", "Estado ou província")],
    school: [L("School or university", "Instituição de ensino")],
    field: [L("Field of study", "Área de formação")],
    linkedin: ["LinkedIn", site("linkedin")],
    github: ["GitHub", site("github")],
    portfolio: ["Portfolio"],
  };
  modal(
    L("Form assistant", "Assistente de formulários"),
    `<div class="stack">
 <div class="pathHeader">${glyph("bolt")}<div><span>JOBHACK FILL</span><h2>${L("Your contact card", "Seu cartão de contato")}</h2></div></div>
 <ol class="fillSteps"><li>${L("In Edge or Chrome, open Extensions, enable developer mode and choose Load unpacked. Pick the extension folder beside JobHack.exe.", "No Edge ou Chrome, abra Extensões, ative o modo do desenvolvedor e clique em Carregar sem compactação. Escolha a pasta extension ao lado de JobHack.exe.")}</li>
 <li>${L("Review this card and copy it. In JobHack Fill, open My answers and Paste from JobHack.", "Revise e copie o cartão. No JobHack Fill abra Minhas respostas e Colar do JobHack.")}</li>
 <li>${L("Open the job form, scan it and check only the fields you want filled. Review and submit on the employer site.", "Abra o formulário, analise a página e marque só os campos desejados. Confira e envie pelo site da empresa.")}</li></ol>
 <div class="grid" id="transferFields">${Object.entries(values)
   .map(([k, [label, v]]) =>
     input(label, k, v || "", "", "text", 'maxlength="250"'),
   )
   .join("")}</div>
 <small>${L("Copying places these details on your system clipboard. The optional extension saves answers locally only if you choose Save. It never submits or attaches files.", "A cópia coloca esses dados na área de transferência. A extensão só guarda respostas neste navegador se você clicar em Salvar. Ela não envia o formulário nem anexa arquivos.")}</small>
 <button class="primary" id="shareCard">${L("Copy reviewed card", "Copiar cartão revisado")}</button>
 <small role="status" id="copied"></small></div>`,
  );
  $("#shareCard").onclick = async () => {
    try {
      const fields = Object.fromEntries(
        [...dialog.querySelectorAll("#transferFields input")].map((el) => [
          el.name,
          el.value.trim(),
        ]),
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
