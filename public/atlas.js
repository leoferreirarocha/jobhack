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
  return `<details class="recs"><summary>${L("Based on your interviews", "Com base nas suas entrevistas")} · ${picks.length}</summary><div class="stack">${picks.map(({ post, role, interviews }) => `<button data-job="${esc(post.id)}"><b>${esc(post.title)} · ${esc(post.company)}</b><small>${L("Recorded interviews", "Entrevistas registradas")} · ${interviews} · ${esc(role)}</small></button>`).join("")}</div></details>`;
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
 <small>${L("Current results and saved jobs. Larger nodes have more listings. Select a company to see its openings.", "Resultados atuais e vagas salvas. Nós maiores têm mais vagas. Selecione uma empresa para ver as oportunidades.")}</small>
 <div class="heading"><strong id="atlasTotal"></strong><div class="actions"><button id="atlasPrev" aria-label="Previous">←</button><button id="atlasNext" aria-label="Next">→</button></div></div>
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
    const groups = [...pool.values()].sort((a, b) => b.length - a.length);
    const batch = groups.slice(page * 7, page * 7 + 7);
    $("#atlasPrev").disabled = !page;
    $("#atlasNext").disabled = (page + 1) * 7 >= groups.length;
    $("#atlasTotal").textContent =
      groups.length +
      L(" companies · ", " empresas · ") +
      size +
      L(" jobs", " vagas") +
      " · " +
      (page + 1) +
      "/" +
      Math.max(1, Math.ceil(groups.length / 7));
    map.replaceChildren();
    jobs.replaceChildren();
    if (!batch.length) {
      map.innerHTML = empty(L("No results", "Nenhum resultado"));
      return;
    }
    const center = [50, 50],
      rings = [
        [],
        [],
        [[50, 80]],
        [
          [20, 22],
          [80, 78],
        ],
        [
          [20, 24],
          [80, 24],
          [50, 82],
        ],
        [
          [20, 22],
          [80, 22],
          [20, 78],
          [80, 78],
        ],
        [
          [19, 22],
          [50, 15],
          [81, 22],
          [20, 78],
          [80, 78],
        ],
        [
          [19, 22],
          [50, 15],
          [81, 22],
          [19, 78],
          [50, 85],
          [81, 78],
        ],
      ];
    const points = [center, ...rings[batch.length]];
    map.innerHTML = `<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">${points
      .slice(1, batch.length)
      .map(([x, y]) => `<line x1="50" y1="50" x2="${x}" y2="${y}"/>`)
      .join("")}</svg>`;
    for (const [i, list] of batch.entries()) {
      const node = document.createElement("button");
      node.className = "planet";
      node.style.left = points[i][0] + "%";
      node.style.top = points[i][1] + "%";
      node.style.setProperty(
        "--weight",
        Math.min(16, Math.log2(list.length) * 4) + "px",
      );
      node.innerHTML = `<b>${list.length}</b><span>${esc(list[0].company)}</span>`;
      node.title = list[0].company;
      node.onclick = () => {
        for (const b of map.querySelectorAll("button"))
          b.setAttribute("aria-pressed", b === node);
        jobs.innerHTML = `<h3>${esc(list[0].company)}</h3>`;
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
  mode.onchange = () => {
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
