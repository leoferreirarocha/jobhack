// Answers from the paired desktop engine. The page is read and filled only on a click,
// and this file has no way to press a submit button.
// Runs in the page. Without picks it lists the questions, with picks it fills them.
function engineForm(expected = null, picks = null) {
  if (
    location.protocol !== "https:" &&
    !["127.0.0.1", "localhost"].includes(location.hostname)
  )
    return { error: "url" };
  if (expected && location.href !== expected) return { error: "changed" };
  const clean = (text) => (text || "").replace(/\s+/g, " ").trim();
  const types = "text email tel url number date month textarea select-one select-multiple radio checkbox".split(" ");
  const seen = (el) => {
    const target = ["radio", "checkbox"].includes(el.type)
      ? el.closest("label") || el.labels?.[0] || el
      : el;
    const box = target.getBoundingClientRect();
    return (
      target.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }) &&
      box.width >= 8 &&
      box.height >= 8 &&
      !el.closest("[hidden],[inert],[aria-hidden=true]")
    );
  };
  const named = (ids) =>
    clean(
      (ids || "")
        .split(/\s+/)
        .map((id) => (id && document.getElementById(id)?.innerText) || "")
        .join(" "),
    );
  // A label may wrap its control: the choices are not part of the question.
  const caption = (el) => {
    const copy = el.labels?.[0]?.cloneNode(true);
    copy?.querySelectorAll("select,textarea,option,script,style,[hidden]").forEach((x) => x.remove());
    return clean(copy?.textContent);
  };
  const own = (el) =>
    caption(el) ||
    clean(el.getAttribute("aria-label")) ||
    named(el.getAttribute("aria-labelledby")) ||
    clean(el.placeholder) ||
    clean(el.name || el.id);
  const groupLabel = (list) => {
    const box = list[0].closest("fieldset,[role=radiogroup],[role=group]");
    if (box) {
      const text =
        clean(box.querySelector("legend")?.innerText) ||
        clean(box.getAttribute("aria-label")) ||
        named(box.getAttribute("aria-labelledby"));
      if (text) return text;
    }
    // The nearest block that holds the whole group usually starts with its question.
    let node = list[0].parentElement;
    while (node && !list.every((el) => node.contains(el))) node = node.parentElement;
    const texts = list.map(own);
    for (let i = 0; node && node !== document.body && i < 3; i++, node = node.parentElement) {
      const text = clean(
        texts.reduce((all, x) => all.replace(x, " "), clean(node.innerText)),
      );
      if (text.length > 3) return text.slice(0, 400);
    }
    return clean(list[0].name);
  };
  const must = (el) =>
    el.required ||
    el.getAttribute("aria-required") === "true" ||
    /[*✱]\s*$/.test(own(el));
  const skip = (el) =>
    el.matches(":disabled,[readonly],[aria-disabled=true]") ||
    el.form?.querySelector("input[type=password]") ||
    !types.includes(el.type) ||
    !seen(el);
  // Its own label, else the shortest text around the control.
  const fileLabel = (el) => {
    const text = caption(el) || clean(el.getAttribute("aria-label")) || named(el.getAttribute("aria-labelledby"));
    const wanted = /resum|curr[ií]c|\bcv\b|cover|carta|portf|certif|attach|anex/i;
    if (wanted.test(text)) return text.slice(0, 200);
    for (let node = el.parentElement, i = 0; node && i < 4; node = node.parentElement, i++) {
      const near = clean(node.innerText);
      if (near.length > 200) break;
      if (wanted.test(near)) return near;
    }
    return text || clean(el.name || el.id);
  };
  const fields = [],
    groups = new Map();
  let other = 0;
  for (const el of document.querySelectorAll("input,textarea,select")) {
    if (el.type === "file") {
      // Portals usually hide the control behind their own button.
      const box = el.closest("label,fieldset,section,form,div");
      if (el.disabled || !(el.checkVisibility() || box?.checkVisibility())) continue;
      const text = fileLabel(el);
      const pdf = !el.accept || /pdf|\*\/\*/i.test(el.accept);
      if (text && pdf) fields.push({ el, text });
      else other++;
      continue;
    }
    if (skip(el)) continue;
    if (el.getAttribute("role") === "combobox" || el.getAttribute("aria-haspopup") === "listbox") {
      other++;
      continue;
    }
    if (["radio", "checkbox"].includes(el.type)) {
      const key = el.type + "|" + (el.name || el.id || fields.length);
      if (groups.has(key)) groups.get(key).push(el);
      else {
        const list = [el];
        groups.set(key, list);
        fields.push({ list });
      }
    } else fields.push({ el });
  }
  const read = fields.map(({ el, list, text }) => {
    if (el?.type === "file")
      return { type: "file", label: text, name: el.name || el.id, options: [], required: must(el), filled: el.files.length > 0 };
    if (list) {
      const single = list.length === 1 && list[0].type === "checkbox";
      return {
        type: single ? "checkbox" : list[0].type === "radio" ? "radio" : "checkboxes",
        label: single ? own(list[0]) : groupLabel(list),
        name: list[0].name,
        options: single ? [] : list.map(own),
        required: list.some(must),
        filled: list.some((x) => x.checked),
      };
    }
    const select = el.tagName === "SELECT";
    return {
      type: select ? (el.multiple ? "multiselect" : "select") : el.type,
      label: own(el),
      name: el.name,
      autocomplete: el.autocomplete,
      options: select
        ? [...el.options].filter((o) => o.value && !o.disabled).map((o) => clean(o.text)).slice(0, 300)
        : [],
      required: must(el),
      limits: { max: el.maxLength > 0 ? el.maxLength : "", low: el.min || "", high: el.max || "" },
      filled: !!clean(el.value) && !(select && el.selectedIndex === 0),
    };
  });
  if (!picks)
    return {
      url: location.href,
      lang: document.documentElement.lang.slice(0, 2),
      fields: read.map((f, i) => ({ ...f, i })).filter((f) => f.label && f.label.length <= 2000),
      other,
    };
  let count = 0;
  const put = (el, value, prototype) => {
    Object.getOwnPropertyDescriptor(prototype, "value").set.call(el, value);
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
    return el.value === value;
  };
  for (const pick of picks) {
    const field = fields[pick.i],
      now = read[pick.i];
    if (!field || now.label !== pick.label || now.filled) continue;
    if (now.type === "file") {
      const bytes = Uint8Array.from(atob(pick.value.data), (c) => c.charCodeAt(0));
      const box = new DataTransfer();
      box.items.add(new File([bytes], pick.value.name, { type: "application/pdf" }));
      field.el.files = box.files;
      // Read before the events: some portals upload at once and clear the control.
      count += field.el.files[0]?.size === bytes.length;
      field.el.dispatchEvent(new Event("input", { bubbles: true }));
      field.el.dispatchEvent(new Event("change", { bubbles: true }));
      continue;
    }
    const wanted = Array.isArray(pick.value) ? pick.value : [pick.value];
    if (field.list) {
      if (now.type === "checkbox") {
        if (pick.value === true) field.list[0].click();
        count += field.list[0].checked === (pick.value === true);
        continue;
      }
      let done = 0;
      for (const el of field.list)
        if (wanted.includes(own(el)) && !el.checked) {
          el.click();
          done += el.checked;
        }
      count += done > 0;
    } else if (field.el.tagName === "SELECT") {
      const options = [...field.el.options].filter((o) => wanted.includes(clean(o.text)));
      if (!options.length) continue;
      if (field.el.multiple) {
        options.forEach((o) => (o.selected = true));
        field.el.dispatchEvent(new Event("change", { bubbles: true }));
        count++;
      } else count += put(field.el, options[0].value, HTMLSelectElement.prototype);
    } else {
      const value = String(pick.value ?? "");
      if (!value || (field.el.maxLength > 0 && value.length > field.el.maxLength)) continue;
      count += put(
        field.el,
        value,
        field.el.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype,
      );
    }
  }
  return { url: location.href, count };
}

