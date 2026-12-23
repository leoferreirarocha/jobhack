// activeTab only: pin a single local document, never its launch URL or credentials.
const linkLabels = {
  connectHint: L(
    "Open JobHack. In its local tab press Alt+Shift+K and choose Connect tab once. This browser will reconnect after restarts.",
    "Abra o JobHack. Na aba local, pressione Alt+Shift+K e escolha Conectar aba uma vez. Este navegador voltará a se conectar após reinícios.",
  ),
  toolsLabel: L("Contact tools", "Ferramentas de contato"),
  home: L("Open JobHack", "Abrir JobHack"),
  pilot: L("Autopilot", "Piloto automático"),
  assistant: L("Contact card", "Cartão de contato"),
  card: L("Read card", "Ler cartão"),
  capture: L("Import full job", "Importar vaga completa"),
  clip: L("Clip selected listing", "Levar seleção ao JobHack"),
  selectionHint: L(
    "Open one HTTPS job listing or select the relevant text. Review the draft in JobHack.",
    "Abra uma vaga em HTTPS ou selecione só o trecho desejado. Revise o rascunho no JobHack.",
  ),
};
for (const [id, text] of Object.entries(linkLabels)) $(id).textContent = text;
const activeTab = async () =>
  (await chrome.tabs.query({ active: true, currentWindow: true }))[0];
async function onTab(tabId, func, ...args) {
  const [response] = await chrome.scripting.executeScript({
    target: { tabId },
    func,
    args,
  });
  if (!response?.result) throw Error("unreadable");
  return response.result;
}

function paintLink() {
  const desk = localStorage.desk && JSON.parse(localStorage.desk);
  $("shortcuts").hidden = !desk;
  $("connectHint").hidden = !!desk;
  $("signal").textContent = desk
    ? L("Connected", "Conectado") + " · " + new URL(desk.origin).port
    : L("Disconnected", "Desconectado");
  $("pair").textContent = desk
    ? L("Disconnect", "Desconectar")
    : L("Connect tab", "Conectar aba");
  $("startDesk").textContent = linkLabels.home;
  if (!desk) $("pilot").textContent = linkLabels.pilot;
}

function sendToDesk(action, payload, instance) {
  return chrome.runtime.sendMessage({
    type: "fill-request",
    action,
    payload,
    instance,
    key: localStorage.fillKey,
  });
}

