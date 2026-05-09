(() => {
  const prefersReduced =
    window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Page reveal (keep it lightweight to avoid flashes)
  try {
    if (!document.documentElement.classList.contains("ss-mounted")) {
      requestAnimationFrame(() => document.documentElement.classList.add("ss-mounted"));
    }
  } catch {}

  const canHover =
    window.matchMedia &&
    window.matchMedia("(hover: hover) and (pointer: fine)").matches;

  if (canHover && !prefersReduced) {
    let pointerRaf = null;
    let pointerX = 50;
    let pointerY = 35;

    window.addEventListener("pointermove", (event) => {
      pointerX = (event.clientX / Math.max(1, window.innerWidth)) * 100;
      pointerY = (event.clientY / Math.max(1, window.innerHeight)) * 100;
      if (!pointerRaf) {
        pointerRaf = requestAnimationFrame(() => {
          document.documentElement.style.setProperty("--ss-pointer-x", pointerX.toFixed(2));
          document.documentElement.style.setProperty("--ss-pointer-y", pointerY.toFixed(2));
          pointerRaf = null;
        });
      }
    });

    const cards = Array.from(document.querySelectorAll(".ss-card-hover, .ss-hero"));
    for (const card of cards) {
      card.addEventListener("pointermove", (event) => {
        const rect = card.getBoundingClientRect();
        const x = (event.clientX - rect.left) / rect.width;
        const y = (event.clientY - rect.top) / rect.height;
        const rx = (0.5 - y) * 5;
        const ry = (x - 0.5) * 7;
        card.style.setProperty("--rx", `${rx.toFixed(2)}deg`);
        card.style.setProperty("--ry", `${ry.toFixed(2)}deg`);
        card.style.setProperty("--mx", `${(x * 100).toFixed(1)}%`);
        card.style.setProperty("--my", `${(y * 100).toFixed(1)}%`);
      });
      card.addEventListener("pointerleave", () => {
        card.style.setProperty("--rx", "0deg");
        card.style.setProperty("--ry", "0deg");
        card.style.setProperty("--mx", "50%");
        card.style.setProperty("--my", "0%");
      });
    }

    const magnetic = Array.from(document.querySelectorAll(".ss-magnetic, .btn"));
    for (const item of magnetic) {
      item.addEventListener("pointermove", (event) => {
        const rect = item.getBoundingClientRect();
        const x = event.clientX - rect.left - rect.width / 2;
        const y = event.clientY - rect.top - rect.height / 2;
        item.style.transform = `translate(${(x * 0.08).toFixed(1)}px, ${(y * 0.10).toFixed(1)}px) translateY(-2px)`;
      });
      item.addEventListener("pointerleave", () => {
        item.style.transform = "";
      });
    }
  }

  if (!prefersReduced) {
    const revealItems = Array.from(document.querySelectorAll(".ss-reveal"));
    if ("IntersectionObserver" in window) {
      const observer = new IntersectionObserver(
        (entries) => {
          for (const entry of entries) {
            if (entry.isIntersecting) {
              entry.target.classList.add("ss-in");
              observer.unobserve(entry.target);
            }
          }
        },
        { threshold: 0.14, rootMargin: "0px 0px -8% 0px" }
      );
      revealItems.forEach((item, index) => {
        item.style.transitionDelay = `${Math.min(index * 55, 280)}ms`;
        observer.observe(item);
      });
    } else {
      revealItems.forEach((item) => item.classList.add("ss-in"));
    }

    let scrollRaf = null;
    const updateScroll = () => {
      const y = window.scrollY;
      document.documentElement.style.setProperty("--ss-scroll-x-a", `${(y * 0.05).toFixed(1)}px`);
      document.documentElement.style.setProperty("--ss-scroll-y-a", `${(y * -0.08).toFixed(1)}px`);
      document.documentElement.style.setProperty("--ss-scroll-x-b", `${(y * -0.04).toFixed(1)}px`);
      document.documentElement.style.setProperty("--ss-scroll-y-b", `${(y * 0.05).toFixed(1)}px`);
      document.documentElement.style.setProperty("--ss-scroll-cinema", `${(y * -0.015).toFixed(1)}px`);
      scrollRaf = null;
    };
    window.addEventListener(
      "scroll",
      () => {
        if (!scrollRaf) scrollRaf = requestAnimationFrame(updateScroll);
      },
      { passive: true }
    );
    updateScroll();
  }

  // Note: View Transitions navigation interception is intentionally disabled.
  // It can cause flashes/lag on slower networks because initial paint waits on JS.

  if (prefersReduced) return;

  const canvas = document.getElementById("ssParticles");
  if (!canvas) return;
  const ctx = canvas.getContext("2d", { alpha: true });
  if (!ctx) return;

  let width = 0;
  let height = 0;
  let dpr = 1;
  let particles = [];
  let raf = null;

  function resize() {
    const rect = canvas.getBoundingClientRect();
    dpr = Math.max(1, Math.min(2, window.devicePixelRatio || 1));
    width = Math.max(1, Math.floor(rect.width));
    height = Math.max(1, Math.floor(rect.height));
    canvas.width = Math.floor(width * dpr);
    canvas.height = Math.floor(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function rand(min, max) {
    return min + Math.random() * (max - min);
  }

  function makeParticle() {
    const speed = rand(0.10, 0.46);
    const angle = rand(0, Math.PI * 2);
    const size = rand(0.7, 2.4);
    const alpha = rand(0.07, 0.24);
    const palette = [
      [139, 108, 255],
      [34, 211, 238],
      [52, 211, 153],
    ];
    const color = palette[Math.floor(rand(0, palette.length))];
    return {
      x: rand(0, width),
      y: rand(0, height),
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed,
      r: size,
      a: alpha,
      c: color,
    };
  }

  function resetParticles() {
    // Lower density for smoother performance on low-end devices
    const target = Math.max(30, Math.min(78, Math.floor((width * height) / 26000)));
    particles = Array.from({ length: target }, makeParticle);
  }

  function draw() {
    ctx.clearRect(0, 0, width, height);

    // soft dots
    for (const p of particles) {
      p.x += p.vx;
      p.y += p.vy;
      if (p.x < -20) p.x = width + 20;
      if (p.x > width + 20) p.x = -20;
      if (p.y < -20) p.y = height + 20;
      if (p.y > height + 20) p.y = -20;

      ctx.beginPath();
      ctx.fillStyle = `rgba(${p.c[0]}, ${p.c[1]}, ${p.c[2]}, ${p.a})`;
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.lineWidth = 1;
    for (let i = 0; i < particles.length; i += 1) {
      for (let j = i + 1; j < particles.length; j += 1) {
        const a = particles[i];
        const b = particles[j];
        const dx = a.x - b.x;
        const dy = a.y - b.y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < 118) {
          const alpha = (1 - dist / 118) * 0.08;
          ctx.strokeStyle = `rgba(190, 225, 255, ${alpha})`;
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(b.x, b.y);
          ctx.stroke();
        }
      }
    }

    raf = requestAnimationFrame(draw);
  }

  const ro = new ResizeObserver(() => {
    resize();
    resetParticles();
  });
  ro.observe(canvas);

  resize();
  resetParticles();
  raf = requestAnimationFrame(draw);

  // Pause when tab is hidden
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      if (raf) cancelAnimationFrame(raf);
      raf = null;
    } else if (!raf) {
      raf = requestAnimationFrame(draw);
    }
  });
})();
