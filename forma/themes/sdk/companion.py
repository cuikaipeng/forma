"""Shared client-side companion overlay for dark 3D themes.

Injects MIT Axiomatic Design dual-axis metrics, one-click High-DPI Poster PNG
export, and a Git Timeline playback bar into galaxy/tower/bonsai/city without
duplicating code across theme templates.
"""

from __future__ import annotations

COMPANION_HTML = r"""
<style>
  .forma-export-btn {
    border: 1px solid rgba(148, 163, 184, 0.34);
    background: rgba(15, 23, 42, 0.55);
    color: #e2e8f0;
    font-size: 11.5px;
    font-weight: 500;
    padding: 4px 10px;
    border-radius: 999px;
    cursor: pointer;
    white-space: nowrap;
    transition: background-color 0.18s ease, border-color 0.18s ease;
  }
  .forma-export-btn:hover { background: rgba(56, 189, 248, 0.24); border-color: rgba(125, 211, 252, 0.65); color: #ffffff; }
  .forma-tl-dock {
    pointer-events: auto;
    position: absolute;
    left: 50%;
    transform: translateX(-50%);
    bottom: 62px;
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 6px 12px;
    border-radius: 999px;
    background: rgba(2, 6, 23, 0.78);
    border: 1px solid rgba(148, 163, 184, 0.26);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    color: #e2e8f0;
    font-size: 11px;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    z-index: 14;
    max-width: min(90%, 460px);
  }
  .forma-tl-dock button {
    border: 1px solid rgba(148, 163, 184, 0.32);
    background: rgba(15, 23, 42, 0.7);
    color: #f8fafc;
    border-radius: 999px;
    padding: 2px 8px;
    font-size: 11px;
    cursor: pointer;
  }
  .forma-tl-dock input[type="range"] { width: 120px; accent-color: #38bdf8; cursor: pointer; }
  .forma-tl-info { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 220px; color: #cbd5e1; }
  .forma-ax-box {
    padding-bottom: 7px;
    margin-bottom: 7px;
    border-bottom: 1px solid rgba(148, 163, 184, 0.20);
    font-size: 11.5px;
  }
  .forma-ax-line { display: flex; justify-content: space-between; margin-top: 3px; color: #cbd5e1; }
</style>
<script>
(function initFormaCompanion() {
  if (typeof REPORT === 'undefined') return;
  const stage = document.getElementById('stage-wrap');
  if (!stage) return;

  // 1. Inject MIT Axiomatic Design dual-axis block into dims-panel
  const dimsPanel = document.getElementById('dims-panel');
  const ax = REPORT.score && REPORT.score.axiomatic;
  if (dimsPanel && ax) {
    const axDiv = document.createElement('div');
    axDiv.className = 'forma-ax-box';
    axDiv.innerHTML =
      `<div style="font-weight:600;color:#f8fafc;margin-bottom:2px">MIT 公理双轴 (AAI)</div>` +
      `<div class="forma-ax-line"><span>独立性 Independence</span><strong style="color:#7dd3fc">${ax.independence}/100</strong></div>` +
      `<div class="forma-ax-line"><span>信息纯度 Information</span><strong style="color:#6ee7b7">${ax.information_quality}/100</strong></div>`;
    dimsPanel.insertBefore(axDiv, dimsPanel.firstChild);
  }

  // 2. One-click High-DPI Poster PNG Export button
  const modeSwitch = document.querySelector('.mode-switch');
  if (modeSwitch) {
    const expBtn = document.createElement('button');
    expBtn.type = 'button';
    expBtn.className = 'forma-export-btn';
    expBtn.textContent = '↓ 导出海报';
    expBtn.title = '导出高清 3D 架构海报 PNG';
    expBtn.onclick = () => {
      const srcCanvas = stage.querySelector('canvas');
      if (!srcCanvas) return;
      const out = document.createElement('canvas');
      out.width = 2048;
      out.height = 1280;
      const g = out.getContext('2d');
      g.fillStyle = '#030612';
      g.fillRect(0, 0, out.width, out.height);
      g.drawImage(srcCanvas, 0, 0, out.width, out.height);

      // Clean gallery poster frame + metadata footer
      g.strokeStyle = 'rgba(255,255,255,0.20)';
      g.lineWidth = 2;
      g.strokeRect(32, 32, out.width - 64, out.height - 64);

      const repo = (REPORT.summary.repo_name || 'forma').toUpperCase();
      const sc = REPORT.score;
      const axTxt = ax ? `  ·  IND ${ax.independence}  ·  INF ${ax.information_quality}` : '';
      g.fillStyle = 'rgba(2, 6, 23, 0.72)';
      g.fillRect(34, out.height - 118, out.width - 68, 84);
      g.fillStyle = '#f8fafc';
      g.font = '700 28px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
      g.fillText(`${repo}  ·  ${sc.total}/100 ${sc.grade_label}`, 64, out.height - 72);
      g.fillStyle = '#94a3b8';
      g.font = '500 17px ui-monospace, SFMono-Regular, Menlo, monospace';
      g.fillText(
        `${REPORT.summary.displayed_modules} MODULES  ·  ${REPORT.summary.edge_count} EDGES  ·  ${REPORT.summary.cycle_count} CYCLES  ·  ${REPORT.summary.prod_loc.toLocaleString()} LOC${axTxt}  ·  FORMA`,
        64, out.height - 46
      );

      const a = document.createElement('a');
      a.download = `${(REPORT.summary.repo_name || 'forma')}-forma-poster.png`;
      a.href = out.toDataURL('image/png');
      a.click();
    };
    modeSwitch.appendChild(expBtn);
  }

  // 3. Git Timeline Evolution Scrubber Dock (shown whenever REPORT.timeline has >= 2 frames)
  const tl = Array.isArray(REPORT.timeline) ? REPORT.timeline : [];
  if (tl.length > 1) {
    let idx = tl.length - 1;
    let timer = null;
    const dock = document.createElement('div');
    dock.className = 'forma-tl-dock';
    dock.innerHTML =
      `<button type="button" id="ftl-play">▶</button>` +
      `<input type="range" id="ftl-rng" min="0" max="${tl.length - 1}" value="${idx}" />` +
      `<span class="forma-tl-info" id="ftl-info"></span>`;
    stage.appendChild(dock);

    const playBtn = dock.querySelector('#ftl-play');
    const rngEl = dock.querySelector('#ftl-rng');
    const infoEl = dock.querySelector('#ftl-info');
    const scoreEl = document.getElementById('hud-score');
    const descEl = document.getElementById('hud-desc');

    const applyFrame = (k) => {
      idx = Math.max(0, Math.min(tl.length - 1, k));
      rngEl.value = String(idx);
      const f = tl[idx];
      const liveTag = idx === tl.length - 1 ? 'LIVE' : f.short_sha;
      infoEl.textContent = `${liveTag} · ${f.date} · ${f.score}分 · ${(f.prod_loc / 1000).toFixed(1)}k行`;
      if (scoreEl) scoreEl.textContent = `${f.score} 分 · IND ${f.independence} / INF ${f.information_quality}`;
      if (descEl) descEl.textContent = `[${f.date} ${f.short_sha}] ${f.message} (${f.displayed_modules}模块 · ${f.cycles}环)`;
    };

    rngEl.addEventListener('input', (e) => {
      if (timer) { clearInterval(timer); timer = null; playBtn.textContent = '▶'; }
      applyFrame(Number(e.target.value));
    });
    playBtn.onclick = () => {
      if (timer) { clearInterval(timer); timer = null; playBtn.textContent = '▶'; return; }
      if (idx >= tl.length - 1) applyFrame(0);
      playBtn.textContent = '⏸';
      timer = setInterval(() => {
        if (idx < tl.length - 1) applyFrame(idx + 1);
        else { clearInterval(timer); timer = null; playBtn.textContent = '▶'; }
      }, 1300);
    };
    applyFrame(idx);
  }
})();
</script>
"""