let checkId = 0;
async function syncDesktop() {
  const n = ++checkId;
  const key = localStorage.fillKey;
  let link, status;
  try {
    if (key) {
      ({ link } = await sendToDesk("locate"));
      if (link) status = await sendToDesk("status", null, link.instance);
    }
  } catch {
    /* A suspended extension may be starting up. */
  }
  if (n !== checkId || key !== localStorage.fillKey) return;
  const old = localStorage.desk;
  if (!status?.pilot) {
    localStorage.removeItem("desk");
  } else {
    localStorage.desk = JSON.stringify(link);
    $("pilot").textContent =
      linkLabels.pilot +
      " · " +
      (status.pilot === "enabled"
        ? L("Sending on", "Envio ativo")
        : L("Sending off", "Envio inativo"));
  }
  if (old !== localStorage.desk) {
    clearListing();
    notice("");
  }
  paintLink();
}
function reconnect() {
  localStorage.removeItem("desk");
  clearListing();
  paintLink();
  notice(linkLabels.connectHint);
  syncDesktop();
}
async function pairDesktop() {
  const { id } = await activeTab();
  const key = await onTab(
    id,
    async (extension) => {
      if (
        window !== window.top ||
        location.protocol !== "http:" ||
        !["localhost", "127.0.0.1"].includes(location.hostname) ||
        document.documentElement.dataset.jobhackVersion !== "0.21" ||
        !location.port ||
        !document.documentElement.dataset.jobhackDesk
      )
        return null;
      return new Promise((resolve) => {
        const timer = setTimeout(() => {
          document.removeEventListener("jobhack-paired", done);
          resolve(null);
        }, 4000);
        function done(event) {
          clearTimeout(timer);
          resolve(event.detail);
        }
        document.addEventListener("jobhack-paired", done, { once: true });
        document.dispatchEvent(
          new CustomEvent("jobhack-pair", { detail: extension }),
        );
      });
    },
    chrome.runtime.id,
  );
  if (!/^[0-9a-f]{64}$/.test(key)) throw Error("pair");
  localStorage.fillKey = key;
  await syncDesktop();
}
$("pair").onclick = async () => {
  $("pair").disabled = true;
  try {
    if (localStorage.desk) {
      const { instance } = JSON.parse(localStorage.desk);
      const pending = sendToDesk("forget", null, instance);
      localStorage.removeItem("fillKey");
      reconnect();
      await pending;
    } else {
      await pairDesktop();
    }
  } catch {
    reconnect();
  } finally {
    $("pair").disabled = false;
  }
};
async function openDesktop() {
  // Keep the cold launch in the browser's click handler, with a real user gesture.
  if (!localStorage.desk) {
    notice(
      L(
        "Opening JobHack… If it stays closed, launch JobHack.exe and enable the shortcut in Preferences. On first use, connect this panel from that tab.",
        "Abrindo JobHack… Se não abrir, inicie JobHack.exe e ative o atalho nas Preferências. Na primeira vez, conecte o painel na aba local.",
      ),
    );
    location.href = "jobhack-preview://open";
    return;
  }
  try {
    const { link } = await sendToDesk("locate");
    if (!link) throw Error("closed");
    const tab = await chrome.tabs.update(link.id, { active: true });
    await chrome.windows.update(tab.windowId, { focused: true });
    await syncDesktop();
  } catch {
    reconnect();
    notice(
      L(
        "The previous tab closed. Choose Open JobHack to restart.",
        "A aba anterior fechou. Use Abrir JobHack para reiniciar.",
      ),
    );
  }
}
const listingErrors = {
  multiple: L(
    "Several jobs found. Open the individual listing.",
    "Há várias vagas. Abra o anúncio individual.",
  ),
  selection: L(
    "Select 1–50,000 characters from a listing first.",
    "Selecione entre 1 e 50.000 caracteres da vaga.",
  ),
  unreadable: L(
    "No complete listing detected. Select the description and clip it below.",
    "Descrição incompleta. Selecione o texto e use Levar seleção abaixo.",
  ),
  access: L(
    "On an HTTPS job page press Alt+Shift+K to allow reading this tab.",
    "Na página HTTPS da vaga pressione Alt+Shift+K para liberar a leitura.",
  ),
  stale: L("The job changed. Analyze again.", "A vaga mudou. Analise de novo."),
  closed: L(
    "Closed listing. You can still import it for reference.",
    "Vaga encerrada. É possível importar para referência.",
  ),
};
function listingError(error) {
  const code = error.message || error;
  notice(listingErrors[code] || listingErrors.unreadable);
  $("clip").classList.toggle("suggest", code === "unreadable");
}
async function captureListing(tab, clip = false) {
  if (!tab?.url?.startsWith("https://")) throw Error("access");
  for (let i = 0; i < 3; i++) {
    try {
      const job = await onTab(tab.id, readJobPage, clip);
      if (job.error) throw Error(job.error);
      if (!job.text) throw Error("unreadable");
      if ((await activeTab())?.id !== tab.id) throw Error("stale");
      return job;
    } catch (err) {
      if (
        /permission|cannot access|must request|extensions gallery/i.test(
          err.message,
        )
      )
        throw Error("access");
      if (i === 2 || err.message !== "unreadable" || clip) throw err;
      await new Promise((resolve) => setTimeout(resolve, 450));
    }
  }
}
async function routeToDesk(action) {
  let request = { action };
  if (action === "capture" || action === "clip") {
    try {
      const job = await captureListing(await activeTab(), action === "clip");
      request = { ...job, action: "clip" };
    } catch (err) {
      return listingError(err);
    }
  }
  try {
    const { id, instance } = JSON.parse(localStorage.desk);
    const result = await sendToDesk(request.action, request, instance);
    if (!result || result.disconnected || result.error) return reconnect();
    if (result.missing)
      return notice(
        L(
          "Open and review Contact card in JobHack first.",
          "Abra e revise o cartão de contato no JobHack primeiro.",
        ),
      );
    if (result.fields) {
      importValues(result.fields);
      return notice(
        L(
          "Card read. Review My answers before saving.",
          "Cartão lido. Revise Minhas respostas antes de salvar.",
        ),
      );
    }
    if (!result.ok)
      return notice(
        L(
          "Finish editing in JobHack or close its open panel first.",
          "Conclua a edição ou feche o painel aberto no JobHack.",
        ),
      );
    const tab = await chrome.tabs.update(id, { active: true });
    await chrome.windows.update(tab.windowId, { focused: true });
  } catch {
    reconnect();
  }
}
for (const key of ["home", "pilot", "assistant", "card", "clip", "capture"])
  $(key).onclick = () => routeToDesk(key);

$("home").onclick = openDesktop;
chrome.runtime.onMessage.addListener((msg) => {
  if (msg.type === "desktop-change") syncDesktop();
});
window.addEventListener("storage", (e) => {
  if (e.key === "fillKey") syncDesktop();
  if (e.key === "desk") {
    clearListing();
    paintLink();
  }
});
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) syncDesktop();
});
// A port can survive a stopped local server. Avoid reporting it as connected.
setInterval(() => {
  if (localStorage.desk && !document.hidden) syncDesktop();
}, 20000);
window.addEventListener("DOMContentLoaded", () => syncDesktop());
