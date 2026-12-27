// Application Profile Setup: facts, answer rules, files and a question tester.
Object.assign(ptLabels, {
  "Add your resume first.": "Adicione seu currículo primeiro.",
  "Answer not found.": "Resposta não encontrada.",
  "Authorize the answer rules first.": "Autorize as regras de resposta primeiro.",
  "Available only in the installed Windows app.": "Disponível apenas no aplicativo do Windows.",
  "Campaign not found.": "Campanha não encontrada.",
  "Check the API settings.": "Confira os dados da API.",
  "Check the campaign limits.": "Confira os limites da campanha.",
  "Check the intervals.": "Confira os intervalos.",
  "Check the platforms.": "Confira as plataformas.",
  "Choose CSV or JSON.": "Escolha CSV ou JSON.",
  "Choose a scope and an effect for each rule.": "Escolha onde cada exceção vale e o que fazer.",
  "Choose a speed.": "Escolha uma velocidade.",
  "Choose what to do with the resumes.": "Escolha o que fazer com os currículos.",
  "Enter the account and the password.": "Informe a conta e a senha.",
  "Enter the address of the portal.": "Informe o endereço do portal.",
  "Choose at least one channel.": "Escolha ao menos um canal.",
  "Choose one of the available options.": "Escolha uma das opções disponíveis.",
  "Choose one of the options.": "Escolha uma das opções.",
  "Choose the answers.": "Escolha as respostas.",
  "Choose the result.": "Escolha o resultado.",
  "Choose the resume to attach.": "Escolha o currículo a anexar.",
  "Choose the type of document.": "Escolha o tipo de documento.",
  "Complete your name and email in Application Profile Setup.": "Preencha nome e e-mail no Perfil de candidatura.",
  "Confirm the authorization to submit.": "Marque a autorização de envio.",
  "Enter a valid date.": "Informe uma data válida.",
  "Enter a valid number.": "Informe um número válido.",
  "Enter an HTTPS address.": "Informe um endereço HTTPS.",
  "Enter compensation as plain numbers.": "Informe a remuneração só com números, sem ponto de milhar.",
  "Enter the answer.": "Escreva a resposta.",
  "Enter years between 0 and 20.": "Informe entre 0 e 20 anos.",
  "Enter years between 0 and 60.": "Informe entre 0 e 60 anos.",
  "Invalid autonomy mode.": "Modo de autonomia inválido.",
  "Invalid autonomy rule.": "Exceção inválida.",
  "Invalid compensation rules.": "Regras de remuneração inválidas.",
  "Invalid exchange rates.": "Cotações inválidas.",
  "Invalid form.": "Formulário inválido.",
  "Invalid profile entry.": "Item do perfil inválido.",
  "No jobs match the campaign settings.": "Nenhuma vaga atende às opções da campanha.",
  "Pause the other campaign first.": "Pause a outra campanha primeiro.",
  "Protected value unavailable on this account.": "Dado protegido indisponível nesta conta do Windows.",
  "Save the email account first.": "Salve a conta de e-mail primeiro.",
  "Select the jobs.": "Selecione as vagas.",
  "Set up the email account and the authorized domains first.": "Configure a conta de e-mail e os domínios autorizados primeiro.",
  "Submitted applications are never repeated.": "Candidaturas enviadas nunca são repetidas.",
  "Task not found.": "Candidatura não encontrada.",
  "This action is not available now.": "Esta ação não está disponível agora.",
  "This application is not uncertain.": "O resultado desta candidatura não está incerto.",
  "This application is not waiting for authorization.": "Esta candidatura não aguarda autorização.",
  "This question was already answered.": "Esta pergunta já foi respondida.",
  "Unknown profile field.": "Campo do perfil desconhecido.",
  "Unknown state.": "Situação desconhecida.",
  "Use a PDF, PNG or JPG file up to 6 MB.": "Use um arquivo PDF, PNG ou JPG de até 6 MB.",
  "Use a three-letter currency.": "Use a moeda com três letras.",
  "Use dates as YYYY or YYYY-MM.": "Use datas como AAAA ou AAAA-MM.",
});
const SETUP = { data: null, tab: "personal" };
const setupWords = {
  high_school: ["High school", "Ensino médio"],
  technical: ["Technical course", "Curso técnico"],
  bachelor_ongoing: ["Bachelor's in progress", "Superior em andamento"],
  bachelor_incomplete: ["Bachelor's not completed", "Superior incompleto"],
  bachelor: ["Bachelor's degree", "Superior completo"],
  postgraduate: ["Postgraduate certificate", "Pós-graduação"],
  master: ["Master's degree", "Mestrado"],
  doctorate: ["Doctorate", "Doutorado"],
  yes: ["Yes", "Sim"],
  no: ["No", "Não"],
  remote: ["Remote", "Remoto"],
  hybrid: ["Hybrid", "Híbrido"],
  onsite: ["On site", "Presencial"],
  immediate: ["Immediately", "Imediatamente"],
  notice: ["After my notice period", "Depois do aviso prévio"],
  date: ["On a date", "Numa data"],
  review: ["Ask me each time", "Perguntar a cada vez"],
  decline: ["Choose “prefer not to answer”", "Marcar “prefiro não responder”"],
  professional: ["Professional", "Profissional"],
  internship: ["Internship", "Estágio"],
  freelance: ["Freelance", "Freelance"],
  independent: ["Independent project", "Projeto independente"],
  academic: ["Academic", "Acadêmico"],
  volunteer: ["Volunteer", "Voluntário"],
  theory: ["Theory only", "Conhecimento teórico"],
  familiar: ["Familiar", "Familiaridade"],
  practical: ["Practical use", "Uso prático"],
  proven: ["Proven results", "Experiência comprovada"],
  specialist: ["Expert", "Especialista"],
  physical: ["Physical", "Física"],
  hearing: ["Hearing", "Auditiva"],
  visual: ["Visual", "Visual"],
  intellectual: ["Intellectual", "Intelectual"],
  psychosocial: ["Psychosocial", "Psicossocial"],
  autism: ["Autism spectrum", "Transtorno do espectro autista"],
  neurodivergence: ["Neurodivergence", "Neurodivergência"],
  chronic: ["Long-term condition", "Condição crônica"],
  multiple: ["Multiple", "Múltipla"],
  rehabilitated: ["Rehabilitated worker (INSS)", "Reabilitado do INSS"],
  other: ["Other", "Outra"],
  basic: ["Basic", "Básico"],
  intermediate: ["Intermediate", "Intermediário"],
  advanced: ["Advanced", "Avançado"],
  fluent: ["Fluent", "Fluente"],
  native: ["Native", "Nativo"],
  company: ["Company", "Empresa"],
  title: ["Role", "Cargo"],
  start: ["Start (YYYY-MM)", "Início (AAAA-MM)"],
  end: ["End, blank if current", "Fim, vazio se atual"],
  kind: ["Kind", "Tipo"],
  mode: ["Work model", "Modelo de trabalho"],
  contract: ["Contract", "Contrato"],
  text: ["What you did", "O que você fez"],
  tools: ["Tools used", "Ferramentas usadas"],
  results: ["Results", "Resultados"],
  institution: ["Institution", "Instituição"],
  course: ["Course", "Curso"],
  degree: ["Degree", "Grau"],
  status: ["Status", "Situação"],
  detail: ["Details", "Detalhes"],
  name: ["Name", "Nome"],
  url: ["Link", "Link"],
  years: ["Years of use", "Anos de uso"],
  professionalYears: ["Professional years", "Anos profissionais"],
  practicalYears: ["Practical years", "Anos de prática"],
  academicYears: ["Academic years", "Anos acadêmicos"],
  level: ["Level", "Nível"],
  reading: ["Reading", "Leitura"],
  writing: ["Writing", "Escrita"],
  speaking: ["Speaking", "Conversação"],
  certificate: ["Certificate", "Certificado"],
  since: ["Since", "Desde"],
  ongoing: ["In progress", "Em andamento"],
  completed: ["Completed", "Concluído"],
  incomplete: ["Not completed", "Incompleto"],
};
const word = (key) => (setupWords[key] ? two(setupWords[key]) : key);
const choiceList = (list, current, blank = "") =>
  `<option value="">${esc(blank)}</option>` +
  list
    .map((k) => `<option value="${esc(k)}" ${k === current ? "selected" : ""}>${esc(word(k))}</option>`)
    .join("");
