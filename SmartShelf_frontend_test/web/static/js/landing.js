(() => {
  const root = document.documentElement;
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const mobile = matchMedia("(max-width: 760px)").matches;

  // Title: split into letters for the staggered reveal
  const title = document.querySelector(".title");
  title.innerHTML = [...title.textContent].map((c, i) =>
    `<span class="ch" style="--i:${i}" aria-hidden="true">${c}</span>`).join("");

  // Admin portal lives on the Streamlit port of the same machine

  // Scroll-driven progress for hero curtain and card flips (reversible)
  const hero = document.getElementById("hero");
  const shelf = document.getElementById("shelf");
  const cards = [...document.querySelectorAll(".card")];
  const progress = el => {
    const r = el.getBoundingClientRect();
    return Math.min(1, Math.max(0, -r.top / (r.height - innerHeight)));
  };
  const ease = t => 1 - Math.pow(1 - t, 3);
  let ticking = false;
  function onScroll() {
    root.style.setProperty("--p", progress(hero).toFixed(4));
    const s = progress(shelf);
    cards.forEach((card, i) => {
      const t = reduce ? 1 : Math.min(1, Math.max(0, (s - i * 0.14) / 0.32));
      card.style.setProperty("--f", ease(t).toFixed(4));
      card.style.setProperty("--lift", Math.sin(t * Math.PI).toFixed(3));
    });
    ticking = false;
  }
  addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  onScroll();

  // Gentle mouse parallax on desktop
  if (!reduce && !mobile) {
    addEventListener("pointermove", e => {
      root.style.setProperty("--mx", (e.clientX / innerWidth - 0.5).toFixed(3));
      root.style.setProperty("--my", (e.clientY / innerHeight - 0.5).toFixed(3));
    }, { passive: true });
  }

  // Curtain transition into the shop
  const curtain = document.querySelector(".curtain");
  document.querySelectorAll("[data-curtain]").forEach(a => a.addEventListener("click", e => {
    e.preventDefault();
    curtain.classList.add("closing");
    setTimeout(() => location.href = a.href, reduce ? 400 : 950);
  }));
  addEventListener("pageshow", () => curtain.classList.remove("closing")); // back button

  // Starfield + drifting gold dust, capped for laptop CPU headroom
  const cv = document.getElementById("stars"), ctx = cv.getContext("2d");
  let W, H, stars = [];
  const dpr = Math.min(devicePixelRatio || 1, 2);
  function resize() {
    W = cv.width = innerWidth * dpr; H = cv.height = innerHeight * dpr;
    const n = mobile ? 70 : 130;
    stars = Array.from({ length: n }, (_, i) => ({
      x: Math.random() * W, y: Math.random() * H, r: (Math.random() * 1.1 + 0.3) * dpr,
      tw: Math.random() * 6.28, dust: i < n * 0.15, v: (Math.random() * 0.15 + 0.05) * dpr
    }));
  }
  function draw(t) {
    ctx.clearRect(0, 0, W, H);
    for (const s of stars) {
      if (s.dust && !reduce) { s.y -= s.v; s.x += Math.sin(t / 3000 + s.tw) * 0.1; if (s.y < -5) s.y = H + 5; }
      const a = reduce ? 0.7 : 0.45 + 0.4 * Math.sin(t / 900 + s.tw);
      ctx.fillStyle = s.dust ? `rgba(196,161,132,${a * 0.8})` : `rgba(245,230,216,${a})`;
      ctx.beginPath(); ctx.arc(s.x, s.y, s.dust ? s.r * 1.6 : s.r, 0, 6.28); ctx.fill();
    }
  }
  let last = 0, running = true;
  function loop(t) {
    if (!running) return;
    if (t - last > 33) { draw(t); last = t; }   // ~30 fps is plenty
    requestAnimationFrame(loop);
  }
  resize(); addEventListener("resize", resize);
  if (reduce) draw(0); else requestAnimationFrame(loop);
  document.addEventListener("visibilitychange", () => {
    running = !document.hidden && !reduce;
    if (running) requestAnimationFrame(loop);
  });
})();
