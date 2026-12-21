// Company constellation. Position encodes rank and volume, never invented coordinates.
function atlasLink() {
  return btn(
    "atlas-open",
    L("Company map", "Mapa de empresas"),
    "map-pin",
    "text",
  );
}
function recommendations() {
  const picks = (result.recommended || [])
    .map((r) => ({ ...r, post: result.items.find((j) => j.id === r.id) }))
    .filter((r) => r.post);
  if (!picks.length) return "";
  return `<details class="recs"><summary>${L("Titles similar to previous interviews", "Cargos parecidos com entrevistas anteriores")} · ${picks.length}</summary><div class="stack">${picks.map(({ post, role, interviews, since, until }) => `<button data-job="${esc(post.id)}"><b>${esc(post.title)} · ${esc(post.company)}</b><small>${L("Recorded interviews", "Entrevistas registradas")} · ${interviews} · ${esc(since)} – ${esc(until)} · ${esc(role)}</small></button>`).join("")}</div></details>`;
}
function atlasAction() {
  const items = [
    ...new Map(
      [...result.items, ...tracked.items].map((j) => [j.id, j]),
    ).values(),
  ];
  modal(
    L("Company map", "Mapa de empresas"),
    `<section class="employerAtlas stack">
 <div class="grid"><label>${L("Company, location or role", "Empresa, local ou cargo")}<input id="atlasFilter" type="search"></label><label>${t("Work model")}<select id="atlasMode"><option value="">${t("All")}</option>${options(modes)}</select></label></div>
 <small>${L("Current results and saved jobs. Select a company to see its openings.", "Resultados atuais e vagas salvas. Selecione uma empresa para ver as oportunidades.")}</small>
 <label>${t("Sort")}<select id="atlasOrder"><option value="volume">${L("Most openings", "Mais vagas")}</option><option value="name">A–Z</option><option value="date">${L("Latest posting", "Última vaga")}</option><option value="fit">${L("Textual fit", "Aderência textual")}</option></select></label><div class="heading"><strong id="atlasTotal"></strong><div class="actions"><button id="atlasPrev" aria-label="${L("Previous", "Anterior")}">←</button><button id="atlasNext" aria-label="${L("Next", "Próxima")}">→</button></div></div>
 <div class="constellation"></div><div class="atlasJobs"></div></section>`,
  );
  const search = $("#atlasFilter"),
    mode = $("#atlasMode"),
    map = $(".constellation"),
    jobs = $(".atlasJobs");
  let page = 0;
  const fold = (s) => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
  const draw = () => {
    const pool = new Map(),
      filter = fold(search.value);
    let size = 0;
    for (const j of items) {
      if (
        (mode.value && mode.value !== j.mode) ||
        !fold([j.company, j.title, j.location].join(" ")).includes(filter)
      )
        continue;
      const id = fold(j.company.trim());
      if (!pool.has(id)) pool.set(id, []);
      pool.get(id).push(j);
      size++;
    }
    const order = $("#atlasOrder").value;
    const key = (list) =>
      order === "date"
        ? list.reduce(
            (n, j) => Math.max(n, Date.parse(j.date || j.firstSeen) || 0),
            0,
          )
        : order === "fit"
          ? list.reduce((n, j) => Math.max(n, j.score ?? -1), -1)
          : list.length;
    const groups = [...pool.values()].sort(
      (a, b) =>
        (order === "name" ? 0 : key(b) - key(a)) ||
        a[0].company.localeCompare(b[0].company),
    );
    const batch = groups.slice(page * 25, page * 25 + 25);
    $("#atlasPrev").disabled = !page;
    $("#atlasNext").disabled = (page + 1) * 25 >= groups.length;
    $("#atlasTotal").textContent =
      groups.length +
      L(" companies · ", " empresas · ") +
      size +
      L(" jobs", " vagas") +
      " · " +
      (page + 1) +
      "/" +
      Math.max(1, Math.ceil(groups.length / 25));
    map.replaceChildren();
    jobs.replaceChildren();
    if (!batch.length) {
      map.innerHTML = empty(L("No results", "Nenhum resultado"));
      return;
    }
    map.classList.add("directory");
    for (const [i, list] of batch.entries()) {
      const node = document.createElement("button");
      node.className = "planet";
      node.innerHTML = `<b>${list.length}</b><span>${esc(list[0].company)}</span><small>${list.some((j) => j.score != null) ? Math.max(...list.map((j) => j.score || 0)) : "—"}${list.some((j) => j.score != null) ? "%" : ""}</small>`;
      node.title = list[0].company;
      node.onclick = () => {
        for (const b of map.querySelectorAll("button"))
          b.setAttribute("aria-pressed", b === node);
        const dates = list
          .map((j) => j.date || j.firstSeen)
          .filter(Boolean)
          .sort();
        const latest = dates.at(-1);
        jobs.innerHTML = `<h3>${esc(list[0].company)}</h3>${latest ? `<small>${L("Latest listing or discovery", "Última vaga ou descoberta")} · ${esc(latest.slice(0, 10))}</small>` : ""}${companyTrail(list[0].company)}`;
        let shown = 0;
        const more = document.createElement("button");
        more.textContent = L("More jobs", "Mais vagas");
        function append() {
          more.remove();
          jobs.insertAdjacentHTML(
            "beforeend",
            list
              .slice(shown, shown + 25)
              .map(
                (j) =>
                  `<button data-job="${esc(j.id)}"><span>${esc(j.title)}<small>${esc(j.location)} · ${esc(labelOf(j.mode))} ${esc(labelOf(j.status || ""))}</small></span><b>${j.score == null ? "—" : j.score + "%"}</b></button>`,
              )
              .join(""),
          );
          shown += 25;
          if (shown < list.length) jobs.append(more);
        }
        more.onclick = append;
        append();
      };
      map.append(node);
      if (!i) node.onclick();
    }
  };
  let timer;
  search.oninput = () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      if (map.isConnected) {
        page = 0;
        draw();
      }
    }, 130);
  };
  $("#atlasOrder").onchange = mode.onchange = () => {
    page = 0;
    draw();
  };
  $("#atlasPrev").onclick = () => {
    page--;
    draw();
  };
  $("#atlasNext").onclick = () => {
    page++;
    draw();
  };
  draw();
}
