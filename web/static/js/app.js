const form = document.getElementById("eval-form");
const btnExportPdf = document.getElementById("btn-export-pdf");
const btnExportPdfResult = document.getElementById("btn-export-pdf-result");
const resultActions = document.getElementById("result-actions");
let lastPayload = null;
const resultPanel = document.getElementById("result-panel");
const resultEmpty = document.getElementById("result-empty");
const resultContent = document.getElementById("result-content");
const resultError = document.getElementById("result-error");

const STAT_LABELS = {
  ip: "局数 IP",
  k9: "K/9",
  bb9: "BB/9",
  hr9: "HR/9",
  k_bb: "K/BB",
  era: "ERA",
  whip: "WHIP",
  fip: "FIP",
  k_pct: "K%",
  bb_pct: "BB%",
  k_bb_pct: "K-BB%",
  era_fip_gap: "ERA−FIP",
};

const STAT_ORDER = ["k9", "bb9", "era", "whip", "fip", "k_bb", "hr9", "k_pct"];
const COMPARE_KEYS = ["era", "fip", "whip", "k9", "bb9", "hr9", "k_bb"];

function flattenSample(data) {
  const flat = { name: data.name };
  if (data.current) {
    const c = data.current;
    flat.curr_games = c.games;
    flat.curr_ip = c.ip;
    flat.curr_k = c.k;
    flat.curr_bb = c.bb;
    flat.curr_h = c.h;
    flat.curr_hr = c.hr;
    flat.curr_er = c.er;
    flat.curr_bf = c.bf;
    flat.curr_era = c.era;
    flat.curr_whip = c.whip;
    flat.curr_fip = c.fip;
  }
  if (data.last) {
    const l = data.last;
    flat.last_games = l.games;
    flat.last_ip = l.ip;
    flat.last_k = l.k;
    flat.last_bb = l.bb;
    flat.last_h = l.h;
    flat.last_hr = l.hr;
    flat.last_er = l.er;
    flat.last_era = l.era;
    flat.last_whip = l.whip;
    flat.last_fip = l.fip;
  }
  if (data.last5) {
    const f = data.last5;
    flat.last5_ip = f.ip;
    flat.last5_k = f.k;
    flat.last5_bb = f.bb;
    flat.last5_h = f.h;
    flat.last5_hr = f.hr;
    flat.last5_er = f.er;
    flat.last5_era = f.era;
  }
  return flat;
}

function formToPayload() {
  const data = {};
  const fd = new FormData(form);
  for (const [key, value] of fd.entries()) {
    if (value !== "") data[key] = value;
  }
  return data;
}

function fillForm(data) {
  const flat = data.current ? flattenSample(data) : data;
  for (const el of form.elements) {
    if (!el.name) continue;
    const v = flat[el.name];
    el.value = v !== undefined && v !== null ? v : "";
  }
}

async function loadSample(name) {
  const res = await fetch(`/api/samples/${name}`);
  const json = await res.json();
  if (json.ok) {
    fillForm(json.data);
    await runAnalyze();
  }
}

async function exportPdf() {
  const payload = lastPayload || formToPayload();
  if (!payload.curr_ip && !payload.last_ip) {
    alert("请先填写本赛季或上赛季数据");
    return;
  }

  btnExportPdf.disabled = true;
  if (btnExportPdfResult) btnExportPdfResult.disabled = true;

  try {
    const res = await fetch("/api/export/pdf", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      alert(err.error || "PDF 导出失败");
      return;
    }

    const blob = await res.blob();
    const disp = res.headers.get("Content-Disposition") || "";
    const match = disp.match(/filename\*?=(?:UTF-8'')?["']?([^"';]+)/i);
    const filename = match
      ? decodeURIComponent(match[1])
      : `投手测评_${payload.name || "report"}.pdf`;

    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  } catch {
    alert("导出失败，请确认服务已启动");
  } finally {
    btnExportPdf.disabled = false;
    if (btnExportPdfResult) btnExportPdfResult.disabled = false;
  }
}

async function runAnalyze() {
  resultPanel.classList.add("loading");
  resultError.classList.add("hidden");
  lastPayload = formToPayload();

  try {
    const res = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(lastPayload),
    });
    const json = await res.json();

    if (!json.ok) {
      showError(json.error || "分析失败");
      return;
    }

    renderReport(json.report);
    btnExportPdf.disabled = false;
    if (resultActions) resultActions.classList.remove("hidden");
  } catch {
    showError("网络错误，请确认服务已启动（运行 start.bat）");
  } finally {
    resultPanel.classList.remove("loading");
  }
}

