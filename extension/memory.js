// Exact normalized prompts only. Remembering and filling are independent user decisions.
const memories = () => {
  const data = JSON.parse(localStorage.remembered || "{}");
  let changed = false;
  for (const [id, item] of Object.entries(data)) {
    if (item.expires && item.expires <= Date.now()) {
      delete data[id];
      changed = true;
    }
  }
  if (changed) localStorage.remembered = JSON.stringify(data);
  return data;
};
const box = document.createElement("div");
$("profile").insertBefore(box, $("values"));
function drawMemories() {
  box.replaceChildren();
  for (const [key, answer] of Object.entries(memories())) {
    const row = document.createElement("p"),
      del = document.createElement("button");
    row.textContent =
      answer.label +
      " · " +
      answer.value +
      " · " +
      (answer.scope
        ? new URL(answer.scope).host +
          (answer.variable ? L(" · this form", " · este formulário") : "") +
          " · " +
          new Date(answer.expires).toLocaleDateString()
        : L("Legacy · inactive", "Antiga · inativa")) +
      " ";
    del.textContent = L("Forget", "Esquecer");
    del.onclick = () => {
      const saved = memories();
      delete saved[key];
      localStorage.remembered = JSON.stringify(saved);
      drawMemories();
      $("preview").hidden = true;
    };
    row.append(del);
    box.append(row);
  }
}
drawMemories();
// Some job boards reuse one pathname for every opening. Keep only public
// numeric job identifiers, never the query string or application tokens.
function formScope(site) {
  for (const name of ["currentJobId", "jobId", "job_id", "gh_jid"]) {
    const id = site.searchParams.get(name);
    if (id && /^\d{1,24}$/.test(id))
      return site.origin + site.pathname + "?" + name + "=" + id;
  }
  return site.origin + site.pathname;
}
function reviewAnswer(field, snapshot) {
  const host = document.createElement("div"),
    label = document.createElement("label"),
    box = document.createElement("input");
  box.type = "checkbox";
  label.append(box, document.createTextNode(field.label));
  const input = document.createElement(field.options ? "select" : "input"),
    site = new URL(snapshot.url),
    variable =
      /availability|disponib|notice|aviso|contrato|contract|start date|in[ií]cio|remote|remoto|h[ií]brid|shift|turno|relocation|mudan[cç]a|on.?site|presencial|model[o]? de trabalho|work model|schedule|hor[aá]rio/i.test(
        field.label,
      ),
    scope = variable ? formScope(site) : site.origin,
    key = scope + "|" + field.kind,
    entry = memories()[key],
    stored = entry?.expires > Date.now() ? entry : null;
  const duration = document.createElement("select");
  duration.setAttribute("aria-label", L("Expires in", "Expira em"));
  for (const n of variable ? [7, 1, 30] : [30, 7, 90])
    duration.add(
      new Option(
        new URL(scope).host +
          (variable ? L(" · this form", " · este formulário") : "") +
          " · " +
          n +
          L(" days", " dias"),
        n,
      ),
    );
  if (field.options) {
    for (const value of ["", ...field.options])
      input.add(new Option(value, value));
  }
  input.maxLength = 500;
  input.value = stored?.value || "";
  input.setAttribute("aria-label", field.label);
  const save = document.createElement("button");
  save.type = "button";
  save.textContent = stored
    ? L("Update saved answer", "Atualizar resposta salva")
    : L("Remember on this device", "Lembrar neste dispositivo");
  save.onclick = () => {
    const value = input.value.trim();
    if (!value)
      return notice(
        L("Enter a response first.", "Preencha uma resposta primeiro."),
      );
    const all = memories();
    all[key] = {
      label: field.label,
      value,
      scope,
      variable,
      expires: Date.now() + Number(duration.value) * 86400000,
    };
    localStorage.remembered = JSON.stringify(all);
    drawMemories();
    save.textContent = L("Saved locally", "Salvo localmente");
  };
  host.className = "question";
  host.append(label, input, duration, save);
  $("rows").append(host);
  snapshot.items.push({ box, field, input });
}