const origins = {
  user: ["Entered by you", "Informado por você"],
  resume: ["From your resume", "Do seu currículo"],
  workbench: ["From your saved cards", "Dos seus cartões salvos"],
};
function setup() {
  return `<div id="setupRoot">${icon("loader-circle")}</div>`;
}
async function mountSetup(sync = !SETUP.data) {
  SETUP.data = await api("applyProfile", { sync });
  drawSetup();
}
function drawSetup() {
  const root = $("#setupRoot"),
    d = SETUP.data;
  if (!root || !d) return;
  const extra = [
    ["rules", L("Answer rules", "Regras de resposta"), d.policy.authorized ? L("Authorized", "Autorizadas") : L("Not authorized", "Não autorizadas")],
    ["files", L("Files", "Arquivos"), d.files.length || ""],
    ["test", L("Test a question", "Testar uma pergunta"), ""],
  ];
  root.innerHTML = `<div class="setup"><nav class="setupNav" aria-label="Application Profile Setup">${d.categories
    .map((c) => setupTab(c.id, L(c.en, c.pt), c.done + "/" + c.total))
    .join("")}${extra.map((x) => setupTab(...x)).join("")}</nav><div id="setupPane">${setupPane()}</div></div>`;
}
const setupTab = (id, label, side) =>
  `<button type="button" data-action="ap-tab" data-id="${id}" ${SETUP.tab === id ? 'aria-current="true"' : ""}><span>${esc(label)}</span><small>${esc(side)}</small></button>`;
