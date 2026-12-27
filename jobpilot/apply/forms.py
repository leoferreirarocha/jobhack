"""Read and fill web forms by their accessible structure, checking every value."""

import re
import time

from ..matching import fold
from . import options

# Text returned by this script is untrusted page content. It is only compared with
# vocabularies and shown to the candidate, never executed or used as a rule.
SCAN = r"""
(scope) => {
  const clean = s => (s || "").replace(/\s+/g, " ").trim();
  const shown = el => {
    if (!el || !el.getClientRects().length) return false;
    const st = getComputedStyle(el);
    return st.visibility !== "hidden" && st.display !== "none";
  };
  window.__jh = window.__jh || 0;
  const mark = el => {
    if (!el.dataset.jh) el.dataset.jh = String(++window.__jh);
    return el.dataset.jh;
  };
  const root = (scope && document.querySelector(scope)) || document;
  const plain = el => {
    if (!el) return "";
    const copy = el.cloneNode(true);
    if (shown(el)) {
      // Messages and lists that are not on the screen are not part of the name.
      const real = el.querySelectorAll("*"), twin = copy.querySelectorAll("*");
      for (let i = real.length - 1; i >= 0; i--) if (getComputedStyle(real[i]).display === "none") twin[i].remove();
    }
    copy.querySelectorAll("input,select,textarea,script,style,option,[role=listbox],[role=alert],svg").forEach(x => x.remove());
    return clean(copy.textContent);
  };
  const refs = ids => clean((ids || "").split(/\s+/).map(i => plain(document.getElementById(i))).join(" "));
  const before = (el, stop) => {
    // Nearest label-like text that precedes the control inside its own block.
    let node = el;
    for (let depth = 0; node && node !== stop && depth < 6; depth++) {
      let prev = node.previousElementSibling;
      while (prev) {
        if (!prev.querySelector("input:not([type=hidden]),select,textarea") && !prev.matches("input,select,textarea,button,script,style")) {
          const text = plain(prev);
          if (text && text.length < 1500) return text;
        } else break;
        prev = prev.previousElementSibling;
      }
      node = node.parentElement;
      if (node && node.matches("form,body")) break;
    }
    return "";
  };
  const own = el => {
    const byFor = el.labels ? [...el.labels].map(plain).filter(Boolean).join(" ") : "";
    return byFor || refs(el.getAttribute("aria-labelledby")) || clean(el.getAttribute("aria-label")) || "";
  };
  const label = el => {
    const direct = own(el);
    if (direct) return direct;
    const block = el.closest("[data-qa],[data-ui],.field,.form-group,.application-question,li,fieldset,div");
    const inside = block && [...block.querySelectorAll("label,legend,[class*=label],[class*=Label]")].find(x => !x.contains(el) && plain(x));
    if (inside && block.querySelectorAll("input:not([type=hidden]),select,textarea").length === 1) return plain(inside);
    return before(el) || "";
  };
  const group = els => {
    const box = els[0].closest("fieldset,[role=radiogroup],[role=group]");
    if (box && els.every(e => box.contains(e))) {
      const legend = box.querySelector("legend");
      const text = plain(legend) || refs(box.getAttribute("aria-labelledby")) || clean(box.getAttribute("aria-label"));
      if (text) return {text, box};
    }
    let node = els[0].parentElement;
    while (node && !els.every(e => node.contains(e))) node = node.parentElement;
    if (!node) return {text: "", box: null};
    // Text of the shared block before the first option.
    let text = "";
    for (const child of node.children) {
      if (els.some(e => child.contains(e))) break;
      if (!child.querySelector("input,select,textarea")) text = clean(text + " " + plain(child));
    }
    return {text: text || before(node), box: node};
  };
  const described = el => refs(el.getAttribute("aria-describedby")).slice(0, 400);
  const needs = (els, text) => els.some(e => e.required || e.getAttribute("aria-required") === "true")
    || /[*✱]|\((?:required|obrigat[oó]ri[oa])\)/i.test(text)
    || els.some(e => { const b = e.closest("fieldset,[role=radiogroup],[role=group]"); return b && (b.getAttribute("aria-required") === "true" || /[*✱]/.test(plain(b.querySelector("legend")))); });
  const trap = el => /honeypot|hp_|leave.?(?:this.?)?(?:blank|empty)|do.?not.?fill/i.test((el.name || "") + " " + (el.id || "") + " " + own(el));
  const fields = [], taken = new Set(), nodes = new Map();
  let password = false, code = false;
  // A box to sign in is not part of the application, even on the same page.
  const boxes = [...document.querySelectorAll("input[type=password]")].filter(shown).map(p => {
    let box = p.form;
    if (!box) for (box = p.parentElement; box && box !== document.body && !box.querySelector("button,input[type=submit],[role=button]"); box = box.parentElement);
    if (!box) return null;
    const rest = [...box.querySelectorAll("input,select,textarea")].filter(x => shown(x) && !["hidden", "password", "submit", "button", "checkbox"].includes(x.type));
    return box.querySelector("input[type=file]") || rest.length > 3 ? null : box;
  }).filter(Boolean);
  const outside = el => !boxes.some(b => b.contains(el));
  const wrong = el => {
    if (el.getAttribute("aria-invalid") === "true") return true;
    const block = el.closest("[data-qa],[data-ui],.field,.form-group,.application-question,li,fieldset") || el.parentElement;
    const said = block && [...block.querySelectorAll("[role=alert],.error,.error-message,[class*=errorMessage],[class*=error-message],[class*=fieldError],[class*=helper-text--error]")].find(x => shown(x) && clean(x.innerText));
    return !!said && block.querySelectorAll("input:not([type=hidden]):not([type=radio]):not([type=checkbox]),select,textarea").length < 2;
  };
  const all = [...root.querySelectorAll("input,textarea,select,[role=combobox],[role=radiogroup],[contenteditable=true],button[aria-haspopup=listbox]")];
  const add = (el, data) => nodes.set(fields[fields.push(Object.assign({ref: mark(el), name: el.name || el.getAttribute("data-name") || "", id: el.id || "", autocomplete: el.autocomplete || "", placeholder: el.placeholder || "", description: described(el), wrong: wrong(el)}, data)) - 1], el);
  for (const el of all) {
    if (taken.has(el)) continue;
    const type = (el.type || "").toLowerCase(), tag = el.tagName;
    if (!outside(el)) { password = true; continue; }
    if (type === "password") {
      if (shown(el)) add(el, {type: "password", label: label(el), required: true, value: ""});
      continue;
    }
    if (el.autocomplete === "one-time-code" && shown(el)) { code = true; continue; }
    if (["hidden", "submit", "button", "reset", "image", "search"].includes(type) && tag === "INPUT") continue;
    if (el.disabled || el.closest("[inert],[aria-hidden=true]") && type !== "file") continue;
    if (trap(el)) continue;
    if (type === "file") {
      // "Attach" is the name of the button. What to attach is the title of its block.
      const block = el.closest("[role=group],fieldset"), title = refs(block?.getAttribute("aria-labelledby")) || plain(block?.querySelector("legend")) || clean(block?.getAttribute("aria-label"));
      let text = label(el);
      if (!text || /^(attach|upload|browse|choose|select|add|drop|drag|anexar|enviar|escolher|selecionar|adicionar|procurar|arraste)(\s+(a|the|your|files?|here|or|and|to|drop|browse|it|um|o|os|seus?|arquivos?|aqui|ou|e))*\W*$/i.test(text))
        text = title || before(el.closest("label") || el) || text || clean(el.closest("div,section,fieldset")?.innerText).slice(0, 200);
      add(el, {type: "file", label: text, required: needs([el], text) || block?.getAttribute("aria-required") === "true", accept: el.accept || "", multiple: el.multiple, value: [...el.files].map(f => f.name).join("|")});
      continue;
    }
    if (type === "radio" || type === "checkbox") {
      const form = el.form || root;
      let set = el.name ? [...form.querySelectorAll(`input[type=${type}]`)].filter(x => x.name === el.name && !x.disabled) : [el];
      if (type === "checkbox" && set.length === 1) {
        const box = el.closest("fieldset,[role=group]");
        const mates = box ? [...box.querySelectorAll("input[type=checkbox]")] : [];
        if (mates.length > 1 && (box.querySelector("legend") || box.getAttribute("aria-labelledby") || box.getAttribute("aria-label"))) set = mates;
      }
      if (type === "radio" && !el.name) { const box = el.closest("fieldset,[role=radiogroup]"); if (box) set = [...box.querySelectorAll("input[type=radio]")]; }
      set.forEach(x => taken.add(x));
      const visible = x => shown(x) || [...(x.labels || [])].some(shown) || shown(x.parentElement);
      if (!set.some(visible)) continue;
      const text = x => own(x) || clean(x.nextElementSibling?.textContent) || clean(x.nextSibling?.textContent) || x.value;
      if (set.length === 1 && type === "checkbox") {
        // "De acordo" says nothing without the sentence it agrees with.
        const box = el.closest("fieldset,[role=group]"), title = box && box.querySelectorAll("input:not([type=hidden]),select,textarea").length === 1 ? plain(box.querySelector("legend")) || refs(box.getAttribute("aria-labelledby")) : "";
        const said = text(el), whole = title && said.split(" ").length < 4 && !title.includes(said) ? title + " " + said : said;
        add(el, {type: "checkbox", label: whole, required: needs([el], whole) || /[*✱]\s*$/.test(title), value: el.checked});
        continue;
      }
      const g = group(set);
      add(el, {type: type === "radio" ? "radio" : "checkboxes", label: g.text, required: needs(set, g.text), options: set.map(text), refs: set.map(mark), value: set.filter(x => x.checked).map(text)});
      continue;
    }
    if (el.getAttribute("role") === "radiogroup") {
      const items = [...el.querySelectorAll("[role=radio]")].filter(x => x.tagName !== "INPUT");
      if (!items.length || !shown(el)) continue;
      const text = refs(el.getAttribute("aria-labelledby")) || clean(el.getAttribute("aria-label")) || before(el);
      add(el, {type: "radio", label: text, required: needs([el], text), options: items.map(x => clean(x.getAttribute("aria-label") || x.textContent)), refs: items.map(mark), value: items.filter(x => x.getAttribute("aria-checked") === "true").map(x => clean(x.textContent)), custom: true});
      continue;
    }
    if (!shown(el)) continue;
    const text = label(el), max = el.maxLength > 0 ? el.maxLength : 0;
    if (tag === "SELECT") {
      const rows = [...el.options].filter(o => !o.disabled || o.selected);
      add(el, {type: el.multiple ? "multiselect" : "select", label: text, required: needs([el], text), options: rows.map(o => clean(o.textContent)), values: rows.map(o => o.value), value: el.value && el.selectedIndex >= 0 ? clean(el.options[el.selectedIndex].textContent) : ""});
      continue;
    }
    const pop = el.getAttribute("role") === "combobox" || el.getAttribute("aria-haspopup") === "listbox" || el.getAttribute("aria-autocomplete") === "list";
    // A place that only counts when it is chosen from the list drawn below the field.
    const near = !pop && tag === "INPUT" && /^(text|search|)$/.test(type || "") && !!el.parentElement?.querySelector(":scope > :is([class*=dropdown],[class*=autocomplete],[class*=suggest],[class*=typeahead])");
    if (near) {
      add(el, {type: "combobox", label: text, required: needs([el], text), options: [], value: el.value, input: true, free: true});
      continue;
    }
    if (pop) {
      // The field itself is often called "select__input", so the search starts above it.
      const box = el.parentElement?.closest("[class*=control]") || el.parentElement?.closest("[class*=select],[class*=Select]") || el.parentElement;
      const chosen = tag === "INPUT" ? (el.value || clean(box?.querySelector("[class*=singleValue],[class*=single-value],[class*=selected]")?.textContent)) : clean(el.textContent);
      add(el, {type: "combobox", label: text, required: needs([el], text), options: [], value: /^(select|choose|selecione|escolha)/i.test(chosen) ? "" : chosen, input: tag === "INPUT"});
      continue;
    }
    if (el.isContentEditable && tag !== "INPUT" && tag !== "TEXTAREA") {
      add(el, {type: "textarea", label: text, required: needs([el], text), value: clean(el.textContent), editable: true, limits: {}});
      continue;
    }
    if (el.readOnly) continue;
    const hint = (el.placeholder || "").toLowerCase().replace(/\s/g, "");
    const dated = /^(?:dd|mm|yyyy|aaaa)[\/.\-](?:dd|mm)/.test(hint);
    const numeric = type === "number" || (["numeric", "decimal"].includes(el.inputMode) && type !== "tel" && !dated);
    add(el, {
      type: tag === "TEXTAREA" ? "textarea" : type === "month" ? "month" : dated ? "date" : numeric ? "number" : ["email", "tel", "url", "date"].includes(type) ? type : "text",
      format: type === "date" ? "iso" : dated ? hint : "", label: text, required: needs([el], text), value: el.value,
      limits: {max, low: el.min || "", high: el.max || "", pattern: type !== "tel" ? (el.pattern || "") : ""},
    });
  }
  // Pairs of plain buttons used as Yes / No.
  for (const box of root.querySelectorAll("div,fieldset")) {
    const items = [...box.children].filter(x => x.matches("button,[role=button]"));
    if (items.length !== 2 || !shown(box)) continue;
    const names = items.map(x => clean(x.textContent));
    if (!/^(yes|sim)$/i.test(names[0]) || !/^(no|n[aã]o)$/i.test(names[1])) continue;
    const text = before(box);
    nodes.set(fields[fields.length] = {ref: mark(box), wrong: wrong(box), name: "", id: "", label: text, type: "buttons", options: names, refs: items.map(mark), required: /[*✱]/.test(text) || !!box.closest("[class*=required]"), value: items.filter(x => x.getAttribute("aria-pressed") === "true" || /(?:^|[\s_-])(?:active|selected)/i.test(x.className)).map(x => clean(x.textContent)), description: ""}, box);
  }
  // Order of the page: a question may continue the one before it.
  fields.sort((a, b) => nodes.get(a).compareDocumentPosition(nodes.get(b)) & 4 ? -1 : 1);
  const buttons = [...document.querySelectorAll("button,input[type=submit],a,[role=button]")]
    .filter(x => shown(x) && !x.disabled && x.getAttribute("aria-disabled") !== "true")
    .map(x => ({ref: mark(x), text: clean(x.value && x.tagName === "INPUT" ? x.value : x.innerText || x.getAttribute("aria-label")).slice(0, 80), submit: x.type === "submit" && !!x.form, link: x.tagName === "A" ? x.href : "", inside: !!x.closest("form"), login: !outside(x)}))
    .filter(x => x.text);
  const errors = [...root.querySelectorAll("[role=alert],[aria-invalid=true],.error,.error-message,[class*=errorMessage],[class*=error-message],[class*=fieldError]")]
    .filter(shown).map(x => x.matches("input,select,textarea") ? label(x) : clean(x.innerText)).filter(Boolean).slice(0, 12).map(s => s.slice(0, 200));
  return {fields, buttons, errors, password, code};
}
"""

