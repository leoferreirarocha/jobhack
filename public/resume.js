function resumeStyle() {
  const s = state.settings.style;
  const field = (k, label, items) =>
    `<label>${label}<select data-style="${k}">${Object.entries(items)
      .map(
        ([key, v]) =>
          `<option value="${key}" ${s[k] === key ? "selected" : ""}>${v}</option>`,
      )
      .join("")}</select></label>`;
  return `<section class="panel stack" id="design"><div class="heading"><h3>${L("PDF appearance", "Estilo do PDF")}</h3>${badge("A4 · 1 " + L("page", "página"))}</div>
 <div class="grid">${field("font", L("Typeface", "Fonte"), { sans: "Arial", serif: "Georgia", humanist: "Segoe UI" })}${field("accent", L("Section color", "Cor dos títulos"), { navy: L("Navy", "Azul-marinho"), ink: L("Black", "Preto"), teal: L("Teal", "Verde-petróleo"), berry: L("Burgundy", "Vinho") })}
 ${field("layout", L("PDF layout", "Modelo do PDF"), { editorial: L("Editorial", "Editorial"), classic: L("Classic", "Clássico"), minimal: L("Minimal", "Minimalista") })}
 ${field("order", L("Section order in drafts", "Ordem nas versões"), { auto: L("Auto · graduation date", "Automática · conclusão do curso"), education: L("Education first", "Formação primeiro"), experience: L("Experience first", "Experiência primeiro") })}
 <label class="check"><input type="checkbox" data-style="title" ${s.title ? "checked" : ""}>${L("Include a short role title in drafts", "Incluir cargo curto nas versões")}</label></div>
 <div id="swatch"></div><small>${L("Saved locally. Auto puts recent education before work experience. Save your plan again to use the new style for scheduled applications.", "Salvo neste PC. Formação recente vem antes da experiência no modo automático. Salve a rotina novamente para aplicar o estilo aos envios agendados.")}</small><span role="status" id="styleStatus"></span></section>`;
}
function showStyle(s) {
  if (!$("#swatch")) return;
  const face = { sans: "Arial", serif: "Georgia", humanist: "Segoe UI" }[
    s.font
  ];
  const color = {
    navy: "#174475",
    ink: "#212121",
    teal: "#006859",
    berry: "#85205a",
  }[s.accent];
  $("#swatch").innerHTML =
    `<div style="font-family:${face}"><strong>${L("Your name", "Seu nome")}</strong>${s.title ? `<div style="color:${color}">${L("Professional title", "Título profissional")}</div>` : ""}<hr><b style="color:${color}">${s.order === "auto" ? L("Summary", "Resumo profissional") : s.order === "education" ? L("Education", "Formação") : L("Experience", "Experiência profissional")}</b></div>`;
}
let saveStyle = Promise.resolve();
document.addEventListener("change", (e) => {
  if (!e.target.matches("#design [data-style]")) return;
  const style = Object.fromEntries(
    [...document.querySelectorAll("#design [data-style]")].map((el) => [
      el.dataset.style,
      el.type === "checkbox" ? el.checked : el.value,
    ]),
  );
  showStyle(style);
  $("#audit-cvText")?.replaceChildren();
  saveStyle = saveStyle
    .then(() => saveSettings({ style }))
    .then(() => {
      if ($("#styleStatus"))
        $("#styleStatus").textContent = L("PDF style saved", "Estilo salvo");
    })
    .catch(fail);
  refreshPaper("cvText", 0);
});
function activeStyle(id) {
  const style = id === "draft" ? $("#draft")?.dataset.style : null;
  return style ? JSON.parse(style) : state.settings.style;
}
async function showPreview(id) {
  await saveStyle;
  const box = $("#" + id);
  const data = await api("pdf", { text: box.value, style: activeStyle(id) });
  const url = URL.createObjectURL(data);
  const a = document.createElement("a");
  a.href = url;
  a.target = "_blank";
  a.rel = "noopener";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 90000);
}
function editedDraft() {
  const field = document.querySelector("dialog[open] #draft");
  return field && !field.readOnly && field.value !== field.defaultValue;
}
function confirmDraftClose() {
  return (
    !editedDraft() ||
    confirm(
      L(
        "Close without downloading your latest edits?",
        "Fechar sem baixar as últimas alterações?",
      ),
    )
  );
}
document.addEventListener("DOMContentLoaded", () => {
  dialog.addEventListener("cancel", (e) => {
    if (!confirmDraftClose()) e.preventDefault();
  });
  window.addEventListener("beforeunload", (e) => {
    if (editedDraft()) {
      e.preventDefault();
      e.returnValue = true;
    }
  });
});
