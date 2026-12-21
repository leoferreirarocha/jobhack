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
    full: "name|full name|nome|nome completo|your name|candidate name|applicant name",
    first:
      "first name|given name|primeiro nome|nome proprio|candidate first name|your first name|firstname",
    last: "last name|family name|surname|candidate last name|sobrenome|lastname",
    email:
      "email|e mail|email address|endereco de e mail|contact email|seu email|your email",
    phone:
      "phone|phone number|mobile|mobile phone|mobile number|telefone|telefone celular|celular|whatsapp",
    city: "city|current city|cidade|cidade atual|cidade de residencia|localidade cidade|city of residence|location city|municipio",
    region:
      "state|region|province|estado|uf|estado de residencia|state province|state region",
    school:
      "school|school name|university|university name|institution|institution name|universidade|instituicao de ensino|faculdade|nome da instituicao|college university",
    field:
      "field of study|area of study|major|degree subject|area de estudo|curso|area de formacao|nome do curso",
    country: "country|pais|country of residence|pais de residencia",
    linkedin:
      "linkedin|linkedin url|linkedin profile|linkedin profile url|perfil linkedin|link do linkedin|urls linkedin|linkedin profile link|linkedin public profile url|perfil do linkedin",
    github:
      "github|github url|github profile|perfil github|urls github|github profile url|link github",
    portfolio:
      "portfolio|portfolio link|website|personal website|urls portfolio|link do portfolio|site portfolio|portfolio url|site pessoal",
    pitch:
      "cover letter|carta de apresentacao|professional summary|resumo profissional|fale sobre voce|tell us about yourself|bio",
  };
  const recurrent =
    /\b(?:experience|experiencia|years|anos|tools|ferramentas|notice period|aviso previo|availability|disponibilidade|portfolio|languages|idiomas|work authorization|autorizacao para trabalhar|why|por que|qual|como|have you|do you|are you|voce|relocation|mudanca|work model|modelo de trabalho)\b/;
  const sensitive =
    /\b(?:idade|age|salario|salarial|remuneracao|salary|wages?|compensation|pay|race|ethnicity|raca|ethnic|identidade|religiao|religion|birth|nascimento|health|medical|disability|disabilities|deficiencia|pcd|genero|gender|sexual|orientation|orientacao|veteran|veterano|passport|passaporte|cpf|rg|bank|banco|consent|consentimento|password|senha|token|access code|codigo|otp|ssn|tax|card|cartao)\b/;
  const inputs = [...document.querySelectorAll("input, textarea, select")];
  const matches = [];
  let count = 0;
  inputs.forEach((el, i) => {
    if (
      el.matches(":disabled,[readonly],[aria-disabled=true]") ||
      el.closest("[hidden],[inert],[aria-hidden=true]") ||
      el.value.trim() ||
      ![
        "text",
        "email",
        "tel",
        "url",
        "textarea",
        "select-one",
        "number",
      ].includes(el.type)
    )
      return;
    if (
      !el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }) ||
      el.getBoundingClientRect().width < 16 ||
      el.getBoundingClientRect().height < 10
    )
      return;
    const fullLabel = (
      el.labels?.[0]?.innerText ||
      el.getAttribute("aria-label") ||
      (el.getAttribute("aria-labelledby") || "")
        .split(/\s+/)
        .map((id) => document.getElementById(id)?.innerText || "")
        .join(" ")
        .trim() ||
      el.placeholder ||
      el.name ||
      el.id ||
      ""
    ).trim();
    if (fullLabel.length > 300) return;
    const label = fullLabel;
    const key = norm(
      label
        .replace(/([a-z])([A-Z])/g, "$1 $2")
        .replace(/^(?:candidate|applicant|application)[_.\[]/i, ""),
    )
      .replace(/\blinked in\b/g, "linkedin")
      .replace(/\bgit hub\b/g, "github")
      .replace(/ (required|obrigatorio|obrigatoria|optional|opcional)$/, "");
    let kind = Object.keys(aliases).find((k) =>
      aliases[k].split("|").includes(key),
    );
    if (
      sensitive.test(key) ||
      /pass(word)?|secret|token|pin|credit|card|cvv|tax|ssn|otp|senha|cpf|race|birth|salary|salario|disabled|gender|genero|ethnic/.test(
        norm([el.name, el.id, el.autocomplete].join(" "))
          .split(" ")
          .filter((s) => !["shipping", "spinning"].includes(s))
          .join(" "),
      )
    )
      return;
    if (el.form?.querySelector("input[type=password]")) return;
    if (
      !kind &&
      key.length >= 8 &&
      /[?]|\b(?:availability|disponibilidade|experience|experiencia|years|anos|languages|idiomas|notice period|aviso previo)\b/.test(
        label.toLowerCase(),
      ) &&
      recurrent.test(key) &&
      !sensitive.test(norm(el.id + " " + el.name))
    )
      kind = "question:" + key;
    if (!kind) return;
    const options =
      el.type === "select-one"
        ? [...el.options]
            .filter((o) => o.value && !o.disabled)
            .map((o) => o.text.trim())
            .slice(0, 100)
        : null;
    if (!picks) {
      matches.push({ i, label, kind, ...(options ? { options } : {}) });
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
    let fillValue = choice.value;
    if (options) {
      const opt = [...el.options].find(
        (o) => o.value && !o.disabled && o.text.trim() === choice.value,
      );
      if (!opt) return;
      fillValue = opt.value;
    }
    const prototype = options
      ? HTMLSelectElement.prototype
      : el.tagName === "TEXTAREA"
        ? HTMLTextAreaElement.prototype
        : HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(prototype, "value").set.call(el, fillValue);
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
    if (el.value === fillValue) count++;
  });
  return { url: location.href, matches, count };
}