function setupPane() {
  if (SETUP.tab === "rules") return rulesPane();
  if (SETUP.tab === "files") return filesPane();
  if (SETUP.tab === "test") return testPane();
  const d = SETUP.data,
    category = d.categories.find((c) => c.id === SETUP.tab);
  const hints = {
    legal: L(
      "Only you can provide these. JobHack never deduces them, encrypts them with your Windows account and sends them only when a form asks.",
      "Só você pode informar estes dados. O JobHack nunca os deduz, criptografa tudo com sua conta do Windows e envia apenas quando um formulário pergunta.",
    ),
    skills: L(
      "Leave the years blank to calculate them from the dates of your jobs and projects.",
      "Deixe os anos em branco para calcular pelas datas dos seus cargos e projetos.",
    ),
    open: L(
      "Optional. Your own words become the base of answers about you.",
      "Opcional. Suas palavras viram a base das respostas sobre você.",
    ),
  };
  return `<form id="setupForm" class="panel stack" autocomplete="off"><div class="heading"><h2>${esc(L(category.en, category.pt))}</h2>${btn("ap-sync", L("Import from resume", "Importar do currículo"), "refresh-cw")}</div>${hints[SETUP.tab] ? `<p>${hints[SETUP.tab]}</p>` : ""}${d.fields
    .filter((f) => f.category === SETUP.tab)
    .map(setupField)
    .join("")}<div class="actions"><button class="primary">${L("Save", "Salvar")}</button></div></form>`;
}
// Shown only when the answer they depend on makes sense.
const setupNeeds = Object.fromEntries(["disabilityType", "disabilityNearest", "disabilityDescription", "disabilityCode", "disabilityReport", "accommodationNeeded", "disabilityDetail"].map((k) => [k, "disability"]));
document.addEventListener("change", (e) => {
  const key = e.target.name?.startsWith("f:") && e.target.name.slice(2);
  if (!key || !e.target.closest("#setupForm,#guideProfile")) return;
  for (const box of e.target.form.querySelectorAll(`[data-needs="${key}"]`)) box.hidden = e.target.value !== "yes";
});
function setupField(f) {
  const row = SETUP.data.values[f.key] || {},
    label = L(f.en, f.pt),
    value = row.state === "known" ? row.value : "";
  if (f.kind === "list") return setupList(f, value || []);
  if (f.kind === "salary") return salaryFields(value || {});
  const name = "f:" + f.key;
  let field;
  if (f.kind === "yesno" || f.kind === "choice")
    field = `<select name="${name}">${choiceList(f.options, value)}</select>`;
  else if (f.kind === "lines")
    field = `<textarea name="${name}" rows="3">${esc((value || []).join("\n"))}</textarea>`;
  else if (f.kind === "area")
    field = `<textarea name="${name}" rows="4">${esc(value)}</textarea>`;
  else
    field = `<input name="${name}" type="${{ number: "text", date: "date" }[f.kind] || "text"}" value="${esc(value)}" ${f.kind === "number" ? 'inputmode="decimal"' : ""}>`;
  const notes = [
    L(f.hint[0], f.hint[1]),
    row.origin && row.state === "known" ? two(origins[row.origin]) || "" : "",
  ].filter(Boolean);
  const needs = setupNeeds[f.key];
  return `<div class="setupField ${["na", "unknown"].includes(row.state) ? "off" : ""}" ${needs ? `data-needs="${needs}" ${SETUP.data.values[needs]?.value === "yes" ? "" : "hidden"}` : ""}><label>${esc(label)}${field}</label><select name="s:${f.key}" aria-label="${esc(label + " · " + L("status", "situação"))}"><option value="known">${value === undefined || value === null || value === "" || value?.length === 0 ? L("Blank", "Em branco") : L("Informed", "Informado")}</option><option value="unknown" ${row.state === "unknown" ? "selected" : ""}>${L("Not known", "Não sei")}</option><option value="na" ${row.state === "na" ? "selected" : ""}>${L("Not applicable", "Não se aplica")}</option></select>${notes.length ? `<small>${esc(notes.join(" · "))}</small>` : ""}</div>`;
}
const listChoices = (key, name) => {
  const d = SETUP.data;
  if (name === "kind") return d.kinds;
  if (key === "skills" && name === "level") return d.levels;
  if (key === "languages" && ["level", "reading", "writing", "speaking"].includes(name)) return d.fluency;
  if (name === "degree") return d.fields.find((f) => f.key === "educationLevel").options;
  if (name === "mode") return ["remote", "hybrid", "onsite"];
  if (name === "status") return ["completed", "ongoing", "incomplete"];
  return null;
};
function setupRow(key, row, open = false) {
  const title = [row.name || row.title || row.course, row.company || row.institution].filter(Boolean).join(" · ") || L("New entry", "Novo item");
  return `<details class="setupRow" data-list="${key}" ${open ? "open" : ""}><summary>${esc(title)}</summary><div class="stack"><div class="grid">${SETUP.data.rows[key]
    .map((name) => {
      const list = listChoices(key, name),
        value = row[name] ?? "";
      if (["text", "results", "detail"].includes(name))
        return `<label class="wide">${esc(word(name))}<textarea data-key="${name}" rows="3">${esc(value)}</textarea></label>`;
      return `<label>${esc(word(name))}${list ? `<select data-key="${name}">${choiceList(list.includes(value) || !value ? list : [value, ...list], value)}</select>` : `<input data-key="${name}" value="${esc(value)}">`}</label>`;
    })
    .join("")}</div><div class="actions">${btn("ap-drop", L("Remove", "Remover"), "trash-2", "danger")}</div></div></details>`;
}
function setupList(f, rows) {
  return `<section class="stack" id="list-${f.key}" data-kind="${f.key}"><h3>${esc(L(f.en, f.pt))}</h3><div class="stack setupRows">${rows.map((r) => setupRow(f.key, r)).join("")}</div><div class="actions">${btn("ap-add", L("Add", "Adicionar"), "plus", "", f.key)}</div></section>`;
}
function salaryRule(rule = {}) {
  return `<div class="setupRow salaryRule"><div class="grid" style="padding-top:14px"><label>${L("Applies to", "Vale para")}<select data-key="country"><option value="">${L("Any country", "Qualquer país")}</option><option value="international" ${rule.country === "international" ? "selected" : ""}>${L("Jobs abroad", "Vagas no exterior")}</option></select></label>${[
    ["family", SETUP.data.families.map((x) => x[0]), L("Professional area", "Área profissional")],
    ["level", ["Estágio", "Júnior", "Pleno", "Sênior+"], L("Level", "Senioridade")],
    ["contract", ["CLT", "PJ"], L("Contract", "Contrato")],
    ["mode", ["Remoto", "Híbrido", "Presencial"], L("Work model", "Modelo")],
    ["currency", ["BRL", "USD", "EUR", "GBP"], L("Currency", "Moeda")],
    ["period", ["hour", "month", "year"], L("Period", "Período")],
  ]
    .map(([k, list, label]) => `<label>${label}<select data-key="${k}"><option value="">${L("Any", "Qualquer")}</option>${list.map((v) => `<option value="${v}" ${rule[k] === v ? "selected" : ""}>${esc(k === "family" ? familyName(v) : periodName(v))}</option>`).join("")}</select></label>`)
    .join("")}${["min", "ideal", "max"].map((k) => `<label>${esc(salaryName(k))}<input inputmode="decimal" data-key="${k}" value="${esc(rule[k] ?? "")}"></label>`).join("")}</div>${btn("ap-drop", L("Remove", "Remover"), "trash-2", "danger")}</div>`;
}
const periodName = (v) =>
  ({ hour: L("Per hour", "Por hora"), month: L("Per month", "Por mês"), year: L("Per year", "Por ano") })[v] || labelOf(v);
