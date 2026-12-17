// Career gear and links into the existing studio.
const gearTypes = () => ({
  project: L("Project", "Projeto"),
  language: L("Language", "Idioma"),
  certificate: L("Certificate", "Certificado"),
});
function gearRoom() {
  const equippedItems = state.kit.filter((i) => i.on),
    projects = toolCards("project");
  modal(
    L("Professional equipment", "Equipamentos profissionais"),
    `<div class="stack"><div class="pathBanner">
 <div class="heading"><h3>${esc(activePack().name)}</h3>${badge(equippedItems.length + " / 8")}</div>
 <div class="gearCells">${Array.from({ length: 8 }, (_, i) => `<span class="${i < equippedItems.length ? "filled" : ""}">${i < equippedItems.length ? icon("star") : String(i + 1).padStart(2, "0")}</span>`).join("")}</div>
 <small>${L("Equipped items affect search matches. Only relevant entries may be included in tailored drafts. Saved plans keep their approved copy until you save again.", "Itens equipados influenciam a busca. Apenas os relevantes podem entrar nos currículos adaptados. A rotina mantém a cópia aprovada até você salvá-la novamente.")}</small>
 ${btn("library", L("Resume collection", "Coleção de currículos") + (equipped ? " · #" + equipped : ""), "book-open")}${removeDoc(equipped)}</div>
 <div class="actions">${Object.entries(gearTypes())
   .map(([k, title]) => btn("lab-add", title, "plus", "", k))
   .join("")}</div>
 ${state.kit.map((i) => `<div class="gearRecord ${i.on ? "active" : ""}"><div><small>${gearTypes()[i.kind]}</small><b>${esc(i.name)}</b><p>${esc(i.detail)}</p></div><div class="actions">${btn("lab-toggle", i.on ? L("Unequip", "Desequipar") : L("Equip", "Equipar"), "bolt", i.on ? "" : "primary", i.id)}${btn("lab-edit", L("Edit", "Editar"), "", "", i.id)}${btn("lab-remove", t("Remove"), "trash-2", "text", i.id)}</div></div>`).join("")}
 ${projects.length ? `<h3>${L("From your portfolio", "Do seu portfólio")}</h3>${projects.map((x) => btn("lab-add", x.name, "plus", "", "project:" + x.id)).join("")}` : ""}</div>`,
  );
}
function newGear(key, editing) {
  const [kind, id] = key.split(":"),
    project = editing
      ? { name: editing.name, text: editing.detail }
      : toolCards("project").find((x) => x.id === id);
  const example = {
    project: L("Attendance dashboard", "Painel de frequência"),
    certificate: L(
      "Course or certificate name",
      "Nome do curso ou certificado",
    ),
    language: L("French", "Francês"),
  }[kind];
  const help = {
    project: L(
      "What did you do, how and with what result?",
      "O que você fez, como e com qual resultado?",
    ),
    certificate: L("Issuer and year", "Instituição e ano"),
    language: L("Level or proficiency", "Nível ou proficiência"),
  }[kind];
  modal(
    gearTypes()[kind],
    `<div class="stack">${input(gearTypes()[kind], "itemName", project?.name || "", example, "text", 'maxlength="78"')}
 <label>${help}<textarea maxlength="340" id="itemDetail" rows="3">${esc(project?.text || "")}</textarea></label>
 ${check("itemConfirm", L("I confirm this is accurate and may appear on my resume when equipped.", "Confirmo que é verdadeiro e pode aparecer no currículo quando equipado."))}
 <div class="actions">${btn("lab-create", t("Save"), "bookmark", "primary", editing ? kind + ":" + editing.id : kind)}${btn("lab-kit", L("Back", "Voltar"), "arrow-left")}</div></div>`,
  );
}
async function labAction(action, id) {
  if (action === "kit") return gearRoom();
  if (action === "add") return newGear(id);
  if (action === "edit") {
    const item = state.kit.find((i) => i.id === id);
    return newGear(item.kind, item);
  }
  if (action === "sources") return catalog(id || "gupy");
  if (action === "preview") return smartPreview(id);
  if (action === "contact") return teamPanel();
  if (action === "refresh") return expandIndex();
  if (action === "batch") return batchPanel();
  if (action === "craft") return craftBatch();
  if (
    action === "remove" &&
    !confirm(L("Remove this item?", "Remover este item?"))
  )
    return;
  const [kind, itemId] = id.split(":");
  const payload =
    action === "create"
      ? {
          op: itemId ? "edit" : "add",
          id: itemId,
          kind,
          name: $("[name=itemName]").value,
          detail: $("#itemDetail").value,
          confirm: $("[name=itemConfirm]").checked,
        }
      : { op: action, id };
  await api("kit", { hero: heroKey(), ...payload });
  await load();
  if (view === "explore") render();
  gearRoom();
  playFX("gear");
}
