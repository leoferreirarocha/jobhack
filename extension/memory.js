// Exact normalized prompts only. Remembering and filling are independent user decisions.
const memories = () => JSON.parse(localStorage.remembered || "{}");
const box = document.createElement("div");
$("profile").insertBefore(box, $("values"));
function drawMemories() {
  box.replaceChildren();
  for (const [key, answer] of Object.entries(memories())) {
    const row = document.createElement("p"),
      del = document.createElement("button");
    row.textContent = answer.label + " · " + answer.value + " ";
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
function reviewAnswer(field, snapshot) {
  const host = document.createElement("div"),
    label = document.createElement("label"),
    box = document.createElement("input");
  box.type = "checkbox";
  label.append(box, document.createTextNode(field.label));
  const input = document.createElement(field.options ? "select" : "input"),
    stored = memories()[field.kind];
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
    all[field.kind] = { label: field.label, value };
    localStorage.remembered = JSON.stringify(all);
    drawMemories();
    save.textContent = L("Saved locally", "Salvo localmente");
  };
  host.className = "question";
  host.append(label, input, save);
  $("rows").append(host);
  snapshot.items.push({ box, field, input });
}