NEXT = re.compile(r"^(?:next(?: step)?|continue|save (?:and|&) continue|proxim[oa](?: etapa| passo)?|continuar|avancar|salvar e (?:continuar|avancar)|seguinte|prosseguir|review|revisar)\b")
SUBMIT = re.compile(r"^(?:submit(?: (?:my |your )?(?:application|form))?|send(?: (?:my )?application)?|apply(?: now)?|finish(?: application)?|complete application|enviar(?: (?:minha |a )?(?:candidatura|inscricao|curriculo|formulario))?|finalizar(?: (?:minha )?(?:candidatura|inscricao))?|concluir(?: (?:candidatura|inscricao))?|candidatar(?:.se)?|confirmar candidatura|quero me candidatar)$")
ENTRY = re.compile(r"^(?:apply(?: (?:now|here|online|for (?:this|the) (?:job|position|role)|to (?:this )?(?:job|position)))?|start (?:my |your )?application|i'?m interested|candidat(?:ar|e)(?:.se)?(?: (?:agora|a vaga|para (?:a|esta) vaga|para vaga))?|quero (?:me candidatar|participar|essa vaga)|inscrev(?:a.se|er.se)|iniciar candidatura|continuar candidatura|aplicar|(?:apply|candidat(?:ar|e)(?:.se)?|aplicar) (?:with|using|com|usando) (?:my |your |meu |seu )?(?:e.?mail|resume|cv|curriculo))$")
# Ways in without an account. They win over any "Sign in".
GUEST = re.compile(r"^(?:apply manually|fill (?:it )?(?:in |out )?manually|manual application|(?:apply|continue|proceed) (?:as (?:a )?guest|without (?:an? |creating an? )?(?:account|registration|signing in|sign.?in|login|linkedin))|guest|skip(?: (?:this(?: step)?|sign.?in|log.?in|for now))?|no,? thanks|not now|candidat(?:ar|e)(?:.se)? (?:manualmente|sem (?:conta|cadastro|login|linkedin))|preencher manualmente|(?:continuar|prosseguir|seguir) (?:como convidad\w+|sem (?:conta|cadastro|login|linkedin|entrar))|pular(?: (?:esta )?(?:etapa|login))?|agora nao)$")
NEVER = re.compile(r"linkedin|indeed|google|facebook|seek|xing|withdraw|desistir|cancel|save (?:job|for later)|salvar vaga|share|compartilh|autofill|import|dropbox|upload|anexar|attach|alert")


