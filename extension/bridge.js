// activeTab only: pin a single local document, never its launch URL or credentials.
const linkLabels = {
  connectHint: L(
    "Start JobHack.exe, then open this extension in its local tab. You can still fill forms without connecting.",
    "Abra o JobHack.exe e clique na extensão na aba local. O preenchimento também funciona sem conexão.",
  ),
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
    ? L("Local shortcut", "Atalho local")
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
  if (!response?.result) throw Error();
  return response.result;
}
const reconnect = () => {
  localStorage.removeItem("desk");
  paintLink();
  notice(
    L(
      "Open JobHack on this browser and connect its local tab again.",
      "Abra o JobHack neste navegador e conecte a aba local novamente.",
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
async function routeToDesk(action) {
  const request = { action };
  if (action === "capture") {
    try {
      const { id } = await activeTab();
      const job = await onTab(id, readJobPage);
      if (job.error === "multiple")
        return notice(
          L(
            "Several jobs found. Open a single listing or clip a selection.",
            "Várias vagas encontradas. Abra uma ou importe o trecho selecionado.",
          ),
        );
      Object.assign(request, job, { action: "clip" });
    } catch {
      return notice(
        L(
          "No complete listing found. Open its HTTPS page or select the description and clip it.",
          "Não encontrei a vaga completa. Abra o anúncio em HTTPS ou selecione a descrição e importe o trecho.",
        ),
      );
    }
  }
  if (action === "clip") {
    try {
      const { id } = await activeTab();
      Object.assign(
        request,
        await onTab(id, () => {
          const text = getSelection()?.toString().trim();
          if (location.protocol !== "https:" || !text || text.length > 50000)
            return null;
          return {
            text,
            title: document.title.slice(0, 180),
            url: location.origin + location.pathname,
          };
        }),
      );
    } catch {
      return notice(
        L(
          "On an HTTPS job page select 1–50,000 characters first.",
          "Selecione de 1 a 50.000 caracteres da vaga numa página HTTPS.",
        ),
      );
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
