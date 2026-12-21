// One document surface per tab. Keep private text and source links out of the URL.
const workspaceRoutes = (() => {
  let route = null,
    editing = null,
    returnFocus = null,
    transition = false;
  const parked = new Map(),
    lookup = new Map();
  function remember() {
    const field = document.querySelector("dialog[open] #draft");
    if (!field || !editing || field.value === field.defaultValue) return;
    const copy = {
      ...editing,
      text: field.value,
      cursor: field.selectionStart,
      filename: $("#filename")?.value || "",
    };
    parked.set(editing.job, copy);
    if (parked.size > 8) parked.delete(parked.keys().next().value);
  }
  function enter(kind, job, extra = {}) {
    const entry = { kind, job, ref: crypto.randomUUID(), ...extra };
    const push = !route || (kind === "edit" && route.kind === "job");
    route = entry;
    if (kind === "edit") editing = entry;
    lookup.set(entry.ref, entry);
    if (lookup.size > 24) lookup.delete(lookup.keys().next().value);
    if (!transition) {
      history[push ? "pushState" : "replaceState"](
        { workspace: entry.ref },
        "",
        "/?view=" + kind,
      );
    }
    dialog.dataset.workspace = kind;
    document.dispatchEvent(
      new CustomEvent("jobhack:workspace", {
        detail: {
          kind,
          job,
          source: extra.source ?? null,
          version: extra.d?.version ?? null,
        },
      }),
    );
  }
  function exit() {
    if (!route) return;
    delete dialog.dataset.workspace;
    route = null;
    editing = null;
    if (!transition) history.replaceState(null, "", "/");
    if (returnFocus?.isConnected) returnFocus.focus({ preventScroll: true });
    returnFocus = null;
  }
  function resume(job) {
    const row = parked.get(job);
    if (!row) return;
    editorDraft(row.d, job, row.title, row.notes);
    const field = $("#draft");
    field.value = row.text;
    field.setSelectionRange(row.cursor, row.cursor);
    $("#filename").value = row.filename;
    field.dispatchEvent(new Event("input", { bubbles: true }));
    field.focus();
  }
  function restore(job) {
    return parked.has(job)
      ? btn(
          "resume-edit",
          L("Resume unsaved edit", "Retomar edição não salva"),
          "file-text",
          "",
          job,
        )
      : "";
  }
  addEventListener("popstate", async (event) => {
    const entry = lookup.get(event.state?.workspace);
    if (!route && !entry) return;
    transition = true;
    try {
      remember();
      if (!entry) {
        dialog.close();
        exit();
      } else if (entry.kind === "job") {
        await detail(entry.job, null, entry.source);
        history.replaceState({ workspace: route.ref }, "", "/?view=job");
      } else if (parked.has(entry.job)) resume(entry.job);
      else editorDraft(entry.d, entry.job, entry.title, entry.notes);
    } catch (error) {
      fail(error);
    } finally {
      transition = false;
    }
  });
  return {
    enter,
    exit,
    remember,
    restore,
    resume,
    focus(el) {
      if (!route && el && el !== document.body) returnFocus = el;
    },
    saved(job) {
      parked.delete(job);
    },
    reset() {
      parked.clear();
      lookup.clear();
      editing = null;
      exit();
    },
  };
})();
