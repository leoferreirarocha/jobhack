// Optional effects share a single audio context and respect the system motion preference.
function motionOK() {
  return (
    !!state?.settings.motion &&
    state.settings.performance === "full" &&
    !matchMedia("(prefers-reduced-motion: reduce)").matches
  );
}
const cues = {
  click: [430, 645],
  book: [660, 990, 1320],
  zone: [370, 555, 740],
  duel: [220, 330, 440, 660],
  hit: [587, 880, 1174],
  miss: [330, 247, 165],
  gear: [523, 784, 1046],
  win: [392, 523, 659, 784, 1046],
  save: [560, 840],
};
function playFX(key) {
  if (!state?.settings.sound || !window.AudioContext) return;
  try {
    context ??= new AudioContext();
    context.resume();
    const tiny = key === "click",
      length = tiny ? 0.056 : 0.21;
    cues[key].forEach((hz, i) => {
      const voice = context.createOscillator(),
        gain = context.createGain(),
        t = context.currentTime + i * (tiny ? 0.026 : 0.068);
      voice.type = key === "miss" ? "triangle" : i === 1 ? "triangle" : "sine";
      voice.frequency.setValueAtTime(hz, t);
      voice.frequency.exponentialRampToValueAtTime(
        hz * (key === "miss" ? 0.61 : 1.008),
        t + length,
      );
      gain.gain.setValueAtTime(0.0001, t);
      gain.gain.exponentialRampToValueAtTime(tiny ? 0.014 : 0.043, t + 0.008);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + length);
      voice.connect(gain);
      gain.connect(context.destination);
      voice.start(t);
      voice.stop(t + length + 0.012);
    });
  } catch {}
}
function sparks(host, x, y, n = 9) {
  if (!motionOK() || !host) return;
  for (let i = 0; i < n; i++) {
    const dot = document.createElement("i");
    dot.className = "burst";
    dot.style.cssText = `left:${x}px;top:${y}px;background:${["#ff55aa", "#ffd477", "#69edc6", "#fff"][i % 4]}`;
    host.append(dot);
    const a = (Math.PI * 2 * i) / n,
      reach = 20 + Math.random() * 65;
    const anim = dot.animate(
      [
        { transform: "scale(1)", opacity: 1 },
        {
          transform: `translate(${Math.cos(a) * reach}px,${Math.sin(a) * reach}px) rotate(180deg) scale(.2)`,
          opacity: 0,
        },
      ],
      { duration: 430 + Math.random() * 270, easing: "ease-out" },
    );
    anim.onfinish = () => dot.remove();
  }
}
document.addEventListener(
  "click",
  (e) => {
    const b = e.target.closest("button");
    if (!b || b.disabled || !state) return;
    const a = b.dataset.action;
    if (
      ["sound", "practice", "equip", "quest"].includes(a) ||
      b.classList.contains("answer")
    )
      return;
    playFX(
      {
        save: "book",
        saveVersion: "save",
        saveCV: "save",
        city: "zone",
        nav: "zone",
      }[a] || "click",
    );
    if (motionOK() && b.animate)
      b.animate([{ scale: ".96" }, { scale: "1.015" }, { scale: "1" }], {
        duration: 235,
        easing: "ease-out",
      });
  },
  true,
);
function afterRender() {
  const scene = $(".scene");
  if (scene && state.settings.game && motionOK()) {
    const sky = document.createElement("div");
    sky.className = "fireflies";
    sky.setAttribute("aria-hidden", "true");
    sky.innerHTML = Array.from(
      { length: 29 },
      (_, i) =>
        `<b style="--i:${i};left:${(i * 31 + 9) % 100}%;top:${(i * 43) % 97}%"></b>`,
    ).join("");
    scene.prepend(sky);
  }
  if (motionOK()) {
    content.animate(
      [
        { opacity: 0.55, transform: "translateY(10px)" },
        { opacity: 1, transform: "none" },
      ],
      { duration: 280, easing: "ease-out" },
    );
    document.querySelectorAll(".card").forEach((node, i) => {
      if (i < 8)
        node.animate(
          [
            { opacity: 0, transform: "translateY(16px)" },
            { opacity: 1, transform: "translateY(0)" },
          ],
          {
            duration: 270,
            delay: 40 * i,
            easing: "ease-out",
            fill: "backwards",
          },
        );
    });
  }
}
let scrollFrame = 0;
function shiftSky() {
  if (scrollFrame || !motionOK() || view !== "explore") return;
  scrollFrame = requestAnimationFrame(() => {
    scrollFrame = 0;
    const scene = $(".scene");
    if (!scene) return;
    const amt = motionOK() ? Math.min(scrollY, 380) : 0;
    scene.style.setProperty("--rise", amt * 0.16 + "px");
    scene.style.setProperty("--fly", amt * 0.44 + "px");
  });
}
window.addEventListener("scroll", shiftSky, { passive: true });
document.addEventListener(
  "pointermove",
  (e) => {
    if (e.pointerType === "touch" || !motionOK()) return;
    const scene = e.target.closest(".scene");
    if (scene)
      scene.style.setProperty(
        "--drift",
        (e.clientX / innerWidth - 0.5) * 18 + "px",
      );
    const card = e.target.closest(".card,.answer,.gearTile");
    if (!card) return;
    const r = card.getBoundingClientRect();
    card.style.setProperty("--x", e.clientX - r.left + "px");
    card.style.setProperty("--y", e.clientY - r.top + "px");
  },
  { passive: true },
);
function relic(key) {
  const art = {
    orbit:
      '<ellipse cx="10" cy="11" rx="9.6" ry="3.3" transform="rotate(-26 10 11)" fill="none" stroke="#6cfff0" stroke-width=".7"/>',
    crown:
      '<path fill="#ffd155" d="M5 0L8 2 10 0 12 2 15 0V4H5Z"/><path fill="#fff5a7" d="M6 3H14V4H6Z"/>',
    wing: '<path fill="#82e8ff" d="M0 7L4 10V16L1 13H3L0 10H2ZM20 7L16 10V16L19 13H17L20 10H18Z"/>',
    nova: '<path fill="#f8e580" d="M2 0L3 3 5 4 3 5 2 8 1 5 0 4 1 3ZM17 0L18 2 20 3 18 4 17 6 16 4 14 3 16 2Z"/>',
    comet:
      '<path fill="#d5a4ff" d="M3 4H6V5H3ZM1 5H4V7H1ZM0 7H2V9H0ZM15 2H18V4H15ZM18 0H20V2H18Z"/><circle cx="10" cy="10" r="9.4" fill="none" stroke="#e59eff" stroke-width=".6"/>',
  };
  return art[key] || "";
}
function inventory() {
  const p = state.progress,
    o = state.settings;
  const items = [
    ["base", L("Classic", "Clássico"), L("Starter", "Inicial")],
    ["orbit", L("Orbit", "Órbita"), L("Bookmark a job", "Marque uma vaga")],
    ["crown", L("Crown", "Coroa"), L("Win a match", "Vença um duelo")],
    ["wing", L("Wings", "Asas"), L("Save a version", "Salve uma versão")],
    [
      "nova",
      L("Nova", "Estrela"),
      L("Printworks mission", "Missão da gráfica"),
    ],
    ["comet", L("Comet", "Cometa"), L("Reach level 3", "Chegue ao nível 3")],
  ];
  modal(
    L("Inventory", "Inventário"),
    `<div class="stack">${experienceBar()}
 <div class="heading"><h3>${L("Pilot accessories", "Acessórios do piloto")}</h3>${badge(p.inventory.length + " / " + items.length)}</div>
 ${collectionSummary()}<div class="gearGrid">${items
   .map(([key, name, hint]) => {
     const ok = p.inventory.includes(key);
     return `<button data-action="equip" data-id="${key}" class="gearTile" aria-pressed="${o.gear === key}" ${ok ? "" : "disabled"}>${avatar({ ...o, gear: key })}<strong>${name}</strong><small>${ok ? (o.gear === key ? L("Equipped", "Equipado") : L("Equip", "Equipar")) : hint}</small></button>`;
   })
   .join("")}</div>
 ${btn("city", L("Explore the city", "Explorar a cidade"), "compass", "primary")}${btn("player", L("Customize character", "Personalizar personagem"), "star")}</div>`,
  );
}
function arena() {
  const p = session,
    enemy = p.boss
      ? ["fox", "owl", "ghost", "bot"][p.tier - 1]
      : ["bot", "owl", "ghost"][p.n],
    done = p.combo;
  return `<div class="duel arena"><div class="scoreHud">
 <div>${esc(state.settings.nickname || L("Pilot", "Piloto"))}<div class="power"><b style="width:${((3 - (p.n - p.score)) * 100) / 3}%"></b></div></div>
 <b>${done ? "×" + done + " COMBO" : "VS"}</b>
 <div>${p.boss ? "BOSS " + p.tier : ["BYTE", "ECHO", "NOVA"][p.n]}<div class="power"><b style="width:${((3 - p.score) * 100) / 3}%"></b></div></div></div>
 <div class="fighters"><div class="heroSprite">${avatar()}</div><strong>0${p.n + 1}<small>/03</small></strong><div class="rival">${avatar({ avatar: enemy, tint: ["cyan", "gold", "violet"][p.n] })}</div></div><div class="strike"></div></div>`;
}
function combat(yes) {
  const a = $(".arena");
  session.combo = yes ? session.combo + 1 : 0;
  playFX(yes ? "hit" : "miss");
  a.classList.add(yes ? "success" : "setback");
  const target = yes ? ".rival" : ".heroSprite";
  const bar = a.querySelectorAll(".power b")[yes ? 1 : 0];
  bar.style.width =
    ((2 - (yes ? session.score : session.n - session.score)) * 100) / 3 + "%";
  a.querySelector(".scoreHud>b").textContent = yes
    ? "×" + session.combo + " COMBO"
    : L("RETRY", "REVER");
  if (!motionOK()) return;
  const el = a.querySelector(target);
  setTimeout(() => {
    if (!el.isConnected) return;
    const pos = el.getBoundingClientRect(),
      host = a.getBoundingClientRect();
    sparks(
      a,
      pos.x + pos.width / 2 - host.x,
      pos.y + pos.height / 2 - host.y,
      18,
    );
    if (state.settings.shake)
      a.animate(
        [
          { translate: "0" },
          { translate: "-3px 1px" },
          { translate: "3px -2px" },
          { translate: "0" },
        ],
        { duration: 165 },
      );
  }, 210);
}
function finale() {
  const yes = session.score === 3;
  playFX(yes ? "win" : "zone");
  const el = $(".medal");
  if (el && yes) sparks(el, el.clientWidth / 2, el.clientHeight / 2, 26);
}
