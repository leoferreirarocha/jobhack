// Motion follows native scrolling. Never intercept wheel, touch or keyboard navigation.
let cardWatch,
  stopBookMotion = () => {},
  clearReel = () => {};
function revealListings() {
  cardWatch?.disconnect();
  if (!motionOK() || !("IntersectionObserver" in window)) return;
  cardWatch = new IntersectionObserver(
    (entries) => {
      for (const { target, isIntersecting } of entries) {
        if (!isIntersecting) continue;
        target.classList.add("inFrame");
        cardWatch.unobserve(target);
      }
    },
    { rootMargin: "0px 0px -3% 0px" },
  );
  document
    .querySelectorAll("#list .card")
    .forEach((node) => cardWatch.observe(node));
}
function mountScroll() {
  clearReel();
  const board = $(".board"),
    scene = $(".scene");
  if (!board || !scene) return;
  const rail = document.createElement("div");
  rail.className = "scanRail";
  rail.innerHTML = "<i></i>";
  rail.setAttribute("aria-hidden", "true");
  board.querySelector(".search").append(rail);
  const metro = document.createElement("div");
  metro.className = "metro";
  metro.setAttribute("aria-hidden", "true");
  metro.innerHTML = "<i></i><i></i><i></i>";
  if (state.settings.game) scene.append(metro);
  cityLights(scene);
  let frame;
  function update() {
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = 0;
      const y = Math.max(0, window.scrollY);
      const max = Math.max(
        1,
        document.documentElement.scrollHeight - innerHeight,
      );
      board.classList.toggle("reading", board.getBoundingClientRect().top <= 0);
      rail.firstChild.style.transform = "scaleX(" + Math.min(y / max, 1) + ")";
      scene.style.setProperty(
        "--depth",
        motionOK() ? Math.min(y / Math.max(scene.clientHeight, 1), 1) : 0,
      );
    });
  }
  window.addEventListener("scroll", update, { passive: true });
  window.addEventListener("resize", update);
  update();
  clearReel = () => {
    window.removeEventListener("scroll", update);
    window.removeEventListener("resize", update);
    cancelAnimationFrame(frame);
    if (!$("#list")) cardWatch?.disconnect();
  };
}
function bookMotion() {
  const story = $(".brief"),
    bar = $(".briefTabs"),
    header = dialog.querySelector(".top"),
    steps = [...story.querySelectorAll(".chapter")],
    buttons = [...bar.querySelectorAll("button")];
  const quick = $(".mobileTailor");
  let frame,
    active = -1;
  function measure() {
    const h = Math.ceil(header.getBoundingClientRect().height);
    const y = dialog.scrollTop,
      end = dialog.scrollHeight - dialog.clientHeight;
    const cutoff =
      dialog.getBoundingClientRect().top + h + bar.offsetHeight + 52;
    const atEnd = end > 2 && y >= end - 2;
    const selected = steps.indexOf(document.activeElement);
    const focusedAtEnd =
      atEnd &&
      selected >= 0 &&
      steps[selected].getBoundingClientRect().top >= cutoff - 60;
    const step = focusedAtEnd
      ? selected
      : atEnd
        ? steps.length - 1
        : Math.max(
            0,
            steps.findLastIndex((s) => s.getBoundingClientRect().top <= cutoff),
          );
    if (quick)
      quick.hidden =
        story.querySelector(".briefDock .primary").getBoundingClientRect()
          .bottom >
        cutoff - 52;
    story.style.setProperty("--headH", h + "px");
    story.style.setProperty(
      "--read",
      Math.max(0, Math.min(1, y / Math.max(end, 1))),
    );
    story.style.setProperty(
      "--skyY",
      motionOK() ? Math.min(70, y * 0.36) + "px" : "0px",
    );
    if (step !== active) {
      active = step;
      buttons.forEach((el, i) =>
        el.setAttribute("aria-current", i === step ? "step" : "false"),
      );
      steps.forEach((el, i) => el.classList.toggle("readingNow", i === step));
    }
    frame = 0;
  }
  const tick = () => {
    if (!frame) frame = requestAnimationFrame(measure);
  };
  dialog.addEventListener("scroll", tick, { passive: true });
  const resize = new ResizeObserver(tick);
  for (const node of [story, header, dialog]) resize.observe(node);
  measure();
  stopBookMotion = () => {
    dialog.removeEventListener("scroll", tick);
    resize.disconnect();
    cancelAnimationFrame(frame);
    stopBookMotion = () => {};
  };
}
document.getElementById("dialog").addEventListener("close", (e) => {
  if (!e.target.open) stopBookMotion();
});
document.addEventListener("click", (e) => {
  const tools = $(".moreTools[open]");
  if (tools && (!tools.contains(e.target) || e.target.closest("button")))
    tools.open = false;
});
document.addEventListener("keydown", (e) => {
  const tools = $(".moreTools[open]");
  if (tools && !dialog.open && e.key === "Escape") {
    tools.open = false;
    tools.querySelector("summary").focus();
  }
});
