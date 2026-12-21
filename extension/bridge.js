// activeTab only: pin a single local document, never its launch URL or credentials.
const linkLabels = {
  connectHint: L(
    "Start JobHack.exe, then open this extension in its local tab. You can still fill forms without connecting.",
    "Abra o JobHack.exe e clique na extensão na aba local. O preenchimento também funciona sem conexão.",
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
async function showPilot(link) {
  try {
    const { id, origin, instance } = JSON.parse(link);
    const status = await onTab(
      id,
      (origin, instance) => {
        if (
          location.origin !== origin ||
          document.documentElement.dataset.jobhackDesk !== instance
        )
          return null;
        return document.documentElement.dataset.jobhackPilot;
      },
      origin,
      instance,
    );
    if (link === localStorage.desk)
      $("pilot").textContent =
        linkLabels.pilot +
        " · " +
        (status === "enabled"
          ? L("Sending on", "Envio ativo")
          : L("Sending off", "Envio inativo"));
  } catch {
    if (link === localStorage.desk) reconnect();
  }
}
const paintLink = () => {
  const linked = !!localStorage.desk;
  $("shortcuts").hidden = !linked;
  $("connectHint").hidden = linked;
  $("signal").textContent = linked
    ? L("Connected", "Conectado") +
      " · " +
      JSON.parse(localStorage.desk).origin.split(":").at(-1)
    : L("On the JobHack tab", "Na aba do JobHack");
  $("pair").textContent = linked
    ? L("Disconnect", "Desconectar")
    : L("Connect tab", "Conectar aba");
};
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
const reconnect = () => {
  localStorage.removeItem("desk");
  paintLink();
  notice(
    L(
      "Open the JobHack 0.21 preview and connect its local tab again.",
      "Abra a prévia do JobHack 0.21 e reconecte a aba local.",
    ),
  );
};
$("pair").onclick = async () => {
  if (localStorage.desk) {
    localStorage.removeItem("desk");
    paintLink();
    notice("");
    return;
  }
  try {
    const { id } = await activeTab();
    const desk = await onTab(id, () => {
      const instance = document.documentElement.dataset.jobhackDesk;
      if (
        window !== window.top ||
        location.protocol !== "http:" ||
        !["localhost", "127.0.0.1"].includes(location.hostname) ||
        document.documentElement.dataset.jobhackVersion !== "0.21" ||
        !location.port ||
        !instance
      )
        return null;
      return { instance, origin: location.origin };
    });
    localStorage.desk = JSON.stringify({ id, ...desk });
    paintLink();
    showPilot(localStorage.desk);
    notice(
      L(
        "Connected until this JobHack page closes or reloads.",
        "Conectado até fechar ou recarregar esta página do JobHack.",
      ),
    );
  } catch {
    reconnect();
  }
};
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
    const { id, instance, origin } = JSON.parse(localStorage.desk);
    const result = await onTab(
      id,
      (instance, origin, request) => {
        if (
          location.origin !== origin ||
          document.documentElement.dataset.jobhackDesk !== instance
        )
          return null;
        if (request.action === "home") return { ok: true };
        if (request.action === "card") {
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
        const event = new CustomEvent("jobhack-desk", {
          cancelable: true,
          detail: JSON.stringify(request),
        });
        return { ok: !document.dispatchEvent(event) };
      },
      instance,
      origin,
      request,
    );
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

paintLink();
if (localStorage.desk) showPilot(localStorage.desk);
