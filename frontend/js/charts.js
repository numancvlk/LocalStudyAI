(function (global) {
  "use strict";

  function cssVar(name, fallback) {
    const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return value || fallback;
  }

  function getCourseColor() {
    return cssVar("--course-color", "#6F6BF0");
  }

  function parseColor(color) {
    if (!color) return { r: 111, g: 107, b: 240 };
    if (color.startsWith("#")) {
      const h = color.replace("#", "");
      const full = h.length === 3 ? h.split("").map((c) => c + c).join("") : h;
      const n = parseInt(full, 16);
      if (Number.isNaN(n)) return { r: 111, g: 107, b: 240 };
      return { r: (n >> 16) & 255, g: (n >> 8) & 255, b: n & 255 };
    }
    return { r: 111, g: 107, b: 240 };
  }

  function drawChartEmptyMessage(ctx, w, h, message) {
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = cssVar("--muted", "#8B8CA3");
    ctx.font = "13px Segoe UI";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(message, w / 2, h / 2);
  }

  function prepareCanvas(canvas) {
    const ctx = canvas.getContext("2d");
    if (!ctx) return null;
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    const w = rect.width || canvas.width || 400;
    const h = rect.height || canvas.height || 160;
    canvas.width = w * dpr;
    canvas.height = h * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx, w, h };
  }

  function drawBarChart(canvas, values, labels, options = {}) {
    if (!canvas) return;
    const prep = prepareCanvas(canvas);
    if (!prep) return;
    const { ctx, w, h } = prep;
    const hasData = values.some((v) => v > 0);
    if (!hasData) {
      drawChartEmptyMessage(ctx, w, h, options.emptyLabel || "Veri yok");
      canvas._chartBars = [];
      return;
    }

    ctx.clearRect(0, 0, w, h);
    const accent = options.color || getCourseColor();
    const max = Math.max(...values, 1);
    const padX = 24;
    const baseY = h - 28;
    const gap = 8;
    const barW = (w - padX * 2) / values.length - gap;
    const bars = [];

    ctx.strokeStyle = cssVar("--line-strong", "rgba(236,236,244,0.14)");
    ctx.beginPath();
    ctx.moveTo(padX, baseY);
    ctx.lineTo(w - padX, baseY);
    ctx.stroke();

    values.forEach((val, i) => {
      const barH = (val / max) * (baseY - 20);
      const x = padX + i * (barW + gap);
      const y = baseY - barH;
      const radius = Math.min(5, barW / 2);
      ctx.fillStyle = accent;
      ctx.beginPath();
      ctx.moveTo(x + radius, y);
      ctx.lineTo(x + barW - radius, y);
      ctx.quadraticCurveTo(x + barW, y, x + barW, y + radius);
      ctx.lineTo(x + barW, baseY);
      ctx.lineTo(x, baseY);
      ctx.lineTo(x, y + radius);
      ctx.quadraticCurveTo(x, y, x + radius, y);
      ctx.closePath();
      ctx.fill();

      ctx.fillStyle = cssVar("--muted", "#8B8CA3");
      ctx.font = "10px Segoe UI";
      ctx.textAlign = "center";
      ctx.fillText(labels[i] || "", x + barW / 2, h - 8);
      bars.push({ x, y, w: barW, h: barH, val, label: labels[i] });
    });

    canvas._chartBars = bars;
    canvas._chartSuffix = options.valueSuffix || " dk";
  }

  function attachBarChartTooltip(canvas, tooltipEl) {
    if (!canvas || !tooltipEl || canvas._tooltipBound) return;
    canvas._tooltipBound = true;

    canvas.addEventListener("mousemove", (e) => {
      const bars = canvas._chartBars || [];
      if (!bars.length) {
        tooltipEl.classList.remove("is-visible");
        return;
      }
      const rect = canvas.getBoundingClientRect();
      const mx = e.clientX - rect.left;
      const my = e.clientY - rect.top;
      const hit = bars.find((b) => mx >= b.x && mx <= b.x + b.w && my >= b.y && my <= b.y + b.h + 18);
      if (!hit) {
        tooltipEl.classList.remove("is-visible");
        return;
      }
      tooltipEl.textContent = `${hit.label}: ${hit.val}${canvas._chartSuffix || ""}`;
      tooltipEl.style.left = `${hit.x + hit.w / 2}px`;
      tooltipEl.style.top = `${hit.y - 6}px`;
      tooltipEl.classList.add("is-visible");
    });
    canvas.addEventListener("mouseleave", () => tooltipEl.classList.remove("is-visible"));
  }

  function drawLineChart(canvas, values, options = {}) {
    if (!canvas) return;
    const prep = prepareCanvas(canvas);
    if (!prep) return;
    const { ctx, w, h } = prep;
    const numeric = values.filter((v) => v != null && !Number.isNaN(v));
    if (!numeric.length) {
      drawChartEmptyMessage(ctx, w, h, options.emptyLabel || "Veri yok");
      return;
    }

    ctx.clearRect(0, 0, w, h);
    const accent = options.color || getCourseColor();
    const max = options.max != null ? options.max : Math.max(...numeric, 1);
    const pad = 22;
    const stepX = (w - pad * 2) / Math.max(values.length - 1, 1);
    const points = [];

    values.forEach((val, i) => {
      if (val == null || Number.isNaN(val)) return;
      const x = pad + i * stepX;
      const y = h - pad - (val / max) * (h - pad * 2);
      points.push({ x, y, val });
    });

    if (!points.length) {
      drawChartEmptyMessage(ctx, w, h, options.emptyLabel || "Veri yok");
      return;
    }

    const { r, g, b } = parseColor(accent);
    if (points.length >= 2) {
      const grad = ctx.createLinearGradient(0, pad, 0, h - pad);
      grad.addColorStop(0, `rgba(${r},${g},${b},0.22)`);
      grad.addColorStop(1, `rgba(${r},${g},${b},0.02)`);
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.moveTo(points[0].x, h - pad);
      points.forEach((p) => ctx.lineTo(p.x, p.y));
      ctx.lineTo(points[points.length - 1].x, h - pad);
      ctx.closePath();
      ctx.fill();
    }

    ctx.strokeStyle = accent;
    ctx.lineWidth = 2.5;
    ctx.lineJoin = "round";
    ctx.lineCap = "round";
    ctx.beginPath();
    points.forEach((p, i) => {
      if (i === 0) ctx.moveTo(p.x, p.y);
      else ctx.lineTo(p.x, p.y);
    });
    ctx.stroke();

    points.forEach((p) => {
      ctx.fillStyle = cssVar("--surface-raised", "#252636");
      ctx.beginPath();
      ctx.arc(p.x, p.y, 4.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = accent;
      ctx.beginPath();
      ctx.arc(p.x, p.y, 3, 0, Math.PI * 2);
      ctx.fill();
    });
  }

  function renderRatioDonut(container, correctPct, options = {}) {
    if (!container) return;
    const pct = Math.max(0, Math.min(100, Number(correctPct) || 0));
    const size = options.size || 120;
    const stroke = options.stroke || 14;
    const green = options.correctColor || cssVar("--ok", "#4FBF95");
    const red = options.wrongColor || cssVar("--err", "#E2605A");

    container.innerHTML = `
      <div class="quiz-donut-wrap" style="width:${size}px;height:${size}px;margin:0">
        <canvas class="quiz-donut-canvas" width="${size}" height="${size}" aria-hidden="true"></canvas>
        <div class="quiz-donut-center">
          <span class="quiz-donut-percent" style="color:${green}">%${pct}</span>
          <span class="quiz-donut-label">${options.label || "Doğru"}</span>
        </div>
      </div>`;

    const canvas = container.querySelector("canvas");
    drawDonutRing(canvas, size, stroke, [
      { pct, color: green },
      { pct: 100 - pct, color: red },
    ]);
  }

  function renderDonutChart(container, percent, options = {}) {
    if (!container) return;
    const pct = Math.max(0, Math.min(100, Number(percent) || 0));
    const color = options.color || getCourseColor();
    const size = options.size || 150;
    const stroke = options.stroke || 14;
    const track = options.trackColor || cssVar("--surface-sunken", "#171821");

    container.innerHTML = `
      <div class="quiz-donut-wrap" style="width:${size}px;height:${size}px">
        <canvas class="quiz-donut-canvas" width="${size}" height="${size}" aria-hidden="true"></canvas>
        <div class="quiz-donut-center">
          <span class="quiz-donut-percent">%${pct}</span>
          <span class="quiz-donut-label">${options.label || "Başarı"}</span>
        </div>
      </div>`;

    const canvas = container.querySelector("canvas");
    drawDonutRing(canvas, size, stroke, [
      { pct, color },
      { pct: 100 - pct, color: track },
    ]);
  }

  function drawDonutRing(canvas, size, stroke, segments) {
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = size * dpr;
    canvas.height = size * dpr;
    canvas.style.width = `${size}px`;
    canvas.style.height = `${size}px`;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const cx = size / 2;
    const cy = size / 2;
    const radius = (size - stroke) / 2;
    let start = -Math.PI / 2;

    segments.forEach((seg) => {
      const sweep = (seg.pct / 100) * Math.PI * 2;
      if (sweep <= 0) return;
      ctx.beginPath();
      ctx.arc(cx, cy, radius, start, start + sweep);
      ctx.strokeStyle = seg.color;
      ctx.lineWidth = stroke;
      ctx.lineCap = "round";
      ctx.stroke();
      start += sweep;
    });
  }

  global.AppCharts = {
    drawBarChart,
    drawLineChart,
    attachBarChartTooltip,
    renderDonutChart,
    renderRatioDonut,
    getCourseColor,
  };
})(window);
