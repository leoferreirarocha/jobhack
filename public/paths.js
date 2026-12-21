// Career selection and progression. All names and suggestions stay on this device.
const heroKey = () => state.roster.active;
const gameCareer = () =>
  heroKey() === "games" ||
  !!state.roster.profiles[heroKey()]?.modules.some((m) =>
    m.startsWith("games:"),
  );
const careerLevel = (xp) => 1 + Math.floor(xp / 100);
const pathLevel = () => careerLevel(state.roster.profiles[heroKey()]?.xp || 0);
const normalizeWords = (s) =>
  String(s || "")
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9+#]+/g, " ")
    .trim();
function rankPaths(reg, roles, body) {
  roles = normalizeWords(roles);
  body = normalizeWords(body);
  const count = (sample, words) =>
    words
      .split(",")
      .filter((w) =>
        (" " + sample + " ").includes(" " + normalizeWords(w) + " "),
      ).length;
  return Object.values(reg)
    .map((p) => ({
      ...p,
      weight:
        count(roles, p.roles) * 8 +
        count(roles, p.hints) * 4 +
        count(body, p.roles) * 2 +
        count(body, p.hints),
    }))
    .sort((a, b) => b.weight - a.weight);
}
function activePack(key = heroKey(), reg = professions()) {
  if (reg[key]) return reg[key];
  const entry = state.roster.profiles[key];
  if (!entry?.modules?.length) return reg.general;
  return {
    id: key,
    name: entry.name,
    roles: entry.name,
    units: entry.modules.map((m) => {
      const [id, index] = m.split(":");
      return reg[id]?.units[index] || reg.general.units[index];
    }),
  };
}
const pathLooks = (i) => ({
  avatar: faceNames[i % faceNames.length],
  tint: ["pink", "cyan", "lime"][Math.floor(i / 2) % 3],
});
function pathPortrait(key, look, level) {
  return `<span class="portrait evo${Math.min(3, level)}">${avatar(look)}${level >= 2 ? "<em>✦</em>" : ""}</span>`;
}
function careerDock() {
  const a = heroKey(),
    n = visibleAlerts().filter((x) => x.n > state.tools.read).length;
  const due = state.tools.items.filter(
    (i) => i.kind === "person" && i.due && i.due <= state.progress.day,
  ).length;
  return `<div class="pathDock">
 <button class="careerKey" data-action="path-picker">${state.settings.game ? pathPortrait(a, state.settings, pathLevel()) : icon("compass")}<span>${a ? esc(activePack().name) : L("Choose a career", "Escolher carreira")}</span>${a && state.settings.game ? "<b>LV " + pathLevel() + "</b>" : ""}${icon("chevron-down")}</button>
 ${a ? btn("path-roles", L("Search this field", "Buscar na área"), "search", "text") : ""}
 ${btn("tool-alerts", L("Alerts", "Alertas") + (n ? " · " + n : ""), "calendar-days", "text")}
 ${btn("tool-hub", L("Workbench", "Ferramentas") + (due ? " · " + due : ""), "bookmark", "text")}</div>`;
}
function picker() {
  const reg = professions(),
    sorted = rankPaths(reg, state.profile.roles, state.resume),
    a = heroKey();
  function tile(id, weight = 0) {
    const item = state.roster.profiles[id],
      p = activePack(id, reg),
      xp = item?.xp || 0,
      lv = careerLevel(xp);
    const look = item?.look || pathLooks(Object.keys(reg).indexOf(id));
    return `<button data-action="path-switch" data-id="${esc(id)}" class="pathTile" aria-pressed="${id === a}">
 ${state.settings.game ? pathPortrait(id, look, lv) : ""}
 <span><b>${esc(p.name)}</b><small>${p.units.map((u) => esc(u.title)).join(" · ")}</small>
 ${item && state.settings.game ? `<span class="heroLevel">LV ${lv} · ${xp} XP</span>` : weight > 0 ? badge(L("Suggested", "Sugestão"), "good") : ""}</span></button>`;
  }
  modal(
    L("Career selection", "Escolha de carreira"),
    `<div class="stack">
 <div class="pathBanner">${state.settings.game ? experienceBar() : ""}<small>${L("Account level is shared. Each career keeps its own character, practice, filters and equipped resume. Switching leaves your saved automation plan intact.", "O nível da conta é compartilhado. Cada carreira guarda personagem, treino, filtros e currículo equipado. A troca preserva o plano de automação salvo.")}</small></div>
 ${
   Object.keys(state.roster.profiles).length
     ? `<h3>${L("Your careers", "Suas carreiras")}</h3><div class="pathGrid">${Object.keys(
         state.roster.profiles,
       )
         .map((id) => tile(id))
         .join("")}</div>`
     : ""
 }
 <div class="heading"><h3>${L("Explore careers", "Explorar carreiras")}</h3>${btn("path-create", L("Mix specialties", "Combinar especializações"), "plus", "primary")}</div>
 <small>${L("Suggestions use words in your search and resume. Select a career to activate it.", "As sugestões usam termos da busca e do currículo. Selecione uma carreira para ativá-la.")}</small>
 <div class="pathGrid">${sorted
   .filter((p) => !state.roster.profiles[p.id])
   .map((p, i) => tile(p.id, i < 2 ? p.weight : 0))
   .join("")}</div>
 ${a ? btn("path-switch", L("Return to unassigned workspace", "Voltar ao espaço sem carreira"), "arrow-left") : ""}</div>`,
  );
}
function mixPath() {
  const reg = professions();
  modal(
    L("Build your own career", "Monte sua carreira"),
    `<div class="stack">${input(L("Occupation", "Profissão"), "occupation", "", L("Museum educator", "Educador de museu"), "text", 'maxlength="55" required')}
 ${[0, 1, 2]
   .map(
     (i) =>
       `<label>${L("Specialty", "Especialização")} ${i + 1}<select data-unit>${Object.values(
         reg,
       )
         .map(
           (p) =>
             `<optgroup label="${esc(p.name)}">${p.units.map((u, k) => `<option value="${p.id}:${k}" ${p.id === "general" && k === i ? "selected" : ""}>${esc(u.title)}</option>`).join("")}</optgroup>`,
         )
         .join("")}</select></label>`,
   )
   .join("")}
 ${btn("path-switch", L("Create career", "Criar carreira"), "plus", "primary", "custom")}</div>`,
  );
}
async function switchPath(key) {
  const reg = professions(),
    custom = key === "custom",
    modules = custom
      ? [...dialog.querySelectorAll("[data-unit]")].map((x) => x.value)
      : [];
  const name = custom
    ? dialog.querySelector("input[name=occupation]").value.trim()
    : activePack(key, reg).name;
  if (custom && (!name || new Set(modules).size !== 3))
    throw Error(
      L(
        "Name your career and choose three distinct specialties.",
        "Nomeie a carreira e escolha três especializações diferentes.",
      ),
    );
  const roles = custom ? name : activePack(key, reg).roles;
  const related = state.profile.roles
    .split(/[,;\n]/)
    .map(normalizeWords)
    .filter(Boolean)
    .some((term) =>
      roles
        .split(",")
        .map(normalizeWords)
        .some(
          (role) =>
            (" " + role + " ").includes(" " + term + " ") ||
            (" " + term + " ").includes(" " + role + " "),
        ),
    );
  await api("career", {
    hero: heroKey(),
    op: "switch",
    key,
    name,
    modules,
    look: pathLooks(Math.max(0, Object.keys(reg).indexOf(key))),
    roles,
    replaceTitles: !related,
  });
  panelsOpen = false;
  previousSearch = null;
  bossJob = null;
  activeJob = null;
  dialog.close();
  await load();
  render();
  toast(key ? name : L("General workspace", "Espaço geral"));
}
function pathSummary() {
  const xp = state.roster.profiles[heroKey()]?.xp || 0;
  return `<div class="classStrip">${pathPortrait(heroKey(), state.settings, pathLevel())}<div><b>${heroKey() ? esc(activePack().name) : L("No active career", "Sem carreira ativa")}</b>
 <small>${heroKey() ? `LV ${pathLevel()} · ${xp} XP · ${completedNodes()}/9` : L("Start with transferable skills", "Comece pelas competências gerais")}</small></div>${btn("path-picker", L("Careers", "Carreiras"), "compass")}</div>`;
}
function medals() {
  const s = state.roster.stats;
  const badges = [
    ["✎", L("Resume maker", "Criação de currículos"), s.versions, 1],
    ["↗", L("Applications logged", "Candidaturas registradas"), s.applied, 5],
    ["◎", L("Correct answers", "Respostas certas"), s.hits, 10],
    ["✧", L("Active days in a row", "Dias ativos seguidos"), s.best, 3],
    ["♜", L("Recovered topics", "Temas recuperados"), s.mastered, 3],
    ["✦", L("Daily practice", "Treino diário"), s.practice.best, 7],
    [
      "✶",
      L("Career explorer", "Exploração de carreiras"),
      Object.values(state.roster.profiles).filter((i) => i.xp >= 100).length,
      2,
    ],
    ["◆", L("Perfect aim", "Mira afiada"), s.hits, 100],
  ];
  return `<details class="medalBook"><summary>${L("Achievements", "Conquistas")} · ${badges.filter((x) => x[2] >= x[3]).length}/${badges.length} · ${s.current} ${L("day streak", "dias seguidos")}</summary>
 <div class="pathGrid">${badges.map(([mark, label, count, goal], i) => `<div class="award ${count >= goal ? "won" : ""} ${i >= 5 ? "rare" : ""}"><strong>${mark}</strong><span>${esc(label)}<small>${count} / ${goal} ${i >= 5 ? L("· Rare", "· Rara") : ""} ${count >= goal ? "✓" : ""}</small></span></div>`).join("")}</div>
 <small>${L("Best streaks count calendar days. Applications include those you mark as applied. Versions count saved PDFs. Careers evolve at levels 2 and 3.", "As sequências usam o melhor período em dias corridos. Candidaturas incluem as marcadas por você. Versões contam PDFs salvos. Personagens evoluem nos níveis 2 e 3.")}</small></details>`;
}
const nodeDone = (i, k) =>
  !!state.progress.paths["path_" + heroKey() + "_" + i + "_" + k];
