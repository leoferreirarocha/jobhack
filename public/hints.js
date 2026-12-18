// One delegated tooltip for controls rendered later, including native modal dialogs.
const guideCopy = () => ({
  facts: L(
    "Reuse verified skills from your profile in future drafts.",
    "Reutilize competências do perfil nos próximos currículos.",
  ),
  "map-open": L(
    "Explore six regions, compare specialties and switch your career character.",
    "Explore seis regiões, compare especializações e troque de personagem.",
  ),
  city: L(
    "Explore the 3D city. Drag to rotate and select a district for its missions.",
    "Arraste para girar a cidade 3D. Escolha um distrito para ver suas missões.",
  ),
  "brief-back": L(
    "Return to this job and its requirements.",
    "Volte à vaga e aos requisitos.",
  ),
  "brief-compare": L(
    "Check scores and coverage for the resumes in your collection.",
    "Veja a afinidade e a cobertura dos currículos da coleção.",
  ),
  "opt-open": L(
    "Set a target and decide how much the optimizer can change your resume.",
    "Defina a meta e quanto o otimizador pode alterar seu currículo.",
  ),
  "opt-filter": L(
    "Filter jobs using your main, equipped or best available resume.",
    "Filtre as vagas pelo currículo principal, equipado ou com maior afinidade.",
  ),
  "opt-recipe": L(
    "Combine one resume and selected items for this job only.",
    "Combine um currículo e seus itens apenas para esta vaga.",
  ),
  "lab-kit": L(
    "Equip confirmed projects, credentials or languages to use in drafts.",
    "Equipe projetos, certificados e idiomas confirmados para usar nos currículos.",
  ),
  "lab-batch": L(
    "Generate up to five private drafts. No messages are sent.",
    "Gere até cinco versões privadas. Nenhuma mensagem será enviada.",
  ),
  "lab-refresh": L(
    "Read the next job descriptions before applying detailed filters.",
    "Leia os próximos anúncios completos antes de aplicar os filtros detalhados.",
  ),
  "quest-story": L(
    "Complete four chapters over time to unlock XP and city upgrades.",
    "Conclua quatro capítulos no seu ritmo e ganhe XP e melhorias na cidade.",
  ),
  library: L(
    "Compare, equip or reuse a saved PDF without editing your main resume.",
    "Compare, equipe ou reaproveite um PDF sem editar o currículo principal.",
  ),
  filters: L(
    "Set affinity, pay, job type, dates and work location.",
    "Ajuste afinidade, salário, contrato, datas e local de trabalho.",
  ),
  today: L(
    "Show jobs first seen on this PC today, even if published earlier.",
    "Mostra as vagas encontradas hoje neste PC, mesmo se publicadas antes.",
  ),
  "path-picker": L(
    "Each character keeps its own search, equipment and skills.",
    "Cada personagem mantém sua busca, equipamentos e habilidades.",
  ),
  "tool-hub": L(
    "Manage projects, recruiter contacts, freelance leads and challenges.",
    "Organize projetos, contatos, trabalhos freelance e desafios.",
  ),
  "tool-person": L(
    "Review contact history and upcoming follow-ups.",
    "Veja o histórico e os próximos retornos de cada contato.",
  ),
  "vault-open": L(
    "Save or restore an encrypted copy of your characters and resumes.",
    "Salve ou restaure uma cópia criptografada dos personagens e currículos.",
  ),
  gameJobs: L(
    "Explore game roles and studios using this career's filters.",
    "Explore vagas e estúdios de jogos usando os filtros desta carreira.",
  ),
  assistant: L(
    "Review a card to transfer to the optional browser extension.",
    "Revise um cartão de dados para a extensão opcional do navegador.",
  ),
  fitCV: L(
    "Choose one listing or the most frequent skills across a search.",
    "Escolha uma vaga ou as competências mais frequentes da busca.",
  ),
  adapt: L(
    "Add the required skills at the end. Keep the rest of your resume.",
    "Acrescenta as habilidades exigidas ao final e mantém o restante do currículo.",
  ),
  fullRewrite: L(
    "Generate a one-page draft and see how its affinity changed.",
    "Gere uma versão de uma página e confira a mudança de afinidade.",
  ),
  compare: L(
    "See which requirements each resume covers and how strongly.",
    "Veja os requisitos atendidos em cada currículo e a força das evidências.",
  ),
  audit: L(
    "Check the PDF page and inspect text in the order a parser reads it.",
    "Confira a página e a ordem em que um leitor extrai o texto do PDF.",
  ),
  contact: L(
    "Find the hiring team and draft a message using a real example.",
    "Procure a equipe e prepare uma mensagem com um exemplo real.",
  ),
  simulate: L(
    "Refresh and test your plan with sending disabled for this run.",
    "Atualize as vagas e teste sua rotina sem enviar candidaturas.",
  ),
  queue: L(
    "Inspect eligible jobs, portal applications and reasons for review.",
    "Confira vagas aptas, portais e motivos de revisão.",
  ),
  tree: L(
    "Practice skills for the active career. Progress unlocks new challenges.",
    "Treine na sua carreira e libere novos desafios.",
  ),
  practice: L(
    "Play a text-based interview challenge with feedback.",
    "Responda a um desafio de entrevista por texto e receba feedback.",
  ),
  levels: L(
    "Choose the difficulty and a role for your next duel.",
    "Escolha a dificuldade e o cargo para seu próximo duelo.",
  ),
  week: L(
    "Practice frequently requested skills from your current search.",
    "Pratique competências frequentes nas vagas da sua busca.",
  ),
  inventory: L(
    "Equip cosmetic rewards. They never affect resume scores.",
    "Equipe recompensas visuais. Elas não afetam a nota do currículo.",
  ),
  saveSearch: L(
    "Keep these filters as a named search on this PC.",
    "Dê um nome a esta busca para reutilizar os filtros.",
  ),
  savedSearches: L(
    "Restore filters without changing your authorized plan.",
    "Recupere filtros sem alterar o plano autorizado.",
  ),
  player: L(
    "Open characters, achievements and encrypted backups.",
    "Abra seus personagens, conquistas e backups criptografados.",
  ),
  sync: L(
    "Refresh connected sources without sending applications.",
    "Atualize as fontes conectadas sem enviar candidaturas.",
  ),
  docChoice: L(
    "The equipped resume is used for search and manual tailoring.",
    "Escolha o currículo equipado para buscas e adaptações.",
  ),
  "nav-auto": L(
    "Configure and simulate an application plan before authorizing delivery.",
    "Configure e simule sua rotina antes de autorizar envios.",
  ),
  "nav-market": L(
    "Compare top skills and gaps across your filtered listings.",
    "Compare as competências e as lacunas das vagas filtradas.",
  ),
  "nav-outreach": L(
    "Research hiring teams and review each message before sending.",
    "Pesquise equipes e revise cada mensagem antes de enviar.",
  ),
  "nav-track": L(
    "Track saved jobs, interviews, proposals and follow-ups.",
    "Acompanhe vagas salvas, entrevistas, propostas e retornos.",
  ),
  "nav-cv": L(
    "Import your main resume or tailor a copy to a specific role.",
    "Importe seu currículo principal ou adapte uma cópia para um cargo.",
  ),
  "nav-explore": L(
    "Search listings by title, location and resume affinity.",
    "Busque vagas por cargo, local e afinidade com seus currículos.",
  ),
  "nav-sources": L(
    "Choose which employer pages and feeds to check.",
    "Escolha as empresas e fontes de vagas para acompanhar.",
  ),
});
(() => {
  let timer, current, tip, described;
  function dismiss() {
    clearTimeout(timer);
    if (tip && current) {
      if (described) current.setAttribute("aria-describedby", described);
      else current.removeAttribute("aria-describedby");
    }
    tip?.remove();
    tip = null;
    current = null;
  }
  function arm(e) {
    if (e.pointerType === "touch") return;
    const el = e.target.closest?.("[data-action],#docChoice,#sync");
    if (el === current) return;
    dismiss();
    if (!el) return;
    const code = el.dataset.action,
      key = code === "nav" ? "nav-" + el.dataset.id : code || el.id;
    const copy = guideCopy(),
      value = Object.hasOwn(copy, key) ? copy[key] : null;
    if (!value) return;
    current = el;
    timer = setTimeout(
      () => {
        if (
          !el.isConnected ||
          current !== el ||
          !(el.matches(":hover") || el === document.activeElement)
        )
          return;
        const root = el.closest("dialog") || document.body;
        if (root === document.body && document.querySelector("dialog[open]"))
          return;
        tip = document.createElement("div");
        tip.id = "jobGuide";
        tip.setAttribute("role", "tooltip");
        tip.textContent = value;
        described = el.getAttribute("aria-describedby");
        el.setAttribute(
          "aria-describedby",
          ((described || "") + " jobGuide").trim(),
        );
        root.append(tip);
        const box = el.getBoundingClientRect(),
          w = tip.offsetWidth,
          h = tip.offsetHeight;
        tip.style.left =
          Math.max(
            10,
            Math.min(innerWidth - w - 12, box.left + box.width / 2 - w / 2),
          ) + "px";
        tip.style.top =
          Math.max(
            10,
            box.bottom + h + 14 < innerHeight
              ? box.bottom + 9
              : box.top - h - 9,
          ) + "px";
      },
      e.type === "focusin" ? 300 : 590,
    );
  }
  for (const event of ["focusin", "pointerover"])
    document.addEventListener(event, arm);
  for (const event of ["pointerout", "focusout"])
    document.addEventListener(event, (e) => {
      if (
        current &&
        (!(e.relatedTarget instanceof Node) ||
          !current.contains(e.relatedTarget))
      )
        dismiss();
    });
  for (const event of ["click", "scroll", "pointerdown", "close"])
    document.addEventListener(event, dismiss, true);
  window.addEventListener("resize", dismiss);
  document.addEventListener(
    "keydown",
    (e) => {
      if (e.key === "Escape" && tip) {
        dismiss();
        e.preventDefault();
      }
    },
    true,
  );
})();
