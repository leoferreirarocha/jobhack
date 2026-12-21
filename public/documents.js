// All persisted references use the same confirmation and invalidation path.
function removeDoc(num, full = false) {
  if (
    num == null ||
    num === "" ||
    !Number.isSafeInteger(+num) ||
    +num < 0 ||
    (!+num && !state.resume)
  )
    return "";
  const name = sourceName(num);
  const label = L("Delete ", "Excluir ") + name;
  return `<button type="button" data-action="forgetVersion" data-id="${Number(num)}" title="${esc(label)}" aria-label="${esc(label)}" class="deleteDocument ${full ? "danger" : "text miniDelete"} ${+num && full ? "removeCV" : ""}">${icon("trash-2")}${full ? L("Delete", "Excluir") : ""}</button>`;
}
document.addEventListener("change", (e) => {
  if (e.target.id === "recipeDoc")
    $("#recipeRemove").innerHTML = removeDoc(e.target.value);
});
async function forgetVersion(id) {
  const num = Number(id);
  const fromHistory = dialog.open ? $("#versions") : null;
  const key = fromHistory?.dataset.key || "";
  const collection = dialog.open && $("#docShelf");
  const filter = $("#documentFilter")?.value || "";
  const record = num
    ? cards.find((c) => c.num === num) || (await api("version", { num }))
    : null;
  const depends =
    !num ||
    (state.plan.smart &&
      [state.plan.sourceVersion, ...(state.plan.approvedIds || [])].includes(
        num,
      ));
  const title = num
    ? docTitle(record) + " · " + stamp(record.created)
    : sourceName(0) + " · " + state.resume.split("\n")[0];
  const warning = num
    ? L(
        "Permanently delete this version's PDF and text? Other documents and delivery history will stay intact.",
        "Excluir definitivamente o PDF e o texto desta versão? Os outros documentos e o histórico de envios serão mantidos.",
      )
    : L(
        "Permanently delete the main resume? Profile skills, saved versions and delivery history will remain.",
        "Excluir definitivamente o currículo principal? As competências do perfil, as versões salvas e o histórico de envios serão mantidos.",
      );
  const edit = dialog.open && $("#draft");
  const dirty = edit && !edit.readOnly && edit.value !== edit.defaultValue;
  const original = $("#cvText");
  const preserve = original && original.value !== state.resume;
  if (
    !confirm(
      title +
        "\n\n" +
        warning +
        (depends
          ? "\n" +
            L(
              "Automatic delivery will be paused.",
              "Os envios automáticos serão pausados.",
            )
          : "") +
        (dirty || (!num && preserve)
          ? "\n" +
            L(
              "This also discards unsaved edits in the open document.",
              "As edições não salvas do documento aberto também serão descartadas.",
            )
          : ""),
    )
  )
    return;
  if (num) await api("forgetVersion", { num });
  else await api("resume", { text: "" });
  workspaceRoutes.reset();
  if (edit) edit.defaultValue = edit.value;
  const compare = dialog.open && dialog.querySelector(".compareCV");
  const detailView = compare && dialog.querySelector('[data-action="adapt"]');
  if (dialog.open && !fromHistory && !collection) {
    dialog.close();
    dialog.replaceChildren();
  }
  queueState = undefined;
  await load();
  render();
  if (num && preserve && $("#cvText")) {
    $("#cvText").value = original.value;
    refreshPaper("cvText", 0);
  }
  if (fromHistory) await historyPanel(key);
  else if (collection) {
    await library();
    $("#documentFilter").value = filter;
    filterDocuments();
  } else if (compare && activeJob && cards.length) {
    if (detailView) await detail(activeJob.id);
    else await comparePanel(activeJob.id);
  }
  toast(L("Deleted · ", "Excluído · ") + sourceName(num));
}

function docMenu(n) {
  const button = removeDoc(n, true);
  return button
    ? `<details class="docMenu"><summary aria-label="${esc(L("Manage resume", "Gerenciar currículo") + " · " + sourceName(n))}">•••</summary><div>${button}<small>${L("Deletes the file everywhere. Application records remain.", "Exclui o arquivo de todas as telas. Mantém o histórico de candidaturas.")}</small></div></details>`
    : "";
}
