// Serialized by executeScript. Keep all helpers inside this function.
// Read only the top document after a click, without following any links.
function readJobPage(selectionOnly = false) {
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
    // Some boards encode the HTML twice in JobPosting.description.
    return lines(
      node.value
        .replace(/<\/?(?:br|p|div|li|h[1-6]|ul|ol|section)\b[^>]*>/gi, "\n")
        .replace(/<\/?(?:strong|em|b|i|a|span|u|small)\b[^>]*>/gi, ""),
    );
  };
  // Keep a single identity across search, direct links and clipped selections.
  const linked = /(^|\.)linkedin\.com$/i.test(location.hostname);
  const foundNumber =
    linked &&
    (original.pathname.match(/\/jobs\/view\/(?:[^/]*-)?(\d+)(?:\/|$)/)?.[1] ||
      original.searchParams.get("currentJobId"));
  const number = /^\d{1,22}$/.test(foundNumber) ? foundNumber : "";
  if (linked && number)
    url.href = "https://www.linkedin.com/jobs/view/" + number + "/";
  const tabTitle = clean(document.title).replace(/^\(\d+\)\s*/, "");
  const publicTitle =
    linked &&
    tabTitle.match(
      /^(.+?)\s+(?:na empresa|at)\s+(.+?)\s+[—–]\s+(.+?)\s*\|\s*LinkedIn(?: Jobs)?$/i,
    );
  const parts = publicTitle
    ? publicTitle.slice(1, 3)
    : linked
      ? tabTitle
          .replace(/\s*[|–]\s*LinkedIn(?: Jobs)?\s*$/i, "")
          .split(/\s+\|\s+/)
      : [tabTitle];
  const clip = selectionOnly ? getSelection()?.toString().trim() : "";
  if (selectionOnly && (!clip || clip.length > 50000))
    return { error: "selection" };
  const selected = (title, company = "") => ({
    text: clip,
    url: url.href,
    method: "clip",
    title: clean(title).slice(0, 260),
    company: clean(company).slice(0, 130),
  });
  if (selectionOnly && !linked) return selected(tabTitle);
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
  // Anchor in the description pane rather than relying on volatile class names.
  const visibleNode = (el) =>
    el.getClientRects().length &&
    !el.closest(
      '[hidden],[aria-hidden="true"],nav,aside,form,[contenteditable=true],footer',
    );
  const texts = (base, sel) =>
    [...base.querySelectorAll(sel)].filter(visibleNode);
  const about =
    /^(?:sobre a vaga|about the job|job description|descrição da vaga|acerca del empleo|à propos de l.offre d.emploi|details zum job)\s*:?\s*$/i;
  const end =
    /^(?:similar jobs|more jobs|vagas semelhantes|vagas similares|mais vagas|about the company|sobre a empresa|people also viewed|meet the hiring team|conheça a equipe de contratação|set alert|criar alerta|see how you compare|candidatos a esta vaga|other jobs|recommended jobs|outras vagas|other opportunities|jobs you may be interested in|descubra vagas|show more jobs)(?:\s|$)/i;
  const marker =
    linked &&
    texts(document, "h1,h2,h3,[role=heading],strong,p,span").find(
      (el) => el.textContent.length < 85 && about.test(clean(el.textContent)),
    );
  const pane = (marker || null)?.closest(
    "main,[role=main],.jobs-details,[data-job-detail],.jobs-search__job-details--container",
  );
  const scoped =
    pane ||
    document.querySelector(
      ".jobs-search__job-details--container,.jobs-details,.job-view-layout,#jobsearch-ViewjobPaneWrapper,[data-job-detail]",
    ) ||
    document;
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
  let heading = read(
    ".job-details-jobs-unified-top-card__job-title,.top-card-layout__title,[data-testid=job-title],.posting-headline h2,.jobsearch-JobInfoHeader-title,[itemprop=title],main h1,h1",
  );
  let liBody = "",
    advertiser = "",
    place = "",
    liMode = "",
    closed = false;
  if (linked) {
    const single = /\/jobs\/view\//.test(original.pathname);
    const titleLink = texts(scoped, 'a[href*="/jobs/view/"]').find(
      (el) =>
        number &&
        new RegExp("/jobs/view/(?:[^/]*-)?" + number + "(?:/|$|[?#])").test(
          el.href,
        ) &&
        clean(el.innerText) &&
        !/verificad|verified/i.test(el.innerText) &&
        !el.closest("[role=listitem],li"),
    );
    const titleNode =
      titleLink ||
      pick(
        "h1,[data-testid=job-title],.job-details-jobs-unified-top-card__job-title",
      );
    const anchor = marker || titleNode;
    let card = anchor;
    for (; card && card !== document.body; card = card.parentElement) {
      if (
        card.querySelector('a[href*="/company/"]') &&
        (single || !titleLink || card.contains(titleLink))
      )
        break;
    }
    const container = card && card !== document.body ? card : scoped;
    const header = lines(
      (
        container.innerText ||
        document.querySelector("main")?.innerText ||
        ""
      ).split(
        /(?:sobre a vaga|about the job|job description|descrição da vaga)/i,
      )[0],
    )
      .split("\n")
      .slice(-36);
    const companies = texts(
      container,
      'a[href*="/company/"],.topcard__org-name-link,.job-details-jobs-unified-top-card__company-name',
    ).filter(
      (el) =>
        !el.closest("li,[role=listitem]") &&
        (!marker || el.compareDocumentPosition(marker) & 4),
    );
    advertiser =
      (single && parts.length >= 2 ? parts.at(-1) : "") ||
      clean(
        companies.at(-1)?.innerText ||
          companies.at(-1)?.getAttribute("aria-label"),
      )
        .replace(/^(?:company|empresa|logo da empresa|view company)\s+/i, "")
        .replace(/\.$/, "");
    const titleFromTab =
      single && parts.length >= 2 ? parts.slice(0, -1).join(" | ") : "";
    heading = titleFromTab || clean(titleLink?.innerText) || heading;
    if (/^(?:jobs|vagas|linkedin|job search|find jobs)(\s|$)/i.test(heading))
      heading = "";
    if (!heading && advertiser) {
      const pos = header.findLastIndex((s) => s === advertiser);
      heading =
        pos >= 0
          ? header
              .slice(pos + 1)
              .find(
                (s) =>
                  s.length > 4 &&
                  !/opções|options|share|compartilhar|verificad|^logo/i.test(s),
              ) || ""
          : "";
    }
    const top = header.join("\n");
    closed =
      /não aceita (?:mais )?candidaturas|no longer accepting applications|applications? (?:are )?closed|vaga encerrada/i.test(
        top,
      );
    liMode =
      header.find((s) =>
        /^(remoto|remote|presencial|on.site|h[iíy]brid[oa]?)$/i.test(s),
      ) || "";
    const loc = header.find((s) =>
      /^(?:brasil|brazil|united states|portugal|canada)(?:\s*[·•(]|$)|^[^·•]{2,65},\s*(?:[A-Z]{2}|Brasil|Brazil|São Paulo|Paraná)(?:\s*[,·•(]|$)/i.test(
        s,
      ),
    );
    if (publicTitle) place = publicTitle[3];
    if (loc) place = loc.split(/[·•]/)[0].trim();
    if (selectionOnly) return selected(heading || parts[0], advertiser);
    if (marker) {
      // A late response may insert a short but complete description beneath the heading.
      // Never expand the search to the full body or the sidebar of other jobs.
      for (
        let region = marker.parentElement;
        region && region !== document.body;
        region = region.parentElement
      ) {
        const body = lines(region.innerText || "").split("\n");
        const pivot = body.findIndex((s) => about.test(s));
        if (pivot >= 0) {
          const tail = body.slice(pivot + 1);
          const edge = tail.findIndex((s) => end.test(s));
          const segment = (edge < 0 ? tail : tail.slice(0, edge)).join("\n");
          if (segment.trim().length >= 25) {
            liBody = segment;
            break;
          }
        }
        if (
          region === scoped ||
          region.matches("main,article,.jobs-details,[role=main]")
        )
          break;
      }
    }
    if (!single && (!number || !marker || !titleLink))
      return { error: "multiple" };
  }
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
  const generic =
    /^(?:find jobs|search jobs|jobs|vagas|job search|pesquisar vagas)$/i;
  const fallbackTitle = () => {
    for (const el of texts(
      scoped,
      "main [role=heading],main h2,article h2,main a,main p",
    )) {
      const v = clean(el.innerText);
      if (
        v &&
        v.length < 110 &&
        !about.test(v) &&
        !end.test(v) &&
        !generic.test(v)
      )
        return v;
    }
    return "";
  };
  const title =
    clean(j.title) ||
    (generic.test(heading) ? "" : heading) ||
    (!linked ? fallbackTitle() : "");
  const publicText =
    linked &&
    publicTitle &&
    !marker &&
    !j.description &&
    !pick(
      "#job-details,.show-more-less-html__markup,.jobs-description__content,.job-description",
    )
      ? (document.querySelector("main")?.innerText || "").split(/\n/).map(clean)
      : [];
  const first = publicText.findIndex(
    (s) =>
      s.length >= 95 &&
      !/cookies|consent|assinar|entrar|sign in|join linkedin|concorda|user agreement/i.test(
        s,
      ),
  );
  const boundary = publicText.findIndex(
    (s) =>
      end.test(s) ||
      /^(?:nível de experiência|seniority level|função|tipo de emprego|as pessoas também visualizaram)$/i.test(
        s,
      ),
  );
  const excerpt =
    first >= 0 && (boundary < 0 || first < boundary)
      ? publicText.slice(first, boundary < 0 ? undefined : boundary).join("\n")
      : "";
  const readable =
    excerpt.length >= 140 &&
    /responsabil|requisitos|qualific|ensino|experiência|conhecimento|skills|required?|requirement|experience|vaga\b|job\b/i.test(
      excerpt,
    );
  const source =
    plain(j.description) || liBody || (readable ? excerpt : visible);
  const descRows = source.split("\n");
  const stop = descRows.findIndex((s) => end.test(clean(s)));
  const description = (stop < 0 ? descRows : descRows.slice(0, stop))
    .filter(
      (x) =>
        !/^(\.\.\.)?(?:see more|ver mais|show more|exibir mais|show less|ver menos|mostrar mais)$/i.test(
          x.trim(),
        ),
    )
    .join("\n")
    .trim();
  if (
    linked &&
    !j.description &&
    !readable &&
    !marker &&
    !pick(
      "#job-details,.show-more-less-html__markup,.jobs-description__content,.job-description",
    )
  )
    return { error: closed ? "closed" : "unreadable" };
  if (
    !title ||
    description.length < 25 ||
    (!marker &&
      !readable &&
      !j.title &&
      !scoped.querySelector(
        "#job-details,.job-description,[itemprop=description],#jobDescriptionText,[data-testid*=job],.posting-headline,.show-more-less-html__markup,.job__description,.posting-body,#job_description,.jobs-description__content",
      ) &&
      !/(vaga|emprego|oportunidade|candidat|requisitos|qualific|hiring|job|responsibilit|requirements|apply)/i.test(
        description,
      ))
  )
    return null;
  if (
    !linked &&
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
    advertiser ||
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
    place ||
    gupyField(/^(?:local de trabalho|workplace|location)\s*:\s*([^\n]+)/im) ||
    read(
      ".job-details-jobs-unified-top-card__primary-description-container .tvm__text,.topcard__flavor--bullet,[data-testid=job-location],[itemprop=jobLocation],.posting-categories .location,.job-location,.job__location",
    );
  const context = [
    flat(j.jobLocationType),
    liMode,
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
  const contactContext = {};
  return {
    closed,
    contactContext,
    publicLinks: [
      ...(pane || scoped).querySelectorAll(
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
      .map((a) => {
        const url = a.href.split("?")[0].replace(/^mailto:/i, "");
        contactContext[url] = clean(
          a.parentElement?.innerText || a.innerText,
        ).slice(0, 210);
        return url;
      })
      .slice(0, 6),
    title: title.slice(0, 260),
    company: plain(company).slice(0, 130),
    location: locationText.slice(0, 300),
    mode,
    url: url.href,
    text: text.slice(0, 50000),
    truncated:
      text.length > 50000 ||
      !!(
        linked &&
        !j.description &&
        marker &&
        liBody.length < 350 &&
        /^(?:see more|show more|exibir mais|ver mais|mostrar mais)\s*$/im.test(
          liBody,
        )
      ),
    method: j.description ? "structured" : "page",
  };
}
