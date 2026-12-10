// Shared kit of the guided tour: each chapter gets a browser window showing the real captures, a camera, a cursor,
// typing, captions and API cards, all placed on one paused GSAP timeline. Positions come from assets/tour/rects.js.
(() => {
  const S0 = 1500 / 1440; // capture CSS px to window px
  const BAR = 44;
  const WIDE = { x: 0, y: 0, scale: 1 };
  const SRC = (shot) => `assets/tour/${shot}.png`;

  // Camera state that puts capture point (cx, cy) at screen point (ax, ay), zoomed z times.
  const cam = (cx, cy, z, ax = 960, ay = 540) => ({ x: ax - z * (210 + cx * S0), y: ay - z * (49 + BAR + cy * S0), scale: z });
  // Where capture point (cx, cy) lands on screen under camera state c.
  const at = (c, cx, cy) => ({ x: c.x + c.scale * (210 + cx * S0), y: c.y + c.scale * (49 + BAR + cy * S0) });
  const mid = (r) => [r.x + r.w / 2, r.y + r.h / 2];
  const rects = (shot) => {
    const r = window.TOUR_RECTS[shot];
    if (!r) throw new Error(`no capture ${shot}`);
    return r;
  };

  function el(tag, className, parent, html) {
    const e = document.createElement(tag);
    if (className) e.className = className;
    if (html !== undefined) e.innerHTML = html;
    parent.appendChild(e);
    return e;
  }
  const words = (text) => text.split(" ").map((w) => `<span>${w}</span>`).join(" ");
  const json = (value, indent = "") => {
    if (value === null) return "null";
    if (typeof value === "string") return `"${value}"`;
    if (typeof value !== "object") return String(value);
    const inner = indent + "  ";
    const keys = Object.keys(value);
    return `{\n${keys.map((k, i) => `${inner}"${k}": ${json(value[k], inner)}${i < keys.length - 1 ? "," : ""}`).join("\n")}\n${indent}}`;
  };

  function chapter(id, { label, shots }) {
    const stage = document.getElementById(`${id}-stage`);
    const camera = el("div", "tour-cam", stage);
    camera.id = `${id}-cam`;
    camera.setAttribute("data-layout-allow-overflow", "");
    const win = el("div", "tour-win", camera);
    const bar = el("div", "tour-bar", win, "<i></i><i></i><i></i>");
    const vp = el("div", "tour-vp", win);

    const urls = [...new Set(shots.map((s) => rects(s).url))];
    const urlEls = Object.fromEntries(urls.map((u) => {
      const span = el("span", "tour-url", bar, u);
      span.setAttribute("data-layout-ignore", "");
      return [u, span];
    }));
    const imgs = Object.fromEntries(shots.map((s) => {
      const img = el("img", "tour-shot", vp);
      img.src = SRC(s);
      img.alt = "";
      return [s, img];
    }));
    const cursor = el("div", "tour-cursor", stage,
      '<svg viewBox="0 0 22 32" aria-hidden="true"><path d="M1.5 1.5 L1.5 25 L7.4 19.6 L11.3 28.8 L15.4 27 L11.6 18.2 L19.5 18.2 Z" fill="#111" stroke="#fff" stroke-width="2" stroke-linejoin="round"/></svg>');

    const tl = gsap.timeline({ paused: true });
    const overlays = [];
    let view = WIDE;
    let point = null; // capture point under the cursor while it is on screen

    const k = {
      tl, cam, at, mid, WIDE, rects,
      // Cuts to a capture: the application has reacted.
      show(shot, t) {
        for (const [s, img] of Object.entries(imgs)) tl.set(img, { opacity: s === shot ? 1 : 0 }, t);
        for (const [u, span] of Object.entries(urlEls)) tl.set(span, { opacity: u === rects(shot).url ? 1 : 0 }, t);
        for (const o of overlays) tl.set(o, { opacity: 0 }, t);
        return k;
      },
      // Moves the camera, or sets it when dur is 0 (a cut). The cursor stays on the point it was on.
      view(c, t, dur = 0.6, ease = "power2.inOut") {
        if (dur) tl.to(camera, { ...c, duration: dur, ease }, t);
        else tl.set(camera, { ...c }, t);
        if (point) {
          const p = at(c, ...point);
          if (dur) tl.to(cursor, { ...p, duration: dur, ease }, t);
          else tl.set(cursor, p, t);
        }
        view = c;
        return k;
      },
      cursorIn(cx, cy, t) {
        point = [cx, cy];
        tl.fromTo(cursor, { x: 2000, y: 1180, opacity: 1 }, { ...at(view, cx, cy), duration: 0.5, ease: "expo.out" }, t);
        return k;
      },
      cursorTo(cx, cy, t, dur = 0.35) {
        point = [cx, cy];
        tl.to(cursor, { ...at(view, cx, cy), duration: dur, ease: "power2.inOut" }, t);
        return k;
      },
      click(t) {
        tl.to(cursor, { scale: 0.86, duration: 0.07, yoyo: true, repeat: 1 }, t);
        return k;
      },
      cursorOut(t) {
        point = null;
        tl.to(cursor, { opacity: 0, duration: 0.15 }, t);
        return k;
      },
      // Typing: the field's text from the next capture, revealed letter by letter over the current one.
      type(shot, r, t, dur, letters) {
        const o = el("div", "tour-type", vp);
        Object.assign(o.style, { left: `${r.x * S0}px`, top: `${r.y * S0}px`, width: `${r.w * S0}px`, height: `${r.h * S0}px` });
        const img = el("img", "", o);
        img.src = SRC(shot);
        img.alt = "";
        Object.assign(img.style, { left: `${-r.x * S0}px`, top: `${-r.y * S0}px` });
        overlays.push(o);
        // The text starts about 12 px into the field and is about 9 px a letter.
        const end = Math.min(r.w, 14 + letters * 9.2);
        tl.fromTo(o, { opacity: 1, clipPath: `inset(0px ${(r.w - 12) * S0}px 0px 0px)` },
          { clipPath: `inset(0px ${(r.w - end) * S0}px 0px 0px)`, duration: dur, ease: `steps(${letters})` }, t);
        return k;
      },
      // An accent band over a row of the capture, the moment it matters.
      band(r, t) {
        const b = el("div", "tour-band", vp);
        Object.assign(b.style, { left: `${r.x * S0}px`, top: `${r.y * S0}px`, width: `${r.w * S0}px`, height: `${r.h * S0}px` });
        overlays.push(b);
        tl.fromTo(b, { opacity: 0 }, { opacity: 1, duration: 0.3, ease: "power2.out" }, t);
        return k;
      },
      // A caption: the chapter's name over one sentence, word by word, held still until it goes.
      caption(text, tIn, tOut) {
        const c = el("div", "tour-cap", stage, `${label ? `<small>${label}</small>` : ""}<b>${words(text)}</b>`);
        tl.fromTo(c, { opacity: 0 }, { opacity: 1, duration: 0.15, ease: "power2.out" }, tIn);
        tl.fromTo(c.querySelectorAll("b span"), { opacity: 0, filter: "blur(6px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.13, stagger: 0.06, ease: "power2.out" }, tIn + 0.05);
        tl.to(c, { opacity: 0, filter: "blur(8px)", duration: 0.18, ease: "power3.in" }, tOut);
        return k;
      },
      // A real API response on a card that opens from the region r of the capture (CSS px), lines set one by one.
      card({ method, path, status, ok = true, body, highlight = [] }, r, tIn, tOut) {
        const c = el("div", "tour-card", stage);
        el("div", "tour-req", c, `<span><b>${method}</b> ${path}</span><em class="${ok ? "ok" : "ko"}">${status}</em>`);
        const lines = json(body).split("\n");
        const lineEls = lines.map((line) => {
          const e = el("div", "tour-line", c, line.replace(/"([^"]+)":/, '<span class="k">"$1"</span>:'));
          if (highlight.some((h) => line.trimStart().startsWith(`"${h}"`))) e.classList.add("hl");
          return e;
        });
        // The card fits its lines, centred a little above the caption.
        const height = 88 + 83 + lines.length * 40;
        const box = { left: 180, top: Math.round((1080 - height) / 2 - 60), width: 1560, height };
        Object.assign(c.style, { top: `${box.top}px`, height: `${height}px` });
        const a = at(view, r.x, r.y);
        const b = at(view, r.x + r.w, r.y + r.h);
        const inset = [a.y - box.top, box.left + box.width - b.x, box.top + box.height - b.y, a.x - box.left].map((v) => `${Math.max(0, v)}px`).join(" ");
        tl.fromTo(c, { clipPath: `inset(${inset} round 6px)`, opacity: 0 }, { clipPath: "inset(0px 0px 0px 0px round 22px)", opacity: 1, duration: 0.6, ease: "power2.inOut" }, tIn);
        tl.to(camera, { opacity: 0.25, filter: "blur(10px)", duration: 0.4, ease: "power2.in" }, tIn);
        tl.fromTo(lineEls, { opacity: 0 }, { opacity: 1, duration: 0.12, stagger: 0.05, ease: "power2.out" }, tIn + 0.45);
        const hl = lineEls.filter((e) => e.classList.contains("hl"));
        if (hl.length) tl.fromTo(hl, { backgroundColor: "rgba(18,75,255,0)", color: "#18181b" }, { backgroundColor: "rgba(18,75,255,0.1)", color: "#124bff", duration: 0.3, ease: "power2.out" }, tIn + 0.5 + lines.length * 0.05);
        if (tOut !== undefined) tl.to(c, { scale: 0.92, opacity: 0, filter: "blur(10px)", duration: 0.3, ease: "power3.in" }, tOut);
        return k;
      },
    };
    tl.set(camera, WIDE, 0);
    tl.set(cursor, { opacity: 0, x: 2000, y: 1180 }, 0);
    k.show(shots[0], 0);
    return k;
  }

  window.Tour = { chapter, cam, at, mid, rects, WIDE };
})();
