// A paired extension can request a score or a local download. There is no send command.
function listenCompanion() {
  // The handle is scoped to this paired window and the exact listing and source.
  const downloads = new Map();
  document.addEventListener("jobhack-listing", async (event) => {
    if (typeof event.detail !== "string" || event.detail.length > 120000)
      return;
    let packet;
    try {
      packet = JSON.parse(event.detail);
    } catch {
      return;
    }
    const { id, action, job } = packet || {};
    if (
      !/^[a-f0-9-]{36}$/.test(id) ||
      !["score", "download"].includes(action) ||
      !job ||
      typeof job.text !== "string" ||
      !job.text.trim() ||
      job.text.length > 50000 ||
      typeof job.url !== "string" ||
      !URL.canParse(job.url) ||
      new URL(job.url).protocol !== "https:"
    )
      return;
    const reply = (data) =>
      document.dispatchEvent(
        new CustomEvent("jobhack-reply-" + id, {
          detail: JSON.stringify(data),
        }),
      );
    try {
      const summary = await api("inspectListing", job);
      if (action === "download" && summary.sourceNum !== null) {
        const key = JSON.stringify([
          job.url,
          job.company,
          job.title,
          job.text,
          summary.sourceNum,
          summary.revision,
        ]);
        const saved = downloads.get(key);
        const draft = saved || (await api("extensionDraft", job));
        if (!saved) {
          downloads.set(key, {
            version: draft.version,
            analysis: { after: { score: draft.analysis?.after?.score } },
            reviewSkills: draft.reviewSkills,
          });
          if (downloads.size > 8)
            downloads.delete(downloads.keys().next().value);
        }
        const [pdf, file] = await Promise.all([
          api("archivePdf", { num: draft.version }),
          api("fileName", { num: draft.version }),
        ]).catch((err) => {
          downloads.delete(key);
          throw err;
        });
        download(pdf, file.name);
        summary.file = file.name;
        summary.version = draft.version;
        summary.after = draft.analysis?.after?.score;
        summary.review = draft.reviewSkills || [];
        try {
          await refreshDeck(false);
        } catch {
          summary.refreshFailed = true;
        }
        if (view === "cv" && $(".vaultWrap"))
          $(".vaultWrap").outerHTML = collectionSummary();
        if (view === "explore" && $("#loadout"))
          $("#loadout").outerHTML = quickDeck();
      }
      reply({ ok: true, ...summary });
    } catch (error) {
      reply({ error: error.code === "restart-required" ? error.code : true });
    }
  });
}
function launcherControl() {
  if (!["on", "off", "update"].includes(state.launcher)) return "";
  return `<div class="stack" id="launchControl"><small>${L("Open JobHack.exe from Fill even when the app is closed. Register a jobhack-preview:// shortcut for this Windows user.", "Abra o JobHack.exe pelo Fill mesmo com o aplicativo fechado. Registre o atalho jobhack-preview:// para este usuário do Windows.")}</small>${btn("launcher", state.launcher === "on" ? L("Remove shortcut", "Remover atalho") : L("Enable extension shortcut", "Ativar atalho da extensão"), "external-link")}</div>`;
}
async function toggleLauncher() {
  const r = await api("launcher", { enable: state.launcher !== "on" });
  state.launcher = r.state;
  $("#launchControl").outerHTML = launcherControl();
}