const engineText = {
  engine: L("Answer with my JobHack profile", "Responder com meu perfil do JobHack"),
  engineFill: L("Fill the checked answers", "Preencher as respostas marcadas"),
  engineSent: L("I submitted this application", "Eu enviei esta candidatura"),
  siteAllow: L("Always read this site", "Sempre ler este site"),
};
for (const [id, text] of Object.entries(engineText)) $(id).textContent = text;
let engineShot = null;
function clearEngine() {
  engineShot = null;
  $("engineRows").replaceChildren();
  $("engineFill").hidden = true;
}
async function askDesk(action, payload) {
  const { instance } = JSON.parse(localStorage.desk);
  const answer = await sendToDesk(action, payload, instance);
  if (!answer || answer.disconnected || answer.error || answer.timeout)
    throw Error("desk");
  return answer;
}
const shown = (value) =>
  value === true
    ? L("Yes", "Sim")
    : value === false
      ? L("No", "Não")
      : Array.isArray(value)
        ? value.join(", ")
        : String(value ?? "");
function engineRow(field, answer) {
  const row = document.createElement(answer.document || answer.status === "answer" ? "label" : "div"),
    title = document.createTextNode(field.label.slice(0, 300)),
    text = document.createElement("span"),
    source = document.createElement("small");
  row.className = "engineRow";
  if (answer.document) {
    const box = document.createElement("input");
    box.type = "checkbox";
    box.checked = true;
    row.append(box);
    text.textContent = L("Attach my resume (PDF)", "Anexar meu currículo (PDF)");
    source.textContent = pt ? answer.document[1] : answer.document[0];
    engineShot.items.push({ box, i: field.i, label: field.label, file: true });
  } else if (answer.status === "answer") {
    const box = document.createElement("input");
    box.type = "checkbox";
    // A statement about you that is not in your history is never checked beforehand.
    box.checked = !answer.private && answer.nature !== "assumption";
    const chosen = (answer.indexes || []).map((i) => field.options[i]);
    const value = chosen.length
      ? ["checkboxes", "multiselect"].includes(field.type)
        ? chosen
        : chosen[0]
      : field.type === "checkbox"
        ? answer.answer === true
        : answer.text;
    row.append(box);
    text.textContent = shown(value);
    source.textContent = pt ? answer.source[1] : answer.source[0];
    engineShot.items.push({ box, i: field.i, label: field.label, value });
  } else {
    text.textContent = answer.status === "file" ? L("Attach this file yourself", "Anexe este arquivo você") : answer.status === "skip" ? L("Optional, left blank", "Opcional, em branco") : L("Answer it yourself", "Responda você");
    source.textContent = (pt ? answer.note?.[1] : answer.note?.[0]) || "";
  }
  row.append(title, text, source);
  $("engineRows").append(row);
}
$("engine").onclick = async () => {
  clearEngine();
  try {
    const tab = await activeTab();
    const page = await onTab(tab.id, engineForm);
    if (page.error) throw Error("access");
    const open = page.fields.filter((f) => !f.filled);
    if (!open.length)
      return notice(L("No empty fields found.", "Nenhum campo vazio encontrado."));
    let job = {};
    try {
      job = await onTab(tab.id, readJobPage, false);
    } catch {
      /* A form page without the description still has questions to answer. */
    }
    notice(L("Asking JobHack…", "Consultando o JobHack…"));
    const posting = {
      url: page.url,
      title: job.title,
      company: job.company,
      text: job.text,
      location: job.location,
    };
    const result = await askDesk("answers", {
      ...posting,
      lang: page.lang,
      fields: open.slice(0, 150),
    });
    engineShot = { id: tab.id, url: page.url, items: [], posting };
    result.answers.forEach((answer, i) => engineRow(open[i], answer));
    $("engineFill").hidden = !engineShot.items.length;
    notice(
      (result.authorized
        ? ""
        : L("Your answer rules are not authorized in JobHack yet. ", "Suas regras de resposta ainda não foram autorizadas no JobHack. ")) +
        L("Review each answer before filling.", "Confira cada resposta antes de preencher.") +
        (page.other
          ? " " + page.other + L(" special fields stay with you.", " campos especiais ficam com você.")
          : ""),
    );
  } catch (err) {
    notice(
      err.message === "desk"
        ? L("JobHack did not answer. Open it and try again.", "O JobHack não respondeu. Abra o aplicativo e tente de novo.")
        : listingErrors.access,
    );
  }
};
$("engineFill").onclick = async () => {
  const picks = engineShot.items.filter((x) => x.box.checked).map(({ box, ...x }) => x);
  if (!picks.length)
    return notice(L("Select at least one field.", "Selecione pelo menos um campo."));
  const { id, url, posting } = engineShot;
  clearEngine();
  try {
    let extra = "";
    if (picks.some((x) => x.file)) {
      notice(L("Preparing the resume…", "Preparando o currículo…"));
      const file = await askDesk("attach", posting).catch(() => ({}));
      for (const pick of picks.filter((x) => x.file)) {
        if (file.data) pick.value = { name: file.name, data: file.data };
        else picks.splice(picks.indexOf(pick), 1);
      }
      extra = file.data
        ? " " + L("Resume: ", "Currículo: ") + file.name + "."
        : " " + L("Resume not attached. ", "Currículo não anexado. ") + (file.note ? (pt ? file.note[1] : file.note[0]) : "");
    }
    if ((await activeTab()).id !== id) throw Error();
    const result = await onTab(id, engineForm, url, picks);
    if (result.error) throw Error();
    notice(
      L("Filled ", "Preenchidos ") + result.count + " / " + picks.length +
        L(". Review the page. Nothing submitted.", ". Confira a página. Nada enviado.") + extra,
    );
  } catch {
    failed();
  }
};

