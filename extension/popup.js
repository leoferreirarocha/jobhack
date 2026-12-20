const $ = (id) => document.getElementById(id);
const pt = localStorage.lang === "pt",
  L = (a, b) => (pt ? b : a);
document.documentElement.lang = pt ? "pt-BR" : "en";
const labels = {
  full: L("Full name", "Nome completo"),
  first: L("First name", "Primeiro nome"),
  last: L("Last name", "Sobrenome"),
  email: "Email",
  phone: L("Phone", "Telefone"),
  city: L("City", "Cidade"),
  country: L("Country", "País"),
  region: L("State or province", "Estado ou província"),
  school: L("School or university", "Instituição de ensino"),
  field: L("Field of study", "Área de formação"),
  linkedin: "LinkedIn",
  github: "GitHub",
  portfolio: "Portfolio",
  pitch: L("Professional summary", "Resumo profissional"),
};
const copy = {
  language: pt ? "EN" : "PT",
  title: L("From listing to application", "Da vaga à candidatura"),
  intro: L(
    "Import a listing or fill the fields you choose. You submit the application.",
    "Importe o anúncio ou preencha os campos que escolher. O envio é feito por você.",
  ),
  summary: L("My answers", "Minhas respostas"),
  save: L("Save locally", "Salvar localmente"),
  erase: L("Erase", "Apagar"),
  importLabel: L("Paste from JobHack", "Colar do JobHack"),
  import: L("Import for review", "Importar para revisão"),
  privacy: L(
    "Saving stores these answers unencrypted in this browser profile. No cloud sync.",
    "As respostas salvas ficam sem criptografia neste perfil do navegador. Sem sincronização.",
  ),
  scan: L("Scan application form", "Analisar formulário de candidatura"),
  fill: L("Fill selected fields", "Preencher selecionados"),
};
Object.entries(copy).forEach(([k, v]) => ($(k).textContent = v));
const fields = {},
  saved = JSON.parse(localStorage.answers || "{}");
for (const [key, title] of Object.entries(labels)) {
  const row = document.createElement("label");
  row.textContent = title;
  const box = document.createElement(key === "pitch" ? "textarea" : "input");
  box.id = "value-" + key;
  box.value = saved[key] || "";
  box.maxLength = key === "pitch" ? 1800 : 250;
  box.oninput = () => {
    $("preview").hidden = true;
  };
  fields[key] = box;
  row.append(box);
  $("values").append(row);
}
$("profile").open = !localStorage.answers;
const values = () =>
  Object.fromEntries(
    Object.entries(fields).map(([k, v]) => [k, v.value.trim()]),
  );
const notice = (text) => ($("notice").textContent = text);
$("language").onclick = () => {
  localStorage.lang = pt ? "en" : "pt";
  location.reload();
};
$("save").onclick = () => {
  localStorage.answers = JSON.stringify(values());
  $("profile").open = false;
  notice(L("Saved on this device.", "Salvo neste dispositivo."));
};
$("erase").onclick = () => {
  localStorage.removeItem("answers");
  localStorage.removeItem("remembered");
  location.reload();
};
function importValues(data) {
  if (!data || typeof data !== "object") throw Error();
  for (const [k, box] of Object.entries(fields))
    if (typeof data[k] === "string")
      box.value = data[k].slice(0, box.maxLength);
  $("preview").hidden = true;
  $("profile").open = true;
}
$("import").onclick = () => {
  try {
    const data = JSON.parse($("transfer").value);
    if (data.format !== "JobHack Fill 1") throw Error();
    importValues(data.fields);
    $("transfer").value = "";
    notice(
      L(
        "Review the imported answers before saving.",
        "Revise as respostas importadas antes de salvar.",
      ),
    );
  } catch {
    notice(
      L(
        "Paste the contact card from JobHack.",
        "Cole o cartão de contato do JobHack.",
      ),
    );
  }
};
const failed = () =>
  notice(
    L(
      "Open the extension again on an HTTPS application form.",
      "Abra a extensão novamente num formulário de candidatura HTTPS.",
    ),
  );
let snapshot;
async function execute(tabId, args = []) {
  const [r] = await chrome.scripting.executeScript({
    target: { tabId },
    func: applicationFields,
    args,
  });
  if (!r?.result || r.result.error) throw Error();
  return r.result;
}
$("scan").onclick = async () => {
  $("preview").hidden = true;
  $("rows").replaceChildren();
  try {
    const [tab] = await chrome.tabs.query({
      active: true,
      currentWindow: true,
    });
    const result = await execute(tab.id);
    snapshot = { id: tab.id, url: result.url, items: [] };
    $("site").textContent = new URL(result.url).host;
    const profile = values();
    for (const field of result.matches) {
      if (field.kind.startsWith("question:")) {
        reviewAnswer(field, snapshot);
        continue;
      }
      const value = profile[field.kind];
      if (!value) continue;
      const row = document.createElement("label"),
        box = document.createElement("input"),
        line = document.createElement("span");
      box.type = "checkbox";
      line.textContent = value;
      row.append(box, document.createTextNode(field.label), line);
      $("rows").append(row);
      snapshot.items.push({ box, field: { ...field, value } });
    }
    $("preview").hidden = !snapshot.items.length;
    notice(
      snapshot.items.length
        ? L(
            "Choose the fields you want to share.",
            "Escolha os campos que deseja compartilhar.",
          )
        : L(
            "No matching empty fields. Check your saved answers.",
            "Nenhum campo vazio compatível. Confira suas respostas.",
          ),
    );
  } catch {
    failed();
  }
};
$("fill").onclick = async () => {
  const picks = snapshot.items
    .filter((x) => x.box.checked)
    .map((x) =>
      x.input ? { ...x.field, value: x.input.value.trim() } : x.field,
    )
    .filter((x) => x.value);
  if (!picks.length)
    return notice(
      L("Select at least one field.", "Selecione pelo menos um campo."),
    );
  $("preview").hidden = true;
  try {
    const [tab] = await chrome.tabs.query({
      active: true,
      currentWindow: true,
    });
    if (tab.id !== snapshot.id) throw Error();
    const result = await execute(tab.id, [snapshot.url, picks]);
    notice(
      L("Filled ", "Preenchidos ") +
        result.count +
        " / " +
        picks.length +
        L(
          ". Review the page. Nothing submitted.",
          ". Confira a página. Nada enviado.",
        ),
    );
  } catch {
    failed();
  }
};
