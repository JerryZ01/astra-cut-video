"use strict";

const el = id => document.getElementById(id);
const film = el("film");
const repo = "https://github.com/JerryZ01/astra-cut-video/blob/main/";
const pad = n => String(n).padStart(2, "0");
let cut, shot, view, frameLoop, pending;
let category = "全部";
const make = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};

function stamp(seconds, precise = true) {
  const cs = Math.round(seconds * 100);
  const clock = pad(Math.floor(cs / 6000)) + ":" + pad(Math.floor(cs / 100) % 60);
  return precise ? clock + "." + pad(cs % 100) : clock;
}

function pointTo(i) {
  const hash = "#" + cut.id + (i === undefined ? "" : "/" + (i + 1));
  history.replaceState(null, "", hash);
}

function showScreen() {
  el("poster").hidden = true;
  film.controls = true;
  film.removeAttribute("inert");
}

function play() {
  showScreen();
  film.play().catch(err => {
    if (err.name !== "AbortError") film.focus();
  });
}

function seek(frame) {
  showScreen();
  if (film.readyState) {
    pending = null;
    film.currentTime = frame / cut.fps;
  } else {
    pending = frame;
    film.preload = "auto";
  }
  sync();
}

function jump(i, startPlayback) {
  seek(cut.shots[i][0]);
  pointTo(i);
  if (startPlayback) play();
}

function sync() {
  const t = pending == null ? film.currentTime : pending / cut.fps;
  const f = Math.min(cut.frames - 1, Math.floor(t * cut.fps + 0.0001));
  el("current").textContent = stamp(Math.min(cut.frames / cut.fps, t));
  el("scrub").value = f;
  // Overlaps belong to the incoming shot from its first dissolve frame.
  let i = cut.shots.length - 1;
  while (i && cut.shots[i][0] > f) --i;
  if (i === shot) return;
  shot = i;
  el("prev").disabled = i === 0;
  el("next").disabled = i === cut.shots.length - 1;
  el("counter").textContent = pad(i + 1) + " / " + pad(cut.shots.length);
  el("intention").textContent = cut.shots[i][2];
  Array.from(el("segments").children).forEach((seg, n) => {
    seg.className = n < i ? "past" : n === i ? "on" : "";
  });
  markActive();
}

function markActive() {
  if (view === "recipe") return;
  const panel = el("panel");
  const markers = Array.from(panel.children);
  const active = markers.filter(m => Number(m.dataset.shot) <= shot).pop();
  if (!active || active.getAttribute("aria-current") === "true") return;
  markers.forEach(m => m.setAttribute("aria-current", String(m === active)));
  if (panel.matches(":hover") && !film.paused) return;
  const a = active.getBoundingClientRect(), b = panel.getBoundingClientRect();
  if (a.bottom > b.bottom) panel.scrollTop += a.bottom - b.bottom;
  else if (a.top < b.top) panel.scrollTop += a.top - b.top;
}