class FieldError(Exception):
    def __init__(self, reason, label="", rows=()):
        super().__init__(reason)
        self.reason, self.label = reason, label
        self.rows = tuple(rows)  # What the menu offered instead.


def scan(frame, scope=""):
    return frame.evaluate(SCAN, scope)


def frames(page):
    """The page and same-purpose frames that may hold the form (embedded boards)."""
    out = [page.main_frame]
    for frame in page.frames[1:]:
        if re.search(r"recaptcha|hcaptcha|turnstile|challenges\.cloudflare|analytics|doubleclick|youtube|intercom|facebook|linkedin\.com|accounts\.google|appleid\.apple|indeed\.com", frame.url):
            continue
        out.append(frame)
    return out[:8]


def read(page, scope=""):
    """Frame with the most application fields, and what it contains."""
    best, asked = None, False
    for frame in frames(page):
        try:
            data = scan(frame, scope)
        except Exception:
            continue
        asked = asked or data["password"]
        size = len([f for f in data["fields"] if f["label"] or f["name"]])
        if best is None or size > best[0]:
            best = (size, frame, data)
    if best is None:
        return page.main_frame, dict(fields=[], buttons=[], errors=[], password=False, code=False)
    best[2]["password"] = asked
    return best[1], best[2]


def button(data, rule, *, inside=False):
    rows = [b for b in data["buttons"] if rule.search(fold(b["text"]).strip(" .!»>→")) and (rule is GUEST or not b.get("login") and not NEVER.search(fold(b["text"])))]
    if inside:
        rows = [b for b in rows if b["inside"]] or rows
    # A real submit control wins over a link with the same wording.
    rows.sort(key=lambda b: (not b["submit"], bool(b["link"])))
    return rows[0] if rows else None


