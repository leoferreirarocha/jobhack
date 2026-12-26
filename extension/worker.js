// A keyboard gesture grants activeTab on the current listing without permanent site access.
chrome.commands.onCommand.addListener((command, tab) => {
  if (command !== "open-jobhack-panel" || tab?.windowId == null) return;
  chrome.sidePanel?.open({ windowId: tab.windowId }).catch(() => {});
});

// The desktop calls us from loopback. It can answer a specific request but
// cannot initiate a browser action, inspect a tab or obtain the extension key.
const desks = new Map();
const notifyPanels = () =>
  chrome.runtime.sendMessage({ type: "desktop-change" }).catch(() => {});
chrome.runtime.onConnectExternal.addListener((port) => {
  const sender = port.sender;
  if (
    port.name !== "jobhack-021" ||
    sender?.frameId !== 0 ||
    sender.tab?.id == null ||
    !/^http:\/\/(localhost|127\.0\.0\.1):\d+$/.test(sender.origin) ||
    new URL(sender.url).origin !== sender.origin
  )
    return port.disconnect();
  const pending = new Map();
  let link;
  const timeout = setTimeout(() => {
    if (!link) port.disconnect();
  }, 5000);
  port.onDisconnect.addListener(() => {
    clearTimeout(timeout);
    for (const reply of pending.values()) reply({ disconnected: true });
    if (desks.delete(port)) notifyPanels();
  });
  port.onMessage.addListener((packet) => {
    if (!link) {
      if (
        !/^[0-9a-f]{64}$/.test(packet?.key) ||
        !/^[0-9a-f-]{36}$/.test(packet?.instance)
      )
        return port.disconnect();
      clearTimeout(timeout);
      link = {
        id: sender.tab.id,
        origin: sender.origin,
        instance: packet.instance,
      };
      desks.set(port, { link, key: packet.key, pending });
      port.postMessage({ version: chrome.runtime.getManifest().version });
      notifyPanels();
      refresh();
      return;
    }
    pending.get(packet?.requestId)?.(packet.answer);
  });
});

// An update of JobHack replaces the files of this folder. The browser reads them
// again only after a reload, so a newer manifest on disk asks for one.
async function refresh() {
  try {
    const file = await fetch(chrome.runtime.getURL("manifest.json"), { cache: "no-store" });
    if ((await file.json()).version !== chrome.runtime.getManifest().version)
      chrome.runtime.reload();
  } catch {
    /* The files are being replaced. The next connection checks again. */
  }
}

chrome.runtime.onMessage.addListener((msg, sender, respond) => {
  if (sender.id !== chrome.runtime.id || msg?.type !== "fill-request") return;
  const entry = [...desks]
    .reverse()
    .find(
      ([, d]) =>
        d.key === msg.key &&
        (!msg.instance || msg.instance === d.link.instance),
    );
  if (!entry) {
    respond({ disconnected: true });
    return;
  }
  const [port, { link, pending }] = entry;
  if (msg.action === "locate") {
    respond({ link });
    return;
  }
  if (
    ![
      "answers",
      "attach",
      "page",
      "pilot",
      "clip",
      "download",
      "score",
      "status",
      "forget",
    ].includes(msg.action)
  )
    return;
  const requestId = crypto.randomUUID();
  const finish = (answer) => {
    clearTimeout(timer);
    pending.delete(requestId);
    respond(answer);
  };
  const timer = setTimeout(() => finish({ timeout: true }), 35000);
  pending.set(requestId, finish);
  try {
    port.postMessage({ action: msg.action, payload: msg.payload, requestId });
  } catch {
    finish({ disconnected: true });
  }
  return true;
});
