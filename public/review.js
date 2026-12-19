// Keep the current sort and filters even beyond the first page of cards.
let readingOrder = [],
  turningPage = false;
function pageControls(job) {
  const index = readingOrder.indexOf(job.id);
  if (index < 0 || readingOrder.length < 2) return;
  const group = document.createElement("div");
  group.className = "jobPager";
  const arrow = (d, label) =>
    `<button class="icon" data-action="turnJob" data-id="${d}" aria-label="${label}" title="${label}" aria-keyshortcuts="${d < 0 ? "ArrowLeft" : "ArrowRight"}" ${!readingOrder[index + d] ? "disabled" : ""}>${icon(d < 0 ? "arrow-left" : "arrow-right")}</button>`;
  group.innerHTML =
    arrow(-1, L("Previous job", "Vaga anterior")) +
    `<span aria-live="polite">${index + 1} / ${readingOrder.length}</span>` +
    arrow(1, L("Next job", "Próxima vaga"));
  dialog.querySelector(".top .icon").before(group);
}
async function turnJob(step) {
  if (
    turningPage ||
    !dialog.open ||
    !dialog.querySelector(".jobPager") ||
    loadoutBusy
  )
    return;
  const next = readingOrder[readingOrder.indexOf(activeJob.id) + step];
  const old = dialog.querySelector(".brief");
  if (!old || !next || dialog.querySelector("[aria-busy=true]")) return;
  turningPage = true;
  old.inert = true;
  try {
    await detail(next, old);
    if (dialog.open && activeJob.id === next) {
      const title = dialog.querySelector(".top h2");
      title.tabIndex = -1;
      title.focus({ preventScroll: true });
      if (motionOK())
        dialog.querySelector(".brief")?.animate(
          [
            { opacity: 0.42, translate: step * 32 + "px" },
            { opacity: 1, translate: "0px" },
          ],
          { duration: 265, easing: "ease-out" },
        );
      playFX("zone");
    }
  } finally {
    old.inert = false;
    turningPage = false;
  }
}
document.addEventListener("keydown", (event) => {
  if (
    !dialog?.open ||
    !dialog.querySelector(".jobPager") ||
    event.isComposing ||
    event.defaultPrevented ||
    event.altKey ||
    event.ctrlKey ||
    event.metaKey ||
    event.shiftKey ||
    event.target.closest("input,textarea,select,[contenteditable=true]") ||
    !window.getSelection().isCollapsed
  )
    return;
  if (["ArrowLeft", "ArrowRight"].includes(event.key)) {
    event.preventDefault();
    if (!event.repeat) turnJob(event.key === "ArrowLeft" ? -1 : 1).catch(fail);
  }
});

