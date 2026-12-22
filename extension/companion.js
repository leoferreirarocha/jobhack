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
  location.href = "jobhack-preview://open";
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
    "On each new page press Alt+Shift+K to use Fill here.",
    "Em uma nova página, pressione Alt+Shift+K para usar o Fill nesta aba.",
  );
  chrome.tabs.onActivated.addListener(() => {
    $("preview").hidden = true;
    clearListing();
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
  "On each new page press Alt+Shift+K to use Fill here.",
  "Em uma nova página, pressione Alt+Shift+K para usar o Fill nesta aba.",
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
function affinityBadge(text, expected, close, title) {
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
  const startTitle = document.title;
  const anchor = [
    ...document.querySelectorAll("h1,h2,p,a,[role=heading]"),
  ].find((el) => el.textContent.trim() === title && el.getClientRects().length);
  const scope = document.querySelector(
    "#job-details,.jobs-description__content,.show-more-less-html__markup,[data-testid=job-description],.job-description,script[type='application/ld+json']",
  );
  const snapshot = scope?.textContent;
  const watcher = setInterval(() => {
    if (
      location.href !== expected ||
      document.title !== startTitle ||
      (scope && (!scope.isConnected || scope.textContent !== snapshot)) ||
      (anchor &&
        (!anchor.isConnected || anchor.textContent.trim() !== title)) ||
      !host.isConnected
    ) {
      host.remove();
      clearInterval(watcher);
    }
  }, 700);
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
  line([job.company, job.location, job.mode].filter(Boolean).join(" · "));
  if (job.closed) line(listingErrors.closed);
  if (job.truncated) line(L("Description truncated", "Descrição cortada"));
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
      : data.score + "% " + L("text match", "de aderência textual");
  line(
    score +
      " · " +
      (data.sourceNum ? "#" + data.sourceNum : L("Main resume", "Principal")),
    "strong",
  );
  line(
    [
      data.docLang?.toUpperCase(),
      {
        best: L("Best · any language", "Melhor · qualquer idioma"),
        bestLanguage: L("Best · listing language", "Melhor · idioma da vaga"),
        equipped: L("Equipped", "Equipado"),
        base: L("Base", "Base"),
      }[data.policy],
      data.terms != null
        ? data.matched + " / " + data.terms + " " + L("terms", "termos")
        : "",
    ]
      .filter(Boolean)
      .join(" · "),
  );
  if (data.after != null)
    line(
      L("Generated PDF", "PDF gerado") +
        " · " +
        data.after +
        "% (" +
        (data.after >= data.score ? "+" : "") +
        (data.after - data.score) +
        " pp)",
    );
  if (data.review?.length)
    line(
      L("Not included, review in JobHack", "Fora do PDF, revisar no JobHack") +
        " · " +
        data.review.join(", "),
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
  if (data.refreshFailed)
    line(
      L(
        "Refresh the collection to see this version.",
        "Atualize a coleção para ver a versão.",
      ),
    );
  if (data.file)
    line(L("Download requested · ", "Download solicitado · ") + data.file);
  if (data.contacts.length)
    line(
      L(
        "Public links from the listing · check roles",
        "Links públicos do anúncio · confira a função",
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
    const context =
      job.text.split("\\n").find((s) => s.includes(c)) ||
      job.contactContext?.[c];
    if (context) {
      const from = Math.max(0, context.indexOf(c) - 65);
      line(context.slice(from, from + 175), "small");
    } else line(L("Role unverified", "Vínculo não verificado"), "small");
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
    job = await captureListing(target);
    if (
      action === "download" &&
      (!lastRead || lastRead.key !== jobKey(job) || lastRead.id !== target.id)
    ) {
      clearListing();
      return notice(
        L(
          "Analyze this job before downloading.",
          "Analise esta vaga antes de baixar.",
        ),
      );
    }
    if (job.closed && action === "download") return listingError("closed");
    if (action === "download" && (job.truncated || !job.company))
      return notice(
        L(
          "Review company and complete description using Import.",
          "Revise a empresa e a descrição completa usando Importar.",
        ),
      );
    if (!job.text || job.error) return notice(linkLabels.selectionHint);
    const { id, origin, instance } = JSON.parse(desk);
    const answer = await onTab(id, askDesktop, origin, instance, job, action);
    if (desk !== localStorage.desk) return;
    if (answer.error === "restart-required")
      return notice(
        L(
          "JobHack changed while open. Quit and reopen the app, then reconnect Fill.",
          "O JobHack foi atualizado. Encerre e reabra o aplicativo e reconecte o Fill.",
        ),
      );
    if (answer.timeout || answer.error)
      return notice(
        L("Review the listing in JobHack.", "Confira a vaga no JobHack."),
      );
    const current = await activeTab();
    if (current.id !== target.id || current.url !== target.url)
      return notice(L("The active page changed.", "A página ativa mudou."));
    const fresh = await captureListing(current);
    if (jobKey(fresh) !== jobKey(job)) {
      clearListing();
      return listingError("stale");
    }
    lastRead = { key: jobKey(job), id: target.id };
    $("tailor").hidden =
      answer.sourceNum === null ||
      !!job.closed ||
      job.truncated ||
      !job.company;
    const score = insight(answer, job);
    $("tailor").textContent = answer.file
      ? L("Download again", "Baixar novamente") + " · #" + answer.version
      : extButtons.tailor;
    notice("");
    if (answer.sourceNum !== null)
      await onTab(
        target.id,
        affinityBadge,
        "JobHack · " + score,
        target.url,
        L("Close", "Fechar"),
        job.title,
      );
  } catch (error) {
    clearListing();
    if (!job || listingErrors[error.message]) return listingError(error);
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
let lastRead;
const jobKey = (j) =>
  JSON.stringify([j.url, j.title, j.company, j.location, j.text, j.closed]);
function clearListing() {
  lastRead = null;
  $("tailor").textContent = extButtons.tailor;
  $("insights").replaceChildren();
  $("tailor").hidden = true;
  $("preview").hidden = true;
  $("rows").replaceChildren();
  snapshot = undefined;
}
chrome.tabs.onUpdated.addListener((id, change) => {
  if (
    (id === lastRead?.id || id === snapshot?.id) &&
    (change.url || change.status === "loading")
  )
    clearListing();
});
let checking = false;
setInterval(async () => {
  const previous = lastRead;
  if (!previous || checking || document.hidden) return;
  checking = true;
  try {
    const tab = await activeTab();
    if (
      tab.id !== previous.id ||
      jobKey(await onTab(tab.id, readJobPage)) !== previous.key
    )
      throw Error();
  } catch {
    if (lastRead === previous) {
      clearListing();
      listingError("stale");
    }
  } finally {
    checking = false;
  }
}, 2400);
$("match").onclick = () => listingAction("score");
$("tailor").onclick = () => listingAction("download");