function showError(msg) {
  resultEmpty.classList.add("hidden");
  resultContent.classList.add("hidden");
  resultError.textContent = msg;
  resultError.classList.remove("hidden");
}

function renderStatGrid(containerId, stats, keys) {
  const el = document.getElementById(containerId);
  el.innerHTML = "";
  for (const key of keys || STAT_ORDER) {
    if (stats[key] === undefined) continue;
    const card = document.createElement("div");
    card.className = "stat-card";
    card.innerHTML = `<span class="label">${STAT_LABELS[key] || key}</span><span class="value">${stats[key]}</span>`;
    el.appendChild(card);
  }
}

function verdictClass(verdict) {
  if (/进步|上升|向好|优秀|出色|火热/.test(verdict)) return "verdict-up";
  if (/退步|下降|回落|低迷|偏弱|堪忧|恶化/.test(verdict)) return "verdict-down";
  return "verdict-flat";
}

function renderCommentary(commentary) {
  const block = document.getElementById("commentary-block");
  if (!commentary) {
    block.classList.add("hidden");
    return;
  }
  block.classList.remove("hidden");

  document.getElementById("commentary-overview").textContent = commentary.overview || "";
  const conclusionEl = document.getElementById("commentary-conclusion");
  if (commentary.conclusion) {
    conclusionEl.textContent = commentary.conclusion;
    conclusionEl.classList.remove("hidden");
  } else {
    conclusionEl.classList.add("hidden");
  }

  const container = document.getElementById("commentary-sections");
  container.innerHTML = "";

  for (const key of ["current_season", "season_comparison", "last5_trend"]) {
    const sec = commentary[key];
    if (!sec) continue;

    const card = document.createElement("article");
    card.className = "commentary-card";
    const vc = verdictClass(sec.verdict);

    let bodyHtml = "";
    for (const p of sec.paragraphs || []) {
      bodyHtml += `<p>${p}</p>`;
    }

    let highlightsHtml = "";
    if (sec.highlights?.length) {
      highlightsHtml =
        "<ul class=\"commentary-highlights\">" +
        sec.highlights.map((h) => `<li>${h}</li>`).join("") +
        "</ul>";
    }

    card.innerHTML = `
      <div class="commentary-card-header">
        <span class="commentary-card-title">${sec.title}</span>
        <span class="commentary-verdict ${vc}">${sec.verdict}</span>
      </div>
      <p class="commentary-summary">${sec.summary}</p>
      <div class="commentary-body">${bodyHtml}</div>
      ${highlightsHtml}
    `;
    container.appendChild(card);
  }
}

function renderSeasonCompare(sc) {
  const block = document.getElementById("season-compare-block");
  if (!sc) {
    block.classList.add("hidden");
    return;
  }
  block.classList.remove("hidden");

  document.getElementById("season-weight-hint").textContent =
    `本赛季 ${sc.games_current} 场（权重 ${sc.weight_current_pct}%）· ` +
    `上赛季 ${sc.games_last} 场（权重 ${sc.weight_last_pct}%）`;

  const tbody = document.querySelector("#season-compare-table tbody");
  tbody.innerHTML = "";

  for (const key of COMPARE_KEYS) {
    if (sc.deltas[key] === undefined) continue;
    const tr = document.createElement("tr");
    const delta = sc.deltas[key];
    const deltaClass = delta < 0 && ["era", "whip", "fip", "bb9", "hr9"].includes(key)
      ? "delta-good"
      : delta > 0 && ["k9", "k_bb"].includes(key)
        ? "delta-good"
        : delta === 0
          ? ""
          : "delta-bad";
    tr.innerHTML = `
      <td>${STAT_LABELS[key] || key}</td>
      <td>${sc.current_rates[key]}</td>
      <td>${sc.last_rates[key]}</td>
      <td class="${deltaClass}">${delta > 0 ? "+" : ""}${delta}</td>
    `;
    tbody.appendChild(tr);
  }
}