const familyName = (v) => {
  const row = SETUP.data.families.find((x) => x[0] === v);
  return row ? L(row[1], row[2]) : v;
};
const salaryName = (k) =>
  ({ min: L("Minimum", "Mínimo"), ideal: L("Target", "Ideal"), max: L("Maximum", "Máximo") })[k];
function salaryFields(s) {
  const rates = s.rates || {};
  return `<section class="stack" id="salaryBox"><div class="grid"><label>${L("How to answer", "Como responder")}<select name="q:strategy"><option value="fixed">${L("My values", "Meus valores")}</option><option value="market" ${s.strategy === "market" ? "selected" : ""}>${L("Average of similar jobs", "Média de vagas semelhantes")}</option></select></label><label>${L("Currency", "Moeda")}<select name="q:currency">${["BRL", "USD", "EUR", "GBP"].map((v) => `<option ${v === (s.currency || "BRL") ? "selected" : ""}>${v}</option>`).join("")}</select></label><label>${L("Period", "Período")}<select name="q:period">${["month", "year", "hour"].map((v) => `<option value="${v}" ${v === (s.period || "month") ? "selected" : ""}>${periodName(v)}</option>`).join("")}</select></label>${["min", "ideal", "max"].map((k) => `<label>${salaryName(k)}<input inputmode="decimal" name="q:${k}" value="${esc(s[k] ?? "")}"></label>`).join("")}</div>
 ${check("q:negotiable", L("Open to negotiation", "Aberto a negociar"), s.negotiable !== false)}
 <fieldset><legend>${L("Exchange rates in BRL", "Cotações em reais")}</legend><div class="grid">${["USD", "EUR", "GBP"].map((k) => `<label>${k}<input inputmode="decimal" data-rate="${k}" value="${esc(rates[k] ?? "")}"></label>`).join("")}</div></fieldset>
 <h3>${L("Different values for some jobs", "Valores diferentes para algumas vagas")}</h3><div class="stack" id="salaryRules">${(s.rules || []).map(salaryRule).join("")}</div><div class="actions">${btn("ap-salary", L("Add rule", "Adicionar regra"), "plus")}</div></section>`;
}
const pick = (box) =>
  Object.fromEntries([...box.querySelectorAll("[data-key]")].map((el) => [el.dataset.key, el.value.trim()]));