def at(frame, ref):
    return frame.locator(f'[data-jh="{ref}"]').first


def expand(frame, field, limit=60):
    """Options of a custom menu. An empty list means they depend on what is typed."""
    target = at(frame, field["ref"])
    try:
        target.click(timeout=3000)
        rows = visible_options(frame, target, 700)
        target.press("Escape")
    except Exception:
        return []
    return rows[:limit] if len(rows) <= limit else []


OPTIONS = r"""
(el) => {
  const clean = x => (x.innerText || x.textContent || "").replace(/\s+/g, " ").trim();
  const id = el.getAttribute("aria-controls") || el.getAttribute("aria-owns");
  const box = id && document.getElementById(id);
  const rows = [...(box || document).querySelectorAll("[role=option]")].filter(x => x.getClientRects().length && x.getAttribute("aria-disabled") !== "true");
  if (!rows.length && !id) {
    const near = [...(el.parentElement?.children || [])].find(x => x !== el && x.matches("[class*=dropdown],[class*=autocomplete],[class*=suggest],[class*=typeahead]") && x.getClientRects().length);
    if (near) rows.push(...[...near.querySelectorAll("li,div,button,a")].filter(x => !x.children.length && x.getClientRects().length && clean(x)));
  }
  return rows.map(x => {
    if (!x.dataset.jh) { window.__jh = (window.__jh || 0) + 1; x.dataset.jh = String(window.__jh); }
    return [x.dataset.jh, (x.innerText || x.textContent).replace(/\s+/g, " ").trim()];
  });
}
"""


