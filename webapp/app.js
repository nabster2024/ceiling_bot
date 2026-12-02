const tg = window.Telegram.WebApp;
tg.ready();
tg.expand();

const canvas = document.getElementById("canvas");
const ctx = canvas.getContext("2d");
const areaEl = document.getElementById("area");
const perimeterEl = document.getElementById("perimeter");
const pointsEl = document.getElementById("points");
const scaleInput = document.getElementById("pxPerMeter");
const undoBtn = document.getElementById("undo");
const resetBtn = document.getElementById("reset");
const doneBtn = document.getElementById("done");

let points = [];
let pxPerMeter = 50;

function resize() {
  const rect = canvas.getBoundingClientRect();
  canvas.width = rect.width * devicePixelRatio;
  canvas.height = rect.height * devicePixelRatio;
  ctx.setTransform(devicePixelRatio, 0, 0, devicePixelRatio, 0, 0);
  draw();
}

function canvasPoint(evt) {
  const rect = canvas.getBoundingClientRect();
  const t = evt.touches ? evt.touches[0] : evt;
  return { x: t.clientX - rect.left, y: t.clientY - rect.top };
}

function addPoint(p) {
  points.push(p);
  draw();
}

function calcMetrics() {
  if (points.length < 3) return { area: 0, perimeter: 0 };
  let perimPx = 0;
  for (let i = 0; i < points.length; i++) {
    const a = points[i];
    const b = points[(i + 1) % points.length];
    perimPx += Math.hypot(b.x - a.x, b.y - a.y);
  }
  let areaPx2 = 0;
  for (let i = 0; i < points.length; i++) {
    const a = points[i];
    const b = points[(i + 1) % points.length];
    areaPx2 += a.x * b.y - b.x * a.y;
  }
  const areaPx = Math.abs(areaPx2) / 2;
  return {
    area: areaPx / (pxPerMeter * pxPerMeter),
    perimeter: perimPx / pxPerMeter,
  };
}

function draw() {
  const w = canvas.width / devicePixelRatio;
  const h = canvas.height / devicePixelRatio;
  ctx.clearRect(0, 0, w, h);

  // сетка
  ctx.strokeStyle = "rgba(0,0,0,.06)";
  ctx.lineWidth = 1;
  for (let x = 0; x < w; x += pxPerMeter) {
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
  }
  for (let y = 0; y < h; y += pxPerMeter) {
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
  }

  if (points.length === 0) { updateMetrics(); return; }

  ctx.beginPath();
  ctx.moveTo(points[0].x, points[0].y);
  for (let i = 1; i < points.length; i++) ctx.lineTo(points[i].x, points[i].y);
  if (points.length >= 3) ctx.closePath();

  ctx.fillStyle = "rgba(36, 129, 204, 0.15)";
  if (points.length >= 3) ctx.fill();

  ctx.strokeStyle = "#2481cc";
  ctx.lineWidth = 2;
  ctx.stroke();

  points.forEach((p, i) => {
    ctx.beginPath();
    ctx.arc(p.x, p.y, 6, 0, Math.PI * 2);
    ctx.fillStyle = "#2481cc";
    ctx.fill();
    ctx.strokeStyle = "#fff";
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.fillStyle = "#fff";
    ctx.font = "bold 10px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(String(i + 1), p.x, p.y);
  });

  ctx.font = "12px sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  for (let i = 0; i < points.length; i++) {
    const a = points[i];
    const b = points[(i + 1) % points.length];
    const len = Math.hypot(b.x - a.x, b.y - a.y) / pxPerMeter;
    if (len < 0.1) continue;
    const mx = (a.x + b.x) / 2;
    const my = (a.y + b.y) / 2;
    const text = `${len.toFixed(2)} м`;
    const tw = ctx.measureText(text).width + 8;
    ctx.fillStyle = "rgba(255,255,255,.85)";
    ctx.fillRect(mx - tw / 2, my - 9, tw, 18);
    ctx.fillStyle = "#000";
    ctx.fillText(text, mx, my);
  }

  updateMetrics();
}

function updateMetrics() {
  const { area, perimeter } = calcMetrics();
  areaEl.textContent = area.toFixed(2);
  perimeterEl.textContent = perimeter.toFixed(2);
  pointsEl.textContent = points.length;
  doneBtn.disabled = points.length < 3;
}

canvas.addEventListener("click", (e) => addPoint(canvasPoint(e)));
canvas.addEventListener("touchstart", (e) => {
  e.preventDefault();
  addPoint(canvasPoint(e));
}, { passive: false });

undoBtn.addEventListener("click", () => { points.pop(); draw(); });
resetBtn.addEventListener("click", () => { points = []; draw(); });

scaleInput.addEventListener("input", () => {
  const v = parseFloat(scaleInput.value);
  if (!isNaN(v) && v >= 5 && v <= 500) { pxPerMeter = v; draw(); }
});

doneBtn.addEventListener("click", () => {
  if (points.length < 3) return;
  const { area, perimeter } = calcMetrics();
  const payload = {
    area: +area.toFixed(2),
    perimeter: +perimeter.toFixed(2),
    points: points.map(p => ({ x: +p.x.toFixed(1), y: +p.y.toFixed(1) })),
    px_per_meter: pxPerMeter,
  };
  tg.sendData(JSON.stringify(payload));
  tg.close();
});

window.addEventListener("resize", resize);
resize();