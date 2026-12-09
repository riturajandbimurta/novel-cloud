"""
WORD LENS: the interactive word cloud.

The cloud is still the PNG that pictures.build_cloud() draws. On top of it sit invisible boxes, one per word
(from pictures.word_boxes), so hovering a word puts a spotlight on it and a frosted "paper glass" panel beside
the cloud shows its rank, count and rate. Tap or click pins a word; "Exclude this word" adds it to the
sidebar's exclude box. Built with st.components.v2 (runs in the page, no iframe, sizes itself).
"""
import base64
import io

import streamlit as st
from PIL import Image

HTML = """
<div class="wrap"><div class="lens">
  <div class="stage" aria-label="Word cloud. Hover or tap a word to see its numbers.">
    <img alt="">
    <div class="spot"></div>
    <div class="hits"></div>
  </div>
  <aside class="panel" aria-live="polite">
    <div class="orb a"></div><div class="orb b"></div>
    <div class="glass"><div class="body"></div></div>
  </aside>
</div></div>
"""

CSS = """
.wrap { container-type: inline-size; font-family: inherit; color: #1F1B16; }
.lens { display: grid; grid-template-columns: minmax(0, 1fr) 260px; gap: 1.5rem; align-items: center; }
@container (max-width: 760px) { .lens { grid-template-columns: minmax(0, 1fr); } }

/* the cloud, with a spotlight that dims every word except the one under the pointer */
.stage { position: relative; overflow: hidden; border-radius: 14px; animation: rise 1s cubic-bezier(.22,1,.36,1) both; }
.stage img { display: block; width: 100%; height: auto; }
.stage { -webkit-user-select: none; user-select: none; -webkit-touch-callout: none; -webkit-tap-highlight-color: transparent; }
/* Water touch: rings spread from the fingertip (and trail it while you slide across the words) */
.ripple { position: absolute; width: 96px; height: 96px; margin: -48px 0 0 -48px; border-radius: 50%; pointer-events: none; z-index: 3;
  background: radial-gradient(circle, rgba(133,206,209,.38) 0 36%, rgba(133,206,209,0) 64%);
  border: 2.5px solid rgba(31,107,102,.62); animation: ripple .8s cubic-bezier(.2,.8,.2,1) forwards; }
.ripple::after { content: ""; position: absolute; inset: 20px; border-radius: 50%; border: 1.5px solid rgba(133,206,209,.85);
  animation: ripple .8s .09s cubic-bezier(.2,.8,.2,1) both; }
@keyframes ripple { from { transform: scale(.15); opacity: .95; } to { transform: scale(1.4); opacity: 0; } }
/* Magic: specks of lamplight (gold) and aqua float up from each touch and fade, like dust in a reading lamp's beam */
.mote { position: absolute; width: 8px; height: 8px; margin: -4px 0 0 -4px; border-radius: 50%; pointer-events: none; z-index: 4;
  background: radial-gradient(circle, #FFF6D8 0 30%, var(--c) 60%, transparent 72%); box-shadow: 0 0 10px 2px var(--c);
  animation: mote 1.1s cubic-bezier(.2,.7,.3,1) forwards; }
@keyframes mote { from { transform: translate(0, 0) scale(.6); opacity: 0; } 15% { opacity: 1; }
  to { transform: translate(var(--dx), var(--dy)) scale(1.1); opacity: 0; } }
.stage.scrub .spot { transition: left .1s, top .1s, width .1s, height .1s, opacity .2s; }
.hits { position: absolute; inset: 0; touch-action: pan-y pinch-zoom; }   /* a finger on the cloud still scrolls the page */
.hit { position: absolute; cursor: pointer; border-radius: 4px; }
.spot { position: absolute; border-radius: 8px; pointer-events: none; opacity: 0;
  box-shadow: 0 0 0 2px rgba(122,31,43,.65), 0 0 0 9999px rgba(246,233,214,.66);
  transition: left .28s cubic-bezier(.22,1,.36,1), top .28s cubic-bezier(.22,1,.36,1),
              width .28s cubic-bezier(.22,1,.36,1), height .28s cubic-bezier(.22,1,.36,1), opacity .2s; }
.stage.on .spot { opacity: 1; }
.stage.pinned .spot { box-shadow: 0 0 0 3px #7A1F2B, 0 0 0 9999px rgba(246,233,214,.72); }

/* the negative space: two soft ink orbs (aqua and oxblood) give the frosted glass something to blur */
.panel { position: relative; min-height: 300px; display: grid; }
.orb { position: absolute; border-radius: 50%; filter: blur(28px); opacity: .55; pointer-events: none;
  animation: float 9s ease-in-out infinite alternate; }
.orb.a { width: 160px; height: 160px; background: #85CED1; top: -10px; right: -12px; }
.orb.b { width: 130px; height: 130px; background: #7A1F2B; opacity: .28; bottom: 0; left: -14px; animation-delay: -4s; }
.glass { position: relative; border-radius: 20px; padding: 1.25rem 1.25rem 1.1rem;
  background: linear-gradient(140deg, rgba(255,255,255,.62), rgba(255,255,255,.28));
  -webkit-backdrop-filter: blur(16px) saturate(1.25); backdrop-filter: blur(16px) saturate(1.25);
  border: 1px solid rgba(255,255,255,.75);
  box-shadow: 0 18px 40px -22px rgba(31,27,22,.45), inset 0 1px 0 rgba(255,255,255,.85); }
.body { animation: swap .35s cubic-bezier(.22,1,.36,1) both; }
.eyebrow { font-size: .78rem; color: #1F6B66; font-weight: 600; margin: 0 0 .5rem; }
.hint { font-size: .9rem; color: #5A4E42; margin: 0 0 .9rem; line-height: 1.45; }
.word { font-family: Literata, Georgia, serif; font-weight: 500; letter-spacing: -.02em; font-size: clamp(1.6rem, 4cqi, 2.2rem);
  line-height: 1.1; color: #7A1F2B; margin: 0 0 .15rem; overflow-wrap: anywhere; }
.rank { font-size: .85rem; color: #5A4E42; margin: 0 0 1rem; }
.row { display: flex; justify-content: space-between; gap: .5rem; padding: .45rem 0;
  border-top: 1px solid rgba(31,27,22,.08); font-size: .9rem; }
.row b { font-variant-numeric: tabular-nums; }
.bar { height: 6px; border-radius: 6px; background: rgba(31,107,102,.14); margin: .7rem 0 .35rem; overflow: hidden; }
.bar i { display: block; height: 100%; border-radius: 6px; background: linear-gradient(90deg, #1F6B66, #85CED1);
  transform-origin: left; animation: grow .6s cubic-bezier(.22,1,.36,1) both; }
.small { font-size: .78rem; color: #5A4E42; margin: 0 0 1rem; }
.top { list-style: none; margin: 0; padding: 0; display: grid; gap: .3rem; }
.top button { width: 100%; display: grid; grid-template-columns: 1.6rem minmax(0,1fr) auto; align-items: center; gap: .4rem;
  min-height: 44px; padding: .35rem .6rem; border-radius: 10px; border: 1px solid transparent; background: rgba(255,255,255,.35);
  font: inherit; font-size: .92rem; color: inherit; text-align: left; cursor: pointer;
  transition: transform .15s cubic-bezier(.2,.8,.2,1), background .15s, border-color .15s; }
.top button:hover { transform: translateY(-1px); background: rgba(255,255,255,.7); border-color: rgba(31,107,102,.25); }
.top button:active { transform: translateY(1px) scale(.985); }
.top .n { color: #1F6B66; font-weight: 600; font-variant-numeric: tabular-nums; }
.top .c { color: #5A4E42; font-variant-numeric: tabular-nums; font-size: .82rem; }
.actions { display: flex; flex-wrap: wrap; gap: .5rem; }
.btn { min-height: 44px; padding: .5rem .9rem; border-radius: 10px; font: inherit; font-size: .9rem; cursor: pointer;
  border: 1px solid rgba(122,31,43,.45); background: rgba(255,255,255,.5); color: #7A1F2B;
  transition: transform .15s cubic-bezier(.2,.8,.2,1), background .15s; }
.btn:hover { transform: translateY(-1px); background: rgba(122,31,43,.07); }
.btn:active { transform: translateY(1px) scale(.985); }
.btn.quiet { border-color: transparent; color: #1F6B66; background: transparent; }
button:focus-visible { outline: 2px solid #7A1F2B; outline-offset: 2px; }

@keyframes rise { from { opacity: 0; transform: translateY(16px); filter: blur(8px); } }
@keyframes swap { from { opacity: 0; transform: translateY(6px); } }
@keyframes grow { from { transform: scaleX(0); } }
@keyframes float { to { transform: translate(-14px, 12px) scale(1.08); } }
/* Phones and tablets: blur and endless motion repaint on every scroll frame, which made scrolling stutter */
@media (hover: none), (max-width: 640px) {
  .orb { animation: none; filter: blur(18px); }
  .glass { -webkit-backdrop-filter: none; backdrop-filter: none; background: rgba(255,255,255,.82); }
  .spot { transition: opacity .2s; }
}
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; transition: none !important; } .ripple, .mote { display: none; } }
"""