def rows_of(target):
    return [r for r in target.evaluate(OPTIONS) if r[1] and not re.match(r"(?:no options|no results|no locations?|no matches|nenhum|loading|carregando|searching)", fold(r[1]))]


def visible_options(frame, target, wait):
    end = time.monotonic() + wait / 1000
    while True:
        rows = rows_of(target)
        if rows or time.monotonic() > end:
            return [r[1] for r in rows]
        frame.page.wait_for_timeout(80)


def same(wanted, got):
    """Masks may add punctuation, never change the content."""
    if wanted.strip() == (got or "").strip():
        return True
    a, b = re.sub(r"\W", "", fold(wanted)), re.sub(r"\W", "", fold(got or ""))
    if a and a == b:
        return True
    digits = re.sub(r"\D", "", wanted), re.sub(r"\D", "", got or "")
    # A phone field may show the country code in a separate control.
    return len(digits[1]) >= 8 and digits[0].endswith(digits[1]) and not re.search("[a-z]", fold(wanted))


def written_date(value, form):
    year, month, day = value.split("-")
    if form in ("", "iso"):
        return value
    out = form
    for token, part in (("yyyy", year), ("aaaa", year), ("dd", day), ("mm", month)):
        out = out.replace(token, part)
    return out


def fill(frame, field, answer):
    """Enter one answer and read it back after blur and re-rendering."""
    kind = field["type"]
    page = frame.page
    target = at(frame, field["ref"])
    label = field["label"]
    if kind in ("radio", "checkboxes", "buttons"):
        chosen = set(answer.indexes)
        if kind != "checkboxes" and len(chosen) != 1:
            raise FieldError("no-option", label)
        for i, ref in enumerate(field["refs"]):
            item = at(frame, ref)
            if kind == "checkboxes":
                if item.is_checked() != (i in chosen):
                    press(item)
            elif i in chosen:
                press(item)
        page.wait_for_timeout(40)
        for i, ref in enumerate(field["refs"]):
            if (i in chosen or kind == "checkboxes") and state_of(at(frame, ref)) != (i in chosen):
                raise FieldError("not-kept", label)
        return
    if kind == "password":
        target.fill(str(answer.value), timeout=4000)
        return
    if kind == "checkbox":
        if target.is_checked() != bool(answer.value):
            press(target)
        if target.is_checked() != bool(answer.value):
            raise FieldError("not-kept", label)
        return
    if kind in ("select", "multiselect"):
        values = [field["values"][i] for i in answer.indexes]
        target.select_option(value=values if kind == "multiselect" else values[0], timeout=4000)
        target.dispatch_event("blur")
        page.wait_for_timeout(40)
        now = target.evaluate("el=>[...el.selectedOptions].map(o=>o.value)")
        if sorted(now) != sorted(values):
            raise FieldError("not-kept", label)
        return
    if kind == "combobox":
        return choose(frame, field, answer)
    text = str(answer.value)
    if kind == "date":
        text = written_date(text, field.get("format", ""))
    elif kind == "month":
        text = text[:7]
    if field.get("editable"):
        target.fill(text)
        target.blur()
        if not same(text, target.inner_text()):
            raise FieldError("not-kept", label)
        return
    target.fill(text, timeout=4000)
    target.blur()
    page.wait_for_timeout(40)
    if not same(text, target.input_value()):
        # Some masks ignore a pasted value: type it like a person would.
        target.fill("")
        target.press_sequentially(text, delay=8)
        target.blur()
        page.wait_for_timeout(60)
        if not same(text, target.input_value()):
            raise FieldError("not-kept", label)


