const specialtyTitles = () => ({
  search: L("Scout", "Explorador"),
  draft: L("Editor", "Editor"),
  practice: L("Strategist", "Estrategista"),
  follow: L("Diplomat", "Diplomata"),
});
function seasonGear(data) {
  const k = data.specialty,
    owned = data.trophies.includes(data.month + "/" + k),
    min = Math.max(2, data.goals[k]),
    current = data.done[k] || 0;
  return `<section class="medals stack"><div class="heading"><h3>${specialtyTitles()[k]} · ${data.month}</h3>${badge(Math.min(current, min) + " / " + min)}</div>
 <small>${L("Meet this specialization’s monthly goal on at least two different days to earn its profile frame. Keep it across seasons.", "Cumpra a meta da especialização em pelo menos dois dias distintos e ganhe uma moldura permanente para o perfil.")}</small>
 ${!owned && current >= min ? btn("medal", L("Claim frame", "Resgatar moldura"), "star", "primary", "claim") : ""}
 <div class="actions">${data.trophies.map((code) => btn("medal", code.split("/")[0] + " · " + specialtyTitles()[code.split("/")[1]], "star", code === data.equipped ? "primary" : "", code)).join("")}${data.equipped ? btn("medal", L("Unequip", "Desequipar"), "", "text") : ""}</div></section>`;
}
