(function (global) {
  "use strict";

  const STREAK_KEY = "ogrenci_streak";
  const QUIZ_SCORES_KEY = "ogrenci_quiz_scores";
  const FLASH_PROGRESS_KEY = "ogrenci_flash_progress";
  const QUIZ_PROGRESS_KEY = "ogrenci_quiz_progress";

  let toastContainer = null;

  function init() {
    toastContainer = document.getElementById("toast-container");
  }

  function showToast(message, type = "info") {
    if (!toastContainer) init();
    if (!toastContainer) return;

    const el = document.createElement("div");
    el.className = "toast";
    if (type === "error") el.classList.add("is-error");
    if (type === "success") el.classList.add("is-success");
    el.textContent = message;
    toastContainer.appendChild(el);

    window.setTimeout(() => {
      el.remove();
    }, 4200);
  }

  function showConfirm({ title = "Onay", message = "", confirmLabel = "Onayla", cancelLabel = "Vazgeç" } = {}) {
    return new Promise((resolve) => {
      const backdrop = document.getElementById("confirm-modal");
      const titleEl = document.getElementById("confirm-title");
      const messageEl = document.getElementById("confirm-message");
      const btnOk = document.getElementById("confirm-ok");
      const btnCancel = document.getElementById("confirm-cancel");

      if (!backdrop || !titleEl || !messageEl || !btnOk || !btnCancel) {
        resolve(false);
        return;
      }

      titleEl.textContent = title;
      messageEl.textContent = message;
      btnOk.textContent = confirmLabel;
      btnCancel.textContent = cancelLabel;
      backdrop.hidden = false;

      function cleanup(result) {
        backdrop.hidden = true;
        btnOk.removeEventListener("click", onOk);
        btnCancel.removeEventListener("click", onCancel);
        backdrop.removeEventListener("click", onBackdrop);
        resolve(result);
      }

      function onOk() {
        cleanup(true);
      }
      function onCancel() {
        cleanup(false);
      }
      function onBackdrop(e) {
        if (e.target === backdrop) cleanup(false);
      }

      btnOk.addEventListener("click", onOk);
      btnCancel.addEventListener("click", onCancel);
      backdrop.addEventListener("click", onBackdrop);
    });
  }

  function showPrompt({ title = "Giriş", label = "", defaultValue = "" } = {}) {
    return new Promise((resolve) => {
      const backdrop = document.getElementById("prompt-modal");
      const titleEl = document.getElementById("prompt-title");
      const labelEl = document.getElementById("prompt-label");
      const input = document.getElementById("prompt-input");
      const btnOk = document.getElementById("prompt-ok");
      const btnCancel = document.getElementById("prompt-cancel");

      if (!backdrop || !titleEl || !labelEl || !input || !btnOk || !btnCancel) {
        resolve(null);
        return;
      }

      titleEl.textContent = title;
      labelEl.textContent = label;
      input.value = defaultValue;
      backdrop.hidden = false;
      input.focus();
      input.select();

      function cleanup(result) {
        backdrop.hidden = true;
        btnOk.removeEventListener("click", onOk);
        btnCancel.removeEventListener("click", onCancel);
        backdrop.removeEventListener("click", onBackdrop);
        input.removeEventListener("keydown", onKey);
        resolve(result);
      }

      function onOk() {
        const val = (input.value || "").trim();
        cleanup(val || null);
      }
      function onCancel() {
        cleanup(null);
      }
      function onBackdrop(e) {
        if (e.target === backdrop) cleanup(null);
      }
      function onKey(e) {
        if (e.key === "Enter") {
          e.preventDefault();
          onOk();
        }
        if (e.key === "Escape") onCancel();
      }

      btnOk.addEventListener("click", onOk);
      btnCancel.addEventListener("click", onCancel);
      backdrop.addEventListener("click", onBackdrop);
      input.addEventListener("keydown", onKey);
    });
  }

  function formatDateLabel(value) {
    if (!value) return "—";
    const normalized = String(value).replace(" ", "T");
    const date = new Date(normalized);
    if (Number.isNaN(date.getTime())) return String(value);
    return date.toLocaleString("tr-TR", {
      day: "2-digit",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  function daysAgoLabel(value) {
    if (!value) return "Henüz Çalışılmadı";
    const normalized = String(value).replace(" ", "T");
    const date = new Date(normalized);
    if (Number.isNaN(date.getTime())) return "—";
    const now = new Date();
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    const that = new Date(date.getFullYear(), date.getMonth(), date.getDate());
    const diff = Math.round((today - that) / 86400000);
    if (diff === 0) return "Bugün";
    if (diff === 1) return "1 Gün Önce";
    return `${diff} Gün Önce`;
  }

  function formatStudyDuration(totalSeconds) {
    const seconds = Math.max(0, Number(totalSeconds) || 0);
    if (seconds < 60) return `${seconds} sn`;
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    if (hours > 0) return minutes > 0 ? `${hours} sa ${minutes} dk` : `${hours} sa`;
    return `${minutes} dk`;
  }

  function todayKey() {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  }

  function loadStreakMap() {
    try {
      return JSON.parse(localStorage.getItem(STREAK_KEY) || "{}");
    } catch {
      return {};
    }
  }

  function saveStreakMap(map) {
    localStorage.setItem(STREAK_KEY, JSON.stringify(map));
  }

  function recordStudyDay(courseId) {
    const map = loadStreakMap();
    const key = String(courseId);
    const today = todayKey();
    const entry = map[key] || { count: 0, lastDate: null, days: {} };

    entry.days = entry.days || {};
    entry.days[today] = (entry.days[today] || 0) + 1;

    const yesterday = new Date();
    yesterday.setDate(yesterday.getDate() - 1);
    const yKey = `${yesterday.getFullYear()}-${String(yesterday.getMonth() + 1).padStart(2, "0")}-${String(yesterday.getDate()).padStart(2, "0")}`;

    if (entry.lastDate === today) {
    } else if (entry.lastDate === yKey) {
      entry.count += 1;
    } else {
      entry.count = 1;
    }
    entry.lastDate = today;
    map[key] = entry;
    saveStreakMap(map);
    return entry.count;
  }

  function getStreak(courseId) {
    const map = loadStreakMap();
    return (map[String(courseId)] && map[String(courseId)].count) || 0;
  }

  function getHeatmapDays(courseId, weeks = 13) {
    const map = loadStreakMap();
    const days = (map[String(courseId)] && map[String(courseId)].days) || {};
    const cells = [];
    const total = weeks * 7;
    const start = new Date();
    start.setDate(start.getDate() - total + 1);

    for (let i = 0; i < total; i++) {
      const d = new Date(start);
      d.setDate(start.getDate() + i);
      const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
      const count = days[key] || 0;
      let level = 0;
      if (count >= 4) level = 4;
      else if (count >= 3) level = 3;
      else if (count >= 2) level = 2;
      else if (count >= 1) level = 1;
      cells.push({ key, level });
    }
    return cells;
  }

  function getQuizScore(courseId, quizId) {
    try {
      const all = JSON.parse(localStorage.getItem(QUIZ_SCORES_KEY) || "{}");
      return all[`${courseId}_${quizId}`] || null;
    } catch {
      return null;
    }
  }

  function saveQuizScore(courseId, quizId, correct, total) {
    const all = JSON.parse(localStorage.getItem(QUIZ_SCORES_KEY) || "{}");
    all[`${courseId}_${quizId}`] = {
      correct,
      total,
      percent: total > 0 ? Math.round((correct / total) * 100) : 0,
      date: new Date().toISOString(),
    };
    localStorage.setItem(QUIZ_SCORES_KEY, JSON.stringify(all));
  }

  function clearQuizScore(courseId, quizId) {
    try {
      const all = JSON.parse(localStorage.getItem(QUIZ_SCORES_KEY) || "{}");
      delete all[`${courseId}_${quizId}`];
      localStorage.setItem(QUIZ_SCORES_KEY, JSON.stringify(all));
    } catch {
    }
  }

  function getFlashProgress(courseId, setId) {
    try {
      const all = JSON.parse(localStorage.getItem(FLASH_PROGRESS_KEY) || "{}");
      const raw = all[`${courseId}_${setId}`];
      if (!raw || typeof raw !== "object") {
        return { index: 0, studied: 0, total: 0, results: {}, completed: false };
      }
      const total = Number(raw.total) || 0;
      const studied = Number(raw.studied) || 0;
      let index = Number(raw.index);
      if (!Number.isFinite(index)) {
        index = studied < total ? studied : 0;
      }
      const results = raw.results && typeof raw.results === "object" ? raw.results : {};
      const answered = Object.keys(results).length;
      return {
        index: Math.max(0, index),
        studied: Math.max(0, studied, answered),
        total,
        results,
        completed: total > 0 && answered >= total,
        date: raw.date || null,
      };
    } catch {
      return { index: 0, studied: 0, total: 0, results: {}, completed: false };
    }
  }

  function saveFlashProgress(courseId, setId, data) {
    let payload = data;
    if (typeof data === "number") {
      const studied = data;
      const total = arguments[3];
      payload = {
        studied,
        total: Number(total) || 0,
        index: studied < Number(total) ? studied : Math.max(0, Number(total) - 1),
        completed: Number(total) > 0 && studied >= Number(total),
        results: {},
      };
    }
    const all = JSON.parse(localStorage.getItem(FLASH_PROGRESS_KEY) || "{}");
    const total = Number(payload.total) || 0;
    const studied = Number(payload.studied) || 0;
    let index = Number(payload.index);
    if (!Number.isFinite(index)) index = studied < total ? studied : 0;
    const results = payload.results && typeof payload.results === "object" ? payload.results : {};
    const answered = Object.keys(results).length;
    all[`${courseId}_${setId}`] = {
      index: Math.max(0, index),
      studied: Math.max(0, studied, answered),
      total,
      results,
      completed: !!payload.completed || (total > 0 && answered >= total),
      date: new Date().toISOString(),
    };
    localStorage.setItem(FLASH_PROGRESS_KEY, JSON.stringify(all));
  }

  function clearFlashProgress(courseId, setId) {
    try {
      const all = JSON.parse(localStorage.getItem(FLASH_PROGRESS_KEY) || "{}");
      delete all[`${courseId}_${setId}`];
      localStorage.setItem(FLASH_PROGRESS_KEY, JSON.stringify(all));
    } catch {
      /* yoksay */
    }
  }

  function getFlashKnownUnknownTotals() {
    try {
      const all = JSON.parse(localStorage.getItem(FLASH_PROGRESS_KEY) || "{}");
      let known = 0;
      let unknown = 0;
      Object.keys(all).forEach((key) => {
        const results = all[key] && all[key].results;
        if (!results || typeof results !== "object") return;
        Object.keys(results).forEach((cardId) => {
          if (results[cardId] === true) known += 1;
          else if (results[cardId] === false) unknown += 1;
        });
      });
      return { known, unknown };
    } catch {
      return { known: 0, unknown: 0 };
    }
  }

  function getQuizProgress(courseId, quizId) {
    try {
      const all = JSON.parse(localStorage.getItem(QUIZ_PROGRESS_KEY) || "{}");
      const raw = all[`${courseId}_${quizId}`];
      if (!raw || typeof raw !== "object") {
        return {
          index: 0,
          phase: "question",
          answers: {},
          total: 0,
          answered: 0,
          completed: false,
        };
      }
      const answers = raw.answers && typeof raw.answers === "object" ? raw.answers : {};
      return {
        index: Math.max(0, Number(raw.index) || 0),
        phase: raw.phase === "feedback" || raw.phase === "summary" ? raw.phase : "question",
        answers,
        total: Number(raw.total) || 0,
        answered: Object.keys(answers).length,
        completed: !!raw.completed || raw.phase === "summary",
        date: raw.date || null,
      };
    } catch {
      return {
        index: 0,
        phase: "question",
        answers: {},
        total: 0,
        answered: 0,
        completed: false,
      };
    }
  }

  function saveQuizProgress(courseId, quizId, data) {
    const all = JSON.parse(localStorage.getItem(QUIZ_PROGRESS_KEY) || "{}");
    const answers = data.answers && typeof data.answers === "object" ? data.answers : {};
    all[`${courseId}_${quizId}`] = {
      index: Math.max(0, Number(data.index) || 0),
      phase: data.phase === "feedback" || data.phase === "summary" ? data.phase : "question",
      answers,
      total: Number(data.total) || 0,
      answered: Object.keys(answers).length,
      completed: !!data.completed || data.phase === "summary",
      date: new Date().toISOString(),
    };
    localStorage.setItem(QUIZ_PROGRESS_KEY, JSON.stringify(all));
  }

  function clearQuizProgress(courseId, quizId) {
    try {
      const all = JSON.parse(localStorage.getItem(QUIZ_PROGRESS_KEY) || "{}");
      delete all[`${courseId}_${quizId}`];
      localStorage.setItem(QUIZ_PROGRESS_KEY, JSON.stringify(all));
    } catch {
      /* yoksay */
    }
  }

  function statusLabel(status) {
    const map = {
      pending: "Bekliyor",
      extracted: "Metin çıkarıldı",
      indexing: "İndeksleniyor…",
      ready: "Hazır",
      failed: "Hata",
    };
    return map[status] || status || "—";
  }

  function formatSourceChip(filename, page) {
    const name = filename || "belge.pdf";
    const p = page != null ? page : 0;
    return `${name} · s.${p}`;
  }

  function autoResizeTextarea(textarea) {
    if (!textarea) return;
    textarea.style.height = "auto";
    textarea.style.height = `${Math.min(textarea.scrollHeight, 160)}px`;
  }

  function formatShortWeekday(dateStr) {
    if (!dateStr) return "";
    const d = new Date(`${dateStr}T12:00:00`);
    if (Number.isNaN(d.getTime())) return dateStr;
    return d.toLocaleDateString("tr-TR", { weekday: "short" });
  }

  function drawBarChart(canvas, values, labels, options) {
    if (global.AppCharts) global.AppCharts.drawBarChart(canvas, values, labels, options);
  }

  function drawLineChart(canvas, values, options) {
    if (global.AppCharts) global.AppCharts.drawLineChart(canvas, values, options);
  }

  global.AppUI = {
    init,
    showToast,
    showConfirm,
    showPrompt,
    formatDateLabel,
    daysAgoLabel,
    formatStudyDuration,
    recordStudyDay,
    getStreak,
    getHeatmapDays,
    getQuizScore,
    saveQuizScore,
    clearQuizScore,
    getFlashProgress,
    saveFlashProgress,
    clearFlashProgress,
    getFlashKnownUnknownTotals,
    getQuizProgress,
    saveQuizProgress,
    clearQuizProgress,
    statusLabel,
    formatSourceChip,
    formatShortWeekday,
    autoResizeTextarea,
    drawBarChart,
    drawLineChart,
  };
})(window);
