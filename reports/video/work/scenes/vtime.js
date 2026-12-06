// Virtual clock for recording the website frame by frame (injected before the page loads, never shipped).
// requestAnimationFrame, timers, performance.now, Date.now and Web Animations (CSS + WAAPI) all follow
// window.__vt.now, which only moves when the recorder calls window.__advance(ms).
(() => {
  const vt = (window.__vt = { now: 0, rafs: [], timers: [], id: 1 });
  // every Web Animation starts paused at the virtual time of its creation; __advance moves it
  const animate = Element.prototype.animate;
  Element.prototype.animate = function (...args) {
    const a = animate.apply(this, args);
    if (a.timeline !== document.timeline) return a;          // scroll/view timelines follow the scroll, not the clock
    a.__vt0 = vt.now;
    try { a.pause(); a.currentTime = 0; } catch {}
    (window.__vtLog ||= []).push([Math.round(vt.now), this.className?.baseVal ?? String(this.className).slice(0, 40), Object.keys(args[0] || {}).join("+")]);
    return a;
  };
  const realNow = performance.now.bind(performance);
  const t0 = realNow(), d0 = Date.now();
  performance.now = () => vt.now;
  Date.now = () => d0 + vt.now;
  window.requestAnimationFrame = (cb) => { const id = vt.id++; vt.rafs.push([id, cb]); return id; };
  window.cancelAnimationFrame = (id) => { vt.rafs = vt.rafs.filter((r) => r[0] !== id); };
  const add = (cb, ms, a, every) => { const id = vt.id++; vt.timers.push({ id, at: vt.now + Math.max(0, +ms || 0), cb, a, every }); return id; };
  window.setTimeout = (cb, ms, ...a) => add(cb, ms, a, 0);
  window.setInterval = (cb, ms, ...a) => add(cb, ms, a, Math.max(1, +ms || 1));
  window.clearTimeout = window.clearInterval = (id) => { vt.timers = vt.timers.filter((t) => t.id !== id); };
  const anims = () => { try { return document.getAnimations(); } catch { return []; } };
  window.__advance = (ms) => {
    const end = vt.now + ms;
    for (;;) {                                   // timers due before the end of this step, in order
      vt.timers.sort((a, b) => a.at - b.at);
      const t = vt.timers[0];
      if (!t || t.at > end) break;
      vt.now = Math.max(vt.now, t.at);
      if (t.every) t.at += t.every; else vt.timers.shift();
      try { typeof t.cb === "function" ? t.cb(...(t.a || [])) : 0; } catch (e) { console.error(e); }
    }
    vt.now = end;
    for (const a of anims()) {                   // Web Animations: pin each one to the virtual clock
      if (a.timeline !== document.timeline) {                // moved onto a scroll timeline after creation: let the scroll drive it
        if (a.__vt0 !== undefined) { a.__vt0 = undefined; try { a.play(); } catch {} }
        continue;
      }
      if (a.__vt0 === undefined) { const c = Number(a.currentTime); a.__vt0 = vt.now - (Number.isFinite(c) ? c : 0); }
      if (a.playState === "finished") continue;
      const ct = vt.now - a.__vt0, endT = Number(a.effect?.getComputedTiming().endTime);
      try {
        if (a.playState !== "paused") a.pause();
        if (Number.isFinite(endT) && ct >= endT) a.finish(); else if (Number.isFinite(ct)) a.currentTime = ct;
      } catch {}
    }
    const r = vt.rafs; vt.rafs = [];
    for (const [, cb] of r) { try { cb(vt.now); } catch (e) { console.error(e); } }
    return vt.now;
  };
})();