// Only what the person changed, for the fields shown in the form.
function collectSetup(form, specs) {
  const f = new FormData(form),
    fields = {};
  const old = SETUP.data.values;
  for (const spec of specs) {
    if (spec.kind === "list") {
      const box = $("#list-" + spec.key);
      const rows = [...box.querySelectorAll(".setupRow")].map((el) => {
        const row = pick(el);
        if (["experiences", "projects"].includes(spec.key) && row.start && !row.end) row.current = true;
        return row;
      });
      const previous = (old[spec.key]?.value || []).map((r) =>
        Object.fromEntries(SETUP.data.rows[spec.key].map((k) => [k, r[k] ?? ""])),
      );
      // Unchanged imported lists keep their origin and stay in sync with the resume.
      const bare = rows.map(({ current, ...r }) => r);
      if (JSON.stringify(bare) !== JSON.stringify(previous)) fields[spec.key] = { value: rows };
      continue;
    }
    if (spec.kind === "salary") {
      const num = (v) => String(v || "").trim();
      const value = {
        strategy: f.get("q:strategy"),
        currency: f.get("q:currency"),
        period: f.get("q:period"),
        min: num(f.get("q:min")),
        ideal: num(f.get("q:ideal")),
        max: num(f.get("q:max")),
        negotiable: f.has("q:negotiable"),
        rates: Object.fromEntries([...form.querySelectorAll("[data-rate]")].filter((x) => x.value.trim()).map((x) => [x.dataset.rate, x.value.trim()])),
        rules: [...form.querySelectorAll(".salaryRule")].map((el) => Object.fromEntries(Object.entries(pick(el)).filter(([, v]) => v))),
      };
      if (value.min || value.ideal || value.max || value.strategy === "market" || value.rules.length) fields.salary = { value };
      else if (old.salary) fields.salary = { value: "", state: "unknown" };
      continue;
    }
    const state = f.get("s:" + spec.key),
      value = String(f.get("f:" + spec.key) ?? "").trim(),
      was = old[spec.key];
    const before = was?.state === "known" ? (Array.isArray(was.value) ? was.value.join("\n") : String(was.value)) : "";
    if (state !== (was?.state || "known") || value !== before.trim())
      fields[spec.key] = state === "known" ? { value } : { state };
  }
  return fields;
}
async function saveSetup(form) {
  const fields = collectSetup(form, SETUP.data.fields.filter((x) => x.category === SETUP.tab));
  const r = await api("applySaveProfile", { fields });
  await mountSetup(false);
  toast(
    r.released
      ? L("Saved. ", "Salvo. ") + amount(r.released) + L(" applications go back to the queue.", " candidaturas voltam para a fila.")
      : L("Saved.", "Salvo."),
  );
}