// The same state the Automation Center shows for this posting.
let engineTurn = 0;
async function enginePage() {
  const turn = ++engineTurn,
    slot = $("enginePage");
  $("engineSent").hidden = true;
  slot.textContent = "";
  await paintSite();
  if (!localStorage.desk) return;
  try {
    const tab = await activeTab();
    if (!tab?.url?.startsWith("https://")) return;
    const page = await askDesk("page", { url: tab.url });
    if (turn !== engineTurn) return;
    const pick = (pair) => (pt ? pair[1] : pair[0]);
    slot.textContent = [
      page.platform === "generic" ? "" : page.name,
      page.task ? L("In the queue: ", "Na fila: ") + pick(page.task.state) : "",
      page.task ? pick(page.task.note) : "",
    ]
      .filter(Boolean)
      .join(" · ");
    $("engineSent").hidden = !page.task?.open;
  } catch {
    /* The panel keeps working without the desktop. */
  }
}
$("engineSent").onclick = async () => {
  try {
    const tab = await activeTab();
    await askDesk("page", { url: tab.url, sent: true });
    notice(L("Recorded as sent by you.", "Registrada como enviada por você."));
  } catch {
    notice(L("JobHack could not record it.", "O JobHack não conseguiu registrar."));
  }
  enginePage();
};
// Optional permission, one site at a time and only on request. It can be removed here.
async function siteOrigin() {
  const tab = await activeTab();
  if (!tab?.url?.startsWith("https://")) return null;
  return new URL(tab.url).origin + "/*";
}
async function paintSite() {
  const origin = await siteOrigin();
  $("siteAllow").hidden = !origin;
  if (!origin) return;
  const allowed = await chrome.permissions.contains({ origins: [origin] });
  $("siteAllow").dataset.origin = origin;
  $("siteAllow").dataset.on = allowed ? "1" : "";
  $("siteAllow").textContent = allowed
    ? L("Stop reading this site", "Parar de ler este site")
    : engineText.siteAllow;
}
$("siteAllow").onclick = async () => {
  // The origin was resolved before the click: the request needs the user gesture.
  const { origin, on } = $("siteAllow").dataset;
  const change = on ? chrome.permissions.remove : chrome.permissions.request;
  await change.call(chrome.permissions, { origins: [origin] }).catch(() => {});
  enginePage();
};
chrome.tabs.onActivated.addListener(() => {
  clearEngine();
  enginePage();
});
new MutationObserver(enginePage).observe($("shortcuts"), { attributeFilter: ["hidden"] });
enginePage();