function panelFor(mode) {
  view = mode;
  const panel = el("panel");
  document.querySelectorAll("[data-view]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.view === mode)));
  panel.replaceChildren();
  panel.scrollTop = 0;
  if (mode === "recipe") {
    for (const [label, key] of [["结构","method"],["声音","sound"],["色彩","color"],["练习","exercise"]]) {
      const p = make("p", "", "lesson");
      p.append(make("b", label), cut[key]);
      panel.append(p);
    }
    return;
  }
  const items = mode === "chapters" ? cut.chapters :
    cut.shots.map(([a,b,note,src,t,fx], i) => [i+1, note, [pad(i+1) + " 镜", b-a+" 帧", fx, src+" / "+stamp(t)].join(" · ")]);
  items.forEach(([n, name, hint]) => {
    const b = make("button", "", "marker");
    b.dataset.shot = n - 1;
    const body = make("span");
    body.append(make("b", name), make("small", hint));
    b.append(make("time", stamp(cut.shots[n-1][0] / cut.fps)), body);
    b.onclick = () => {
      jump(n-1, true);
      if (film.getBoundingClientRect().bottom < 100) el("film").scrollIntoView({block:"center"});
    };
    panel.append(b);
  });
  markActive();
}

function buildShelf() {
  const options = ["全部", ...new Set(CUTS.map(d => d.category))];
  for (const option of options) {
    const b = make("button", option);
    b.onclick = () => {
      category = option;
      updateShelf();
    };
    el("filters").append(b);
  }
  for (const d of CUTS) {
    const b = make("button", "", "card");
    b.setAttribute("aria-label", d.style + " · 播放《" + d.title + "》");
    const thumb = make("span", "", "thumb");
    const img = make("img");
    img.alt = "";
    img.src = "media/" + d.id + ".jpg";
    thumb.append(img, make("time", stamp(d.frames / d.fps, false)));
    b.append(thumb, make("b",d.style), make("small",d.title));
    b.onclick = () => {
      loadCut(d);
      pointTo();
      play();
      if (film.getBoundingClientRect().top < 0) window.scrollTo(0,0);
    };
    el("cards").append(b);
  }
}

function updateShelf() {
  Array.from(el("filters").children).forEach(b => b.setAttribute("aria-pressed", String(b.textContent === category)));
  let n = 0;
  Array.from(el("cards").children).forEach((b,i) => {
    b.hidden = category !== "全部" && CUTS[i].category !== category;
    b.setAttribute("aria-current", String(CUTS[i] === cut));
    if (!b.hidden) n++;
  });
  el("count").textContent = pad(n) + " 部";
}

function loadCut(d, target) {
  film.pause();
  cut = d;
  shot = -1;
  pending = null;
  document.title = d.title + " · " + d.style + " ｜ Astra Cut 剪辑风格库";
  const time = d.frames / d.fps;
  el("poster").hidden = false;
  el("poster").setAttribute("aria-label","播放成片《" + d.title + "》");
  el("problem").hidden = true;
  el("still").src = "media/" + d.id + ".jpg";
  el("source").textContent = d.source;
  el("en").textContent = d.en;
  el("title").textContent = d.title;
  el("length").textContent = stamp(time,false);
  el("total").textContent = stamp(time);
  el("number").textContent = pad(CUTS.indexOf(d)+1);
  el("style").textContent = d.style;
  el("hook").textContent = d.hook;
  el("stats").textContent = d.fps + " FPS · " + d.shots.length + " 镜";
  el("paper").href = repo + "docs/" + d.id + ".md";
  el("json").href = repo + "examples/" + d.id + ".json";
  el("json").textContent = d.paper ? "纸剪 JSON ↗" : "时间线 JSON ↗";
  el("scrub").max = d.frames - 1;
  el("segments").replaceChildren(...d.shots.map(([a],i) => {
    const s = make("span");
    const next = d.shots[i+1];
    s.style.width = 100 * ((next ? next[0] : d.frames) - a) / d.frames + "%";
    return s;
  }));
  film.controls = false;
  film.setAttribute("inert","");
  film.setAttribute("aria-label", d.title + "，含画内字幕");
  film.preload = "metadata";
  film.src = el("fallback").href = "media/" + d.id + ".mp4";
  film.load();
  film.playbackRate = 1;
  updateShelf();
  panelFor("chapters");
  if (Number.isInteger(target) && d.shots[target]) seek(d.shots[target][0]);
  else sync();
}

function route() {
  const [id, n] = location.hash.slice(1).split("/");
  const selected = CUTS.find(d => d.id === id) || CUTS[0];
  category = "全部";
  loadCut(selected, Number(n)-1);
}

function exportCSV() {
  const rows = [["镜号","起帧","出帧(不含)","FPS","成片入秒","成片出秒","源","源入秒","处理","剪辑意图"]];
  cut.shots.forEach(([a,b,note,source,t,change], i) => {
    rows.push([i+1,a,b,cut.fps,(a/cut.fps).toFixed(4),(b/cut.fps).toFixed(4),source,t,change,note]);
  });
  const quote = val => {
    const s = String(val).replace(/"/g,'""');
    return '"' + (/^\s*[=+@-]/.test(s) ? "'" : "") + s + '"';
  };
  const file = new Blob(["\ufeff",rows.map(row => row.map(quote).join(",")).join("\r\n")], {type:"text/csv;charset=utf-8"});
  const link = make("a");
  link.download = cut.title + "_逐镜表.csv";
  link.href = URL.createObjectURL(file);
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href),3000);
}

function transport() {
  const label = film.paused ? "播放" : "暂停";
  el("play").title = label;
  el("play").setAttribute("aria-label", label);
  el("play").querySelector("path").setAttribute("d",film.paused ? "M5 2l13 8-13 8z" : "M4 3h4v14H4zm8 0h4v14h-4z");
  cancelAnimationFrame(frameLoop);
  function tick() {
    sync();
    if (!film.paused) frameLoop = requestAnimationFrame(tick);
  }
  tick();
}

el("browse").onclick = () => document.querySelector(".shelf").scrollIntoView({block:"start"});
el("poster").onclick = play;
el("play").onclick = () => film.paused ? play() : film.pause();
el("prev").onclick = () => jump(shot-1, false);
el("next").onclick = () => jump(shot+1, false);
el("slow").onclick = () => film.playbackRate = film.playbackRate === .5 ? 1 : .5;
el("scrub").oninput = e => seek(Number(e.target.value));
el("scrub").onchange = () => pointTo(shot);
el("csv").onclick = exportCSV;
document.querySelectorAll("[data-view]").forEach(b => b.onclick = () => panelFor(b.dataset.view));
film.onloadedmetadata = () => { if (pending != null) seek(pending); };
film.onseeked = film.ontimeupdate = sync;
film.onplay = film.onpause = transport;
film.onratechange = () => el("slow").setAttribute("aria-pressed", String(film.playbackRate === .5));
film.onerror = () => { el("problem").hidden = false; };
window.addEventListener("hashchange", route);
buildShelf();
route();