// ------------------------------------------------------------- answer rules
const answerCategories = {
  A: ["Your details, exactly as saved", "Seus dados, exatamente como salvos"],
  B: ["Skills and time of experience", "Competências e tempo de experiência"],
  C: ["Texts written from your experience", "Textos escritos com base na sua experiência"],
  D: ["Preferences, salary and availability", "Preferências, salário e disponibilidade"],
  E: ["Legal and personal statements you saved", "Declarações legais e pessoais que você salvou"],
  F: ["New questions", "Perguntas novas"],
};
const minimumNames = {
  evidence: [
    "State only what my dates, projects and typed durations show",
    "Declarar só o que minhas datas, projetos e durações informadas mostram",
  ],
  listed: [
    "State the minimum the employer asks for, when the skill is in my profile or resume",
    "Declarar o mínimo pedido pela empresa, quando a competência está no meu perfil ou currículo",
  ],
  always: [
    "State the minimum the employer asks for, even when the skill is not in my profile",
    "Declarar o mínimo pedido pela empresa, mesmo quando a competência não está no meu perfil",
  ],
};
function rulesPane() {
  const p = SETUP.data.policy;
  const modes = {
    conservative: [L("Conservative", "Conservador"), L("Only documented facts. Texts and new questions wait for you.", "Só fatos documentados. Textos e perguntas novas aguardam você.")],
    balanced: [L("Balanced", "Equilibrado"), L("Also writes texts and applies your defaults. New questions wait for you.", "Também escreve textos e aplica seus padrões. Perguntas novas aguardam você.")],
    autonomous: [L("Autonomous", "Autônomo"), L("Also estimates what is missing from your profile and the posting, and accepts the conditions of the job. Personal and legal statements still come only from you.", "Também estima o que falta com base no seu perfil e na vaga, e aceita as condições dela. Declarações pessoais e legais continuam vindo só de você.")],
  };
  return `<form id="rulesForm" class="panel stack"><div class="heading"><h2>${L("Answer rules", "Regras de resposta")}</h2>${badge(p.authorized ? L("Authorized on ", "Autorizadas em ") + stamp(p.authorized) : L("Not authorized", "Não autorizadas"), p.authorized ? "good" : "warm")}</div>
 <p>${L("Nothing is answered or sent until you authorize these rules. They stay valid until you change or revoke them.", "Nada é respondido ou enviado antes da sua autorização. As regras valem até você alterar ou revogar.")}</p>
 <div class="modeCards" role="radiogroup" aria-label="${L("Autonomy", "Autonomia")}">${Object.entries(modes).map(([k, [name, text]]) => `<label><input type="radio" name="mode" value="${k}" ${p.mode === k ? "checked" : ""}> ${name}<p>${text}</p></label>`).join("")}</div>
 <fieldset class="stack"><legend>${L("When a job asks for a minimum time of experience", "Quando a vaga pede um tempo mínimo de experiência")}</legend>${Object.entries(minimumNames).map(([k, v]) => `<label class="check"><input type="radio" name="minimum" value="${k}" ${p.minimum === k ? "checked" : ""}>${esc(two(v))}</label>`).join("")}
 <div class="info">${L("With the last two options, a form can state more experience than your resume shows. You are responsible for that statement and an employer may verify it. These answers are marked “not from your history” in every receipt.", "Nas duas últimas opções, o formulário pode declarar mais experiência do que o seu currículo mostra. A declaração é sua, e a empresa pode verificar. Essas respostas aparecem como “não vem do seu histórico” em cada comprovante.")}</div></fieldset>
 <details ${view === "guide" ? "" : "open"}><summary>${L("Details of the rules", "Detalhes das regras")}</summary><div class="stack">
 <fieldset><legend>${L("What JobHack may answer alone", "O que o JobHack pode responder sozinho")}</legend>${Object.entries(answerCategories).map(([k, v]) => check("cat:" + k, two(v), p.categories[k] === "auto")).join("")}</fieldset>
 <fieldset class="stack"><legend>${L("Defaults", "Padrões")}</legend>${check("fallback", L("Skill in my profile without a duration: use the years below", "Competência no perfil sem duração: usar os anos abaixo"), p.fallback)}<div class="grid">${Object.entries({ any: ["Experience in general", "Experiência em geral"], professional: ["Professional experience", "Experiência profissional"], practical: ["Practical use", "Uso prático"], academic: ["Academic use", "Uso acadêmico"], knowledge: ["Knowledge", "Conhecimento"] }).map(([k, v]) => `<label>${esc(two(v))}<input name="y:${k}" inputmode="decimal" value="${esc(p.years[k])}"></label>`).join("")}</div>
 ${check("absentZero", L("Skill not found anywhere: answer 0 or No", "Competência não encontrada: responder 0 ou Não"), p.absentZero)}${check("openQuestions", L("New questions and missing preferences: estimate from my profile and the posting, and accept working conditions", "Perguntas novas e preferências em branco: estimar pelo meu perfil e pela vaga, e aceitar as condições de trabalho"), p.openQuestions)}${check("optionalBlank", L("Leave optional fields blank instead of asking me", "Deixar campos opcionais em branco em vez de me perguntar"), p.optionalBlank)}</fieldset>
 <section class="stack"><h3>${L("Exceptions", "Exceções")}</h3><div id="ruleRows" class="stack">${p.rules.map(ruleRow).join("")}</div><div class="actions">${btn("ap-rule", L("Add exception", "Adicionar exceção"), "plus")}</div></section></div></details>
 <div class="actions"><button class="primary" name="go" value="authorize">${p.authorized ? L("Save rules", "Salvar regras") : L("Authorize these rules", "Autorizar estas regras")}</button>${p.authorized ? btn("ap-revoke", L("Revoke authorization", "Revogar autorização"), "x", "danger") : ""}</div>
 <details><summary>${L("Changes to your rules", "Alterações das suas regras")}</summary><ul class="acFeed">${SETUP.data.policyLog.slice().reverse().map((x) => `<li><time>${stamp(x.at)}</time><span>${esc(modes[x.mode][0])}</span>${badge(x.authorized ? L("Authorized", "Autorizadas") : L("Revoked", "Revogadas"))}</li>`).join("")}</ul></details></form>`;
}
function ruleRow(rule = { scope: { company: "" }, effect: { action: "review" } }) {
  const kind = Object.keys(rule.scope)[0] || "company",
    scopes = {
      company: L("Company", "Empresa"),
      platform: L("Platform", "Plataforma"),
      family: L("Professional area", "Área profissional"),
      language: L("Language (pt or en)", "Idioma (pt ou en)"),
      category: L("Kind of question (A–F)", "Tipo de pergunta (A–F)"),
      campaign: L("Campaign number", "Número da campanha"),
    },
    effect = rule.effect.minimum ? "minimum:" + rule.effect.minimum : "action:" + (rule.effect.action || "review");
  const families = SETUP.data.families;
  return `<div class="setupRow ruleRow" data-extra="${esc(JSON.stringify(Object.keys(rule.scope).length > 1 ? rule : null))}"><div class="grid" style="padding-top:14px"><label>${L("For", "Para")}<select data-key="scope">${Object.entries(scopes).map(([k, v]) => `<option value="${k}" ${k === kind ? "selected" : ""}>${esc(v)}</option>`).join("")}</select></label><label>${L("Value", "Valor")}<input data-key="value" value="${esc(rule.scope[kind] || "")}" list="familyList"></label><label class="wide">${L("Do", "Fazer")}<select data-key="effect">${[["action:review", L("Always ask me", "Sempre me perguntar")], ["action:auto", L("Answer alone", "Responder sozinho")], ...Object.entries(minimumNames).map(([k, v]) => ["minimum:" + k, two(v)])].map(([k, v]) => `<option value="${k}" ${k === effect ? "selected" : ""}>${esc(v)}</option>`).join("")}</select></label></div>${btn("ap-drop", L("Remove", "Remover"), "trash-2", "danger")}<datalist id="familyList">${[...families.map((x) => `<option value="${x[0]}">${esc(L(x[1], x[2]))}</option>`), ...Object.entries(centerPlatforms).map(([k, v]) => `<option value="${k}">${v}</option>`)].join("")}</datalist></div>`;
}
async function saveRules(form) {
  const f = new FormData(form),
    p = SETUP.data.policy;
  const data = {
    mode: f.get("mode"),
    minimum: f.get("minimum"),
    categories: Object.fromEntries(Object.keys(answerCategories).map((k) => [k, f.has("cat:" + k) ? "auto" : "review"])),
    years: Object.fromEntries(Object.keys(p.years).map((k) => [k, Number(String(f.get("y:" + k)).replace(",", ".")) || 0])),
    rules: [...form.querySelectorAll(".ruleRow")].map((el) => {
      const extra = JSON.parse(el.dataset.extra);
      if (extra) return extra;
      const v = pick(el),
        [name, value] = v.effect.split(":");
      return { scope: { [v.scope]: v.value }, effect: { [name]: value } };
    }),
    authorize: true,
  };
  for (const k of ["fallback", "absentZero", "openQuestions", "optionalBlank"]) data[k] = f.has(k);
  if (!p.authorized || data.minimum !== p.minimum) {
    const text = two(minimumNames[data.minimum]);
    if (!confirm(L("You authorize JobHack to answer forms in your name.\n\nMinimum experience: ", "Você autoriza o JobHack a responder formulários em seu nome.\n\nExperiência mínima: ") + text + "."))
      return;
  }
  await api("applyPolicy", data);
  await mountSetup(false);
  if ($("#guideRoot")) await mountGuide("pilot");
  toast(L("Rules saved.", "Regras salvas."));
}

