/* Coding Key LLP — site interactions (no dependencies) */
(function () {
  "use strict";
  document.documentElement.classList.remove("no-js");
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- Nav: mobile toggle ---------- */
  var nav = document.querySelector(".nav");
  var toggle = document.querySelector(".nav-toggle");
  function closeMenu() {
    if (!nav) return;
    nav.classList.remove("is-open");
    document.body.style.removeProperty("overflow");
    if (toggle) { toggle.setAttribute("aria-expanded", "false"); toggle.setAttribute("aria-label", "Open menu"); }
  }
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
      if (open) document.body.style.setProperty("overflow", "hidden");
      else document.body.style.removeProperty("overflow");
    });
    nav.querySelectorAll(".nav-links a").forEach(function (a) { a.addEventListener("click", closeMenu); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") closeMenu(); });
    window.addEventListener("resize", function () { if (window.innerWidth > 960) closeMenu(); });
  }

  /* ---------- Reveal on scroll ---------- */
  var reveals = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window && !reduceMotion) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add("is-in"); io.unobserve(en.target); }
      });
    }, { rootMargin: "0px 0px -6% 0px", threshold: 0.06 });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add("is-in"); });
  }

  /* ---------- Theme toggle (light / dark) ---------- */
  var root = document.documentElement;
  var themeBtn = document.querySelector(".theme-toggle");
  function currentTheme() { return root.getAttribute("data-theme") === "dark" ? "dark" : "light"; }
  function labelThemeBtn() {
    if (themeBtn) themeBtn.setAttribute("aria-label", currentTheme() === "dark" ? "Switch to light mode" : "Switch to dark mode");
  }
  function setTheme(t, persist) {
    root.setAttribute("data-theme", t);
    if (persist) { try { localStorage.setItem("ck-theme", t); } catch (e) { /* ignore */ } }
    labelThemeBtn();
  }
  labelThemeBtn();
  if (themeBtn) {
    themeBtn.addEventListener("click", function (e) {
      var next = currentTheme() === "dark" ? "light" : "dark";
      if (document.startViewTransition && !reduceMotion) {
        var r = themeBtn.getBoundingClientRect();
        var x = r.left + r.width / 2, y = r.top + r.height / 2;
        var rad = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
        var vt = document.startViewTransition(function () { setTheme(next, true); });
        vt.ready.then(function () {
          root.animate(
            { clipPath: ["circle(0px at " + x + "px " + y + "px)", "circle(" + rad + "px at " + x + "px " + y + "px)"] },
            { duration: 650, easing: "cubic-bezier(.65,0,.35,1)", pseudoElement: "::view-transition-new(root)" }
          );
        }).catch(function () { /* ignore */ });
      } else {
        root.classList.add("theme-anim");
        setTheme(next, true);
        setTimeout(function () { root.classList.remove("theme-anim"); }, 400);
      }
    });
  }
  // Follow the OS setting until the visitor picks a theme themselves
  if (window.matchMedia) {
    var mq = window.matchMedia("(prefers-color-scheme: dark)");
    var onSys = function (ev) {
      var saved = null;
      try { saved = localStorage.getItem("ck-theme"); } catch (e) { /* ignore */ }
      if (!saved) setTheme(ev.matches ? "dark" : "light", false);
    };
    if (mq.addEventListener) mq.addEventListener("change", onSys);
  }

  /* ---------- Scroll progress ---------- */
  var prog = document.querySelector(".progress");
  if (prog) {
    var ticking = false;
    var upd = function () {
      var h = document.documentElement.scrollHeight - innerHeight;
      prog.style.setProperty("--p", h > 0 ? String(Math.min(1, scrollY / h)) : "0");
      ticking = false;
    };
    window.addEventListener("scroll", function () { if (!ticking) { ticking = true; requestAnimationFrame(upd); } }, { passive: true });
    upd();
  }

  /* ---------- Figures draw themselves ---------- */
  var figs = document.querySelectorAll("svg.fig");
  if (reduceMotion) {
    figs.forEach(function (svg) { if (svg.pauseAnimations) svg.pauseAnimations(); });
  } else if ("IntersectionObserver" in window) {
    figs.forEach(function (svg) {
      var big = !svg.classList.contains("fig-svc");
      var step = big ? 0.018 : 0.06, i = 0;
      svg.querySelectorAll("path, rect, circle, line, polyline, text").forEach(function (el) {
        if (el.closest("defs, pattern, marker")) return;
        var c = el.getAttribute("class") || "";
        if (/\b(bg|frame)\b/.test(c) || el.getAttribute("fill") === "url(#fh-dots)") return;
        var d = Math.min(i++ * step, big ? 1.4 : 0.6);
        if (el.tagName.toLowerCase() === "text" || /\b(dash|flow|fill-ink|fill-acc|blink)\b/.test(c) || el.closest(".packets")) {
          el.classList.add("tx-fade");
          el.style.setProperty("--d", (d + 0.35).toFixed(2) + "s");
        } else {
          el.setAttribute("pathLength", "1");
          el.classList.add("ln-draw");
          el.style.setProperty("--d", d.toFixed(2) + "s");
        }
      });
    });
    var fo = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add("is-drawn"); fo.unobserve(en.target); }
      });
    }, { threshold: 0.25 });
    figs.forEach(function (svg) { fo.observe(svg); });
  }

  /* ---------- Measuring crosshair over figures ---------- */
  document.querySelectorAll(".fig-wrap").forEach(function (wrap) {
    var xh = wrap.querySelector(".xhair"), svg = wrap.querySelector("svg.fig");
    if (!xh || !svg) return;
    var read = xh.querySelector(".xh-read");
    var vb = (svg.getAttribute("viewBox") || "0 0 100 100").split(/\s+/).map(Number);
    wrap.addEventListener("pointermove", function (e) {
      var r = svg.getBoundingClientRect();
      var px = Math.max(0, Math.min(r.width, e.clientX - r.left)), py = Math.max(0, Math.min(r.height, e.clientY - r.top));
      xh.style.setProperty("--x", px + "px");
      xh.style.setProperty("--y", py + "px");
      xh.classList.toggle("flip-x", px > r.width - 130);
      var sx = (px / r.width) * vb[2], sy = (py / r.height) * vb[3];
      read.textContent = "X " + sx.toFixed(1).padStart(5, "0") + " · Y " + sy.toFixed(1).padStart(5, "0");
    });
  });

  /* ---------- Labels decode into place ---------- */
  if (!reduceMotion && "IntersectionObserver" in window) {
    var glyphs = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/#";
    var decode = function (node) {
      var finalText = node.nodeValue, n = finalText.length, frame = 0, total = 16;
      var tick = function () {
        frame++;
        var shown = Math.floor((frame / total) * n), out = "";
        for (var k = 0; k < n; k++) {
          var ch = finalText.charAt(k);
          out += (k < shown || ch === " " || ch === "·" || ch === "&") ? ch : glyphs.charAt(Math.floor(Math.random() * glyphs.length));
        }
        node.nodeValue = out;
        if (frame < total) setTimeout(tick, 28); else node.nodeValue = finalText;
      };
      tick();
    };
    var lo = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        lo.unobserve(en.target);
        Array.prototype.forEach.call(en.target.childNodes, function (c) {
          if (c.nodeType === 3 && c.nodeValue.trim()) decode(c);
        });
      });
    }, { threshold: 1 });
    document.querySelectorAll(".label").forEach(function (l) { lo.observe(l); });
  }

  /* ---------- Footer year ---------- */
  document.querySelectorAll("[data-year]").forEach(function (el) { el.textContent = String(new Date().getFullYear()); });

  /* ---------- Services sub-nav active state ---------- */
  var subLinks = document.querySelectorAll(".subnav a");
  if (subLinks.length && "IntersectionObserver" in window) {
    var map = {};
    subLinks.forEach(function (a) { map[a.getAttribute("href").slice(1)] = a; });
    var so = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        subLinks.forEach(function (a) { a.classList.remove("is-active"); });
        var a = map[en.target.id];
        if (a) {
          a.classList.add("is-active");
          var bar = a.parentElement;
          bar.scrollTo({ left: a.offsetLeft - bar.clientWidth / 2 + a.clientWidth / 2, behavior: reduceMotion ? "auto" : "smooth" });
        }
      });
    }, { rootMargin: "-35% 0px -60% 0px" });
    Object.keys(map).forEach(function (id) { var s = document.getElementById(id); if (s) so.observe(s); });
  }

  /* ---------- Preselect service from ?service= ---------- */
  var sel = document.querySelector("#cf-service");
  if (sel && window.URLSearchParams) {
    var want = new URLSearchParams(location.search).get("service");
    if (want) Array.prototype.forEach.call(sel.options, function (o) { if (o.value === want) sel.value = want; });
  }

  /* ---------- Contact form ---------- */
  var form = document.querySelector("[data-contact-form]");
  if (form) {
    var status = form.querySelector(".form-status");
    var btn = form.querySelector("button[type=submit]");
    var started = form.querySelector("input[name=_t]");
    if (started) started.value = String(Date.now());
    var show = function (ok, msg) {
      status.className = "form-status " + (ok ? "is-ok" : "is-err");
      status.textContent = msg;
    };
    var q = window.URLSearchParams ? new URLSearchParams(location.search) : null;
    if (q && q.get("sent") === "1") show(true, "Thanks, your message has been sent. We'll be in touch shortly.");
    if (q && q.get("error") === "1") show(false, "Your message could not be sent. Please email codingkeyllp@gmail.com.");

    form.addEventListener("submit", function (e) {
      if (!window.fetch || !window.FormData) return; // fall back to a normal POST
      e.preventDefault();
      if (!form.checkValidity()) { form.reportValidity(); return; }
      btn.disabled = true;
      var label = btn.querySelector("span"); var orig = label ? label.textContent : "";
      if (label) label.textContent = "Sending…";
      fetch(form.action, { method: "POST", body: new FormData(form), headers: { "Accept": "application/json" } })
        .then(function (r) { return r.json().catch(function () { return { ok: false }; }); })
        .then(function (res) {
          if (res && res.ok) { form.reset(); show(true, "Thanks, your message has been sent. We'll be in touch shortly."); }
          else show(false, (res && res.error) || "Something went wrong. Please email codingkeyllp@gmail.com.");
        })
        .catch(function () { show(false, "Network error. Please email codingkeyllp@gmail.com."); })
        .finally(function () { btn.disabled = false; if (label) label.textContent = orig; if (started) started.value = String(Date.now()); });
    });
  }
})();