def state_of(item):
    return item.evaluate(
        """el => el.matches("input") ? el.checked
        : el.getAttribute("aria-checked") === "true" || el.getAttribute("aria-pressed") === "true"
        || /(?:^|[\\s_-])(?:active|selected|checked)/i.test(el.className)"""
    )


def press(item):
    """Click the control, or its label when the design hides the native input."""
    try:
        item.click(timeout=1200)
    except Exception:
        ident = item.get_attribute("id")
        if ident and item.page.locator(f'label[for="{ident}"]').count():
            item.page.locator(f'label[for="{ident}"]').first.click(timeout=2500)
        else:
            item.evaluate("el => (el.closest('label') || el).click()")


def choose(frame, field, answer):
    """Custom menu or autocomplete: open, search, click the equivalent option, verify."""
    target = at(frame, field["ref"])
    wanted = [str(v) for v in answer.value] if isinstance(answer.value, list) else [str(answer.value)]
    if len(wanted) > 1 and not target.evaluate(MANY):
        wanted = wanted[:1]
    answer.text = "; ".join(pick(frame, field, target, each) for each in wanted)


MANY = """el => { const box = el.parentElement?.closest("[class*=control],[class*=select],[class*=Select]");
  return el.getAttribute("aria-multiselectable") === "true" || !!box && /multi/i.test(box.outerHTML.replace(/ value="[^"]*"/g, "")); }"""
