const ROLES = {
  pitcher: {
    statLabels: {
      k9: "K/9", bb9: "BB/9", hr9: "HR/9", era: "ERA", whip: "WHIP", fip: "FIP",
      k_bb: "K/BB", k_pct: "K%", bb_pct: "BB%",
    },
    statOrder: ["k9", "bb9", "era", "whip", "fip", "k_bb", "hr9", "k_pct"],
    compareKeys: ["era", "fip", "whip", "k9", "bb9"],
    last5Keys: ["ip", "era", "k9", "bb9", "whip", "fip"],
    lowerBetterCompare: new Set(["era", "fip", "whip", "bb9", "hr9"]),
  },
  batter: {
    statLabels: {
      avg: "AVG", obp: "OBP", slg: "SLG", ops: "OPS", iso: "ISO",
      k_pct: "K%", bb_pct: "BB%", hr_pct: "HR%", bb_k: "BB/K",
    },
    statOrder: ["ops", "avg", "obp", "slg", "iso", "k_pct", "bb_pct", "hr_pct"],
    compareKeys: ["ops", "avg", "obp", "slg", "iso", "k_pct", "bb_pct"],
    last5Keys: ["pa", "ops", "avg", "obp", "slg", "k_pct"],
    lowerBetterCompare: new Set(["k_pct"]),
  },
  fielder: {
    statLabels: {
      fpct: "FPCT", err_rate: "失误率%", rf9: "RF9", dp_rate: "双杀率%",
      chances_per_g: "机会/场", drs: "DRS", oaa: "OAA",
    },
    statOrder: ["fpct", "err_rate", "rf9", "dp_rate", "chances_per_g", "drs", "oaa"],
    compareKeys: ["fpct", "err_rate", "rf9", "dp_rate", "drs", "oaa"],
    last5Keys: ["fpct", "err_rate", "rf9", "inn"],
    lowerBetterCompare: new Set(["err_rate"]),
  },
};

let currentRole = "pitcher";
let lastPayload = null;

const resultPanel = document.getElementById("result-panel");
const resultEmpty = document.getElementById("result-empty");
const resultContent = document.getElementById("result-content");
const resultError = document.getElementById("result-error");

function activeForm() {
  return document.getElementById(`form-${currentRole}`);
}

function formToPayload() {
  const data = {};
  const fd = new FormData(activeForm());
  for (const [k, v] of fd.entries()) if (v !== "") data[k] = v;
  return data;
}

function flattenSample(data) {
  const flat = { name: data.name };
  const mapSeason = (pfx, s) => {
    if (!s) return;
    flat[`${pfx}_games`] = s.games;
    Object.keys(s).forEach((k) => {
      if (k !== "games") flat[`${pfx}_${k}`] = s[k];
    });
  };
  mapSeason("curr", data.current);
  mapSeason("last", data.last);
  if (data.last5) {
    Object.keys(data.last5).forEach((k) => {
      flat[`last5_${k}`] = data.last5[k];
    });
  }
  return flat;
}

function fillForm(data) {
  const flat = data.current ? flattenSample(data) : data;
  const form = activeForm();
  for (const el of form.elements) {
    if (!el.name) continue;
    const v = flat[el.name];
    el.value = v !== undefined && v !== null ? v : "";
  }
}

function switchRole(role) {
  currentRole = role;
  document.querySelectorAll(".role-tab").forEach((t) => {
    t.classList.toggle("active", t.dataset.role === role);
  });
  document.querySelectorAll(".role-form").forEach((f) => {
    f.classList.toggle("hidden", f.dataset.role !== role);
  });
  resetResult();
}

function resetResult() {
  resultContent.classList.add("hidden");
  resultError.classList.add("hidden");
  resultEmpty.classList.remove("hidden");
  document.getElementById("btn-export-pdf").disabled = true;
  lastPayload = null;
}

