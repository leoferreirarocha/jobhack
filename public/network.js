// Career pages and outreach use public company data. No profile scraping.
function sectorName(id) {
  return {
    teaching: L("Education", "Educação"),
    health: L("Health & science", "Saúde e ciência"),
    law: L("Legal", "Direito"),
    services: L("Retail & services", "Varejo e serviços"),
    industry: L("Industry & logistics", "Indústria e logística"),
  }[id];
}
function brazilDeck() {
  return `<section class="panel stack"><div class="heading"><h3>${L("Brazilian employers", "Empresas brasileiras")}</h3>${btn("lab-sources", "Gupy", "search")}</div>
 <div class="actions">${Object.entries(state.brazil)
   .map(([k, keys]) =>
     btn(
       "lab-sources",
       sectorName(k) +
         " · " +
         keys.filter((id) => !state.boards.some((b) => b.id === id)).length,
       "plus",
       "",
       k,
     ),
   )
   .join("")}</div>
 <small>${L("Counts show available connections. Indexes contain titles and locations. Open a role for details or read the first eight from your results. Review and apply on the official portal.", "Os números mostram fontes disponíveis. O índice contém cargos e locais. Abra uma vaga para ler os detalhes ou carregue até oito da busca. Confira e envie a candidatura no portal oficial.")}</small></section>`;
}
function indexBar() {
  const n = result.pendingCount;
  return n
    ? `<div class="record indexBar"><small>${n} ${L("Gupy listings need details to check all filters.", "vagas Gupy precisam da descrição para conferir todos os filtros.")}</small>${btn("lab-refresh", L("Read up to 8", "Ler até 8"), "book-open")}</div>`
    : "";
}
async function expandIndex() {
  const jobs = result.pendingBatch;
  let n = 0;
  modal(
    L("Reading official listings", "Lendo os anúncios oficiais"),
    `<div class="stack" id="fetchBatch"><progress max="${jobs.length || 1}" value="0"></progress><p role="status"></p></div>`,
  );
  const panel = $("#fetchBatch");
  for (const [i, j] of jobs.entries()) {
    if (!panel.isConnected || !dialog.open) break;
    panel.querySelector("p").textContent = j.company + " · " + j.title;
    try {
      await api("posting", { id: j.id });
      n++;
    } catch {}
    panel.querySelector("progress").value = i + 1;
  }
  if (panel.isConnected && dialog.open) {
    dialog.close();
    await load();
    render();
    toast(
      n +
        "/" +
        jobs.length +
        " · " +
        L("Full listings loaded", "Anúncios completos carregados"),
    );
  }
}
async function readPosting(id) {
  let job = await api("job", { id });
  if (job.partialIndex && job.active) {
    try {
      await api("posting", { id });
      job = await api("job", { id });
      await load();
      if (view === "explore") render();
    } catch {
      job.loadFailed = true;
    }
  }
  return job;
}
function teamLinks(j) {
  const search = (role) =>
    "https://www.linkedin.com/search/results/people/?keywords=" +
    encodeURIComponent(j.company + " " + role);
  const roles = {
    education: "coordenador pedagógico",
    law: "sócio advogado",
    science: "research manager",
    art: "art director",
    games: "producer",
    support: "IT manager",
    care: "coordenação",
    people: "HR manager",
    operations: "operations manager",
    business: "controller",
    service: "commercial manager",
    media: "marketing manager",
    data: "data manager",
    qa: "QA manager",
    code: "engineering manager",
  };
  return `<div class="actions">${link(search("recruiter talent acquisition"), L("Recruiting", "Recrutamento"))}${link(search(roles[heroKey()] || "hiring manager"), L("Team lead", "Liderança da área"))}
 ${link("https://www.linkedin.com/search/results/companies/?keywords=" + encodeURIComponent(j.company), L("Company", "Empresa"))}</div>`;
}
async function teamPanel() {
  const j = activeJob;
  const r = await api("contactFacts", { id: j.id });
  const contacts = toolCards("person").filter(
    (i) => normalizeWords(i.company) === normalizeWords(j.company),
  );
  modal(
    t("First contact"),
    `<div class="stack"><h3>${esc(j.company)} · ${esc(j.title)}</h3>${teamLinks(j)}
 <small>${L("Search links are suggestions. Confirm each person's role before contacting them.", "Os links são buscas sugeridas. Confira o vínculo de cada pessoa antes do contato.")}</small>
 ${contactContext(j)}${companyTrail(j.company)}
 ${contacts.map((c) => `<div class="record"><div><b>${esc(c.name)}</b>${esc(c.address)} · ${esc(c.due)}</div>${btn("tool-edit", L("Open", "Abrir"), "bookmark", "", "person:" + c.id)}</div>`).join("")}
 <div class="grid"><label>${L("Message goal", "Objetivo")}<select id="purpose"><option>${L("First contact", "Apresentação")}</option><option>${L("Ask about priorities", "Entender prioridades")}</option><option>${L("Follow up", "Retomar contato")}</option></select></label>
 <label>${L("Evidence from my resume", "Evidência do currículo")}<select id="workSample"><option value="">${L("No excerpt", "Sem trecho")}</option>${r.examples.map((x, i) => `<option value="${i}">${esc(x)}</option>`).join("")}</select></label></div>
 <label>${L("Message language", "Idioma da mensagem")}<select id="messageLang"><option value="en">English</option><option value="pt">Português</option></select></label>
 <small id="checkQuote" role="status"></small><textarea id="msg" rows="7"></textarea>
 <div class="heading"><small id="msgLen"></small>${btn("copy", L("Copy message", "Copiar mensagem"), "copy", "primary")}</div>
 <div class="actions">${btn("tool-edit", L("Track this contact", "Registrar contato"), "plus", "", "person:job")}${btn("nav", L("Outreach", "Contatos"), "mail", "", "outreach")}${btn("detail", L("Back to job", "Voltar à vaga"), "arrow-left", "", j.id)}</div></div>`,
  );
  const box = $("#msg"),
    measure = () =>
      ($("#msgLen").textContent =
        box.value.length + " " + L("characters", "caracteres"));
  $("#messageLang").value = ["pt", "en"].includes(j.postingLang)
    ? j.postingLang
    : lang;
  const draft = () => {
    const L = (en, pt) => ($("#messageLang").value === "pt" ? pt : en);
    const example = r.examples[$("#workSample").value] || "",
      name = state.plan.name;
    $("#checkQuote").textContent = example
      ? L(
          "Original excerpt. Check the language before copying.",
          "Trecho original. Confira o idioma antes de copiar.",
        )
      : "";
    const signature = name
      ? L("Thank you,\n", "Agradeço pela atenção,\n") + name
      : L("Thank you for your time.", "Agradeço pela atenção.");
    const purpose = $("#purpose").selectedIndex;
    const openings = [
      L("I am interested in", "Tenho interesse na vaga de"),
      L("I saw the opening for", "Vi a vaga de"),
      L(
        "I wanted to check whether you are still hiring for",
        "Gostaria de saber se ainda estão contratando para",
      ),
    ];
    const questions = [
      L("May I send you my resume?", "Posso enviar meu currículo?"),
      L(
        "What would the team like the new hire to achieve first?",
        "Qual seria a primeira entrega esperada pela equipe?",
      ),
      L(
        "Is there a good time to talk?",
        "Há um bom horário para conversarmos?",
      ),
    ];
    box.value = [
      L("Hello!", "Olá!"),
      openings[purpose] + " " + j.title + L(" at ", " na ") + j.company + ".",
      example,
      questions[purpose],
      signature,
    ]
      .filter(Boolean)
      .join("\n\n");
    measure();
  };
  $("#messageLang").onchange =
    $("#purpose").onchange =
    $("#workSample").onchange =
      draft;
  box.oninput = measure;
  draft();
}
