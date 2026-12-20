// Serialized by executeScript. Keep all helpers inside this function.
// Read only the top document after a click, without following any links.
function readJobPage() {
  if (location.protocol !== "https:" || window !== top) return null;
  const list = (x) => (x == null ? [] : Array.isArray(x) ? x : [x]);
  const clean = (v) =>
    typeof v === "string" ? v.replace(/\s+/g, " ").trim() : "";
  const flat = (v) =>
    list(v)
      .map((x) => clean(x?.name || x?.value || x))
      .filter(Boolean)
      .join(", ");
  const idKeys = [
    "currentJobId",
    "jobId",
    "jobid",
    "jk",
    "gh_jid",
    "vacancyId",
    "id",
    "vjk",
    "job",
    "requisitionId",
  ];
  const original = new URL(location.href);
  const url = new URL(location.origin + location.pathname);
  for (const key of idKeys) {
    const v = original.searchParams.get(key);
    if (v && /^[a-z0-9_-]{1,90}$/i.test(v)) url.searchParams.set(key, v);
  }
  const lines = (s) => s.split(/\r?\n/).map(clean).filter(Boolean).join("\n");
  const plain = (value) => {
    if (typeof value !== "string") return "";
    // Decode character references using an inert textarea, with markup stripped first.
    const node = document.createElement("textarea");
    node.innerHTML = value
      .slice(0, 250000)
      .replace(/<(script|style)\b[^>]*>[\s\S]*?<\/\1>/gi, " ")
      .replace(/<\/?(?:br|h[1-6]|p|li|div|section|tr|ul|ol)\b[^>]*>/gi, "\n")
      .replace(/<[^>]*>/g, " ")
      .replace(/</g, "&lt;");
    return lines(node.value);
  };
  const postings = [];
  function visit(item, depth = 0) {
    if (!item || typeof item !== "object" || depth > 8 || postings.length > 12)
      return;
    if (Array.isArray(item)) {
      item.slice(0, 120).forEach((x) => visit(x, depth + 1));
      return;
    }
    if (list(item["@type"]).some((t) => /(^|[/#])JobPosting$/i.test(t)))
      postings.push(item);
    for (const name of ["@graph", "mainEntity", "itemListElement", "item"])
      visit(item[name], depth + 1);
  }
  for (const tag of [
    ...document.querySelectorAll('script[type="application/ld+json" i]'),
  ].slice(0, 30)) {
    if (tag.textContent.length > 1500000) continue;
    try {
      visit(JSON.parse(tag.textContent));
    } catch {}
  }
  const scoped =
    document.querySelector(
      ".jobs-search__job-details--container,.jobs-details,.job-view-layout,#jobsearch-ViewjobPaneWrapper,[data-job-detail]",
    ) || document;
  const pick = (selectors) => {
    for (const sel of selectors.split(",")) {
      for (const el of scoped.querySelectorAll(sel)) {
        if (
          el.getClientRects().length &&
          !el.closest(
            "[hidden],[aria-hidden=true],nav,aside,form,[contenteditable=true]",
          )
        )
          return el;
      }
    }
  };
  const read = (sel) => clean(pick(sel)?.innerText);
  const heading = read(
    ".job-details-jobs-unified-top-card__job-title,.top-card-layout__title,[data-testid=job-title],.posting-headline h2,.jobsearch-JobInfoHeader-title,[itemprop=title],main h1,h1",
  );
  const jobs = [
    ...new Map(
      postings.map((j) => [
        JSON.stringify([
          j.title,
          j.hiringOrganization,
          j.identifier,
          j.jobLocation,
        ]),
        j,
      ]),
    ).values(),
  ];
  const matching = jobs.filter(
    (j) => heading && clean(j.title).toLowerCase() === heading.toLowerCase(),
  );
  if (jobs.length > 1 && matching.length !== 1) return { error: "multiple" };
  const j = matching[0] || jobs[0] || {};
  const root = pick(
    "#job-details,.show-more-less-html__markup,.jobs-description__content,.job-description,.job__description,[itemprop=description],#jobDescriptionText,[data-testid=job-description],[data-testid=job-details],.posting-page .content,.posting-body,#content .description,#job_description,article,main",
  );
  let visible = "";
  if (root) {
    const copy = root.cloneNode(true);
    copy
      .querySelectorAll(
        "header,footer,form,nav,script,style,iframe,textarea,button,input,select,aside,svg,noscript,[hidden],[aria-hidden=true],[contenteditable],[role=navigation],.related-jobs,[data-testid=similar-jobs]",
      )
      .forEach((x) => x.remove());
    copy
      .querySelectorAll("br,p,h1,h2,h3,h4,li,div,section,tr")
      .forEach((el) => {
        el.before("\n");
        el.after("\n");
      });
    visible = lines(copy.textContent);
  }
  const title = clean(j.title) || heading;
  const description = plain(j.description) || visible;
  if (
    !title ||
    description.length < 25 ||
    (!j.title &&
      !scoped.querySelector(
        "#job-details,.job-description,[itemprop=description],#jobDescriptionText,[data-testid*=job],.posting-headline,.show-more-less-html__markup,.job__description,.posting-body,#job_description,.jobs-description__content",
      ) &&
      !/(vaga|emprego|oportunidade|candidat|requisitos|qualific|hiring|job|responsibilit|requirements|apply)/i.test(
        description,
      ))
  )
    return null;
  if (
    !j.title &&
    root?.querySelectorAll("h1,[itemtype$=JobPosting]").length > 1
  )
    return { error: "multiple" };
  const host = location.hostname;
  const gupy = host.endsWith(".gupy.io");
  const intro = lines((root?.innerText || "").slice(0, 1600));
  // Gupy uses localized accessible labels. Its site_name often repeats the title.
  const gupyField = (pattern) => (gupy ? clean(intro.match(pattern)?.[1]) : "");
  function pageCompany() {
    if (gupy) {
      const about = [...document.querySelectorAll("h2,h3")]
        .map(
          (node) =>
            node.innerText
              .trim()
              .match(
                /^(?:sobre (?:a |o )?|conheça (?:a |o )?|about )(.+)$/i,
              )?.[1],
        )
        .find(
          (name) =>
            name &&
            !/^(?:a |o )?(vaga|empresa|nosso time|nós|us|role|time|the role|the company)$/i.test(
              name,
            ),
        );
      const slug = host.split(".")[0].toLowerCase().replace(/-/g, "");
      if (
        about &&
        about
          .normalize("NFD")
          .toLowerCase()
          .replace(/[^a-z0-9]/g, "")
          .includes(slug)
      )
        return about;
      return (
        description
          .match(/[\p{L}\d]+/gu)
          ?.find((word) => word.toLowerCase() === slug && slug.length >= 3) ||
        ""
      );
    }
    const name = clean(document.title);
    const separator = name.toLowerCase().lastIndexOf(" at ");
    if (
      host.endsWith(".greenhouse.io") &&
      separator > 0 &&
      name.slice(0, separator).endsWith(title)
    )
      return name.slice(separator + 4);
    if (host === "jobs.lever.co" && name.endsWith(" - " + title))
      return name.slice(0, -(title.length + 3));
    return "";
  }
  const company =
    flat(j.hiringOrganization) ||
    read(
      ".job-details-jobs-unified-top-card__company-name,.topcard__org-name-link,.company-name,[data-testid=company-name],[data-testid=inlineHeader-companyName],[itemprop=hiringOrganization],.posting-company,.job-company",
    ) ||
    pageCompany();
  const places = list(j.jobLocation)
    .map((v) => {
      const a = v?.address || v;
      return typeof a === "string"
        ? clean(a)
        : [a?.addressLocality, a?.addressRegion, flat(a?.addressCountry)]
            .map(clean)
            .filter(Boolean)
            .join(", ") || flat(v);
    })
    .filter(Boolean);
  const locationText =
    places.join(" / ") ||
    flat(j.applicantLocationRequirements) ||
    gupyField(/^(?:local de trabalho|workplace|location)\s*:\s*([^\n]+)/im) ||
    read(
      ".job-details-jobs-unified-top-card__primary-description-container .tvm__text,.topcard__flavor--bullet,[data-testid=job-location],[itemprop=jobLocation],.posting-categories .location,.job-location,.job__location",
    );
  const context = [
    flat(j.jobLocationType),
    locationText,
    gupyField(/^(?:modelo de trabalho|work model)\s*:\s*([^\n]+)/im),
    read(
      "[data-testid=work-model],.workplaceTypes,.job-workplace,.job-details-jobs-unified-top-card__workplace-type",
    ),
  ].join(" ");
  const mode = /h[iíy]brid/i.test(context)
    ? "Híbrido"
    : /telecommute|home[- ]based|\bremot[eoas]*\b|home office/i.test(context)
      ? "Remoto"
      : /on.site|presencial/i.test(context)
        ? "Presencial"
        : "";
  const extras = [
    "responsibilities",
    "qualifications",
    "skills",
    "experienceRequirements",
    "educationRequirements",
    "jobBenefits",
    "employmentType",
    "applicantLocationRequirements",
  ]
    .map((k) => plain(flat(j[k])))
    .filter(Boolean);
  const pay = j.baseSalary,
    amount = pay?.value;
  const range =
    [amount?.minValue, amount?.maxValue].filter(Number.isFinite).join(" – ") ||
    [amount?.value, amount].find(Number.isFinite);
  if (range && clean(pay?.currency))
    extras.push(
      [clean(pay.currency), range, clean(amount?.unitText)]
        .filter(Boolean)
        .join(" "),
    );
  const body = [description];
  for (const extra of extras)
    if (
      !clean(body.join(" ")).toLowerCase().includes(clean(extra).toLowerCase())
    )
      body.push(extra);
  const text = body.join("\n");
  return {
    publicLinks: [
      ...document.querySelectorAll(
        'a[href^="mailto:"],a[href*="linkedin.com/in/"]',
      ),
    ]
      .slice(0, 80)
      .filter((a) => {
        const nearby =
          (a.parentElement?.innerText || a.textContent).slice(0, 320) +
          " " +
          a.href;
        return (
          /recruit|recrut|hiring manager|talent acquisition|hiring team|jobs@|careers@|vagas@|rh@/i.test(
            nearby,
          ) &&
          !/privacy|privacidade|dpo@|accommodation|fraud|lgpd|accessibility|do not|não envie/i.test(
            nearby,
          )
        );
      })
      .map((a) => a.href.split("?")[0].replace(/^mailto:/i, ""))
      .slice(0, 6),
    title: title.slice(0, 260),
    company: plain(company).slice(0, 130),
    location: locationText.slice(0, 300),
    mode,
    url: url.href,
    text: text.slice(0, 50000),
    truncated: text.length > 50000,
    method: j.description ? "structured" : "page",
  };
}
