/**
 * Webkit overlay for Millennium v3 (Steam Desktop) — Bilingual FR / EN.
 * Injected via isolated CDP world (.millennium/Dist/webkit.js) to bypass Steam CSP.
 * Uses pure DOM creation (no innerHTML / eval / Function) for strict security compliance.
 */
(function () {
  "use strict";

  const PLUGIN_NAME = "steam-compatibility-checker";
  const BANNER_ID = "scc-millennium-banner";

  const lang = (document.documentElement.lang || navigator.language || "en")
    .toLowerCase()
    .startsWith("fr")
    ? "fr"
    : "en";

  const I18N = {
    fr: {
      loading: "Analyse de la compatibilité de votre PC et ProtonDB...",
      showDetails: "Voir les détails",
      hideDetails: "Masquer les détails",
      reports: "retours ProtonDB",
      cpu: "Processeur (CPU)",
      gpu: "Carte graphique (GPU)",
      ram: "Mémoire vive (RAM)",
      storage: "Stockage libre",
      unit: "Go",
      levels: {
        recommended: "Recommandée",
        minimum: "Minimale / Réglages",
        insufficient: "Insuffisante",
        incompatible: "Incompatible",
        unknown: "À vérifier",
      },
      status: {
        recommended: "Min: ✓  Rec: ✓",
        minimum: "Min: ✓  Rec: ✕",
        insufficient: "Min: ✕",
        unknown: "Inconnu",
      },
    },
    en: {
      loading: "Checking your PC hardware and ProtonDB compatibility...",
      showDetails: "Show details",
      hideDetails: "Hide details",
      reports: "ProtonDB reports",
      cpu: "Processor (CPU)",
      gpu: "Graphics (GPU)",
      ram: "Memory (RAM)",
      storage: "Free storage",
      unit: "GB",
      levels: {
        recommended: "Recommended",
        minimum: "Minimum / Tweaks",
        insufficient: "Insufficient",
        incompatible: "Incompatible",
        unknown: "Needs check",
      },
      status: {
        recommended: "Min: ✓  Rec: ✓",
        minimum: "Min: ✓  Rec: ✕",
        insufficient: "Min: ✕",
        unknown: "Unknown",
      },
    },
  };

  const t = I18N[lang];

  const LEVEL_STYLE = {
    recommended: {
      bg: "linear-gradient(135deg, #1b4d33 0%, #153826 100%)",
      border: "#3ba56d",
      badgeBg: "#2e8b57",
      badgeFg: "#e6fff1",
      icon: "✓",
    },
    minimum: {
      bg: "linear-gradient(135deg, #4d3a12 0%, #36290c 100%)",
      border: "#d4a017",
      badgeBg: "#b58900",
      badgeFg: "#fff9db",
      icon: "!",
    },
    insufficient: {
      bg: "linear-gradient(135deg, #4f1d1d 0%, #381414 100%)",
      border: "#d9534f",
      badgeBg: "#a93226",
      badgeFg: "#ffe5e5",
      icon: "✕",
    },
    incompatible: {
      bg: "linear-gradient(135deg, #4a1212 0%, #2d0b0b 100%)",
      border: "#c0392b",
      badgeBg: "#7b1d1d",
      badgeFg: "#ffd6d6",
      icon: "✕",
    },
    unknown: {
      bg: "linear-gradient(135deg, #22303f 0%, #18232e 100%)",
      border: "#5c7e9e",
      badgeBg: "#3d5368",
      badgeFg: "#dce6f0",
      icon: "?",
    },
  };

  const PROTON_COLORS = {
    native: { bg: "#1a6f5c", fg: "#d6fff5" },
    platinum: { bg: "#b4c7dc", fg: "#101826" },
    gold: { bg: "#cfb53b", fg: "#1a1400" },
    silver: { bg: "#a6a6a6", fg: "#1a1a1a" },
    bronze: { bg: "#cd7f32", fg: "#1f0f00" },
    borked: { bg: "#b02a2a", fg: "#ffe5e5" },
    unknown: { bg: "#3a4654", fg: "#cbd5e1" },
  };

  const STATUS_COLOR = {
    recommended: "#4ade80",
    minimum: "#fbbf24",
    insufficient: "#f87171",
    unknown: "#94a3b8",
  };

  function el(tag, cssText, text) {
    const node = document.createElement(tag);
    if (cssText) node.style.cssText = cssText;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function makePill(text, bg, fg, fontSize) {
    return el(
      "span",
      `display:inline-block;padding:3px 9px;border-radius:999px;background:${bg};color:${fg};font-weight:700;font-size:${fontSize || "11px"};`,
      text
    );
  }

  function getAppIdFromUrl() {
    const match = window.location.pathname.match(/\/app\/(\d{2,10})\b/);
    return match ? parseInt(match[1], 10) : null;
  }

  async function callBackend(method, args) {
    const api = window.Millennium;
    if (!api || typeof api.callServerMethod !== "function") {
      throw new Error("Millennium API unavailable on this page.");
    }
    const raw = await api.callServerMethod(PLUGIN_NAME, method, args || {});
    return typeof raw === "string" ? JSON.parse(raw) : raw;
  }

  function findInsertTarget() {
    const leftCol = document.querySelector(".leftcol.game_description_column");
    if (leftCol) {
      return { node: leftCol, mode: "prepend" };
    }
    const purchase =
      document.querySelector(".game_area_purchase") ||
      document.querySelector("#game_area_purchase");
    if (purchase && purchase.parentNode) {
      return { node: purchase, mode: "before" };
    }
    const fallback =
      document.querySelector(".rightcol.game_meta_data") ||
      document.querySelector(".apphub_HomeHeaderContent");
    if (fallback && fallback.parentNode) {
      return { node: fallback, mode: "before" };
    }
    return null;
  }

  function renderLoading(target) {
    const existing = document.getElementById(BANNER_ID);
    if (existing) existing.remove();

    const box = el(
      "div",
      "margin:0 0 14px 0;padding:12px 14px;border-radius:4px;background:#1b2838;border:1px solid #2a475e;color:#c7d5e0;font-family:'Motiva Sans',Arial,sans-serif;font-size:13px;",
      t.loading
    );
    box.id = BANNER_ID;
    if (target.mode === "prepend") {
      target.node.insertBefore(box, target.node.firstChild);
    } else {
      target.node.parentNode.insertBefore(box, target.node);
    }
    return box;
  }

  function buildCheckRow(title, status, localText, reqText) {
    const color = STATUS_COLOR[status] || STATUS_COLOR.unknown;
    const statusText = t.status[status] || t.status.unknown;

    const row = el(
      "div",
      "display:flex;justify-content:space-between;gap:12px;padding:6px 0;border-top:1px solid rgba(255,255,255,0.08);font-size:12px;"
    );
    const left = el("div", "flex:1;min-width:0;");
    left.appendChild(el("div", "font-weight:600;color:#ffffff;", title));
    left.appendChild(el("div", "color:#c7d5e0;word-break:break-word;", `PC: ${localText || "?"}`));
    if (reqText) {
      left.appendChild(el("div", "color:#8f98a0;font-size:11px;word-break:break-word;", reqText));
    }
    const right = el(
      "div",
      `white-space:nowrap;font-weight:700;color:${color};align-self:center;`,
      statusText
    );
    row.appendChild(left);
    row.appendChild(right);
    return row;
  }

  function renderReport(container, report) {
    container.textContent = "";
    if (report.error) {
      container.style.borderColor = "#d9534f";
      container.textContent = `Compat Checker: ${report.error}`;
      return;
    }

    const level = LEVEL_STYLE[report.overall] || LEVEL_STYLE.unknown;
    const levelLabel = t.levels[report.overall] || t.levels.unknown;
    const pTier = String(report.protondb?.tier || "unknown").toLowerCase();
    const pColor = PROTON_COLORS[pTier] || PROTON_COLORS.unknown;
    const checks = report.checks || {};

    container.style.background = level.bg;
    container.style.borderColor = level.border;

    // Header bar
    const header = el(
      "div",
      "display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;"
    );
    const badges = el("div", "display:flex;align-items:center;gap:8px;flex-wrap:wrap;");

    const mainBadge = el(
      "span",
      `display:inline-flex;align-items:center;gap:5px;padding:3px 10px;border-radius:999px;background:${level.badgeBg};color:${level.badgeFg};font-weight:700;font-size:12px;`
    );
    mainBadge.appendChild(el("span", "", level.icon));
    mainBadge.appendChild(el("span", "", levelLabel));
    badges.appendChild(mainBadge);

    if (report.overall === "recommended" || report.overall === "minimum") {
      badges.appendChild(makePill("Min: ✓", "#1f6f43", "#d8ffe8", "11px"));
      if (report.overall === "recommended") {
        badges.appendChild(makePill("Rec: ✓", "#1f6f43", "#d8ffe8", "11px"));
      } else {
        badges.appendChild(makePill("Rec: ✕", "#8a5a00", "#fff1c2", "11px"));
      }
    }

    badges.appendChild(
      makePill(report.protondb?.label || "ProtonDB", pColor.bg, pColor.fg, "12px")
    );

    const toggleBtn = el(
      "button",
      "background:rgba(255,255,255,0.12);border:1px solid rgba(255,255,255,0.2);color:#fff;padding:4px 10px;border-radius:3px;cursor:pointer;font-size:11px;",
      t.showDetails
    );
    toggleBtn.type = "button";

    header.appendChild(badges);
    header.appendChild(toggleBtn);
    container.appendChild(header);

    // Summary line
    const summaryDiv = el("div", "margin-top:8px;font-size:13px;color:#edf2f7;", report.summary || "");
    if (report.protondb?.total_reports > 0) {
      summaryDiv.appendChild(
        el(
          "span",
          "color:#b8c7d4;font-size:11px;",
          ` (${report.protondb.total_reports} ${t.reports})`
        )
      );
    }
    container.appendChild(summaryDiv);

    // Collapsible details section
    const details = el("div", "display:none;margin-top:10px;");
    const fmtReq = (minStr, recStr) => [minStr, recStr].filter(Boolean).join(" | ");

    details.appendChild(
      buildCheckRow(
        t.cpu,
        checks.cpu?.status,
        checks.cpu?.local_match ? `${checks.cpu.local} (${checks.cpu.local_match})` : checks.cpu?.local,
        fmtReq(
          checks.cpu?.min_raw ? `Min: ${checks.cpu.min_raw}` : "",
          checks.cpu?.rec_raw ? `Rec: ${checks.cpu.rec_raw}` : ""
        )
      )
    );
    details.appendChild(
      buildCheckRow(
        t.gpu,
        checks.gpu?.status,
        checks.gpu?.local_match ? `${checks.gpu.local} (${checks.gpu.local_match})` : checks.gpu?.local,
        fmtReq(
          checks.gpu?.min_raw ? `Min: ${checks.gpu.min_raw}` : "",
          checks.gpu?.rec_raw ? `Rec: ${checks.gpu.rec_raw}` : ""
        )
      )
    );
    details.appendChild(
      buildCheckRow(
        t.ram,
        checks.ram?.status,
        `${checks.ram?.local_gb ?? "?"} ${t.unit}`,
        fmtReq(
          checks.ram?.min_gb ? `Min: ${checks.ram.min_gb} ${t.unit}` : "",
          checks.ram?.rec_gb ? `Rec: ${checks.ram.rec_gb} ${t.unit}` : ""
        )
      )
    );
    details.appendChild(
      buildCheckRow(
        t.storage,
        checks.storage?.status,
        `${checks.storage?.local_free_gb ?? "?"} ${t.unit}`,
        fmtReq(
          checks.storage?.min_gb ? `Min: ${checks.storage.min_gb} ${t.unit}` : "",
          checks.storage?.rec_gb ? `Rec: ${checks.storage.rec_gb} ${t.unit}` : ""
        )
      )
    );
    container.appendChild(details);

    toggleBtn.addEventListener("click", () => {
      const open = details.style.display === "block";
      details.style.display = open ? "none" : "block";
      toggleBtn.textContent = open ? t.showDetails : t.hideDetails;
    });
  }

  async function init() {
    const appid = getAppIdFromUrl();
    if (!appid) return;

    console.log("[SteamCompatChecker] Detected AppID:", appid);

    const target = findInsertTarget();
    if (!target) {
      console.warn("[SteamCompatChecker] Insert target not found on page.");
      return;
    }

    const banner = renderLoading(target);
    try {
      const report = await callBackend("check_game", { appid, lang });
      renderReport(banner, report);
      console.log("[SteamCompatChecker] Rendered report:", report.overall, report.protondb?.label);
    } catch (err) {
      banner.style.borderColor = "#d9534f";
      banner.textContent = `Compat Checker: ${err.message || err}`;
      console.error("[SteamCompatChecker] Error:", err);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, { once: true });
  } else {
    void init();
  }
})();
