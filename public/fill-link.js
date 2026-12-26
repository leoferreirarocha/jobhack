// The application session stays in the local page. Only this explicit pairing
// survives a port change. The browser cannot invoke a generic desktop API.
function connectFillLink() {
  if (!window.chrome?.runtime?.connect) return;
  const instance = document.documentElement.dataset.jobhackDesk;
  let port,
    retry,
    delay = 750,
    generation = 0;

  async function handle(action, payload, binding) {
    if (action === "status") {
      await api("ping");
      return { pilot: document.documentElement.dataset.jobhackPilot };
    }
    if (action === "forget") {
      await api("fillLink", { forget: binding.key });
      return { ok: true };
    }
    // Questions of the open form, or the queue state of its address.
    if (action === "answers") return api("applyAsk", payload || {});
    // The PDF for that form. Attaching is a separate click in the extension.
    if (action === "attach") return api("applyDocument", payload || {});
    if (action === "page")
      return api("applyPage", { url: payload?.url, sent: payload?.sent === true });
    if (action === "score" || action === "download") {
      return new Promise((resolve) => {
        const id = crypto.randomUUID(),
          name = "jobhack-reply-" + id;
        const timer = setTimeout(() => {
          document.removeEventListener(name, receive);
          resolve({ timeout: true });
        }, 30000);
        function receive(event) {
          clearTimeout(timer);
          resolve(JSON.parse(event.detail));
        }
        document.addEventListener(name, receive, { once: true });
        document.dispatchEvent(
          new CustomEvent("jobhack-listing", {
            detail: JSON.stringify({ id, action, job: payload }),
          }),
        );
      });
    }
    if (action === "card") {
      const form = document.querySelector("dialog[open] #transferFields");
      if (!form) return { missing: true };
      return {
        fields: Object.fromEntries(
          [...form.querySelectorAll("input,textarea")]
            .filter((el) => el.value.trim())
            .map((el) => [el.name, el.value.trim()]),
        ),
      };
    }
    if (!["clip", "pilot", "assistant"].includes(action))
      return { error: true };
    const event = new CustomEvent("jobhack-desk", {
      cancelable: true,
      detail: JSON.stringify({ ...payload, action }),
    });
    return { ok: !document.dispatchEvent(event) };
  }

  function stop() {
    generation++;
    clearTimeout(retry);
    port?.disconnect();
    port = null;
  }
  async function start(extension) {
    stop();
    const current = generation;
    const binding = await api("fillLink", extension ? { extension } : {});
    if (!binding.key || generation !== current) return;
    const channel = chrome.runtime.connect(binding.extension, {
      name: "jobhack-021",
    });
    port = channel;
    channel.onDisconnect.addListener(() => {
      void chrome.runtime.lastError;
      if (generation !== current) return;
      port = null;
      retry = setTimeout(() => start().catch(() => {}), delay);
      delay = Math.min(delay * 2, 30000);
    });
    channel.onMessage.addListener(async ({ requestId, action, payload }) => {
      delay = 750;
      let answer;
      try {
        answer = await handle(action, payload, binding);
      } catch {
        answer = { error: true };
      }
      if (port !== channel) return;
      channel.postMessage({ requestId, answer });
      if (action === "forget" && answer.ok) stop();
    });
    channel.postMessage({ key: binding.key, instance });
    return binding.key;
  }
  // Only a click on Fill while this local page has activeTab can initiate pairing.
  document.addEventListener("jobhack-pair", async ({ detail }) => {
    if (!/^[a-p]{32}$/.test(detail)) return;
    const key = await start(detail).catch(() => "");
    document.dispatchEvent(new CustomEvent("jobhack-paired", { detail: key }));
  });
  window.addEventListener("pagehide", stop);
  window.addEventListener("jobhack-exit", stop);
  window.addEventListener("pageshow", (e) => {
    if (e.persisted) start().catch(() => {});
  });
  start().catch(() => {});
}