# What the menu shows as chosen. It is next to the field, not inside it.
SHOWN = """el => { const up = el.parentElement;
  const box = up?.closest("[class*=control]") || up?.closest("[class*=select],[class*=Select],[class*=field]") || up;
  return (el.value || "") + " " + (box ? box.innerText : "") + " " + el.innerText; }"""


VALUE = """el => { const box = el.parentElement?.closest("[class*=control]");
  return (box?.querySelector("[class*=singleValue],[class*=single-value]")?.innerText || "").trim(); }"""


def pick(frame, field, target, wanted):
    page = frame.page
    target.click(timeout=4000)
    rows = visible_options(frame, target, 500)
    index = options.pick_text(wanted, rows) if rows else None
    if index is None and field.get("input"):
        target.fill("")
        target.press_sequentially(re.split(r"[,(]", wanted)[0][:60], delay=15)
        before = rows
        for _ in range(40):
            rows = [r[1] for r in rows_of(target)]
            index = nearest(wanted, rows)
            if index is not None and rows != before:
                break
            page.wait_for_timeout(120)
    if index is None and field.get("free") and not rows:
        # The list did not answer. What was typed may be enough: the page says if it is not.
        target.press("Tab")
        if same(re.split(r"[,(]", wanted)[0][:60], target.input_value()):
            return target.input_value()
    if index is None:
        target.press("Escape")
        raise FieldError("no-option", field["label"], rows)
    chosen = rows[index]
    if not take(frame, target, chosen):
        raise FieldError("no-option", field["label"])
    page.wait_for_timeout(80)
    shown = ""
    for _ in range(10):
        shown = fold(target.evaluate(SHOWN))
        if fold(chosen)[:40] in shown:
            return chosen
        # Some menus show a short form of the option: "+55" for "Brazil +55".
        short = fold(target.evaluate(VALUE)).strip()
        if len(short) > 1 and short in fold(chosen):
            return chosen
        page.wait_for_timeout(80)
    raise FieldError("not-kept", field["label"])


