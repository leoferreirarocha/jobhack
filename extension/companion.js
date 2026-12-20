// Request only the visible listing and send it to the explicitly paired local tab.
const extButtons = {
  match: L("Show affinity on listing", "Ver afinidade na vaga"),
  tailor: L("Download tailored PDF", "Baixar PDF adaptado"),
  side: L("Side panel", "Painel lateral"),
  startDesk: L("Open JobHack", "Abrir JobHack"),
};
for (const [id, label] of Object.entries(extButtons)) $(id).textContent = label;
$("startDesk").onclick = async () => {
  if (localStorage.desk) return routeToDesk("home");
  location.href = "jobhack://open";
  notice(
    L(
      "Enable the extension shortcut once in JobHack preferences. Connect its tab to analyze listings.",
      "Ative o atalho da extensão nas preferências do JobHack uma vez. Conecte a aba para analisar vagas.",
    ),
  );
};
if (location.search === "?side") {
  document.body.classList.add("side");
  $("side").hidden = true;
  $("intro").textContent = L(
    "On each new page press Alt+Shift+J to use Fill here.",
    "Em uma nova página, pressione Alt+Shift+J para usar o Fill nesta aba.",
  );
  chrome.tabs.onActivated.addListener(() => {
    $("preview").hidden = true;
    $("insights").replaceChildren();
    notice("");
    paintLink();
  });
  window.addEventListener("storage", paintLink);
} else if (chrome.sidePanel?.open) {
  $("side").onclick = async () => {
    try {
      const win = await chrome.windows.getCurrent();
      await chrome.sidePanel.open({ windowId: win.id });
    } catch {
      notice(
        L(
          "Open the browser's side panel and choose JobHack Fill.",
          "Abra o painel lateral do navegador e selecione JobHack Fill.",
        ),
      );
    }
  };
} else $("side").hidden = true;
$("intro").textContent = L(
  "On each new page press Alt+Shift+J to use Fill here.",
  "Em uma nova página, pressione Alt+Shift+J para usar o Fill nesta aba.",
);
function askDesktop(origin, instance, job, action) {
  if (
    location.origin !== origin ||
    document.documentElement.dataset.jobhackDesk !== instance
  )
    return null;
  const id = crypto.randomUUID(),
    name = "jobhack-reply-" + id;
  return new Promise((resolve) => {
    const timer = setTimeout(() => {
      document.removeEventListener(name, receive);
      resolve({ timeout: true });
    }, 30000);
    function receive(ev) {
      clearTimeout(timer);
      resolve(JSON.parse(ev.detail));
    }
    document.addEventListener(name, receive, { once: true });
    document.dispatchEvent(
      new CustomEvent("jobhack-listing", {
        detail: JSON.stringify({ id, action, job }),
      }),
    );
  });
}
function affinityBadge(text, expected, close) {
  if (location.href !== expected) return { stale: true };
  document.querySelector("jobhack-affinity[data-jh]")?.remove();
  const host = document.createElement("jobhack-affinity");
  host.dataset.jh = "1";
  host.style.cssText =
    "position:fixed!important;bottom:18px!important;right:18px!important;z-index:2147483646!important;display:block!important";
  const root = host.attachShadow({ mode: "closed" }),
    button = document.createElement("button");
  button.style.cssText =
    "background:#191323;color:#fff;border:2px solid #ff60ac;border-radius:14px;padding:12px 16px;box-shadow:0 5px 22px #09041b55;font:700 14px system-ui;cursor:pointer";
  button.textContent = text + "   ×";
  button.title = close;
  button.onclick = () => host.remove();
  root.append(button);
  document.documentElement.append(host);
  const watcher = setInterval(() => {
    if (location.href !== expected || !host.isConnected) {
      host.remove();
      clearInterval(watcher);
    }
  }, 1500);
  setTimeout(() => {
    clearInterval(watcher);
    host.remove();
  }, 120000);
  return { shown: true };
}
function insight(data, job) {
  const host = $("insights");
  host.replaceChildren();
  const line = (text, tag = "p") => {
    const node = document.createElement(tag);
    node.textContent = text;
    host.append(node);
    return node;
  };
  line(job.title, "b");
  if (data.sourceNum === null)
    return line(
      L(
        "Save a resume in JobHack first.",
        "Salve um currículo no JobHack primeiro.",
      ),
    );
  const score =
    data.score == null
      ? L("Insufficient terms", "Termos insuficientes")
      : data.score + "% " + L("affinity", "de afinidade");
  line(
    score +
      " · " +
      (data.sourceNum ? "#" + data.sourceNum : L("Main resume", "Principal")),
    "strong",
  );
  if (data.postingLang && data.postingLang !== data.docLang)
    line(
      L("Listing language", "Idioma da vaga") +
        " · " +
        data.postingLang.toUpperCase() +
        L(" · No translation", " · Sem tradução"),
    );
  if (data.duplicate)
    line(
      data.duplicate.exact
        ? L("Application on record", "Candidatura registrada")
        : L(
            "Possible duplicate across sites",
            "Possível duplicata entre sites",
          ),
    );
  if (data.file)
    line(L("Download requested · ", "Download solicitado · ") + data.file);
  if (data.contacts.length)
    line(
      L(
        "Hiring contacts in this listing",
        "Contatos de recrutamento nesta vaga",
      ),
      "b",
    );
  for (const c of data.contacts) {
    if (/^https:\/\/([\w-]+\.)?linkedin\.com\/in\/[\w%-]+\/?$/i.test(c)) {
      const a = line(c, "a");
      a.href = c;
      a.target = "_blank";
      a.rel = "noreferrer noopener";
    } else line(c);
  }
  return score;
}
async function listingAction(action) {
  let target, job;
  const desk = localStorage.desk;
  if (!desk) return notice(linkLabels.connectHint);
  $("match").disabled = $("tailor").disabled = true;
  $("insights").replaceChildren();
  notice(L("Reading job…", "Lendo vaga…"));
  try {
    target = await activeTab();
    job = await onTab(target.id, readJobPage);
    if (!job.text || job.error) return notice(linkLabels.selectionHint);
    const { id, origin, instance } = JSON.parse(desk);
    const answer = await onTab(id, askDesktop, origin, instance, job, action);
    if (desk !== localStorage.desk) return;
    if (answer.timeout || answer.error)
      return notice(
        L("Review the listing in JobHack.", "Confira a vaga no JobHack."),
      );
    const current = await activeTab();
    if (current.id !== target.id || current.url !== target.url)
      return notice(L("The active page changed.", "A página ativa mudou."));
    const score = insight(answer, job);
    notice("");
    if (answer.sourceNum !== null)
      await onTab(
        target.id,
        affinityBadge,
        "JobHack · " + score,
        target.url,
        L("Close", "Fechar"),
      );
  } catch {
    notice(
      job
        ? L("Reconnect the JobHack tab.", "Reconecte a aba do JobHack.")
        : L(
            "Click Fill on the HTTPS listing to grant access to this tab.",
            "Clique no Fill na vaga HTTPS para liberar a leitura desta aba.",
          ),
    );
  } finally {
    $("match").disabled = $("tailor").disabled = false;
  }
}
$("match").onclick = () => listingAction("score");
$("tailor").onclick = () => listingAction("download");
