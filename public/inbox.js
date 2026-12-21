// The queue lives outside #content and the modal so navigation never cancels an import.
const imports = new Map();
function manual(retry = "") {
  modal(
    t("Add job"),
    `<form id="manual" class="grid">
    <div class="wide linkStart">
     ${input(L("Paste a public job link", "Cole o link público da vaga"), "url", retry, "https://…", "url", 'maxlength="4096"')}
     <button class="primary">${icon("plus")}${L("Import job", "Importar vaga")}</button>
     <small>${L("Keep browsing while we read the page. Imported jobs go to My jobs.", "Continue navegando enquanto lemos a página. A vaga será salva em Minhas vagas.")}</small>
    </div>
    <details class="wide" id="manualFields"><summary>${L("Or enter the details manually", "Ou preencher os dados manualmente")}</summary>
     <div class="grid">
      ${input(t("Job title"), "title", "", "", "text")}${input(t("Company"), "company", "", "", "text")}
      ${input(L("End employer, if stated", "Empresa contratante, se informada"), "employer", "", "", "text", 'maxlength="130"')}
      ${input(t("Location"), "location", "", t("City or country"))}
      <label>${t("Work model")}<select name="mode"><option value="">${t("Detect from text")}</option>${options(modes)}</select></label>
      <label class="wide">${t("Full description")}<textarea rows="9" name="text" maxlength="50000"></textarea></label>
     </div>
    </details>
    </form>`,
  );
  const form = $("#manual"),
    fields = $("#manualFields"),
    go = form.querySelector("button.primary");
  fields.ontoggle = () => {
    go.textContent = fields.open
      ? t("Analyze job")
      : L("Import job", "Importar vaga");
    form.elements.url.required = !fields.open;
    for (const k of ["text", "company", "title"])
      form.elements[k].required = fields.open;
    if (fields.open) fields.after(go);
    else form.querySelector(".linkStart label").after(go);
  };
  form.elements.url.required = true;
  form.elements.url.focus();
}

function drawImports() {
  rememberImportQueue();
  let host = $("#imports");
  if (!host) {
    host = document.createElement("section");
    host.id = "imports";
    host.setAttribute("aria-live", "polite");
    document.body.append(host);
  }
  host.hidden = !imports.size;
  host.innerHTML = [...imports.values()]
    .map(
      ({
        id,
        label,
        created,
        state: phase,
        job,
        error,
      }) => `<article class="importTask ${phase}">
 <div><small>${phase === "wait" ? L("Reading listing…", "Lendo vaga…") : phase === "done" ? (job.duplicate ? L("Already applied? Review", "Possível duplicata. Confira") : L("Saved in My jobs", "Salva em Minhas vagas")) : L("Page unavailable", "Página indisponível")}</small>
 <strong>${esc(job?.title || label)}</strong>${created ? `<small>${esc(new Date(created).toLocaleTimeString())} · ${esc(label)}</small>` : ""}${error ? "<p>" + esc(error) + "</p>" : ""}
 ${phase === "wait" ? "<progress></progress>" : ""}</div>
 ${phase === "wait" ? "" : (phase === "failed" ? btn("inbox-retry", L("Retry", "Tentar de novo"), "", "", "" + id) : "") + btn("inbox-open", job ? L("Review", "Ver vaga") : L("Edit", "Revisar"), "", "", id) + btn("inbox-clear", t("Close"), "", "text", id)}
 </article>`,
    )
    .join("");
}
function refreshImports() {
  const profile = { affinityMode: "equipped", ...state.profile },
    version = equipped;
  return Promise.all([
    api("search", { profile: { ...profile, signals: true }, version }),
    api("search", { profile, tracked: true, version }),
  ]).then(([found, saved]) => {
    if (
      version !== equipped ||
      JSON.stringify(profile) !==
        JSON.stringify({ affinityMode: "equipped", ...state.profile })
    )
      return;
    result = found;
    tracked = saved;
    if ((view === "track" || view === "explore") && !dialog.open) {
      list();
      if (view === "explore" && $(".layout .total"))
        $(".layout .total").textContent = result.items.length;
    }
  });
}
let importTimer;
async function enqueueLink(raw) {
  const url = raw.trim();
  if (!URL.canParse(url) || new URL(url).protocol !== "https:")
    throw Error(L("Use a public HTTPS link.", "Use um link HTTPS público."));
  if ([...imports.values()].some((v) => v.url === url && v.state === "wait"))
    throw Error(L("Already importing.", "Importação em andamento."));
  const item = {
    id: crypto.randomUUID(),
    url,
    label: new URL(url).hostname,
    created: Date.now(),
    state: "wait",
  };
  imports.set(item.id, item);
  dialog.close();
  drawImports();
  try {
    item.job = await api("importLink", { url });
    item.state = "done";
    clearTimeout(importTimer);
    importTimer = setTimeout(
      () =>
        refreshImports().catch(() => {
          item.error = L(
            "Saved. Refresh your list.",
            "Vaga salva. Atualize a lista.",
          );
          drawImports();
        }),
      240,
    );
  } catch (e) {
    item.state = "failed";
    item.error = Object.hasOwn(issueMessages, e.code)
      ? labelOf(e.code)
      : L(
          "Check the public link, use Fill or paste the description.",
          "Confira o link, use o Fill ou cole a descrição.",
        );
  }
  drawImports();
}
async function openImport(action, id) {
  const task = imports.get(id);
  if (!task) return;
  if (action === "inbox-retry") {
    imports.delete(id);
    return enqueueLink(task.url);
  }
  if (action === "inbox-open") {
    if (!task.job) {
      manual(task.url);
      $("#manualFields").open = true;
    } else {
      await refreshImports();
      await detail(task.job.id);
    }
  }
  imports.delete(id);
  drawImports();
}
function webSources() {
  return `<section class="panel stack webSources">
 <div class="heading"><h2>${L("Connect a source by URL", "Conectar fonte por link")}</h2>${btn("manual", t("Add job"), "plus")}</div>
 <p>${L("Paste an employer board, RSS or Atom feed, or a careers page that publishes structured JobPosting data. The catalog is optional.", "Cole uma página de carreiras com dados JobPosting, um feed RSS ou Atom ou um portal de empresa. O catálogo é opcional.")}</p>
 <form id="webSource" class="grid">${input(L("Public HTTPS link", "Link HTTPS público"), "url", "", "https://…", "url", 'required maxlength="4096"')}${input(L("Display name (optional)", "Nome de exibição (opcional)"), "name")}<button class="primary wide">${t("Connect and refresh")}</button></form>
 <small>${L("Gupy, Greenhouse, Lever, Ashby and Workable are recognized automatically. Connecting pauses scheduled delivery until approved again.", "Gupy, Greenhouse, Lever, Ashby e Workable são identificados automaticamente. Conectar pausa os envios até nova autorização.")}</small>
 </section>`;
}