function renderReport(report) {
  resultEmpty.classList.add("hidden");
  resultError.classList.add("hidden");
  resultContent.classList.remove("hidden");

  document.getElementById("pitcher-name").textContent = report.pitcher_name;
  document.getElementById("overall-score").textContent = report.overall_score;

  const ring = document.getElementById("score-ring");
  ring.style.setProperty("--pct", `${report.overall_score}%`);

  const gradeEl = document.getElementById("overall-grade");
  gradeEl.textContent = `等级 ${report.overall_grade}`;
  gradeEl.className = `badge badge-grade grade-${report.overall_grade}`;

  document.getElementById("level-label").textContent = report.level_label;
  document.getElementById("status-label").textContent = report.status_label;

  const basisEl = document.getElementById("eval-basis");
  const basis = report.derived_stats?.evaluation_basis;
  if (basis) {
    basisEl.textContent = basis;
    basisEl.classList.remove("hidden");
  } else {
    basisEl.classList.add("hidden");
  }

  renderCommentary(report.commentary);
  renderSeasonCompare(report.season_comparison);

  const last5Block = document.getElementById("last5-block");
  if (report.last5_stats) {
    last5Block.classList.remove("hidden");
    renderStatGrid("last5-stats", report.last5_stats, ["ip", "era", "k9", "bb9", "whip", "fip"]);
  } else {
    last5Block.classList.add("hidden");
  }

  renderStatGrid("derived-stats", report.derived_stats);

  const dimsEl = document.getElementById("dimensions");
  dimsEl.innerHTML = "";
  for (const dim of report.dimensions) {
    const card = document.createElement("div");
    card.className = "dim-card";
    card.innerHTML = `
      <div class="dim-header">
        <span class="dim-name">${dim.name}</span>
        <span class="dim-grade grade-${dim.grade}">${dim.grade} · ${dim.score}分</span>
      </div>
      <div class="dim-bar"><div class="dim-bar-fill" style="width:0%"></div></div>
      <p class="dim-summary">${dim.summary}</p>
    `;
    dimsEl.appendChild(card);
    requestAnimationFrame(() => {
      card.querySelector(".dim-bar-fill").style.width = `${dim.score}%`;
    });
  }

  renderList("insights", report.insights, "insights-block");
  renderList("warnings", report.warnings, "warnings-block");
}

function renderList(id, items, blockId) {
  const ul = document.getElementById(id);
  const block = document.getElementById(blockId);
  ul.innerHTML = "";
  if (!items?.length) {
    block.classList.add("hidden");
    return;
  }
  block.classList.remove("hidden");
  for (const text of items) {
    const li = document.createElement("li");
    li.textContent = text;
    ul.appendChild(li);
  }
}

form.addEventListener("submit", (e) => {
  e.preventDefault();
  runAnalyze();
});

form.addEventListener("reset", () => {
  setTimeout(() => {
    resultContent.classList.add("hidden");
    resultError.classList.add("hidden");
    resultEmpty.classList.remove("hidden");
    if (resultActions) resultActions.classList.add("hidden");
    btnExportPdf.disabled = true;
    lastPayload = null;
  }, 0);
});

btnExportPdf?.addEventListener("click", exportPdf);
btnExportPdfResult?.addEventListener("click", exportPdf);

document.querySelectorAll("[data-sample]").forEach((btn) => {
  btn.addEventListener("click", () => loadSample(btn.dataset.sample));
});
