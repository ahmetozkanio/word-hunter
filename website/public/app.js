// Word stream (from the app's launch screen), spaced repetition chart, entrance effect,
// language menu, and Google Analytics that loads only after the visitor allows it.
(() => {
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)");

  /* ---------- Launch-screen word stream (LaunchWordStreamView.swift) ---------- */
  const canvas = document.querySelector(".word-stream");
  if (canvas && canvas.getContext) {
    const words = ["hello", "merhaba", "bonjour", "hola", "ciao", "こんにちは", "안녕", "مرحبا",
      "hallo", "olá", "你好", "γεια", "नमस्ते", "hej", "привет", "jambo"];
    const blue = "rgb(125, 184, 222)";   // 0.49, 0.72, 0.87
    const orange = "rgb(240, 153, 84)";  // 0.94, 0.60, 0.33
    const ctx = canvas.getContext("2d");
    let rows = [], width = 0, height = 0, start = performance.now(), frame = 0, visible = true, last = 0;

    const layout = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = canvas.clientWidth; height = canvas.clientHeight;
      canvas.width = Math.round(width * dpr); canvas.height = Math.round(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const scale = width < 600 ? 0.9 : width < 1000 ? 1.1 : 1.35;
      rows = Array.from({ length: 8 }, (_, row) => {
        const size = (20 + (row % 3) * 5) * scale;
        const font = `500 ${size}px -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, "Hiragino Sans", "PingFang SC", "Noto Sans", sans-serif`;
        ctx.font = font;
        const items = Array.from({ length: 7 }, (_, index) => {
          const text = words[(row * 3 + index) % words.length];
          return { text, color: index % 3 === 0 ? orange : blue, width: ctx.measureText(text).width + 32 * scale };
        });
        return { font, items, period: items.reduce((sum, item) => sum + item.width, 0),
          speed: (26 + (row % 3) * 5) * scale, offset: row * 83 * scale, dir: row % 2 === 0 ? -1 : 1 };
      });
    };

    const draw = (now) => {
      const elapsed = reduceMotion.matches ? 0 : (now - start) / 1000;
      ctx.clearRect(0, 0, width, height);
      ctx.globalAlpha = 0.34;
      ctx.textBaseline = "middle";
      ctx.textAlign = "left";
      ctx.direction = "ltr";
      rows.forEach((row, index) => {
        ctx.font = row.font;
        const phase = (elapsed * row.speed + row.offset) % row.period;
        const y = height * (index + 0.5) / 8;
        for (let cycle = -1; cycle <= Math.ceil(width / row.period); cycle++) {
          let x = cycle * row.period + phase * row.dir;
          for (const item of row.items) {
            ctx.fillStyle = item.color;
            ctx.fillText(item.text, x, y);
            x += item.width;
          }
        }
      });
    };

    const tick = (now) => {
      frame = 0;
      if (!visible || document.hidden || reduceMotion.matches) return;
      if (now - last >= 1000 / 30) { last = now; draw(now); } // 30 fps, as in the app
      frame = requestAnimationFrame(tick);
    };
    const run = () => {
      cancelAnimationFrame(frame);
      draw(performance.now());
      if (visible && !document.hidden && !reduceMotion.matches) frame = requestAnimationFrame(tick);
    };

    layout(); run();
    new ResizeObserver(() => { layout(); draw(performance.now()); }).observe(canvas);
    if ("IntersectionObserver" in window) {
      const streamObserver = new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; run(); });
      streamObserver.observe(canvas);
    }
    document.addEventListener("visibilitychange", run);
    reduceMotion.addEventListener?.("change", run);
  }

  /* ---------- Spaced repetition chart (OnboardingRepetitionPreview.swift) ---------- */
  const section = document.querySelector(".sr");
  if (section) {
    const clip = section.querySelector("#sr-reveal rect");
    const ring = section.querySelector(".sr-ring");
    const legend = [...section.querySelectorAll(".sr-legend li")];
    const steps = [...section.querySelectorAll(".tl li")];
    const positions = [60, 64, 115, 169, 222, 274, 336, 417];
    const colors = ["#8e8e93", "#ff3b30", "#ff9500", "#ffcc00", "#00c7be", "#30b0c7", "#34c759"];
    const duration = 9000, opening = 250 / duration, levels = 7;
    let raf = 0, startedAt = 0, holdTimer = 0, inView = false;

    // Same pacing as OnboardingIntroPlayback.repetitionRevealProgress: a short first beat, then even steps.
    const reveal = (t) => t < opening ? t / opening / levels
      : (1 + (t - opening) / (1 - opening) * (levels - 1)) / levels;

    const render = (progress) => {
      const level = Math.min(levels - 1, Math.max(0, Math.floor(progress * levels)));
      const fraction = Math.min(1, progress * levels - level);
      const x = positions[level] + (positions[level + 1] - positions[level]) * fraction;
      clip.setAttribute("width", progress >= 1 ? 417 : x);
      ring.style.opacity = level > 0 ? 1 : 0;
      ring.setAttribute("cx", positions[level]);
      ring.style.stroke = colors[level];
      legend.forEach((item, i) => { item.classList.toggle("on", i <= level); item.classList.toggle("now", i === level && progress < 1); });
      steps.forEach((item, i) => { item.classList.toggle("on", i <= level); item.classList.toggle("now", i === level); });
    };

    const showAll = () => { section.classList.remove("playing"); render(1); steps.forEach((s) => s.classList.remove("now")); };

    const frame = (now) => {
      const t = Math.min(1, (now - startedAt) / duration);
      render(reveal(t));
      if (t < 1) raf = requestAnimationFrame(frame);
      else holdTimer = setTimeout(() => { if (inView && !document.hidden) play(); }, 3000);
    };
    const play = () => {
      cancelAnimationFrame(raf); clearTimeout(holdTimer);
      if (reduceMotion.matches) return showAll();
      section.classList.add("playing");
      startedAt = performance.now();
      raf = requestAnimationFrame(frame);
    };
    const stop = () => { cancelAnimationFrame(raf); clearTimeout(holdTimer); };

    showAll();
    if ("IntersectionObserver" in window && !reduceMotion.matches) {
      const chartObserver = new IntersectionObserver(([entry]) => {
        inView = entry.isIntersecting;
        if (inView) play(); else { stop(); showAll(); }
      }, { threshold: 0.35 });
      chartObserver.observe(section.querySelector(".sr-grid"));
      document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); else if (inView) play(); });
    }
  }

  /* ---------- Entrance effect ---------- */
  const targets = document.querySelectorAll(".step-list li, .mac, .sr-card, .feature, .mini, .closing-card");
  if ("IntersectionObserver" in window && !reduceMotion.matches) {
    const revealObserver = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          entry.target.classList.add("in");
          revealObserver.unobserve(entry.target);
        }
      }
    }, { rootMargin: "0px 0px -8% 0px" });
    targets.forEach((el) => { el.classList.add("reveal"); revealObserver.observe(el); });
  }

  /* ---------- Language menu: close on outside click or Escape ---------- */
  const menu = document.querySelector(".lang-menu");
  if (menu) {
    document.addEventListener("click", (event) => { if (menu.open && !menu.contains(event.target)) menu.open = false; });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && menu.open) { menu.open = false; menu.querySelector("summary").focus(); }
    });
  }

  /* ---------- GA4: set by prepare.py --ga-id. Empty means analytics are off and no banner. ---------- */
  const gaId = document.querySelector('meta[name="wh-ga-id"]')?.content.trim();
  if (!gaId) return;

  const KEY = "wh-analytics-consent";
  const banner = document.getElementById("consent");
  const reopen = document.querySelector("[data-consent-open]");
  let loaded = false;

  const store = (value) => { try { localStorage.setItem(KEY, value); } catch { /* private mode */ } };
  const read = () => { try { return localStorage.getItem(KEY); } catch { return null; } };

  function loadAnalytics() {
    if (loaded) return;
    loaded = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function gtag() { window.dataLayer.push(arguments); };
    window.gtag("js", new Date());
    window.gtag("config", gaId, { anonymize_ip: true });
    const script = document.createElement("script");
    script.async = true;
    script.src = `https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(gaId)}`;
    document.head.appendChild(script);
  }

  function choose(value) {
    store(value);
    banner.hidden = true;
    if (value === "granted") loadAnalytics();
    else if (loaded) location.reload(); // drop the already-loaded tag
  }

  banner.addEventListener("click", (event) => {
    const value = event.target.closest("[data-consent]")?.dataset.consent;
    if (value) choose(value);
  });
  if (reopen) {
    reopen.hidden = false;
    reopen.addEventListener("click", () => { banner.hidden = false; });
  }

  const saved = read();
  if (saved === "granted") loadAnalytics();
  else if (saved !== "denied") banner.hidden = false;
})();
