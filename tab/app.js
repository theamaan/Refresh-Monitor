/* ============================================================
   app.js — Teams Tab for Power BI Refresh Monitor
   Initialises the Teams JS SDK, fetches /api/pbi/status,
   renders the table, and auto-refreshes every 60 seconds.
   ============================================================ */

(function () {
  "use strict";

  // ---------------------------------------------------------------------------
  // Teams SDK init + theme
  // ---------------------------------------------------------------------------
  microsoftTeams.app.initialize().then(function () {
    microsoftTeams.app.getContext().then(function (ctx) {
      applyTheme(ctx.app && ctx.app.theme ? ctx.app.theme : "default");
    });
    microsoftTeams.app.registerOnThemeChangeHandler(applyTheme);
  });

  function applyTheme(theme) {
    document.body.setAttribute("data-theme", theme || "default");
  }

  // ---------------------------------------------------------------------------
  // DOM refs
  // ---------------------------------------------------------------------------
  const loadingEl   = document.getElementById("loading");
  const errorEl     = document.getElementById("error");
  const errorMsgEl  = document.getElementById("error-msg");
  const emptyEl     = document.getElementById("empty");
  const wrapperEl   = document.getElementById("table-wrapper");
  const tbodyEl     = document.getElementById("table-body");
  const lastUpdEl   = document.getElementById("last-updated");
  const refreshBtn  = document.getElementById("refresh-btn");

  // ---------------------------------------------------------------------------
  // Helpers
  // ---------------------------------------------------------------------------

  function show(el) { el.classList.remove("hidden"); }
  function hide(el) { el.classList.add("hidden"); }

  /**
   * Format an ISO-8601 UTC string into "M/D/YYYY, H:MM AM/PM" local time.
   * Returns "—" for null/empty values.
   */
  function formatDate(isoStr) {
    if (!isoStr) return "—";
    try {
      return new Date(isoStr).toLocaleString(undefined, {
        month:  "numeric",
        day:    "numeric",
        year:   "numeric",
        hour:   "numeric",
        minute: "2-digit",
        hour12: true,
      });
    } catch (_) {
      return isoStr;
    }
  }

  /** Map Power BI status string → CSS badge class */
  function badgeClass(status) {
    switch ((status || "").toLowerCase()) {
      case "completed": return "badge badge-completed";
      case "failed":    return "badge badge-failed";
      case "unknown":   return "badge badge-unknown";
      case "disabled":  return "badge badge-disabled";
      default:          return "badge badge-unknown";
    }
  }

  /** Escape text to prevent XSS when injecting into innerHTML */
  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  // ---------------------------------------------------------------------------
  // Render
  // ---------------------------------------------------------------------------

  function renderRows(items) {
    tbodyEl.innerHTML = items.map(function (item) {
      const name        = esc(item.name || "Unknown");
      const type        = esc(item.type || "—");
      const lastRefresh = formatDate(item.lastRefreshEnd || item.lastRefreshStart);
      const nextRefresh = formatDate(item.nextRefresh);
      const status      = esc(item.status || "—");
      const cls         = badgeClass(item.status);

      return `<tr>
        <td class="col-name">${name}</td>
        <td>${type}</td>
        <td>${lastRefresh}</td>
        <td>${nextRefresh}</td>
        <td><span class="${cls}">${status}</span></td>
      </tr>`;
    }).join("");
  }

  // ---------------------------------------------------------------------------
  // Data fetch
  // ---------------------------------------------------------------------------

  let isLoading = false;

  async function load(isInitial) {
    if (isLoading) return;
    isLoading = true;

    if (isInitial) {
      hide(errorEl);
      hide(emptyEl);
      hide(wrapperEl);
      show(loadingEl);
    }

    // Spin the manual refresh button
    refreshBtn.classList.add("spinning");

    try {
      const response = await fetch("/api/pbi/status");
      if (!response.ok) {
        throw new Error(`Server returned ${response.status}`);
      }

      const data = await response.json();
      const items = data.items || [];

      hide(loadingEl);
      hide(errorEl);

      if (items.length === 0) {
        hide(wrapperEl);
        show(emptyEl);
      } else {
        hide(emptyEl);
        renderRows(items);
        show(wrapperEl);
      }

      if (data.lastUpdated) {
        lastUpdEl.textContent = "Synced " + formatDate(data.lastUpdated);
      }

    } catch (err) {
      hide(loadingEl);
      hide(wrapperEl);
      hide(emptyEl);
      errorMsgEl.textContent = "Could not load data: " + err.message;
      show(errorEl);
    } finally {
      isLoading = false;
      refreshBtn.classList.remove("spinning");
    }
  }

  // ---------------------------------------------------------------------------
  // Wiring
  // ---------------------------------------------------------------------------

  refreshBtn.addEventListener("click", function () { load(false); });

  // Initial load
  load(true);

  // Auto-refresh every 60 seconds
  setInterval(function () { load(false); }, 60_000);

})();
