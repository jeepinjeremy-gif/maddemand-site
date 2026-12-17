/* Mad Demand site script: the phone menu, sections sliding in as you scroll, numbers counting up,
   the funnel on the home page and the Meta 2020 vs now cards.
   The page never depends on this file to be readable. Without it every section shows in full, and if it
   hasn't run within four seconds, a line in the page head drops the "js" class so nothing stays hidden.
   Visitors who ask their device for less motion get the finished state of everything with no animation. */
(function () {
  "use strict";
  var d = document, root = d.documentElement;
  // If this file arrived late, the page is already showing everything, so skip the motion and keep the controls
  var reduce = root.classList.contains("no-motion") || !!window.mdLate ||
    !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  root.classList.add("js");
  if (reduce) root.classList.add("no-motion");
  function all(sel, scope) { return [].slice.call((scope || d).querySelectorAll(sel)); }

  // Phone menu
  var toggle = d.querySelector(".nav-toggle");
  if (toggle) toggle.addEventListener("click", function () {
    var open = d.querySelector(".site-header").classList.toggle("open");
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
    toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
  });

  // Run something once, the first time an element scrolls into view
  var io = !reduce && "IntersectionObserver" in window ? new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting) { io.unobserve(e.target); seen(e.target); }
    });
  }, { threshold: 0, rootMargin: "0px 0px -12% 0px" }) : null;

  function seen(el) {
    el.classList.add("seen");
    if (el.mdOnSeen) el.mdOnSeen();
    if (el.mdDone) setTimeout(el.mdDone, 1600);
  }
  function inView(el) {
    var r = el.getBoundingClientRect();
    return r.top < window.innerHeight && r.bottom > 0;
  }
  // A visit that jumps straight to a spot on the page (services/#tracking) shows everything at once
  var jumped = location.hash.length > 1;
  function watch(el, onSeen, slide) {
    if (onSeen) el.mdOnSeen = onSeen;
    if (!io) { seen(el); return; }
    if (slide && !jumped && !inView(el)) {
      el.classList.add("rv");
      var done = function (ev) {
        if (ev && (ev.target !== el || ev.propertyName !== "opacity")) return;
        el.classList.remove("rv");
        el.style.removeProperty("--rv-d");
        el.removeEventListener("transitionend", done);
      };
      el.addEventListener("transitionend", done);
      el.mdDone = done;
    }
    io.observe(el);
  }

  // Sections slide up into place as they scroll into view; cards in a row follow each other
  all(".section-head, .svc-row, .prose > .shot, .prose > .two-shots, .prose > .table-scroll, .author-box, " +
      ".next-case, .about-grid > *, .faq, .logos, .tn-after").forEach(function (el) { watch(el, null, true); });
  all(".cards, .reviews, .terms, .posts, .services, .steps").forEach(function (group) {
    [].slice.call(group.children).forEach(function (el, i) {
      el.style.setProperty("--rv-d", (i % 3) * 90 + "ms");
      watch(el, null, true);
    });
  });
  all(".steps").forEach(function (el) { watch(el); });

  // Numbers count up from zero. Screen readers get the real number the whole time.
  var counting = [];
  function finishCount(job) {
    if (job.done) return;
    job.done = true;
    job.el.textContent = job.txt;
  }
  function countUp(el, delay) {
    var txt = el.textContent.trim();
    var m = /^([^\d]*)(\d[\d,]*(?:\.\d+)?)(.*)$/.exec(txt);
    if (!m) return null;
    var dec = (m[2].split(".")[1] || "").length, commas = m[2].indexOf(",") > -1;
    var target = parseFloat(m[2].replace(/,/g, ""));
    function fmt(v) {
      var s = v.toFixed(dec);
      if (commas) s = s.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
      return m[1] + s + m[3];
    }
    // The count starts only when the number comes into view, and the plain number goes back when it ends
    return function () {
      var shown = d.createElement("span"), spoken = d.createElement("span");
      shown.setAttribute("aria-hidden", "true");
      spoken.className = "sr-only";
      spoken.textContent = txt;
      el.textContent = "";
      el.appendChild(shown);
      el.appendChild(spoken);
      shown.textContent = fmt(0);
      var job = { el: el, txt: txt, done: false };
      counting.push(job);
      setTimeout(function () {
        var t0 = null;
        requestAnimationFrame(function step(t) {
          if (job.done) return;
          if (t0 === null) t0 = t;
          var k = Math.min(1, (t - t0) / 1300);
          if (k < 1) {
            shown.textContent = fmt(target * (1 - Math.pow(1 - k, 3)));
            requestAnimationFrame(step);
          } else {
            finishCount(job);
          }
        });
      }, delay);
    };
  }
  if (!reduce) {
    // The hero numbers and the big numbers at the top of a case study rise in on load, so they count while they rise
    all(".hero-stats strong, .page-head .bignums strong").forEach(function (el, i) {
      var go = countUp(el, 450 + i * 120);
      if (go) go();
    });
    all(".stats strong, .bignums strong").forEach(function (el, i) {
      if (el.closest(".page-head") || jumped || inView(el)) return;
      var go = countUp(el, (i % 4) * 120);
      if (go) watch(el, go);
    });
  }

  // The funnel: each band is a tab that opens what we do at that step
  var fn = d.querySelector(".funnel");
  if (fn) {
    var tabs = all('[role="tab"]', fn), panels = all(".fn-panel", fn), segs = all(".fn-switch .seg", fn);
    panels.forEach(function (p) {
      p.setAttribute("role", "tabpanel");
      p.setAttribute("aria-labelledby", "fn-tab-" + p.getAttribute("data-step"));
      p.tabIndex = 0;
    });
    var current = 0;
    var select = function (i, focus) {
      var mode = fn.getAttribute("data-mode");
      current = i;
      tabs.forEach(function (t, j) {
        t.setAttribute("aria-selected", i === j ? "true" : "false");
        t.setAttribute("aria-controls", "fn-" + mode + "-" + (j + 1));
        t.tabIndex = i === j ? 0 : -1;
      });
      panels.forEach(function (p) {
        p.classList.toggle("is-active", p.getAttribute("data-mode") === mode && +p.getAttribute("data-step") === i + 1);
      });
      if (focus) tabs[i].focus();
    };
    tabs.forEach(function (t, i) {
      t.addEventListener("click", function () { select(i); });
      t.addEventListener("keydown", function (e) {
        var n = tabs.length, j = null;
        if (e.key === "ArrowDown" || e.key === "ArrowRight") j = (i + 1) % n;
        else if (e.key === "ArrowUp" || e.key === "ArrowLeft") j = (i + n - 1) % n;
        else if (e.key === "Home") j = 0;
        else if (e.key === "End") j = n - 1;
        if (j !== null) { e.preventDefault(); select(j, true); }
      });
    });
    segs.forEach(function (b) {
      b.addEventListener("click", function () {
        var mode = b.getAttribute("data-mode");
        if (fn.getAttribute("data-mode") === mode) return;
        fn.setAttribute("data-mode", mode);
        segs.forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
        select(current);
        if (reduce || !fn.classList.contains("seen")) return;
        fn.classList.add("fn-reset");
        fn.classList.remove("seen");
        void fn.offsetWidth;
        fn.classList.remove("fn-reset");
        fn.classList.add("seen");
        setTimeout(function () { dots(fn); }, 650);
      });
    });
    watch(fn, function () { if (!reduce) setTimeout(function () { dots(fn); }, 700); });
  }

  // People fall through the funnel: most leave at the ad, fewer at each step after it, two make it through.
  // It plays once, for about four seconds.
  function tr(x, y) { return "translate(" + x.toFixed(1) + "px, " + y.toFixed(1) + "px)"; }
  function dots(f) {
    var layer = f.querySelector(".fn-dots"), out = f.querySelector(".fn-out");
    if (!layer || !layer.animate || !layer.offsetWidth) return;
    layer.textContent = "";
    var L = layer.getBoundingClientRect();
    var B = all(".fn-band", f).map(function (b) {
      var r = b.getBoundingClientRect();
      return { x: r.left - L.left, y: r.top - L.top, w: r.width, h: r.height };
    });
    var oy = out.getBoundingClientRect().top - L.top + out.offsetHeight / 2;
    var cx = B[0].x + B[0].w / 2;
    [0, 1, 0, 2, 4, 0, 1, 3, 0, 2, 1, 0, 3, 4, 0, 1, 2].forEach(function (stage, n) {
      var dot = d.createElement("span"), last = stage === 4 ? B.length - 1 : stage;
      var off = (Math.random() - 0.5) * B[0].w * 0.62, k, frames;
      dot.className = "fn-dot" + (stage === 4 ? " win" : "");
      layer.appendChild(dot);
      frames = [{ transform: tr(cx + off, B[0].y - 14), opacity: 0 }];
      for (k = 0; k <= last; k++) {
        frames.push({ transform: tr(cx + off * B[k].w / B[0].w, B[k].y + B[k].h / 2), opacity: 1 });
      }
      if (stage === 4) {
        frames.push({ transform: tr(cx + off * 0.15, oy), opacity: 1 });
        frames.push({ transform: tr(cx + off * 0.15, oy) + " scale(1.8)", opacity: 0 });
      } else {
        frames.push({ transform: tr(cx + (off < 0 ? -1 : 1) * (B[stage].w / 2 + 20), B[stage].y + B[stage].h / 2 + 18), opacity: 0 });
      }
      dot.animate(frames, { duration: 400 + 300 * frames.length, delay: n * 70, easing: "ease-in-out", fill: "both" })
        .onfinish = function () { dot.remove(); };
    });
  }

  // Meta 2020 vs now: the dots light up as the cards come into view, and the switch swaps the example ad
  var tn = d.querySelector(".then-now");
  if (tn) {
    watch(tn);
    all(".tn-switch", tn).forEach(function (sw) {
      var card = sw.closest(".tn-card"), btns = all("button", sw);
      btns.forEach(function (b) {
        b.addEventListener("click", function () {
          var v = b.getAttribute("data-ad");
          card.setAttribute("data-ad", v);
          var live = card.querySelector("[data-tn-live]"), cap = card.querySelector('.tn-cap [data-ad="' + v + '"]');
          if (live && cap) live.textContent = cap.textContent;
          btns.forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
          all("span[data-ad]", card).forEach(function (s) { s.hidden = s.getAttribute("data-ad") !== v; });
        });
      });
    });
  }
  window.addEventListener("beforeprint", function () {
    counting.forEach(finishCount);
    all(".rv").forEach(function (el) { el.classList.remove("rv"); });
    all(".funnel, .then-now, .steps, .svc-row").forEach(function (el) { el.classList.add("seen"); });
  });
  window.mdReady = true;
})();