const completedNodes = () =>
  Array.from({ length: 9 }, (_, i) =>
    nodeDone(i % 3, Math.floor(i / 3)),
  ).filter(Boolean).length;
function pathTree() {
  if (!heroKey()) return picker();
  const p = activePack(),
    legacy = ["code", "data", "qa", "support", "games"].includes(p.id);
  modal(
    L("Skill tree", "Árvore de habilidades"),
    `<div class="stack">${pathSummary()}<div class="pathBranches">
 ${p.units
   .map(
     (u, i) =>
       `<section><h3>${esc(u.title)}</h3>${[
         L("Decide", "Decisão"),
         L("Transfer", "Aplicação"),
         L("Field note", "Relato prático"),
       ]
         .map((step, k) => {
           const done = nodeDone(i, k),
             open = !k || nodeDone(i, k - 1);
           return `<button class="lesson ${done ? "lit" : ""}" data-action="path-node" data-id="${i}:${k}" ${open ? "" : "disabled"}><span class="stepNumber">${done ? "✓" : "0" + (k + 1)}</span><strong>${step}</strong><small>${done ? L("Review", "Revisar") : open ? "+" + [15, 25, 40][k] + " XP" : L("Locked", "Bloqueado")}</small></button>`;
         })
         .join("")}</section>`,
   )
   .join("")}</div>
 <small>${L("Solve two situations, then write a practical example. Notes stay private. No skills are added to your resume.", "Resolva duas situações e registre um exemplo prático. As notas são privadas. Nenhuma habilidade é acrescentada ao currículo.")}</small>
 <div class="actions">${btn("practice", L("Adaptive duel", "Duelo adaptativo"), "trophy", "primary")}${btn("tool-drills", L("Extra drills", "Treinos extras"), "star")}${legacy ? btn("specialize", branchData()[p.id][0] + " · " + L("Advanced", "Avançado"), "", "", p.id) : ""}</div></div>`,
  );
}
function caseRow(pack, i, variant, tier = 2, job = null) {
  const u = pack.units[i],
    other = pack.units.filter((x, n) => n !== i);
  const wrong = variant
    ? [...u.fallacies, ...other.map((x) => x.why)]
    : [...u.wrong, ...other.map((x) => x.answer)];
  const factor = job?.gaps?.[0] || job?.common?.[0] || job?.tags?.[0];
  const heading = job
    ? job.company + " · " + job.title + (factor ? " · " + factor : "") + " — "
    : "";
  const task = variant
    ? L(
        "Which reasoning best explains the issue?",
        "Qual raciocínio explica melhor o problema?",
      )
    : L("What is your next step?", "Qual é o próximo passo?");
  return {
    topic: "path:" + i,
    variant,
    q: [
      heading + u.prompts[variant] + " " + task,
      variant ? u.why : u.answer,
      ...wrong.slice(0, tier),
      variant ? u.answer : u.why,
    ],
  };
}
async function logAnswer(item, correct, extra = {}) {
  if (correct && reviewFor(item.topic)) await saveReflection(item, "", true);
  const result = await api("career", {
    op: "answer",
    hero: heroKey(),
    topic: item.topic || "general",
    variant: item.variant || 0,
    correct,
    ...extra,
  });
  Object.assign(state, result);
  refreshHud();
  progressFeedback();
}
function pathNode(id) {
  const [i, k] = id.split(":").map(Number),
    p = activePack(),
    u = p.units[i],
    topic = "path:" + i;
  if (k === 2) {
    modal(
      u.title,
      `<div class="stack"><strong>${esc(u.prompts[1])}</strong><p>${esc(u.why)}</p>
 <label>${L("In your own words, describe an action and how you would check its effect. Self-assessed, 40–1500 characters.", "Com suas palavras, descreva uma ação e como verificaria seu efeito. Autoavaliação, 40–1500 caracteres.")}<textarea id="fieldNote" rows="5" maxlength="1500">${esc(state.roster.examples[topic] || "")}</textarea></label>
 ${btn("path-note", L("Save example", "Salvar exemplo"), "bookmark", "primary", id)}</div>`,
    );
    return;
  }
  const item = caseRow(p, i, k, k ? 4 : 2),
    choices = randomOrder(item.q.slice(1, -1));
  modal(
    u.title,
    `<div class="stack"><h3>${esc(item.q[0])}</h3>${choices.map((s, n) => `<button class="answer" data-answer="${n}">${esc(s)}</button>`).join("")}<div id="pathAnswer"></div></div>`,
  );
  const buttons = [...dialog.querySelectorAll("[data-answer]")];
  buttons.forEach(
    (el, n) =>
      (el.onclick = async () => {
        buttons.forEach((x) => (x.disabled = true));
        const hit = choices[n] === item.q[1];
        try {
          await logAnswer(item, hit, { stage: k });
          if (!el.isConnected) return;
          buttons[choices.indexOf(item.q[1])].classList.add("right");
          playFX(hit ? "win" : "miss");
          $("#pathAnswer").innerHTML =
            info(item.q.at(-1)) +
            btn(
              "tree",
              L("Back to tree", "Voltar à árvore"),
              "arrow-left",
              "primary",
            );
        } catch (e) {
          fail(e);
        }
      }),
  );
}
async function pathAction(cmd, id) {
  switch (cmd) {
    case "picker":
      return picker();
    case "switch":
      return switchPath(id);
    case "create":
      return mixPath();
    case "roles":
      return applyFilters({
        ...state.profile,
        roles: activePack().roles,
        directGames: false,
      });
    case "node":
      return pathNode(id);
    case "note": {
      const note = $("#fieldNote").value.trim();
      if (note.length < 40)
        throw Error(
          L(
            "Write at least 40 characters.",
            "Escreva pelo menos 40 caracteres.",
          ),
        );
      await logAnswer({ topic: "path:" + id[0] }, true, { stage: 2, note });
      return pathTree();
    }
  }
}
