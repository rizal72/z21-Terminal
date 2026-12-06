/* The engine: navigation, reveals, the WebGL rails, the railway line. */
(() => {
  "use strict";

  const params = new URLSearchParams(location.search);
  const still = params.get("still") === "1";
  const reducedQuery = matchMedia("(prefers-reduced-motion: reduce)");
  const reduced = () => reducedQuery.matches;
  if (still) document.body.classList.add("is-still");

  const slides = [...document.querySelectorAll(".slide")];
  const lastIndex = slides.length - 1;
  const canvas = document.querySelector("#gl");
  const motionButton = document.querySelector("#motion");
  const lineTrain = document.querySelector("#line-train");
  const lineName = document.querySelector("#line-name");
  const stationLayer = document.querySelector("#line-stations");
  const video = document.querySelector(".camera-shot video");
  const backdrops = {
    0: document.querySelector("#bg-cover"),
    [lastIndex]: document.querySelector("#bg-arrival"),
  };

  let index = 0;
  let step = 0;
  let paused = false;
  let entering = false;

  /* ---------------------------------------------------------------- WebGL */

  const VERT = "attribute vec2 a; void main(){ gl_Position = vec4(a, 0.0, 1.0); }";
  const FRAG = `
    precision highp float;
    uniform vec2 u_res;
    uniform float u_time;
    uniform float u_tie;
    uniform float u_dim;
    uniform vec2 u_mouse;
    float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
    void main(){
      vec2 p = (gl_FragCoord.xy * 2.0 - u_res) / u_res.y;
      p.x += u_mouse.x * 0.06;
      float horizon = -0.04 + u_mouse.y * 0.02;
      vec3 col = vec3(0.008, 0.009, 0.011);
      vec2 sp = floor(p * 160.0);
      float star = step(0.997, hash(sp)) * smoothstep(horizon, horizon + 0.25, p.y);
      col += star * vec3(0.9, 0.75, 0.45) * 0.55 * u_dim;
      if (p.y < horizon) {
        float z = 1.0 / max(horizon - p.y, 0.001);
        float x = p.x * z;
        float fade = exp(-z * 0.055);
        float rails = 0.0;
        float ties = 0.0;
        float head = 0.0;
        for (int i = 0; i < 2; i++) {
          float cx = (i == 0) ? -1.15 : 1.15;
          float gauge = 0.42;
          rails += smoothstep(0.038, 0.0, abs(abs(x - cx) - gauge));
          float inTrack = 1.0 - smoothstep(gauge + 0.02, gauge + 0.22, abs(x - cx));
          float tie = smoothstep(0.055, 0.0, abs(fract(z * 3.0 + u_tie) - 0.5) - 0.44);
          ties += tie * inTrack;
          float tz = mod(u_time * (4.4 + float(i) * 0.7) + float(i) * 7.0, 18.0) + 1.0;
          head += exp(-abs(z - tz) * 1.4) * smoothstep(0.16, 0.0, abs(abs(x - cx) - gauge));
        }
        float pulse = smoothstep(0.52, 0.48, fract(z * 1.2 + u_time * 1.8));
        vec3 amber = vec3(1.0, 0.58, 0.0);
        vec3 cyan = vec3(0.02, 0.84, 0.63);
        col += rails * amber * (0.45 + pulse * 0.35) * fade * u_dim;
        col += ties * vec3(0.35, 0.38, 0.42) * 0.28 * fade * u_dim;
        col += head * amber * 0.65 * fade * u_dim;
        col += head * cyan * 0.12 * u_dim;
        col += amber * exp(-abs(p.y - horizon) * 38.0) * 0.35 * u_dim;
      }
      col *= 1.0 - 0.35 * dot(p, p);
      gl_FragColor = vec4(col, 1.0);
    }
  `;

  const state = { time: 0, tie: 0, dim: 1, surge: 0 };
  let gl = null;
  let uRes, uTime, uTie, uDim, uMouse;
  let raf = 0;
  let lastNow = 0;
  let mouse = [0, 0];

  function initGL() {
    try {
      gl = canvas.getContext("webgl", { antialias: true, alpha: false });
      if (!gl) return;
      const compile = (type, source) => {
        const s = gl.createShader(type);
        gl.shaderSource(s, source);
        gl.compileShader(s);
        if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
        return s;
      };
      const program = gl.createProgram();
      gl.attachShader(program, compile(gl.VERTEX_SHADER, VERT));
      gl.attachShader(program, compile(gl.FRAGMENT_SHADER, FRAG));
      gl.linkProgram(program);
      if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
      gl.useProgram(program);
      const buffer = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
      const a = gl.getAttribLocation(program, "a");
      gl.enableVertexAttribArray(a);
      gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
      uRes = gl.getUniformLocation(program, "u_res");
      uTime = gl.getUniformLocation(program, "u_time");
      uTie = gl.getUniformLocation(program, "u_tie");
      uDim = gl.getUniformLocation(program, "u_dim");
      uMouse = gl.getUniformLocation(program, "u_mouse");
      resizeGL();
      addEventListener("resize", resizeGL);
      addEventListener("pointermove", (e) => {
        mouse = [(e.clientX / innerWidth) * 2 - 1, -((e.clientY / innerHeight) * 2 - 1)];
      }, { passive: true });
    } catch (err) {
      gl = null;
      console.warn("rails off:", err.message);
    }
  }

  function resizeGL() {
    if (!gl) return;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    canvas.width = Math.floor(innerWidth * dpr);
    canvas.height = Math.floor(innerHeight * dpr);
    gl.viewport(0, 0, canvas.width, canvas.height);
    draw();
  }

  function draw() {
    if (!gl) return;
    gl.uniform2f(uRes, canvas.width, canvas.height);
    gl.uniform1f(uTime, state.time);
    gl.uniform1f(uTie, state.tie);
    gl.uniform1f(uDim, state.dim);
    gl.uniform2f(uMouse, mouse[0], mouse[1]);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  function animating() {
    return !paused && !reduced() && !still;
  }

  function tick(now) {
    const dt = lastNow ? Math.min(0.06, (now - lastNow) / 1000) : 0;
    lastNow = now;
    state.time += dt;
    state.tie += dt * (1.2 + state.surge);
    draw();
    raf = requestAnimationFrame(tick);
  }

  function startRender() {
    cancelAnimationFrame(raf);
    lastNow = 0;
    if (animating()) raf = requestAnimationFrame(tick);
    else draw();
  }

  function surgeRails(direction) {
    if (!animating()) return;
    gsap.killTweensOf(state, "surge");
    state.surge = direction * 2.6;
    gsap.to(state, { surge: 0, duration: 0.8, ease: "power2.out" });
  }

  /* -------------------------------------------------------------- the line */

  function buildLine() {
    slides.forEach((slide, i) => {
      const station = document.createElement("button");
      station.type = "button";
      station.className = "station";
      station.style.left = `calc(34px + (100% - 68px) * ${lastIndex ? i / lastIndex : 0})`;
      station.dataset.num = String(i).padStart(2, "0");
      station.setAttribute("aria-label", `Vai a: ${stationName(slide)}`);
      // A station is an explicit jump, so it is the one click the deck obeys; it lands at step 0.
      station.addEventListener("click", (e) => {
        e.stopPropagation();
        station.blur();
        if (i === index) { step = 0; applyStep(false); return; }
        goSlide(i, i > index ? 1 : -1, true);
      });
      stationLayer.appendChild(station);
    });
  }

  function stationName(slide) {
    return slide.dataset.station || (slide.querySelector(".eyebrow")?.textContent || "").trim();
  }

  function updateLine() {
    const slide = slides[index];
    const max = Math.max(1, reveals(slide).length);
    const pos = Math.min(index + Math.min(0.82, 0.82 * (step / max)), lastIndex);
    const fraction = lastIndex ? pos / lastIndex : 0;
    lineTrain.style.left = `calc(34px + (100% - 68px) * ${fraction})`;
    const name = stationName(slide);
    if (lineName.textContent !== name) lineName.textContent = name;
    [...stationLayer.children].forEach((station, i) => {
      station.classList.toggle("is-done", i < index);
      station.classList.toggle("is-current", i === index);
    });
  }

  /* --------------------------------------------------------------- reveals */

  const reveals = (slide) => [...slide.querySelectorAll("[data-reveal]")];

  function applyStep(animate = true) {
    const slide = slides[index];
    reveals(slide).forEach((el, i) => {
      const show = i < step;
      const was = el.dataset.shown === "1";
      if (show === was) return;
      el.dataset.shown = show ? "1" : "0";
      el.setAttribute("aria-hidden", String(!show));
      gsap.killTweensOf(el);
      const to = {
        autoAlpha: show ? 1 : 0,
        x: show ? 0 : 18,
        filter: show ? "blur(0px)" : "blur(6px)",
        duration: show ? 0.65 : 0.35,
        ease: "power3.inOut",
        overwrite: true,
      };
      if (!animate || reduced() || still) gsap.set(el, to);
      else gsap.to(el, to);
    });
    slide.dataset.step = String(step);
    if (slide.dataset.scene === "motion") {
      if (step === 0) resetCrash();
      else if (entering || step === 1) playCrash();
    }
    entering = false;
    updateLine();
    syncVideo();
  }

  function animateSlideIn() {
    const items = [...slides[index].querySelectorAll(".eyebrow, h1")];
    gsap.killTweensOf(items);
    if (reduced() || still) {
      gsap.set(items, { autoAlpha: 1, x: 0, y: 0, filter: "blur(0px)" });
      return;
    }
    gsap.fromTo(items,
      { autoAlpha: 0, x: 18, y: 0, filter: "blur(8px)" },
      { autoAlpha: 1, x: 0, y: 0, filter: "blur(0px)", duration: 0.7, ease: "power3.inOut", stagger: 0.1, overwrite: true }
    );
  }

  /* ------------------------------------------------------------ the journey */

  function syncBackdrop() {
    const full = index === 0 || index === lastIndex;
    const target = full ? 1 : 0.2;
    if (animating()) gsap.to(state, { dim: target, duration: 0.9, ease: "power2.out", overwrite: true });
    else { state.dim = target; draw(); }
    for (const [slideIndex, el] of Object.entries(backdrops)) {
      if (el) el.classList.toggle("is-on", Number(slideIndex) === index);
    }
    document.body.classList.toggle("is-arrival", index === lastIndex);
  }

  function goSlide(next, direction, fromStart = false) {
    if (next === index || next < 0 || next >= slides.length) return;
    const current = slides[index];
    current.classList.remove("is-active");
    current.classList.add("is-leaving");
    current.setAttribute("aria-hidden", "true");
    setTimeout(() => current.classList.remove("is-leaving"), 700);
    index = next;
    step = direction < 0 && !fromStart ? reveals(slides[index]).length : 0;
    entering = true;
    slides[index].classList.add("is-active");
    slides[index].setAttribute("aria-hidden", "false");
    syncBackdrop();
    applyStep(false);
    animateSlideIn();
    surgeRails(direction);
  }

  function advance(direction) {
    if (direction > 0) {
      if (step < reveals(slides[index]).length) { step += 1; applyStep(); }
      else goSlide(index + 1, 1);
    } else if (step > 0) {
      step -= 1;
      applyStep();
    } else {
      goSlide(index - 1, -1);
    }
  }

  /* --------------------------------------------------------- crash, footage */

  function crashParts() {
    return {
      white: document.querySelector("#train-white"),
      amber: document.querySelector("#train-amber"),
      burst: document.querySelector(".burst"),
    };
  }

  function playCrash() {
    const { white, amber, burst } = crashParts();
    if (!white || !amber || !burst) return;
    gsap.killTweensOf([white, amber, burst]);
    gsap.set(white, { x: 0, y: 0, scale: 1.08, transformOrigin: "50% 50%" });
    gsap.set(amber, { x: -55, y: 24, scale: 1.05, transformOrigin: "50% 50%" });
    gsap.set(burst, { opacity: 0, scale: 0.3, transformOrigin: "50% 50%" });
    if (reduced() || still) {
      gsap.set(white, { x: 136, y: -46, scale: 0.96 });
      gsap.set(amber, { x: 6, y: 13, scale: 0.98 });
      return;
    }
    gsap.timeline()
      .to(white, { x: 131, y: -57, scale: 0.98, duration: 5.2, ease: "none" }, 0)
      .to(amber, { x: 0, y: 0, scale: 1, duration: 5.2, ease: "none" }, 0)
      .to(burst, { opacity: 1, scale: 1.15, duration: 0.16, ease: "power2.out" })
      .to(burst, { opacity: 0, duration: 0.7, ease: "power2.in" }, "+=.1")
      .to(white, { x: 136, y: -46, scale: 0.96, duration: 0.8, ease: "power2.out" }, "-=.55")
      .to(amber, { x: 6, y: 13, scale: 0.98, duration: 0.8, ease: "power2.out" }, "<");
  }

  function resetCrash() {
    const { white, amber, burst } = crashParts();
    if (white) gsap.set(white, { x: 0, y: 0, scale: 1 });
    if (amber) gsap.set(amber, { x: 0, y: 0, scale: 1 });
    if (burst) gsap.set(burst, { opacity: 0, scale: 1 });
  }

  const SEG_START = 3.6;
  const SEG_END = 7.3;

  function videoShown() {
    return slides[index].dataset.scene === "yolo" && step >= 3;
  }

  function syncVideo() {
    if (!video) return;
    if (videoShown() && animating()) {
      if (video.currentTime < SEG_START - 0.05 || video.currentTime >= SEG_END - 0.06) {
        try { video.currentTime = SEG_START; } catch (err) { /* not seekable yet */ }
      }
      if (video.paused) video.play().catch(() => {});
    } else {
      if (!video.paused) video.pause();
      if (still && video.readyState >= 1) {
        try { video.currentTime = 6.5; } catch (err) { /* not seekable yet */ }
      }
    }
  }

  if (video) {
    video.addEventListener("loadedmetadata", () => {
      if (still) {
        try { video.currentTime = 6.5; } catch (err) { /* nothing yet */ }
      }
    });
    video.addEventListener("timeupdate", () => {
      if (!animating()) return;
      if (video.currentTime >= SEG_END - 0.04) {
        try { video.currentTime = SEG_START; } catch (err) { /* ignore */ }
      }
    });
    video.addEventListener("ended", () => {
      try { video.currentTime = SEG_START; } catch (err) { /* ignore */ }
      if (videoShown() && animating()) video.play().catch(() => {});
    });
  }

  /* ----------------------------------------------------- SMIL, keyboard, pause */

  function syncSmil() {
    document.querySelectorAll(".scene svg").forEach((svg) => {
      if (typeof svg.pauseAnimations !== "function") return;
      if (paused || reduced() || still) svg.pauseAnimations();
      else svg.unpauseAnimations();
    });
  }

  addEventListener("keydown", (e) => {
    if (["ArrowRight", "PageDown"].includes(e.key)) { e.preventDefault(); advance(1); }
    if (["ArrowLeft", "PageUp"].includes(e.key)) { e.preventDefault(); advance(-1); }
    if (e.key === "p" || e.key === "P") { motionButton.click(); }
  });

  motionButton.addEventListener("click", () => {
    paused = !paused;
    motionButton.textContent = paused ? "Riprendi" : "Pausa";
    startRender();
    syncSmil();
    syncVideo();
  });

  reducedQuery.addEventListener("change", () => {
    applyStep(false);
    animateSlideIn();
    syncBackdrop();
    startRender();
    syncSmil();
    syncVideo();
  });

  /* ------------------------------------------------------------------ boot */

  buildLine();
  initGL();
  gsap.set("[data-reveal]", { autoAlpha: 0, x: 18, filter: "blur(6px)" });
  slides[0].classList.add("is-active");
  syncBackdrop();
  applyStep(false);
  animateSlideIn();
  startRender();
  syncSmil();

  const wantedSlide = Number(params.get("slide"));
  if (Number.isInteger(wantedSlide) && wantedSlide > 0 && wantedSlide < slides.length) goSlide(wantedSlide, 1);
  const wantedStep = Number(params.get("step"));
  if (Number.isInteger(wantedStep) && wantedStep > 0) {
    step = Math.min(wantedStep, reveals(slides[index]).length);
    applyStep(false);
  }
})();
