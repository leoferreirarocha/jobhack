// This function runs only in the top frame, on an explicit extension action.
function applicationFields(expected = null, picks = null) {
  if (
    location.protocol !== "https:" &&
    !["127.0.0.1", "localhost"].includes(location.hostname)
  )
    return { error: "url" };
  if (expected && location.href !== expected) return { error: "changed" };
  const norm = (value) =>
    value
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .replace(/[^a-z0-9 ]/g, " ")
      .replace(/\s+/g, " ")
      .trim();
  const aliases = {
    full: "name|full name|legal name|nome|nome completo|your name|candidate name|applicant name",
    first: "first name|given name|primeiro nome|your first name|firstname",
    last: "last name|family name|surname|sobrenome|lastname",
    email:
      "email|e mail|email address|endereco de e mail|contact email|seu email|your email",
    phone:
      "phone|phone number|mobile|mobile phone|mobile number|telefone|telefone celular|celular|whatsapp",
    city: "city|current city|cidade|cidade atual|cidade de residencia",
    country: "country|pais|country of residence|pais de residencia",
    linkedin:
      "linkedin|linkedin url|linkedin profile|linkedin profile url|perfil linkedin|link do linkedin",
    github: "github|github url|github profile|perfil github",
    portfolio:
      "portfolio|portfolio link|website|personal website|portfolio url|site pessoal",
    pitch:
      "cover letter|carta de apresentacao|professional summary|resumo profissional|fale sobre voce|tell us about yourself|bio",
  };
  const inputs = [...document.querySelectorAll("input, textarea")];
  const matches = [];
  let count = 0;
  inputs.forEach((el, i) => {
    if (
      el.matches(":disabled,[readonly],[aria-disabled=true]") ||
      el.closest("[hidden],[inert],[aria-hidden=true]") ||
      el.value.trim() ||
      !["text", "email", "tel", "url", "textarea"].includes(el.type)
    )
      return;
    if (
      !el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }) ||
      el.getBoundingClientRect().width < 16 ||
      el.getBoundingClientRect().height < 10
    )
      return;
    const label = (
      el.labels?.[0]?.innerText ||
      el.getAttribute("aria-label") ||
      el.placeholder ||
      el.name ||
      el.id ||
      ""
    )
      .trim()
      .slice(0, 110);
    const key = norm(label).replace(
      / (required|obrigatorio|obrigatoria|optional|opcional)$/,
      "",
    );
    const kind = Object.keys(aliases).find((k) =>
      aliases[k].split("|").includes(key),
    );
    if (
      !kind ||
      /pass(word)?|secret|token|pin|credit|card|cvv|tax|ssn|otp|senha|cpf|race|birth|salary|salario|disabled|gender|genero|ethnic/.test(
        norm([el.name, el.id, el.autocomplete].join(" "))
          .split(" ")
          .filter((s) => !["shipping", "spinning"].includes(s))
          .join(" "),
      )
    )
      return;
    if (el.form?.querySelector("input[type=password]")) return;
    if (!picks) {
      matches.push({ i, label, kind });
      return;
    }
    const choice = picks.find(
      (x) => x.i === i && x.kind === kind && x.label === label,
    );
    if (
      !choice ||
      !choice.value ||
      el.value ||
      (el.maxLength >= 0 && choice.value.length > el.maxLength)
    )
      return;
    const prototype =
      el.tagName === "TEXTAREA"
        ? HTMLTextAreaElement.prototype
        : HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(prototype, "value").set.call(
      el,
      choice.value,
    );
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
    if (el.value === choice.value) count++;
  });
  return { url: location.href, matches, count };
}