def take(frame, target, chosen):
    """Click the option once the list is still: a search that is slower than the typing
    draws the same rows again and drops the ones that were just read."""
    last = None
    for _ in range(25):
        found = rows_of(target)
        ref = next((r[0] for r in found if r[1] == chosen), None)
        if ref is not None and found == last:
            try:
                at(frame, ref).click(timeout=900)
                return True
            except Exception:
                found = None  # Drawn again meanwhile.
        last = found
        frame.page.wait_for_timeout(170)
    return False


def nearest(wanted, rows):
    """Autocomplete rows such as "São Paulo, São Paulo, Brasil" for "São Paulo"."""
    index = options.pick_text(wanted, rows)
    if index is not None:
        return index
    words = lambda text: set(re.findall(r"\w{2,}", fold(text)))
    head, whole = words(wanted.split(",")[0]), words(wanted)
    if whole & {"brazil", "brasil"}:
        whole |= {"brazil", "brasil", "bra", "br"}
    # The city itself has to match. State and country only break ties.
    scored = [(len(whole & words(r)), -len(r), i) for i, r in enumerate(rows) if head and head <= words(r.split(",")[0])]
    return max(scored)[2] if scored else None


def upload(frame, field, document, *, wait=15000):
    """Attach one file and wait until the page acknowledges its name or size."""
    page, target = frame.page, at(frame, field["ref"])
    target.set_input_files(
        dict(name=document["name"], mimeType="application/pdf" if document["name"].lower().endswith(".pdf") else "image/png" if document["name"].lower().endswith(".png") else "image/jpeg", buffer=document["pdf"])
    )
    stem = re.sub(r"\s+", " ", document["name"].rsplit(".", 1)[0])
    end = time.monotonic() + wait / 1000
    while time.monotonic() < end:
        busy = frame.evaluate("()=>[...document.querySelectorAll('[role=progressbar],[class*=uploading],[class*=spinner]')].some(x=>x.getClientRects().length)")
        held = False
        try:
            held = target.evaluate("(el,n)=>[...el.files].some(f=>f.name===n[0]&&f.size===n[1])", [document["name"], document["size"]], timeout=500)
        except Exception:
            pass  # Some portals replace the input after uploading.
        text = frame.evaluate("()=>document.body.innerText")
        named = stem[:24].lower() in re.sub(r"\s+", " ", text).lower()
        refused = re.search(r"(?:file (?:is )?too large|exceeds the (?:maximum|limit)|invalid file|unsupported file|arquivo (?:muito grande|invalido)|formato nao (?:suportado|permitido)|upload failed|falha (?:no|ao) (?:upload|envi))", fold(text))
        if refused:
            raise FieldError("upload-refused", field["label"])
        # Some pages keep an animation that has nothing to do with the file.
        settled = named and held and time.monotonic() > end - wait / 2000
        if settled or not busy and (named or held):
            return "page" if named else "field"
        page.wait_for_timeout(150)
    raise FieldError("upload-unconfirmed", field["label"])


def signature(data):
    return "|".join(sorted((f["name"] or f["label"])[:60] + ":" + f["type"] for f in data["fields"]))


def invalid(frame):
    """Fields the browser itself would refuse on submit."""
    return frame.evaluate(
        """() => [...document.querySelectorAll("input,select,textarea")]
        .filter(x => !x.disabled && x.type !== "hidden" && x.willValidate && !x.checkValidity() && !x.closest("[aria-hidden=true]"))
        .slice(0, 10).map(x => ((x.labels && x.labels[0] && x.labels[0].innerText) || x.name || x.id || "").trim().slice(0, 120))"""
    )