JS = """
export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  const root = parentElement;
  const stage = root.querySelector('.stage'), img = root.querySelector('img'), spot = root.querySelector('.spot');
  const hits = root.querySelector('.hits'), body = root.querySelector('.body');
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const fmt = n => n.toLocaleString('en-US');
  const words = data.words;                       // [word, x, y, w, h, count, rank]
  const byWord = new Map(words.map(w => [w[0], w]));
  let pinned = null;

  if (img.getAttribute('src') !== data.img) img.setAttribute('src', data.img);
  hits.innerHTML = words.map((w, i) =>
    `<div class="hit" data-i="${i}" style="left:${w[1]*100}%;top:${w[2]*100}%;width:${w[3]*100}%;height:${w[4]*100}%"></div>`).join('');

  function show(w) {
    const pad = 0.4;  // % of the image around the word, so the ring does not touch the letters
    spot.style.left = (w[1]*100 - pad) + '%'; spot.style.top = (w[2]*100 - pad) + '%';
    spot.style.width = (w[3]*100 + 2*pad) + '%'; spot.style.height = (w[4]*100 + 2*pad) + '%';
    stage.classList.add('on');
    const per10k = (w[5] / data.total * 10000).toFixed(1);
    const share = Math.round(w[5] / data.topCount * 100);
    body.innerHTML = `
      <p class="eyebrow">${pinned ? 'Pinned word' : 'Word lens'}</p>
      <p class="word">${esc(w[0])}</p>
      <p class="rank">#${w[6]} of ${fmt(data.unique)} different words</p>
      <div class="row"><span>Appears</span><b>${fmt(w[5])} times</b></div>
      <div class="row"><span>Per 10,000 words</span><b>${per10k}</b></div>
      <div class="bar"><i style="width:${share}%"></i></div>
      <p class="small">${w[6] === 1 ? 'The most used word in the book' : share + '% as often as “' + esc(data.topWord) + '”'}</p>
      <div class="actions">
        <button class="btn" data-exclude="${esc(w[0])}">Exclude this word</button>
        ${pinned ? '<button class="btn quiet" data-unpin>✕ Unpin word</button>' : ''}
      </div>`;
    body.style.animation = 'none'; body.offsetHeight; body.style.animation = '';
  }

  function rest() {
    stage.classList.remove('on', 'pinned');
    body.innerHTML = `
      <p class="eyebrow">Word lens</p>
      <p class="hint">Hover or tap a word to see its numbers. On a phone, touch and hold, then slide across the cloud. Tap again, tap empty space or press Esc to let go.</p>
      <ol class="top">${words.slice(0, 5).map(w =>
        `<li><button data-word="${esc(w[0])}"><span class="n">${w[6]}</span><span>${esc(w[0])}</span><span class="c">${fmt(w[5])}</span></button></li>`).join('')}</ol>`;
  }

  const unpin = () => { pinned = null; rest(); };
  // hover previews only for a real mouse; on touch, a tap pins (so scrolling never flips the panel)
  hits.onpointerover = e => { if (e.pointerType !== 'mouse' || pinned) return; const h = e.target.closest('.hit'); if (h) show(words[h.dataset.i]); };
  stage.onpointerleave = e => { if (e.pointerType === 'mouse' && !pinned) rest(); };
  // --- water touch: tap = one ripple; touch-and-hold then slide = scrub across words (the page holds still) ---
  const shadow = stage.getRootNode();
  const ripple = (x, y) => {
    const r = stage.getBoundingClientRect(), d = document.createElement('span');
    d.className = 'ripple'; d.style.left = (x - r.left) + 'px'; d.style.top = (y - r.top) + 'px';
    stage.appendChild(d); setTimeout(() => d.remove(), 1000);
    for (let i = 0; i < 3; i++) {                                   // three specks of light per ripple
      const m = document.createElement('span'); m.className = 'mote';
      m.style.left = d.style.left; m.style.top = d.style.top;
      m.style.setProperty('--c', Math.random() < .6 ? 'rgba(255,196,92,.9)' : 'rgba(133,206,209,.95)');
      m.style.setProperty('--dx', (Math.random() * 60 - 30) + 'px'); m.style.setProperty('--dy', -(30 + Math.random() * 50) + 'px');
      stage.appendChild(m); setTimeout(() => m.remove(), 1200);
    }
  };
  const wordAt = (x, y) => {
    const el = (shadow.elementFromPoint ? shadow : document).elementFromPoint(x, y);
    const h = el && el.closest && el.closest('.hit'); return h ? words[h.dataset.i] : null;
  };
  const pin = w => { if (w && w !== pinned) { pinned = w; stage.classList.add('pinned'); show(w); } };
  let hold = 0, scrub = false, sx = 0, sy = 0, lastRipple = 0, lastTouch = 0, swallowClick = false;
  stage.ontouchstart = e => {
    const t = e.touches[0]; sx = t.clientX; sy = t.clientY; lastTouch = performance.now(); ripple(sx, sy);
    hold = setTimeout(() => { scrub = true; stage.classList.add('scrub'); navigator.vibrate && navigator.vibrate(8); pin(wordAt(sx, sy)); }, 260);
  };
  stage.ontouchmove = e => {               // a property handler on an element is not passive, so preventDefault works
    const t = e.touches[0];
    if (!scrub) { if (Math.hypot(t.clientX - sx, t.clientY - sy) > 8) clearTimeout(hold); return; }   // moved early: it is a scroll
    e.preventDefault();
    const now = performance.now(); if (now - lastRipple > 70) { ripple(t.clientX, t.clientY); lastRipple = now; }
    pin(wordAt(t.clientX, t.clientY));
  };
  stage.ontouchend = stage.ontouchcancel = () => {
    clearTimeout(hold);
    if (scrub) { scrub = false; stage.classList.remove('scrub'); swallowClick = true; setTimeout(() => swallowClick = false, 400); }
  };
  stage.onclick = e => {
    if (swallowClick) return;                                       // the tap that ends a scrub keeps the word pinned
    if (performance.now() - lastTouch > 600) ripple(e.clientX, e.clientY);   // mouse clicks ripple too (touch already did)
    const h = e.target.closest('.hit');
    if (!h) { if (pinned) unpin(); return; }                       // empty spot: let go
    const w = words[h.dataset.i];
    if (pinned === w) { unpin(); return; }                          // same word again: let go
    pinned = w; stage.classList.add('pinned'); show(pinned);
  };
  stage._unpin = () => { if (pinned) unpin(); };                    // always the latest run's state
  if (!stage.dataset.esc) {                                         // one Esc listener per component, not one per rerun
    stage.dataset.esc = '1';                                        // (parentElement is a shadow root, so flags live on .stage)
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && stage.isConnected) stage._unpin(); });
  }
  body.onclick = e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.exclude) setTriggerValue('exclude', b.dataset.exclude);
    else if (b.dataset.unpin !== undefined) unpin();
    else if (b.dataset.word) { pinned = byWord.get(b.dataset.word); stage.classList.add('pinned'); show(pinned); }
  };
  rest();
}
"""

_component = st.components.v2.component("word_lens", html=HTML, css=CSS, js=JS)


@st.cache_data(show_spinner=False)
def _display_url(png):
    """The PNG stays the download; the page shows a lighter WebP so each rerun sends less."""
    buffer = io.BytesIO()
    Image.open(io.BytesIO(png)).convert("RGB").save(buffer, format="WEBP", quality=88)
    return "data:image/webp;base64," + base64.b64encode(buffer.getvalue()).decode()


def word_lens(png, boxes, counts, total, key, on_exclude):
    """Show the interactive cloud. boxes: pictures.word_boxes(); counts: the Counter from analysis.count_words."""
    ranked = {word: rank for rank, (word, _) in enumerate(counts.most_common(), start=1)}
    words = [[w, float(x), float(y), float(bw), float(bh), counts[w], ranked[w]] for w, x, y, bw, bh in boxes]
    words.sort(key=lambda w: w[6])
    top_word, top_count = counts.most_common(1)[0]
    _component(data={"img": _display_url(png), "words": words, "total": total, "unique": len(counts),
                     "topWord": top_word, "topCount": top_count},
               key=key, on_exclude_change=on_exclude)