// ------------------------------------------------------------ files and test
function filesPane() {
  const kinds = {
    coverLetter: L("Cover letter", "Carta de apresentação"),
    portfolio: L("Portfolio", "Portfólio"),
    certificate: L("Certificates", "Certificados"),
  };
  const files = SETUP.data.files;
  return `<div class="stack"><section class="panel stack"><h2>${L("Files", "Arquivos")}</h2><p>${L("Attached only when a form has a field for them. Your resume comes from the Resume tab.", "Anexados só quando o formulário tem o campo. Seu currículo vem da aba Currículo.")}</p>${Object.entries(kinds)
    .map(([k, label]) => {
      const file = files.find((x) => x.kind === k);
      return `<div class="record"><div><b>${label}</b>${file ? esc(file.name) + " · " + Math.ceil(file.size / 1024) + " KB" : L("None", "Nenhum")}</div><label class="btn">${file ? L("Replace", "Trocar") : L("Choose file", "Escolher arquivo")}<input type="file" hidden data-apply-file="${k}" accept=".pdf,.png,.jpg,.jpeg"></label>${file ? btn("ap-unfile", L("Remove", "Remover"), "trash-2", "danger", k) : ""}</div>`;
    })
    .join("")}</section>
 <form id="apiForm" class="panel stack"><h2>${L("Official APIs", "APIs oficiais")}</h2><p>${L("Optional and rarely needed: these keys are issued by employers. Without them JobHack uses the browser.", "Opcional e raramente necessário: essas chaves são emitidas pelas empresas. Sem elas, o JobHack usa o navegador.")}</p>${SETUP.data.apis.map((x) => `<div class="record"><div>${esc(x)}</div>${btn("ap-unapi", L("Remove", "Remover"), "trash-2", "danger", x)}</div>`).join("")}<div class="grid"><label>${L("Platform", "Plataforma")}<select name="platform"><option value="greenhouse">Greenhouse</option><option value="ashby">Ashby</option><option value="workable">Workable</option></select></label>${input(L("Employer ID in the address", "ID da empresa no endereço"), "org")}${input(L("API key", "Chave da API"), "key", "", "", "password", 'autocomplete="new-password"')}</div><div class="actions"><button>${L("Save key", "Salvar chave")}</button></div></form>
 <section class="panel stack"><h2>${L("Email account", "Conta de e-mail")}</h2><p>${L("Signs in to the account of your Autopilot plan and closes. No message is sent.", "Entra na conta do seu plano do Autopilot e encerra. Nenhuma mensagem é enviada.")}</p><div class="actions">${btn("ap-mail", L("Test connection", "Testar conexão"), "mail")}</div><div id="mailResult" role="status"></div></section></div>`;
}
function testPane() {
  return `<form id="askForm" class="panel stack"><h2>${L("Test a question", "Testar uma pergunta")}</h2><p>${L("See the answer a form would receive, and where it comes from. Nothing is sent.", "Veja a resposta que um formulário receberia e de onde ela vem. Nada é enviado.")}</p>${input(L("Question", "Pergunta"), "question", "", L("How many years of experience do you have with Unity?", "Quantos anos de experiência você possui com Unity?"), "text", "required")}<div class="grid"><label>${L("Answer type", "Tipo de resposta")}<select name="type"><option value="text">${L("Short text", "Texto curto")}</option><option value="textarea">${L("Long text", "Texto longo")}</option><option value="number">${L("Number", "Número")}</option><option value="radio">${L("Yes or No", "Sim ou Não")}</option></select></label>${input(L("Role", "Cargo"), "title", "", "Unity Developer")}${input(L("Company", "Empresa"), "company", "", L("Sample Studio", "Estúdio Exemplo"))}</div><label>${L("Job description", "Descrição da vaga")}<textarea name="text" rows="4"></textarea></label><div class="actions"><button class="primary">${L("Show answer", "Ver resposta")}</button></div><div id="askResult" role="status"></div></form>`;
}
async function askEngine(data) {
  const pt = /[ãõçáéíóúê]|\b(você|quantos|possui|qual)\b/i.test(data.question);
  const r = await api("applyAsk", {
    title: data.title,
    company: data.company,
    text: data.text,
    lang: pt ? "pt" : "en",
    fields: [{ label: data.question, type: data.type, options: data.type === "radio" ? (pt ? ["Sim", "Não"] : ["Yes", "No"]) : [], required: true }],
  });
  const a = r.answers[0];
  $("#askResult").innerHTML =
    a.status === "answer"
      ? `<ul class="acAnswers">${answerRow({ ...a, answer: a.text })}</ul>${a.facts.length ? `<small>${esc(a.facts.map((x) => x.name || x.kind).filter(Boolean).join(" · "))}</small>` : ""}`
      : info(L("It would wait for you: ", "Aguardaria você: ") + two(a.note)) + (a.draft ? `<p>${esc(a.draft)}</p>` : "");
}
async function setupAction(action, id) {
  switch (action) {
    case "tab":
      SETUP.tab = id;
      if (view !== "setup") return navigate("setup");
      return drawSetup();
    case "sync":
      await mountSetup(true);
      return toast(L("Imported. What you typed was kept.", "Importado. O que você digitou foi mantido."));
    case "add":
      $("#list-" + id + " .setupRows").insertAdjacentHTML("beforeend", setupRow(id, {}, true));
      return $("#list-" + id + " .setupRow:last-child input")?.focus();
    case "drop":
      return document.activeElement.closest(".setupRow")?.remove();
    case "salary":
      return $("#salaryRules").insertAdjacentHTML("beforeend", salaryRule());
    case "rule":
      return $("#ruleRows").insertAdjacentHTML("beforeend", ruleRow());
    case "revoke":
      await api("applyPolicy", { revoke: true });
      await mountSetup(false);
      return toast(L("Authorization revoked. Running campaigns stop.", "Autorização revogada. Campanhas em execução param."));
    case "unfile":
      await api("applyFile", { remove: id });
      return mountSetup(false);
    case "unapi": {
      const [platform, ...org] = id.split(":");
      await api("applyApi", { platform, org: org.join(":"), key: "" });
      return mountSetup(false);
    }
    case "mail": {
      const slot = $("#mailResult");
      slot.textContent = L("Connecting…", "Conectando…");
      const r = await api("applyTestMail");
      slot.textContent = {
        connected: L("Connected and signed in.", "Conectado e autenticado."),
        password: L("The server refused the user or app password.", "O servidor recusou o usuário ou a senha de aplicativo."),
        connection: L("Could not reach the server.", "Não foi possível acessar o servidor."),
        refused: L("The server refused the session.", "O servidor recusou a sessão."),
      }[r.result];
      return;
    }
  }
}
document.addEventListener("change", async (e) => {
  const kind = e.target.dataset?.applyFile,
    file = kind && e.target.files[0];
  if (!file) {
    if (e.target.name === "mode" && e.target.closest("#rulesForm")) {
      // A mode is a preset: show what it changes before saving.
      const p = SETUP.data.presets[e.target.value],
        form = e.target.form;
      for (const k of Object.keys(answerCategories)) form.elements["cat:" + k].checked = p.categories[k] === "auto";
      for (const k of ["fallback", "absentZero", "openQuestions", "optionalBlank"]) form.elements[k].checked = p[k];
      form.elements.minimum.value = p.minimum;
    }
    return;
  }
  try {
    const body = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result).split(",")[1] || "");
      reader.onerror = reject;
      reader.readAsDataURL(file);
    });
    await api("applyFile", { kind, name: file.name, body });
    await mountSetup(false);
  } catch (err) {
    fail(err);
  }
});
async function setupSubmit(form, data) {
  switch (form.id) {
    case "setupForm":
      return saveSetup(form);
    case "rulesForm":
      return saveRules(form);
    case "askForm":
      return askEngine(data);
    case "apiForm":
      await api("applyApi", { platform: data.platform, org: data.org, key: data.key });
      form.reset();
      return mountSetup(false);
  }
}
