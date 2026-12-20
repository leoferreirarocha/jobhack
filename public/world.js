// A procedural city. All geometry is local and uses a single WebGL draw per frame.
function expedition() {
  return [
    [
      L("Signal Hill", "Morro do sinal"),
      L(
        "Find a role worth returning to.",
        "Encontre uma vaga que valha rever.",
      ),
      L(
        "Save a search and bookmark a job to light up the signal tower.",
        "Salve uma busca e marque uma vaga para acender a torre.",
      ),
      "scout",
      15,
      ["search", "save"],
      "explore",
    ],
    [
      L("The printworks", "Gráfica central"),
      L("Make the first page count.", "Faça a primeira página valer."),
      L(
        "Tailor a job draft, check the PDF and save a version. Unlock a new look for your pilot.",
        "Adapte um currículo, confira o PDF e salve uma versão para liberar um visual.",
      ),
      "craft",
      30,
      ["draft", "audit", "archive"],
      "cv",
    ],
    [
      L("Sky arena", "Arena celeste"),
      L("Get ready for the next call.", "Prepare-se para a próxima ligação."),
      L(
        "Win a practice match and set a follow-up. No messages are sent.",
        "Vença um treino e marque uma data de retorno. Nenhuma mensagem será enviada.",
      ),
      "ready",
      25,
      ["practice", "follow"],
      "practice",
    ],
  ];
}
function cityPanel() {
  const chapters = expedition(),
    p = state.progress;
  modal(
    L("Career city", "Cidade das carreiras"),
    `<div class="atlas">
 <div class="theatre">
 <div class="heading"><span class="zoneTitle"></span><span>${L("City", "Cidade")} ${growth() + 1}/5 · LV ${p.level}</span></div>
 <canvas id="city3d" tabindex="0" aria-label="${L("3D city. Drag or use arrow keys to rotate.", "Cidade 3D. Arraste ou use as setas para girar.")}"></canvas>
 <div class="mapNodes">${chapters.map(([name, , , ,], i) => `<button data-pin="${i}" title="${esc(name)}" aria-label="${esc(name)}">0${i + 1}</button>`).join("")}</div>
 <div class="mapFoot"><small id="mapTip">${L("Drag to rotate · Scroll to explore", "Arraste para girar · Role para explorar")}</small>
 ${btn("inventory", L("Inventory", "Inventário"), "star", "mapGear")}</div></div>
 <div class="itinerary"><div class="waypoints">${chapters.map((c, i) => `<button data-stop="${i}" aria-label="${esc(c[0])}">0${i + 1}</button>`).join("")}<span>${L("Daily missions", "Missões diárias")}</span></div>
 <div class="chapters" tabindex="0" role="region" aria-label="${L("Mission list", "Lista de missões")}">
 ${chapters
   .map(
     (
       [name, tag, tip, key, points, tasks, dest],
       i,
     ) => `<section data-chapter="${i}">
 <span class="zoneNum">0${i + 1} / 03 · ${p.today.includes(key) ? L("COMPLETE", "CONCLUÍDA") : "+" + points + " XP"}</span>
 <h2>${name}</h2><strong>${tag}</strong><p>${tip}</p>
 <div class="trackDots">${tasks.map((k) => `<b class="${p.today.includes(k) ? "lit" : ""}"></b>`).join("")}</div>
 <div>${tasks.map(questRow).join("")}</div>
 ${btn(dest === "practice" ? "practice" : "nav", [t("Find jobs"), t("Resume"), L("Enter arena", "Entrar na arena")][i], "arrow-right", "primary", dest)}</section>`,
   )
   .join("")}</div></div></div>`,
  );
  const box = $(".chapters"),
    panels = [...box.children],
    tabs = [...dialog.querySelectorAll("[data-stop]")];
  let active = -1;
  const city = $("#city3d");
  const setZone = makeCity(city);
  dialog
    .querySelectorAll("[data-pin]")
    .forEach((pin, i) => (pin.onclick = () => tabs[i].click()));
  const select = (i) => {
    if (active === i) return;
    if (active !== -1) playFX("zone");
    active = i;
    $(".zoneTitle").textContent = "0" + (i + 1) + " / " + chapters[i][0];
    tabs.forEach((b, k) => b.setAttribute("aria-pressed", String(i === k)));
    setZone(i);
  };
  select(0);
  tabs.forEach(
    (b, i) =>
      (b.onclick = () =>
        box.scrollTo({
          top: panels[i].offsetTop,
          behavior: motionOK() ? "smooth" : "instant",
        })),
  );
  box.onscroll = () => {
    const focus = box.scrollTop + box.clientHeight * 0.5;
    select(
      Math.max(
        0,
        panels.findLastIndex((p) => p.offsetTop <= focus),
      ),
    );
  };
  city.onwheel = (e) => {
    if (!e.ctrlKey) {
      box.scrollTop += e.deltaY;
      e.preventDefault();
    }
  };
}
function makeCity(canvas) {
  const gl = canvas.getContext("webgl", {
    antialias: true,
    alpha: true,
    powerPreference: "low-power",
  });
  const fallback = () => {
    canvas.dataset.graphics = "poster";
    $("#mapTip").textContent = L("Scroll to explore", "Role para explorar");
    return () => {};
  };
  if (!gl) return fallback();
  const pins = [...dialog.querySelectorAll("[data-pin]")];
  const completed = expedition().map((c) =>
    state.progress.today.includes(c[3]),
  );
  const vertices = [];
  const color = (hex) =>
    [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  function block(x, y, z, w, h, d, hex, zone = -1, hover = 0) {
    const rgb = color(hex),
      pts = [];
    for (let i = 0; i < 8; i++)
      pts.push([
        x + (i & 1 ? w : -w) / 2,
        y + (i & 2 ? h : -h) / 2,
        z + (i & 4 ? d : -d) / 2,
      ]);
    [
      [2, 3, 7, 6, 1],
      [0, 4, 5, 1, 0.4],
      [4, 6, 7, 5, 0.8],
      [1, 3, 2, 0, 0.65],
      [0, 2, 6, 4, 0.56],
      [5, 7, 3, 1, 0.9],
    ].forEach(([a, b, c, d, k]) => {
      for (const i of [a, b, c, a, c, d])
        vertices.push(...pts[i], ...rgb.map((v) => v * k), zone, hover);
    });
  }
  const stage = growth();
  canvas.dataset.stage = String(stage + 1);
  const lights = ["#58f2ed", "#ff4eac", "#efb858"];
  let seed = 338;
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  block(0, -0.34, 0, 8.3, 0.53, 8.3, "#391453");
  block(0, -0.26, 0, 8.4, 0.075, 8.4, "#e545b7");
  block(0, -0.04, 0, 8.5, 0.12, 8.5, "#36315f");
  for (let x = -4; x <= 4; x++)
    for (let z = -4; z <= 4; z++) {
      if (x === 0 || z === 0 || Math.abs(x) === 4 || Math.abs(z) === 4) {
        block(x, 0.05, z, 0.23, 0.022, 0.23, "#75b7ff");
        continue;
      }
      const district = x < 0 ? 0 : z > 0 ? 1 : 2;
      const peak = (x === -2 && z === -2) || (x === 2 && Math.abs(z) === 2);
      const scaleHeight = rand();
      if (!peak && Math.abs(x * 5 + z * 7) % 5 > stage + 1) {
        block(x, 0.095, z, 0.8, 0.08, 0.8, "#264563");
        block(x, 0.22, z, 0.23, 0.25, 0.23, "#41a58f");
        continue;
      }
      const height = peak
        ? 3.25
        : scaleHeight * (0.78 + stage * 0.27) + 0.2 + stage * 0.06;
      const c = lights[district];
      block(
        x,
        height / 2 + 0.05,
        z,
        0.78,
        height,
        0.78,
        peak ? "#6441ac" : "#373366",
      );
      block(x, height + 0.06, z, 0.83, 0.074, 0.83, c, district);
      block(x, height + 0.14, z, 0.49, 0.09, 0.49, "#8870c8");
      for (let j = 0.28; j < height - 0.1; j += 0.27) {
        block(
          x,
          j,
          z,
          0.79,
          0.06,
          0.79,
          rand() > 0.45 ? c : "#5149a2",
          district,
        );
      }
      if (peak) {
        block(x, height + 0.46, z, 0.06, 0.6, 0.06, c, district);
        block(
          x,
          height + 0.98,
          z,
          0.35,
          0.35,
          0.35,
          completed[district] ? "#fff28d" : c,
          district,
          1,
        );
      }
    }
  if (stage >= 1) {
    for (let i = -3; i <= 3; i++) {
      block(0, 0.39, i, 0.24, 0.09, 0.99, "#62ffff");
      block(0, 0.24, i, 0.12, 0.42, 0.12, "#a376da");
    }
  }
  if (stage >= 2) {
    for (const v of [-3.6, 3.6]) {
      block(v, 1.85, 0, 0.28, 3.7, 0.28, "#ff7ad9");
      block(v, 3.78, 0, 0.58, 0.2, 0.58, "#fffca3");
    }
    block(0, 1.23, 0, 7.3, 0.11, 0.27, "#fea5ff");
  }
  if (stage >= 3) {
    for (let h = 0; h < 6; h++)
      block(
        0,
        1.46 + h * 0.36,
        0,
        1.1 - h * 0.12,
        0.31,
        1.1 - h * 0.12,
        "#a083ee",
      );
    block(0, 3.75, 0, 0.39, 0.39, 0.39, "#ffe077", -1, 1);
  }
  if (stage >= 4) {
    for (let i = 0; i < 32; i++) {
      const a = (i * Math.PI) / 16;
      block(
        2.7 * Math.cos(a),
        4.45,
        2.7 * Math.sin(a),
        0.16,
        0.1,
        0.16,
        i % 2 ? "#ffd973" : "#ff96df",
        -1,
        1,
      );
    }
  }
  for (let i = 0; i < 114; i++)
    block(
      rand() * 12 - 6,
      rand() * 5 - 0.1,
      rand() * 12 - 6,
      0.027,
      0.027,
      0.027,
      i % 2 ? "#efe5ff" : "#ff71c8",
      -1,
      2,
    );
  const program = gl.createProgram();
  function shader(kind, src) {
    const s = gl.createShader(kind);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS))
      throw new Error(gl.getShaderInfoLog(s));
    gl.attachShader(program, s);
    gl.deleteShader(s);
  }
  try {
    shader(
      gl.VERTEX_SHADER,
      `attribute vec3 position,rgb;
 attribute vec2 meta;
 uniform float turn,tilt,ratio,time,zone;
 varying vec3 color;
 void main(){
 vec3 v=position;
 v.y-=1.12;
 if(meta.y>0.0)v.y+=.16*sin(time*2.2+v.x+v.z);
 float a=cos(turn),b=sin(turn);
 vec3 p=vec3(v.x*a-v.z*b,v.y,v.x*b+v.z*a);
 float c=cos(tilt),d=sin(tilt);
 vec3 q=vec3(p.x,p.y*c-p.z*d,p.y*d+p.z*c);
 float s=.148*min(ratio,1.14);
 gl_Position=vec4(q.x*s/ratio,q.y*s,-q.z*.055,1.-q.z*.024);
 float on=1.-step(.3,abs(meta.x-zone));
 float power=meta.x<0.?1.:mix(.45,1.2+.18*sin(time*2.0),on);
 color=rgb*power+max(q.z,0.)*.007;
 }`,
    );
    shader(
      gl.FRAGMENT_SHADER,
      "precision mediump float; varying vec3 color; void main(){gl_FragColor=vec4(color,1.);}",
    );
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return fallback();
  } catch {
    return fallback();
  }
  gl.useProgram(program);
  const buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(vertices), gl.STATIC_DRAW);
  for (const [name, n, offset] of [
    ["position", 3, 0],
    ["rgb", 3, 12],
    ["meta", 2, 24],
  ]) {
    const slot = gl.getAttribLocation(program, name);
    gl.enableVertexAttribArray(slot);
    gl.vertexAttribPointer(slot, n, gl.FLOAT, false, 32, offset);
  }
  const uniforms = Object.fromEntries(
    ["ratio", "turn", "tilt", "zone", "time"].map((k) => [
      k,
      gl.getUniformLocation(program, k),
    ]),
  );
  gl.enable(gl.DEPTH_TEST);
  canvas.dataset.graphics = "webgl";
  let previousFrame = "";
  let angle = 0.74,
    target = angle,
    tilt = 0.52,
    zone = 0,
    drag = null,
    stamp = 0,
    disposed = false,
    frame = 0;
  function draw(t) {
    if (disposed) return;
    if (!canvas.isConnected || !dialog.open) {
      disposed = true;
      gl.deleteBuffer(buf);
      gl.deleteProgram(program);
      gl.getExtension("WEBGL_lose_context")?.loseContext();
      return;
    }
    frame = 0;
    if (motionOK()) frame = requestAnimationFrame(draw);
    if ((frame && t - stamp < 32) || document.hidden) return;
    stamp = t;
    const motion = motionOK();
    angle = motion ? angle + (target - angle) * 0.12 : target;
    const scale = Math.min(devicePixelRatio, motion ? 1.6 : 1);
    const w = Math.max(1, Math.floor(canvas.clientWidth * scale)),
      h = Math.max(1, Math.floor(canvas.clientHeight * scale));
    const tick = [w, h, angle, tilt, zone, motion].join("|");
    if (!motion && previousFrame === tick) return;
    previousFrame = tick;
    if (w !== canvas.width || h !== canvas.height) {
      canvas.width = w;
      canvas.height = h;
    }
    gl.viewport(0, 0, w, h);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const values = {
      turn:
        angle + (motion && !drag?.active ? Math.sin(t * 0.0004) * 0.085 : 0),
      ratio: w / h,
      tilt,
      time: motion ? t * 0.001 : 0,
      zone,
    };
    for (const k in values) gl.uniform1f(uniforms[k], values[k]);
    gl.drawArrays(gl.TRIANGLES, 0, vertices.length / 8);
    const r = values.ratio,
      scale3d = 0.148 * Math.min(r, 1.14),
      si = Math.sin(values.turn),
      co = Math.cos(values.turn);
    [
      [-2, -2],
      [2, 2],
      [2, -2],
    ].forEach(([x, z], i) => {
      const pz = x * si + z * co,
        py = 3.4;
      const depth = 1 - (py * Math.sin(tilt) + pz * Math.cos(tilt)) * 0.024;
      const u = (((x * co - z * si) * scale3d) / r / depth + 1) * 0.5;
      const v =
        (1 - ((py * Math.cos(tilt) - pz * Math.sin(tilt)) * scale3d) / depth) *
        0.5;
      const pin = pins[i];
      pin.style.left = 100 * u + "%";
      pin.style.top = Math.max(14, 100 * v - 4) + "%";
      pin.classList.toggle("lit", i === zone);
      pin.classList.toggle("earned", completed[i]);
    });
  }
  function invalidate() {
    if (!frame && !disposed) frame = requestAnimationFrame(draw);
  }
  const resize = new ResizeObserver(invalidate);
  resize.observe(canvas);
  const detach = new MutationObserver(() => {
    if (!canvas.isConnected || !dialog.open) {
      resize.disconnect();
      detach.disconnect();
      invalidate();
    }
  });
  detach.observe(dialog, {
    childList: true,
    attributes: true,
    attributeFilter: ["open"],
  });
  canvas.onpointerdown = (e) => {
    canvas.setPointerCapture(e.pointerId);
    drag = { active: true, x: e.clientX, y: e.clientY, angle: target, tilt };
  };
  canvas.onpointermove = (e) => {
    if (drag) {
      target = drag.angle + (e.clientX - drag.x) * 0.012;
      tilt = Math.min(
        1,
        Math.max(0.18, drag.tilt + (e.clientY - drag.y) * 0.006),
      );
      invalidate();
      canvas.dataset.moved = "true";
    }
  };
  canvas.onpointerup =
    canvas.onpointercancel =
    canvas.onlostpointercapture =
      () => (drag = null);
  canvas.onkeydown = (e) => {
    if (["ArrowRight", "ArrowLeft"].includes(e.key)) {
      invalidate();
      target += e.key === "ArrowRight" ? 0.3 : -0.3;
      e.preventDefault();
    }
  };
  canvas.addEventListener(
    "webglcontextlost",
    () => {
      if (!disposed && canvas.isConnected) {
        cancelAnimationFrame(frame);
        fallback();
      }
    },
    { once: true },
  );
  draw(0);
  return (i) => {
    zone = i;
    target = [0.74, 2.31, 3.95][i];
    invalidate();
    canvas.dataset.zone = i;
  };
}