// Longest common subsequence with bounded allocation. Large pasted documents
// use a common prefix/suffix instead of a quadratic token table.
function splitChanges(a, b, limit = 240000) {
  let i = 0,
    j = 0,
    x = a.length,
    y = b.length;
  const parts = [];
  const put = (kind, v) => {
    const last = parts.at(-1);
    if (last?.kind === kind) last.items.push(v);
    else parts.push({ kind, items: [v] });
  };
  while (i < x && j < y && a[i] === b[j]) {
    put("equal", a[i++]);
    j++;
  }
  while (x > i && y > j && a[x - 1] === b[y - 1]) {
    x--;
    y--;
  }
  const w = y - j + 1,
    origin = i,
    start = j;
  if ((x - i + 1) * w <= limit && x > i && y > j) {
    const table = new Uint32Array((x - i + 1) * w);
    for (let r = x - 1; r >= i; r--)
      for (let c = y - 1; c >= j; c--) {
        const k = (r - origin) * w + c - start;
        table[k] =
          a[r] === b[c]
            ? table[k + w + 1] + 1
            : Math.max(table[k + 1], table[k + w]);
      }
    while (i < x && j < y) {
      const k = (i - origin) * w + j - start;
      if (a[i] === b[j]) {
        put("equal", a[i++]);
        j++;
      } else if (table[k + w] >= table[k + 1]) put("del", a[i++]);
      else put("ins", b[j++]);
    }
  }
  while (i < x) put("del", a[i++]);
  while (j < y) put("ins", b[j++]);
  while (i < a.length) put("equal", a[i++]);
  return parts;
}
function compareDraft() {
  const area = $("#original"),
    field = $("#draft");
  if (!area || area.hidden || !field) return;
  const before = area.querySelector(".rawSource").textContent,
    after = field.value;
  const blocks = splitChanges(before.split("\n"), after.split("\n"), 600000);
  const rows = [];
  let del = 0,
    add = 0,
    edit = 0;
  const tokens = (s) => s.match(/\s+|[\p{L}\d_]+|./gu) || [];
  const block = (l, r, cls) =>
    `<div class="splitRow ${cls}"><div>${l}</div><div>${r}</div></div>`;
  for (let i = 0; i < blocks.length; i++) {
    const part = blocks[i];
    if (part.kind === "equal") {
      const text = esc(part.items.join("\n"));
      rows.push(block(text, text, "same"));
      continue;
    }
    const left = part.kind === "del" ? part.items : [];
    const right =
      part.kind === "ins"
        ? part.items
        : blocks[i + 1]?.kind === "ins"
          ? blocks[++i].items
          : [];
    const paired = Math.min(left.length, right.length);
    del += left.length - paired;
    add += right.length - paired;
    edit += paired;
    let old = [],
      now = [];
    for (let n = 0; n < paired; n++) {
      let a = "",
        b = "";
      for (const { kind, items } of splitChanges(
        tokens(left[n]),
        tokens(right[n]),
        50000,
      )) {
        const v = esc(items.join(""));
        if (kind !== "ins") a += kind === "del" ? `<del>${v}</del>` : v;
        if (kind !== "del") b += kind === "ins" ? `<ins>${v}</ins>` : v;
      }
      old.push(a);
      now.push(b);
    }
    if (left.length > paired)
      old.push(`<del>${esc(left.slice(paired).join("\n"))}</del>`);
    if (right.length > paired)
      now.push(`<ins>${esc(right.slice(paired).join("\n"))}</ins>`);
    rows.push(block(old.join("\n"), now.join("\n"), "changed"));
  }
  const changed = add + del + edit;
  area.querySelector(".diffCount").textContent = changed
    ? L("Lines", "Linhas") +
      " · +" +
      add +
      " / −" +
      del +
      " / " +
      edit +
      L(" edited", " editadas")
    : L("Identical text", "Texto idêntico");
  area.querySelector(".splitRows").innerHTML = rows.join("");
}
function switchDiff() {
  const area = $("#original");
  area.hidden = !area.hidden;
  dialog
    .querySelector("[data-action=original]")
    .setAttribute("aria-expanded", String(!area.hidden));
  if (area.hidden) {
    $("#draft").scrollIntoView({
      block: "center",
      behavior: motionOK() ? "smooth" : "instant",
    });
  }
  if (!area.hidden) {
    compareDraft();
    alignChanges(area);
    area.querySelector("input").onchange = () => alignChanges(area);
  }
}
function alignChanges(area) {
  const toolbar = dialog.querySelector(".deskTools");
  const head = dialog.querySelector(".top");
  const toolsHeight =
    getComputedStyle(toolbar).position === "sticky" ? toolbar.offsetHeight : 0;
  const destination =
    dialog.scrollTop +
    area.getBoundingClientRect().top -
    head.getBoundingClientRect().bottom -
    toolsHeight -
    12;
  dialog.scrollTo({ top: Math.max(0, destination), behavior: "instant" });
}
let diffTimer;
document.addEventListener("input", (e) => {
  if (e.target.id === "draft" && $("#original") && !$("#original").hidden) {
    clearTimeout(diffTimer);
    diffTimer = setTimeout(compareDraft, 180);
  }
});
