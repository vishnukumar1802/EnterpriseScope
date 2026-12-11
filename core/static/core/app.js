/* EnterpriseScope - chart helpers (Chart.js) + small UI behaviour */
(function () {
  const C = {
    blue: "#2563eb", blueSoft: "rgba(37,99,235,.10)", violet: "#7c3aed", green: "#16a34a", amber: "#f59e0b",
    red: "#dc2626", slate: "#94a3b8", grid: "#eef1f6", text: "#64748b",
    palette: ["#2563eb", "#7c3aed", "#0ea5e9", "#16a34a", "#f59e0b", "#ec4899", "#14b8a6", "#64748b"],
    risk: { Low: "#16a34a", Medium: "#f59e0b", High: "#dc2626" },
  };

  // sidebar toggle on small screens
  document.addEventListener("click", (e) => {
    const sb = document.querySelector(".sidebar");
    if (!sb) return;
    if (e.target.closest(".menu-toggle")) sb.classList.toggle("open");
    else if (e.target.closest(".backdrop")) sb.classList.remove("open");
  });

  // apply dynamic styles from data-* attributes (keeps Django templates clean of inline CSS syntax)
  document.querySelectorAll("[data-style-width]").forEach((el) => { el.style.width = el.dataset.styleWidth; });
  document.querySelectorAll("[data-style-bg]").forEach((el) => { el.style.background = el.dataset.styleBg; });
  document.querySelectorAll("[data-style-color]").forEach((el) => { el.style.color = el.dataset.styleColor; });
  document.querySelectorAll("[data-style-height]").forEach((el) => { el.style.height = el.dataset.styleHeight; });
  document.querySelectorAll("[data-style-val]").forEach((el) => { el.style.setProperty("--val", el.dataset.styleVal); });
  document.querySelectorAll("[data-style-col]").forEach((el) => { el.style.setProperty("--col", el.dataset.styleCol); });

  if (!window.Chart) return;   // charts library not loaded (offline) - page still works without charts
  Chart.defaults.font.family = "Inter, system-ui, sans-serif";
  Chart.defaults.font.size = 12;
  Chart.defaults.color = C.text;
  Chart.defaults.plugins.legend.labels.usePointStyle = true;
  Chart.defaults.plugins.legend.labels.boxWidth = 8;
  Chart.defaults.plugins.tooltip.backgroundColor = "#0f172a";
  Chart.defaults.plugins.tooltip.padding = 10;
  Chart.defaults.plugins.tooltip.cornerRadius = 8;
  Chart.defaults.maintainAspectRatio = false;

  const inr = (v) => {
    const a = Math.abs(v);
    if (a >= 1e7) return "₹" + (v / 1e7).toFixed(2) + "Cr";
    if (a >= 1e5) return "₹" + (v / 1e5).toFixed(1) + "L";
    if (a >= 1e3) return "₹" + (v / 1e3).toFixed(0) + "K";
    return "₹" + Math.round(v);
  };
  const fmt = { inr, num: (v) => Number(v).toLocaleString("en-IN"), pct: (v) => v + "%", raw: (v) => v };
  const axes = (yFmt, opts = {}) => ({
    x: { grid: { display: false }, ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: opts.xTicks || 8 }, stacked: !!opts.stacked },
    y: {
      grid: { color: C.grid }, border: { display: false }, ticks: { callback: (v) => fmt[yFmt || "raw"](v), maxTicksLimit: 6 },
      beginAtZero: opts.zero !== false, stacked: !!opts.stacked, suggestedMax: opts.max
    },
  });
  const el = (id) => document.getElementById(id);

  const ES = {
    C, fmt,
    data(id) { const n = el(id); return n ? JSON.parse(n.textContent) : null; },

    /** actual history + model fit + dashed forecast */
    forecast(id, fc, yFmt = "inr", label = "Actual") {
      if (!el(id) || !fc) return;
      const labels = fc.labels.concat(fc.future_labels);
      const pad = (arr, before, after) => Array(before).fill(null).concat(arr, Array(after).fill(null));
      const n = fc.labels.length, f = fc.future_labels.length;
      const fcLine = pad([fc.actual[n - 1]].concat(fc.future), n - 1, 0);
      const datasets = [
        { label, data: pad(fc.actual, 0, f), borderColor: C.blue, backgroundColor: C.blueSoft, fill: true, tension: .35, pointRadius: 0, pointHoverRadius: 4, borderWidth: 2.2 },
        { label: "AI expected trend", data: pad(fc.fitted, 0, f), borderColor: C.slate, borderWidth: 1.4, borderDash: [3, 3], pointRadius: 0, tension: .35, fill: false },
        { label: "Forecast", data: fcLine, borderColor: C.violet, borderWidth: 2.4, borderDash: [6, 5], pointRadius: (c) => (c.dataIndex >= n ? 4 : 0), pointBackgroundColor: C.violet, tension: .3, fill: false },
      ];
      if (Array.isArray(fc.future_upper) && Array.isArray(fc.future_lower)) {
        const upLine = pad([fc.actual[n - 1]].concat(fc.future_upper), n - 1, 0);
        const loLine = pad([fc.actual[n - 1]].concat(fc.future_lower), n - 1, 0);
        datasets.push({ label: "95% upper bound", data: upLine, borderColor: "rgba(124,58,237,.25)", borderWidth: 1, borderDash: [2, 3], pointRadius: 0, tension: .3, fill: false });
        datasets.push({ label: "95% lower bound", data: loLine, borderColor: "rgba(124,58,237,.25)", backgroundColor: "rgba(124,58,237,.08)", borderWidth: 1, borderDash: [2, 3], pointRadius: 0, tension: .3, fill: "-1" });
      }
      new Chart(el(id), {
        type: "line",
        data: { labels, datasets },
        options: {
          interaction: { mode: "index", intersect: false }, scales: axes(yFmt, { xTicks: 9 }),
          plugins: { tooltip: { callbacks: { label: (c) => c.raw == null ? null : `${c.dataset.label}: ${fmt[yFmt](c.raw)}` } } }
        },
      });
    },

    line(id, labels, datasets, yFmt = "raw", opts = {}) {
      if (!el(id)) return;
      new Chart(el(id), {
        type: "line", data: {
          labels, datasets: datasets.map((d, i) => ({
            borderColor: d.color || C.palette[i], backgroundColor: d.fill ? C.blueSoft : "transparent", fill: !!d.fill,
            tension: .35, pointRadius: 0, pointHoverRadius: 4, borderWidth: 2.2, ...d
          }))
        },
        options: { interaction: { mode: "index", intersect: false }, scales: axes(yFmt, opts) }
      });
    },

    bar(id, labels, datasets, yFmt = "raw", opts = {}) {
      if (!el(id)) return;
      const horizontal = !!opts.horizontal;
      const sc = axes(yFmt, opts);
      new Chart(el(id), {
        type: "bar",
        data: {
          labels, datasets: datasets.map((d, i) => ({
            backgroundColor: d.color || C.palette[i], borderRadius: 6, borderSkipped: false,
            maxBarThickness: opts.thick || 34, ...d
          }))
        },
        options: {
          indexAxis: horizontal ? "y" : "x",
          scales: horizontal ? { x: { ...sc.y, grid: { color: C.grid } }, y: { grid: { display: false }, ticks: { autoSkip: false } } } : sc,
          plugins: {
            legend: { display: datasets.length > 1 },
            tooltip: { callbacks: { label: (c) => `${c.dataset.label || ""} ${fmt[yFmt](c.raw)}`.trim() } }
          },
        },
      });
    },

    donut(id, labels, values, colors, yFmt = "num", centerText) {
      if (!el(id)) return;
      const center = {
        id: "center", afterDraw(chart) {
          if (!centerText) return;
          const { ctx, chartArea: a } = chart;
          ctx.save(); ctx.textAlign = "center"; ctx.textBaseline = "middle";
          ctx.fillStyle = "#0f172a"; ctx.font = "700 20px Inter, sans-serif";
          ctx.fillText(centerText[0], (a.left + a.right) / 2, (a.top + a.bottom) / 2 - 8);
          ctx.fillStyle = "#64748b"; ctx.font = "500 11px Inter, sans-serif";
          ctx.fillText(centerText[1], (a.left + a.right) / 2, (a.top + a.bottom) / 2 + 12); ctx.restore();
        }
      };
      new Chart(el(id), {
        type: "doughnut",
        data: { labels, datasets: [{ data: values, backgroundColor: colors || C.palette, borderWidth: 3, borderColor: "#fff", hoverOffset: 4 }] },
        options: {
          cutout: "70%", plugins: {
            legend: { position: "bottom" },
            tooltip: { callbacks: { label: (c) => `${c.label}: ${fmt[yFmt](c.raw)}` } }
          }
        },
        plugins: [center],
      });
    },

    scatter(id, normal, anomaly) {
      if (!el(id)) return;
      new Chart(el(id), {
        type: "scatter",
        data: {
          datasets: [
            { label: "Normal", data: normal.map((p) => ({ x: Date.parse(p.x), y: p.y })), backgroundColor: "rgba(37,99,235,.25)", pointRadius: 3 },
            { label: "Unusual (AI flagged)", data: anomaly.map((p) => ({ x: Date.parse(p.x), y: p.y })), backgroundColor: C.red, pointRadius: 5, pointStyle: "triangle" },
          ]
        },
        options: {
          scales: {
            x: { type: "linear", grid: { display: false }, ticks: { maxTicksLimit: 7, callback: (v) => new Date(v).toLocaleDateString("en-IN", { month: "short", year: "2-digit" }) } },
            y: { type: "logarithmic", grid: { color: C.grid }, border: { display: false }, ticks: { callback: (v) => ([1e3, 1e4, 1e5, 1e6].includes(v) ? inr(v) : "") } }
          },
          plugins: { tooltip: { callbacks: { label: (c) => `${new Date(c.raw.x).toLocaleDateString("en-IN")}: ${inr(c.raw.y)}` } } }
        },
      });
    },

    /** JSON helpers for the what-if simulator (sends Django's CSRF token) */
    async get(url) {
      const r = await fetch(url, { headers: { Accept: "application/json" } });
      return r.json();
    },
    async post(url, body) {
      const token = (document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/) || [])[1] || "";
      const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json", "X-CSRFToken": token }, body: JSON.stringify(body) });
      return r.json();
    },

    /** SHAP "why" chart: red bars push risk up, green bars pull it down (percentage points) */
    whyChart(id, why) {
      const canvas = el(id);
      if (!canvas || !why) return;
      if (canvas._chart) canvas._chart.destroy();
      const f = why.factors.slice().sort((a, b) => b.impact - a.impact);
      canvas._chart = new Chart(canvas, {
        type: "bar",
        data: {
          labels: f.map((x) => `${x.feature} = ${x.value}`),
          datasets: [{ label: "Effect on risk (percentage points)", data: f.map((x) => x.impact),
                       backgroundColor: f.map((x) => (x.impact >= 0 ? C.red : C.green)), borderRadius: 5, maxBarThickness: 22 }],
        },
        options: {
          indexAxis: "y", plugins: { legend: { display: false },
            tooltip: { callbacks: { label: (c) => `${c.raw > 0 ? "+" : ""}${c.raw} points ${c.raw >= 0 ? "more" : "less"} risk` } } },
          scales: { x: { grid: { color: C.grid }, ticks: { callback: (v) => (v > 0 ? "+" : "") + v } }, y: { grid: { display: false } } },
        },
      });
    },
  };
  window.ES = ES;
})();