async function runAnalyze() {
  resultPanel.classList.add("loading");
  resultError.classList.add("hidden");
  lastPayload = formToPayload();

  try {
    const res = await fetch(`/api/${currentRole}/analyze`, {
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
    document.getElementById("btn-export-pdf").disabled = false;
  } catch {
    showError("网络错误，请确认已运行 start.bat");
  } finally {
    resultPanel.classList.remove("loading");
  }
}

async function exportPdf() {
  const payload = lastPayload || formToPayload();
  try {
    const res = await fetch(`/api/${currentRole}/export/pdf`, {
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
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "report.pdf";
    a.click();
  } catch {
    alert("导出失败");
  }
}

function showError(msg) {
  resultEmpty.classList.add("hidden");
  resultContent.classList.add("hidden");
  resultError.textContent = msg;
  resultError.classList.remove("hidden");
}

function renderReport(report) {
  const cfg = ROLES[currentRole];
  resultEmpty.classList.add("hidden");
  resultError.classList.add("hidden");
  resultContent.classList.remove("hidden");

  const name = report.player_name || report.pitcher_name;
  document.getElementById("player-name").textContent = name;
  document.getElementById("overall-score").textContent = report.overall_score;
  document.getElementById("score-ring").style.setProperty("--pct", `${report.overall_score}%`);

  const gradeEl = document.getElementById("overall-grade");
  gradeEl.textContent = `等级 ${report.overall_grade}`;
  gradeEl.className = `badge badge-grade grade-${report.overall_grade}`;
  document.getElementById("level-label").textContent = report.level_label;
  document.getElementById("status-label").textContent = report.status_label;

  const basis = report.derived_stats?.evaluation_basis;
  const basisEl = document.getElementById("eval-basis");
  if (basis) {
    basisEl.textContent = basis;
    basisEl.classList.remove("hidden");
  } else basisEl.classList.add("hidden");

  renderCommentary(report.commentary);
  renderSeasonCompare(report.season_comparison, cfg);
  renderStatGrid("last5-stats", report.last5_stats, cfg.last5Keys, cfg.statLabels);
  renderStatGrid("derived-stats", report.derived_stats, cfg.statOrder, cfg.statLabels);
  renderDimensions(report.dimensions);
  renderWarnings(report.warnings);
}

function renderCommentary(c) {
  const block = document.getElementById("commentary-block");
  if (!c) {
    block.classList.add("hidden");
    return;
  }
  block.classList.remove("hidden");
  document.getElementById("commentary-overview").textContent = c.overview || "";
  const con = document.getElementById("commentary-conclusion");
  con.textContent = c.conclusion || "";
  con.classList.toggle("hidden", !c.conclusion);

  const box = document.getElementById("commentary-sections");
  box.innerHTML = "";
  for (const key of ["current_season", "season_comparison", "last5_trend"]) {
    const sec = c[key];
    if (!sec) continue;
    const card = document.createElement("article");
    card.className = "commentary-card";
    let body = sec.paragraphs.map((p) => `<p>${p}</p>`).join("");
    let hi = (sec.highlights || []).map((h) => `<li>${h}</li>`).join("");
    card.innerHTML = `
      <div class="commentary-card-header">
        <span class="commentary-card-title">${sec.title}</span>
        <span class="commentary-verdict">${sec.verdict}</span>
      </div>
      <p class="commentary-summary">${sec.summary}</p>
      <div class="commentary-body">${body}</div>
      <ul class="commentary-highlights">${hi}</ul>`;
    box.appendChild(card);
  }
}

function renderSeasonCompare(sc, cfg) {
  const block = document.getElementById("season-compare-block");
  if (!sc) {
    block.classList.add("hidden");
    return;
  }
  block.classList.remove("hidden");
  document.getElementById("season-weight-hint").textContent =
    `本赛季 ${sc.games_current} 场（${sc.weight_current_pct}%）· 上赛季 ${sc.games_last} 场（${sc.weight_last_pct}%）`;
  const tbody = document.querySelector("#season-compare-table tbody");
  tbody.innerHTML = "";
  for (const key of cfg.compareKeys) {
    if (sc.deltas[key] === undefined) continue;
    const tr = document.createElement("tr");
    const d = sc.deltas[key];
    const good = cfg.lowerBetterCompare.has(key) ? d < 0 : d > 0;
    tr.innerHTML = `
      <td>${cfg.statLabels[key] || key}</td>
      <td>${sc.current_rates[key]}</td>
      <td>${sc.last_rates[key]}</td>
      <td class="${good ? "delta-good" : d === 0 ? "" : "delta-bad"}">${d > 0 ? "+" : ""}${d}</td>`;
    tbody.appendChild(tr);
  }
}

function renderStatGrid(id, stats, keys, labels) {
  const el = document.getElementById(id);
  const block = document.getElementById("last5-block");
  if (!stats) {
    if (id === "last5-stats") block.classList.add("hidden");
    return;
  }
  if (id === "last5-stats") block.classList.remove("hidden");
  el.innerHTML = "";
  for (const key of keys) {
    if (stats[key] === undefined) continue;
    const card = document.createElement("div");
    card.className = "stat-card";
    card.innerHTML = `<span class="label">${labels[key] || key}</span><span class="value">${stats[key]}</span>`;
    el.appendChild(card);
  }
}

function renderDimensions(dims) {
  const el = document.getElementById("dimensions");
  el.innerHTML = "";
  for (const dim of dims) {
    const card = document.createElement("div");
    card.className = "dim-card";
    card.innerHTML = `
      <div class="dim-header"><span class="dim-name">${dim.name}</span>
      <span class="dim-grade grade-${dim.grade}">${dim.grade} · ${dim.score}分</span></div>
      <div class="dim-bar"><div class="dim-bar-fill" style="width:0%"></div></div>
      <p class="dim-summary">${dim.summary}</p>`;
    el.appendChild(card);
    requestAnimationFrame(() => {
      card.querySelector(".dim-bar-fill").style.width = `${dim.score}%`;
    });
  }
}

function renderWarnings(items) {
  const block = document.getElementById("warnings-block");
  const ul = document.getElementById("warnings");
  ul.innerHTML = "";
  if (!items?.length) {
    block.classList.add("hidden");
    return;
  }
  block.classList.remove("hidden");
  items.forEach((w) => {
    const li = document.createElement("li");
    li.textContent = w;
    ul.appendChild(li);
  });
}

async function loadSample(name) {
  const res = await fetch(`/api/samples/${name}`);
  const json = await res.json();
  if (json.ok) {
    fillForm(json.data);
    await runAnalyze();
  }
}

document.querySelectorAll(".role-tab").forEach((tab) => {
  tab.addEventListener("click", () => switchRole(tab.dataset.role));
});

document.getElementById("btn-analyze").addEventListener("click", runAnalyze);
document.getElementById("btn-export-pdf").addEventListener("click", exportPdf);
document.getElementById("btn-export-pdf-2")?.addEventListener("click", exportPdf);
document.getElementById("btn-clear").addEventListener("click", () => {
  activeForm().reset();
  resetResult();
});

document.querySelectorAll("[data-sample]").forEach((btn) => {
  btn.addEventListener("click", () => loadSample(btn.dataset.sample));
});
