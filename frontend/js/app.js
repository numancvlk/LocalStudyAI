(function () {
  "use strict";

  const state = () => window.AppState.get();
  const ui = () => window.AppUI;
  const api = () => window.AppB;
  const colors = () => window.AppColors;
  const charts = () => window.AppCharts;

  const els = {};

  function cacheElements() {
    const ids = [
      "app-shell", "sources-sidebar", "sources-overlay", "btn-toggle-sources", "nav-brand",
      "home-view", "courses-view", "course-view",
      "dash-stats", "dash-courses", "week-list",
      "dash-overview", "dash-donut", "dash-donut-legend", "dash-donut-flash", "dash-donut-flash-legend",
      "courses-page-grid", "courses-page-empty",
      "course-title",
      "btn-rename-course", "btn-delete-course", "btn-new-course",
      "btn-clear-chat",
      "chat-log", "chat-empty", "chat-form", "chat-input", "active-docs-chips",
      "btn-change-color", "color-modal", "color-modal-picker",
      "color-modal-cancel", "color-modal-ok", "new-course-color-picker",
      "document-list", "document-list-empty", "document-file-input", "drop-zone", "btn-upload-pdf",
      "flashcard-set-list", "flashcard-empty", "flashcard-list-header",
      "flashcard-overlay", "flashcard-detail-title", "btn-flashcard-back",
      "btn-generate-flashcards", "flashcard-study", "flashcard-summary", "flashcard-progress",
      "flashcard-3d", "flashcard-inner", "flashcard-front", "flashcard-back",
      "flashcard-hint", "flashcard-actions", "btn-flashcard-known", "btn-flashcard-unknown",
      "btn-flashcard-prev", "btn-flashcard-next",
      "quiz-set-list", "quiz-empty", "quiz-list-header",
      "quiz-overlay", "quiz-detail-title", "btn-quiz-back", "btn-generate-quiz",
      "quiz-flow", "quiz-summary", "quiz-progress-fill", "quiz-progress-label",
      "quiz-question-area",
      "summary-set-list", "summary-empty", "summary-list-header",
      "summary-overlay", "summary-detail-title", "summary-detail-meta",
      "btn-summary-back", "btn-generate-summary", "summary-view",
      "stats-grid",
      "generate-modal", "generate-modal-title", "generate-modal-close",
      "generate-form", "generate-title-label", "generate-title",
      "generate-count-group", "generate-count-label", "generate-count",
      "generate-difficulty-group", "generate-length-group",
      "generate-form-error", "generate-cancel", "generate-submit",
      "new-course-modal", "new-course-input", "new-course-cancel", "new-course-ok",
    ];
    ids.forEach((id) => {
      els[id] = document.getElementById(id);
    });
    els.tabs = document.querySelectorAll(".tab");
    els.panels = document.querySelectorAll(".tab-panel");
    els.navItems = document.querySelectorAll(".top-nav-item");
  }

  // —— Yardımcılar ——

  function setBusy(isBusy) {
    state().busy = isBusy;
    const s = state();
    if (els["btn-new-course"]) els["btn-new-course"].disabled = isBusy;
    if (els["btn-clear-chat"]) els["btn-clear-chat"].disabled = isBusy;
    if (els["btn-rename-course"]) els["btn-rename-course"].disabled = isBusy;
    if (els["btn-delete-course"]) els["btn-delete-course"].disabled = isBusy;
    if (els["btn-change-color"]) els["btn-change-color"].disabled = isBusy;
    if (els["chat-input"]) els["chat-input"].disabled = isBusy;
    if (els["btn-upload-pdf"]) els["btn-upload-pdf"].disabled = isBusy;
    if (els["document-file-input"]) els["document-file-input"].disabled = isBusy;
    if (els["btn-generate-flashcards"]) els["btn-generate-flashcards"].disabled = isBusy;
    if (els["btn-generate-quiz"]) els["btn-generate-quiz"].disabled = isBusy;
    if (els["btn-generate-summary"]) els["btn-generate-summary"].disabled = isBusy;
    if (els["generate-submit"]) els["generate-submit"].disabled = isBusy;
  }

  function notifyError(error) {
    ui().showToast((error && error.message) || "Bir hata oluştu.", "error");
    console.warn(error);
  }

  function recordActivity(activity) {
    const s = state();
    if (s.activeCourseId == null) return;
    api().recordStatisticsActivity(s.activeCourseId, activity).catch((e) => console.warn(e));
  }

  function isStudyContextActive() {
    const s = state();
    if (s.activeCourseId == null) return false;
    if (s.activeTab === "chat") return true;
    if (s.activeTab === "flashcards" && s.activeFlashcardSet && s.activeFlashcardSet.phase !== "summary") return true;
    if (s.activeTab === "quizzes" && s.activeQuiz && s.quizPhase !== "summary") return true;
    return false;
  }

  function stopStudyFlushTimer() {
    const s = state();
    if (s.studyFlushTimer != null) {
      clearInterval(s.studyFlushTimer);
      s.studyFlushTimer = null;
    }
  }

  function startStudyFlushTimer() {
    stopStudyFlushTimer();
    if (!isStudyContextActive()) return;
    const s = state();
    s.studyFlushTimer = setInterval(() => {
      flushStudyTime(false).catch((e) => console.warn(e));
    }, window.AppState.STUDY_FLUSH_INTERVAL_MS);
  }

  async function flushStudyTime(resetTimer) {
    const s = state();
    if (!s.studyTimer || s.activeCourseId == null) return;
    if (s.studyTimer.courseId !== s.activeCourseId) {
      s.studyTimer = null;
      return;
    }
    const elapsed = Math.floor((Date.now() - s.studyTimer.startedAt) / 1000);
    if (elapsed < 1) {
      if (resetTimer) s.studyTimer = null;
      return;
    }
    const courseId = s.studyTimer.courseId;
    if (resetTimer) s.studyTimer = null;
    else s.studyTimer.startedAt = Date.now();
    await api().recordStatisticsActivity(courseId, { study_seconds: elapsed });
  }

  function syncStudyTimer() {
    const s = state();
    if (!isStudyContextActive()) {
      flushStudyTime(true)
        .catch((e) => console.warn(e))
        .finally(stopStudyFlushTimer);
      return;
    }
    if (!s.studyTimer || s.studyTimer.courseId !== s.activeCourseId) {
      s.studyTimer = { courseId: s.activeCourseId, startedAt: Date.now() };
    }
    startStudyFlushTimer();
  }


  function setSourcesPanel(visible) {
    const shell = els["app-shell"];
    const panel = els["sources-sidebar"];
    if (!shell || !panel) return;
    panel.hidden = !visible;
    shell.classList.toggle("has-sources", visible);
    if (!visible) {
      shell.classList.remove("sources-open");
      syncOverlay();
    }
  }

  function toggleSourcesDrawer(open) {
    const shell = els["app-shell"];
    if (!shell || !shell.classList.contains("has-sources")) return;
    const next = open != null ? open : !shell.classList.contains("sources-open");
    shell.classList.toggle("sources-open", next);
    syncOverlay();
  }

  function syncOverlay() {
    const shell = els["app-shell"];
    const sourcesOpen = shell && shell.classList.contains("sources-open");
    if (!els["sources-overlay"]) return;
    els["sources-overlay"].classList.toggle("is-visible", !!sourcesOpen);
    els["sources-overlay"].hidden = !sourcesOpen;
  }

  function setActiveNav(nav) {
    state().activeNav = nav;
    els.navItems.forEach((item) => {
      item.classList.toggle("is-active", item.dataset.nav === nav);
    });
  }

  function getCourseColorHex(courseId) {
    return colors().getCourseColor(courseId) || colors().getDefaultColor();
  }

  function applyActiveCourseTheme() {
    const course = window.AppState.getActiveCourse();
    if (course) {
      colors().applyCourseTheme(getCourseColorHex(course.id));
    } else {
      colors().applyCourseTheme(colors().getDefaultColor());
    }
  }

  function courseInitials(name) {
    const parts = String(name || "").trim().split(/\s+/).filter(Boolean);
    if (!parts.length) return "?";
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return (parts[0][0] + parts[1][0]).toUpperCase();
  }

  function estimateProgress(stats) {
    if (!stats) return 0;
    const studied = Number(stats.flashcards_studied || 0);
    const quizzes = Number(stats.quizzes_completed || 0);
    const docs = Number(stats.document_count || 0);
    const raw = studied * 4 + quizzes * 12 + docs * 8;
    return Math.max(0, Math.min(100, Math.round(raw > 0 ? Math.min(100, 18 + raw) : 0)));
  }

  async function loadCourseStatsForSidebar() {
    const s = state();
    const results = await Promise.allSettled(
      s.courses.map((c) => api().getStatistics(c.id))
    );
    results.forEach((res, i) => {
      if (res.status === "fulfilled") {
        s.courseStatsMap[s.courses[i].id] = res.value;
      }
    });
  }

  function renderDashboard() {
    const s = state();
    let docs = 0;
    let flash = 0;
    let quizzes = 0;
    let studySec = 0;
    let correct = 0;
    let incorrect = 0;
    let quizzesCompleted = 0;
    let flashStudied = 0;
    let questionsAsked = 0;
    let maxStreak = 0;
    let lastStudy = null;

    s.courses.forEach((c) => {
      const st = s.courseStatsMap[c.id];
      if (!st) return;
      docs += Number(st.document_count || 0);
      flash += Number(st.flashcard_count || 0);
      quizzes += Number(st.quiz_count || 0);
      studySec += Number(st.total_study_seconds || 0);
      correct += Number(st.correct_answers || 0);
      incorrect += Number(st.incorrect_answers || 0);
      quizzesCompleted += Number(st.quizzes_completed || 0);
      flashStudied += Number(st.flashcards_studied || 0);
      questionsAsked += Number(st.questions_asked || 0);
      maxStreak = Math.max(maxStreak, Number(st.streak_days || 0));
      const last = st.last_study_at || null;
      if (last && (!lastStudy || String(last) > String(lastStudy))) lastStudy = last;
    });

    const weekMin = Math.round(studySec / 60);
    const weekLabel = weekMin >= 60
      ? `${Math.floor(weekMin / 60)}sa ${weekMin % 60}dk`
      : `${weekMin} dk`;
    const totalAns = correct + incorrect;
    const successPct = totalAns > 0 ? Math.round((correct / totalAns) * 100) : null;

    const statItems = [
      { label: "Ders Sayısı", value: String(s.courses.length), color: "#6f6bf0", bg: "rgba(111,107,240,0.14)", ico: "ico-courses" },
      { label: "Doküman", value: String(docs), color: "#9a96f5", bg: "rgba(154,150,245,0.14)", ico: "ico-doc" },
      { label: "Flashcard", value: String(flash), color: "#4fbf95", bg: "rgba(79,191,149,0.14)", ico: "ico-flash" },
      { label: "Test", value: String(quizzes), color: "#f5b942", bg: "rgba(245,185,66,0.14)", ico: "ico-quiz" },
      { label: "Çalışma Süresi", value: weekLabel, color: "#e2605a", bg: "rgba(226,96,90,0.14)", ico: "ico-clock" },
    ];

    if (els["dash-stats"]) {
      els["dash-stats"].innerHTML = statItems
        .map(
          (item) => `<article class="dash-stat">
            <div class="dash-stat-icon" style="background:${item.bg};color:${item.color}" aria-hidden="true">
              <span class="dash-ico ${item.ico}"></span>
            </div>
            <div class="dash-stat-body">
              <p class="dash-stat-value">${item.value}</p>
              <p class="dash-stat-label">${item.label}</p>
            </div>
          </article>`
        )
        .join("");
    }

    if (els["dash-overview"]) {
      const overviewItems = [
        { label: "Toplam Çalışma", value: ui().formatStudyDuration(studySec), hint: "Tüm Dersler", accent: "#6f6bf0" },
        { label: "Başarı Oranı", value: successPct == null ? "—" : `%${successPct}`, hint: totalAns ? `${correct} Doğru / ${incorrect} Yanlış` : "Henüz Cevap Yok", accent: "#4fbf95" },
        { label: "En Uzun Seri", value: `${maxStreak} Gün`, hint: "Günlük Çalışma Zinciri", accent: "#f5b942" },
        { label: "Çözülen Test", value: String(quizzesCompleted), hint: `${quizzes} Test Seti`, accent: "#9a96f5" },
        { label: "Çalışılan Kart", value: String(flashStudied), hint: `${flash} Flashcard`, accent: "#3daa82" },
        { label: "Sohbet Sorusu", value: String(questionsAsked), hint: "Asistana Sorulan", accent: "#e0a63a" },
        { label: "Belgeler", value: String(docs), hint: "Yüklenen PDF", accent: "#c9544f" },
        { label: "Son Çalışma", value: ui().daysAgoLabel(lastStudy), hint: lastStudy ? "En Yakın Aktivite" : "Kayıt Yok", accent: "#8b8ca3" },
      ];

      els["dash-overview"].innerHTML = overviewItems
        .map(
          (item) => `<article class="dash-overview-card" style="--ov-accent:${item.accent}">
            <p class="dash-overview-label">${item.label}</p>
            <p class="dash-overview-value">${item.value}</p>
            <p class="dash-overview-hint">${item.hint}</p>
          </article>`
        )
        .join("");
    }

    if (els["dash-courses"]) {
      els["dash-courses"].innerHTML = "";
      if (!s.courses.length) {
        els["dash-courses"].innerHTML = `<p class="empty-state-inline">Henüz Ders Yok.</p>`;
      } else {
        s.courses.slice(0, 6).forEach((course, index) => {
          if (!colors().getCourseColor(course.id)) colors().assignColorForCourse(course.id, index);
          const courseColor = getCourseColorHex(course.id);
          const st = s.courseStatsMap[course.id];
          const docCount = st ? st.document_count || 0 : 0;
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "dash-course-card";
          btn.style.setProperty("--item-color", courseColor);
          btn.innerHTML = `
            <div class="dash-course-top">
              <span class="dash-course-mark">${escapeHtml(courseInitials(course.name))}</span>
              <div>
                <p class="dash-course-name">${escapeHtml(course.name)}</p>
                <p class="dash-course-meta">${docCount} Doküman</p>
              </div>
            </div>`;
          btn.addEventListener("click", () => selectCourse(course.id));
          els["dash-courses"].appendChild(btn);
        });
      }
    }

    if (els["week-list"]) {
      els["week-list"].innerHTML = "";
      const tasks = s.courses
        .map((c) => {
          const st = s.courseStatsMap[c.id];
          return {
            course: c,
            color: getCourseColorHex(c.id),
            last: st ? st.last_study_at : null,
            quizzes: st ? st.quiz_count || 0 : 0,
            flash: st ? st.flashcard_count || 0 : 0,
          };
        })
        .sort((a, b) => String(b.last || "").localeCompare(String(a.last || "")))
        .slice(0, 5);

      if (!tasks.length) {
        els["week-list"].innerHTML = `<p class="empty-state-inline">Bu Hafta İçin Öneri Yok.</p>`;
      } else {
        tasks.forEach((t) => {
          const action = t.quizzes > 0 ? "Test Çöz" : t.flash > 0 ? "Kart Çalış" : "Belge Yükle";
          const tab = t.quizzes > 0 ? "quizzes" : t.flash > 0 ? "flashcards" : "chat";
          const row = document.createElement("div");
          row.className = "week-item";
          row.style.setProperty("--item-color", t.color);
          row.innerHTML = `
            <span class="week-check" aria-hidden="true"></span>
            <div class="week-item-body">
              <p class="week-item-title">${escapeHtml(t.course.name)}</p>
              <p class="week-item-meta">${action} · ${ui().daysAgoLabel(t.last)}</p>
            </div>
            <button type="button" class="btn-continue">Devam Et</button>`;
          row.querySelector(".btn-continue").addEventListener("click", () => {
            selectCourse(t.course.id, tab);
          });
          els["week-list"].appendChild(row);
        });
      }
    }

    charts().renderRatioDonut(els["dash-donut"], successPct || 0, {
      label: totalAns ? "Doğru" : "Veri Yok",
      size: 118,
    });
    if (els["dash-donut-legend"]) {
      els["dash-donut-legend"].innerHTML = totalAns
        ? `<span><i class="donut-swatch" style="background:#4fbf95"></i> Doğru %${successPct}</span>
           <span><i class="donut-swatch" style="background:#e2605a"></i> Yanlış %${100 - successPct}</span>`
        : `<span>Henüz Test Cevabı Yok</span>`;
    }

    const flashTotals = ui().getFlashKnownUnknownTotals();
    const flashAnswered = flashTotals.known + flashTotals.unknown;
    const flashPct = flashAnswered > 0
      ? Math.round((flashTotals.known / flashAnswered) * 100)
      : 0;
    charts().renderRatioDonut(els["dash-donut-flash"], flashPct, {
      label: flashAnswered ? "Bildim" : "Veri Yok",
      size: 118,
    });
    if (els["dash-donut-flash-legend"]) {
      els["dash-donut-flash-legend"].innerHTML = flashAnswered
        ? `<span><i class="donut-swatch" style="background:#4fbf95"></i> Bildim %${flashPct}</span>
           <span><i class="donut-swatch" style="background:#e2605a"></i> Bilemedim %${100 - flashPct}</span>`
        : `<span>Henüz Flashcard Cevabı Yok</span>`;
    }
  }

  function renderCoursesPage() {
    const s = state();
    const grid = els["courses-page-grid"];
    if (!grid) return;
    grid.innerHTML = "";
    const has = s.courses.length > 0;
    if (els["courses-page-empty"]) els["courses-page-empty"].hidden = has;

    s.courses.forEach((course, index) => {
      if (!colors().getCourseColor(course.id)) colors().assignColorForCourse(course.id, index);
      const courseColor = getCourseColorHex(course.id);
      const st = s.courseStatsMap[course.id];
      const docCount = st ? st.document_count || 0 : 0;
      const flashCount = st ? st.flashcard_count || 0 : 0;
      const quizCount = st ? st.quiz_count || 0 : 0;
      const summaryCount = st ? st.summary_count || 0 : 0;
      const streak = st ? st.streak_days || 0 : 0;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "course-tile";
      btn.style.setProperty("--item-color", courseColor);
      btn.innerHTML = `
        <span class="course-tile-glow" aria-hidden="true"></span>
        <span class="course-tile-mark">${escapeHtml(courseInitials(course.name))}</span>
        <p class="course-tile-name">${escapeHtml(course.name)}</p>
        ${streak > 0 ? `<p class="course-tile-streak">${streak} gün seri</p>` : `<p class="course-tile-streak is-muted">Henüz seri yok</p>`}
        <div class="course-tile-stats">
          <div class="course-tile-stat"><strong>${docCount}</strong><span>Belge</span></div>
          <div class="course-tile-stat"><strong>${flashCount}</strong><span>Flashcard</span></div>
          <div class="course-tile-stat"><strong>${quizCount}</strong><span>Test</span></div>
          <div class="course-tile-stat"><strong>${summaryCount}</strong><span>Özet</span></div>
        </div>
        <span class="course-tile-cta">Dersi aç</span>`;
      btn.addEventListener("click", () => selectCourse(course.id));
      grid.appendChild(btn);
    });
  }

  /** Eski sidebar listesi yerine dashboard/courses yenile */
  function renderCourseList() {
    if (state().activeView === "home") renderDashboard();
    if (state().activeView === "courses") renderCoursesPage();
  }

  function escapeHtml(str) {
    const d = document.createElement("div");
    d.textContent = str;
    return d.innerHTML;
  }

  // —— Görünüm geçişleri ——

  function hideAllViews() {
    if (els["home-view"]) els["home-view"].hidden = true;
    if (els["courses-view"]) els["courses-view"].hidden = true;
    if (els["course-view"]) els["course-view"].hidden = true;
    if (els["flashcard-overlay"]) els["flashcard-overlay"].hidden = true;
    if (els["quiz-overlay"]) els["quiz-overlay"].hidden = true;
    if (els["summary-overlay"]) els["summary-overlay"].hidden = true;
    if (els["generate-modal"]) {
      els["generate-modal"].hidden = true;
      state().generateMode = null;
    }
    syncBodyOverlayLock();
  }

  function showHome() {
    flushStudyTime(true).catch(() => {});
    stopStudyFlushTimer();
    state().studyTimer = null;
    stopDocumentPolling();
    state().activeCourseId = null;
    state().activeView = "home";
    window.AppState.resetCourseData();
    hideAllViews();
    els["home-view"].hidden = false;
    setActiveNav("home");
    setSourcesPanel(false);
    applyActiveCourseTheme();
    renderDashboard();
  }

  function showCoursesPage() {
    flushStudyTime(true).catch(() => {});
    stopStudyFlushTimer();
    state().studyTimer = null;
    stopDocumentPolling();
    state().activeCourseId = null;
    state().activeView = "courses";
    window.AppState.resetCourseData();
    hideAllViews();
    els["courses-view"].hidden = false;
    setActiveNav("courses");
    setSourcesPanel(false);
    applyActiveCourseTheme();
    renderCoursesPage();
  }

  async function showCourseView(preferredTab) {
    const course = window.AppState.getActiveCourse();
    if (!course) {
      showHome();
      return;
    }
    state().activeView = "course";
    hideAllViews();
    els["course-view"].hidden = false;
    els["course-title"].textContent = course.name;
    applyActiveCourseTheme();
    setSourcesPanel(true);
    const tab = preferredTab || state().activeTab || "chat";
    setActiveNav("courses");
    setTab(tab);
    await Promise.all([
      loadDocuments(),
      loadChat(),
      loadFlashcards(),
      loadQuizzes(),
      loadSummaries(),
    ]);
  }

  async function selectCourse(courseId, preferredTab) {
    flushStudyTime(true).catch(() => {});
    state().activeCourseId = Number(courseId);
    state().activeTab = preferredTab || "chat";
    window.AppState.resetCourseData();
    toggleSourcesDrawer(false);
    await showCourseView(preferredTab);
  }

  function navigate(nav) {
    toggleSourcesDrawer(false);
    if (nav === "home") {
      showHome();
      return;
    }
    if (nav === "courses") {
      showCoursesPage();
    }
  }

  function setTab(tabName) {
    flushStudyTime(true).catch(() => {});
    if (els["flashcard-overlay"] && !els["flashcard-overlay"].hidden) {
      persistFlashProgress();
      state().activeFlashcardSet = null;
      state().flashcardIndex = 0;
      state().flashcardFlipped = false;
      els["flashcard-overlay"].hidden = true;
    }
    if (els["quiz-overlay"] && !els["quiz-overlay"].hidden) {
      persistQuizProgress();
      state().activeQuiz = null;
      state().quizIndex = 0;
      state().quizPhase = "question";
      els["quiz-overlay"].hidden = true;
      if (els["quiz-flow"]) {
        els["quiz-flow"].hidden = true;
        els["quiz-flow"].classList.add("hidden");
      }
      if (els["quiz-summary"]) {
        els["quiz-summary"].hidden = true;
        els["quiz-summary"].classList.add("hidden");
      }
    }
    if (els["summary-overlay"] && !els["summary-overlay"].hidden) {
      state().activeSummary = null;
      els["summary-overlay"].hidden = true;
      if (els["summary-view"]) els["summary-view"].innerHTML = "";
    }
    syncBodyOverlayLock();
    state().activeTab = tabName;

    els.tabs.forEach((tab) => {
      const active = tab.dataset.tab === tabName;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", active ? "true" : "false");
    });
    els.panels.forEach((panel) => {
      const active = panel.dataset.panel === tabName;
      panel.classList.toggle("is-active", active);
      panel.hidden = !active;
    });

    syncStudyTimer();

    const cid = state().activeCourseId;
    if (cid == null) return;
    if (tabName === "chat") loadChat().catch(notifyError);
    if (tabName === "flashcards") loadFlashcards().catch(notifyError);
    if (tabName === "quizzes") loadQuizzes().catch(notifyError);
    if (tabName === "summaries") loadSummaries().catch(notifyError);
    if (tabName === "statistics") loadStatistics().catch(notifyError);
  }

  // —— Sohbet ——

  function renderActiveDocs() {
    const container = els["active-docs-chips"];
    if (!container) return;
    container.innerHTML = "";
    const selected = window.AppState.getSelectedReadyDocuments();
    if (!selected.length) {
      const empty = document.createElement("span");
      empty.className = "doc-chip";
      empty.style.opacity = "0.7";
      empty.textContent = "Kaynaklardan En Az Bir Belge Seç";
      container.appendChild(empty);
      return;
    }
    selected.forEach((doc) => {
      const chip = document.createElement("span");
      chip.className = "doc-chip";
      chip.innerHTML = `<span class="doc-chip-icon" aria-hidden="true"></span>${escapeHtml(doc.filename)}`;
      container.appendChild(chip);
    });
  }

  function toggleDocumentSelection(documentId, checked) {
    const id = Number(documentId);
    const current = new Set(window.AppState.getSelectedDocumentIds());
    if (checked) current.add(id);
    else current.delete(id);
    window.AppState.setSelectedDocumentIds([...current]);
    renderActiveDocs();
  }

  function renderDocuments() {
    const s = state();
    els["document-list"].innerHTML = "";
    const has = s.documents.length > 0;
    els["document-list-empty"].hidden = has;

    window.AppState.syncSelectedDocuments();
    const selected = new Set(window.AppState.getSelectedDocumentIds());

    s.documents.forEach((doc) => {
      const li = document.createElement("li");
      li.className = "doc-item doc-item--rail";
      let badgeClass = "status-badge";
      let badgeContent = ui().statusLabel(doc.status);
      if (doc.status === "ready") {
        badgeClass += " is-ready";
      } else if (doc.status === "indexing" || doc.status === "extracted" || doc.status === "pending") {
        badgeClass += " is-processing";
        badgeContent = `<span class="status-pulse" aria-hidden="true"></span> ${ui().statusLabel(doc.status)}`;
      } else if (doc.status === "failed") {
        badgeClass += " is-failed";
      }
      const pages = doc.page_count ? `${doc.page_count} sayfa` : "";
      const isReady = doc.status === "ready";
      const checked = isReady && selected.has(doc.id);
      const metaTail = isReady
        ? (pages ? `<span class="doc-item-pages">${pages}</span>` : "")
        : `<span class="doc-item-status"><span class="${badgeClass}">${badgeContent}</span></span>`;

      li.innerHTML = `
        <label class="doc-rail-row${isReady ? "" : " is-disabled"}">
          <input type="checkbox" class="doc-select" value="${doc.id}" ${isReady ? "" : "disabled"} ${checked ? "checked" : ""} />
          <span class="doc-check-box" aria-hidden="true"></span>
          <div class="doc-item-meta">
            <span class="doc-item-name" title="${escapeHtml(doc.filename)}">${escapeHtml(doc.filename)}</span>
            ${metaTail}
          </div>
        </label>
        <div class="doc-item-actions"></div>`;

      const checkbox = li.querySelector(".doc-select");
      if (checkbox && isReady) {
        checkbox.addEventListener("change", () => {
          toggleDocumentSelection(doc.id, checkbox.checked);
        });
      }

      const actions = li.querySelector(".doc-item-actions");
      if (doc.status === "failed" || doc.status === "extracted") {
        const retry = document.createElement("button");
        retry.type = "button";
        retry.className = "btn btn-ghost btn-sm";
        retry.textContent = "Yeniden İndeksle";
        retry.addEventListener("click", () => reindexDocument(doc.id));
        actions.appendChild(retry);
      }
      const del = document.createElement("button");
      del.type = "button";
      del.className = "btn btn-ghost btn-sm btn-danger-text";
      del.textContent = "Sil";
      del.addEventListener("click", () => removeDocument(doc.id, doc.filename));
      actions.appendChild(del);
      els["document-list"].appendChild(li);
    });
    startDocumentPolling();
    renderActiveDocs();
  }

  function renderChat() {
    const s = state();
    els["chat-log"].innerHTML = "";
    const has = s.chatMessages.length > 0;
    els["chat-empty"].hidden = has;
    renderActiveDocs();

    s.chatMessages.forEach((msg) => {
      const bubble = document.createElement("div");
      bubble.className = "chat-bubble " + (msg.role === "user" ? "is-user" : "is-assistant");
      bubble.textContent = msg.content;

      if (msg.role === "assistant" && msg.sources && msg.sources.length) {
        const chips = document.createElement("div");
        chips.className = "source-chips";
        msg.sources.forEach((src) => {
          const chip = document.createElement("span");
          chip.className = "source-chip";
          chip.textContent = ui().formatSourceChip(src.filename, src.page);
          chips.appendChild(chip);
        });
        bubble.appendChild(chips);
      }
      els["chat-log"].appendChild(bubble);
    });
    els["chat-log"].scrollTop = els["chat-log"].scrollHeight;
  }

  async function loadChat() {
    const s = state();
    if (s.activeCourseId == null) {
      s.chatMessages = [];
      renderChat();
      return;
    }
    s.chatMessages = await api().listChat(s.activeCourseId);
    renderChat();
  }

  async function clearChatHistory() {
    const s = state();
    if (s.busy || s.activeCourseId == null) return;
    if (!s.chatMessages.length) {
      ui().showToast("Sohbet zaten boş.");
      return;
    }
    const ok = await ui().showConfirm({
      title: "Sohbeti temizle",
      message: "Bu dersteki tüm yazışmalar silinecek. Devam etmek istiyor musunuz?",
      confirmLabel: "Temizle",
    });
    if (!ok) return;
    setBusy(true);
    try {
      await api().clearChat(s.activeCourseId);
      s.chatMessages = [];
      renderChat();
      ui().showToast("Sohbet temizlendi.");
    } catch (e) {
      notifyError(e);
    } finally {
      setBusy(false);
    }
  }

  async function sendChatMessage() {
    const s = state();
    if (s.busy || s.activeCourseId == null) return;
    const message = (els["chat-input"].value || "").trim();
    if (!message) return;

    const docIds = window.AppState.getSelectedDocumentIds();
    if (!docIds.length) {
      ui().showToast("Kaynaklardan en az bir hazır belge seç.", "error");
      return;
    }

    setBusy(true);
    try {
      const result = await api().sendChat(s.activeCourseId, message, docIds);
      els["chat-input"].value = "";
      ui().autoResizeTextarea(els["chat-input"]);
      s.chatMessages.push(result.user_message, result.assistant_message);
      renderChat();
    } catch (e) {
      notifyError(e);
    } finally {
      setBusy(false);
    }
  }


  function stopDocumentPolling() {
    const s = state();
    if (s.documentPollTimer != null) {
      clearInterval(s.documentPollTimer);
      s.documentPollTimer = null;
    }
  }

  function startDocumentPolling() {
    stopDocumentPolling();
    const s = state();
    const needs = s.documents.some((d) => d.status === "indexing" || d.status === "extracted");
    if (!needs || s.activeCourseId == null) return;
    s.documentPollTimer = setInterval(() => {
      loadDocuments().catch((e) => console.warn(e));
    }, 2000);
  }

  async function loadDocuments() {
    const s = state();
    if (s.activeCourseId == null) {
      stopDocumentPolling();
      s.documents = [];
      renderDocuments();
      return;
    }
    s.documents = await api().listDocuments(s.activeCourseId);
    renderDocuments();
  }

  async function uploadDocument(file) {
    const s = state();
    if (s.busy || s.activeCourseId == null) return;
    if (!file || !file.name.toLowerCase().endsWith(".pdf")) {
      ui().showToast("Yalnızca PDF dosyaları yüklenebilir.", "error");
      return;
    }
    setBusy(true);
    try {
      await api().uploadDocument(s.activeCourseId, file);
      await loadDocuments();
      ui().showToast("Belge yüklendi.");
    } catch (e) {
      notifyError(e);
    } finally {
      setBusy(false);
      els["document-file-input"].value = "";
    }
  }

  async function removeDocument(documentId, filename) {
    const ok = await ui().showConfirm({
      title: "Belgeyi sil",
      message: `"${filename}" belgesini silmek istiyor musunuz?`,
      confirmLabel: "Sil",
    });
    if (!ok) return;
    setBusy(true);
    try {
      await api().deleteDocument(state().activeCourseId, documentId);
      const selected = window.AppState.getSelectedDocumentIds().filter((id) => id !== documentId);
      window.AppState.setSelectedDocumentIds(selected);
      await loadDocuments();
    } catch (e) {
      notifyError(e);
    } finally {
      setBusy(false);
    }
  }

  async function reindexDocument(documentId) {
    setBusy(true);
    try {
      await api().reindexDocument(state().activeCourseId, documentId);
      await loadDocuments();
    } catch (e) {
      notifyError(e);
    } finally {
      setBusy(false);
    }
  }


  function syncBodyOverlayLock() {
    const flashOpen = els["flashcard-overlay"] && !els["flashcard-overlay"].hidden;
    const quizOpen = els["quiz-overlay"] && !els["quiz-overlay"].hidden;
    const summaryOpen = els["summary-overlay"] && !els["summary-overlay"].hidden;
    const genOpen = els["generate-modal"] && !els["generate-modal"].hidden;
    document.body.classList.toggle(
      "overlay-open",
      !!(flashOpen || quizOpen || summaryOpen || genOpen)
    );
  }

  function showFlashcardList() {
    const s = state();
    s.activeFlashcardSet = null;
    s.flashcardIndex = 0;
    s.flashcardFlipped = false;
    if (els["flashcard-overlay"]) els["flashcard-overlay"].hidden = true;
    if (els["flashcard-study"]) {
      els["flashcard-study"].hidden = false;
      els["flashcard-study"].classList.remove("hidden");
    }
    if (els["flashcard-summary"]) {
      els["flashcard-summary"].hidden = true;
      els["flashcard-summary"].innerHTML = "";
    }
    syncBodyOverlayLock();
  }

  function showFlashcardStudy() {
    if (els["flashcard-overlay"]) els["flashcard-overlay"].hidden = false;
    if (els["flashcard-study"]) {
      els["flashcard-study"].hidden = false;
      els["flashcard-study"].classList.remove("hidden");
    }
    if (els["flashcard-summary"]) {
      els["flashcard-summary"].hidden = true;
      els["flashcard-summary"].classList.add("hidden");
    }
    syncBodyOverlayLock();
  }

  function closeFlashcardOverlay() {
    flushStudyTime(true).catch(() => {});
    persistFlashProgress();
    showFlashcardList();
    renderFlashcardSets();
    syncStudyTimer();
  }

  function persistFlashProgress() {
    const s = state();
    if (!s.activeFlashcardSet || s.activeCourseId == null) return;
    const cards = s.activeFlashcardSet.cards || [];
    const total = cards.length;
    const results = s.activeFlashcardSet.results || {};
    const studied = Object.keys(results).length;
    const completed = s.activeFlashcardSet.phase === "summary" || (total > 0 && studied >= total);
    ui().saveFlashProgress(s.activeCourseId, s.activeFlashcardSet.id, {
      index: s.flashcardIndex,
      studied: Math.max(studied, completed ? total : studied),
      total,
      results,
      completed,
    });
  }

  function renderFlashcardSets() {
    const s = state();
    showFlashcardList();
    els["flashcard-set-list"].innerHTML = "";
    const has = s.flashcardSets.length > 0;
    els["flashcard-empty"].hidden = has;

    s.flashcardSets.forEach((set, index) => {
      const progress = ui().getFlashProgress(s.activeCourseId, set.id);
      const total = set.card_count || progress.total || 0;
      const answered = Object.keys(progress.results || {}).length;
      const studied = Math.min(Math.max(Number(progress.studied) || 0, answered), total);
      const resumeIndex = Math.min(Math.max(0, Number(progress.index) || 0), Math.max(0, total - 1));
      const completed = total > 0 && answered >= total;
      const pct = total > 0
        ? (completed ? 100 : Math.round((studied / total) * 100))
        : 0;
      const statusLabel = completed
        ? "Tamamlandı"
        : studied > 0 || (resumeIndex > 0 && !completed)
          ? `Kaldığın yer · ${Math.min(resumeIndex + 1, total)}/${total}`
          : `${total} kart`;

      const card = document.createElement("button");
      card.type = "button";
      card.className = `set-card flash-set-card set-card--tone-${index % 4}`;
      card.innerHTML = `
        <div class="set-card-header">
          <span class="set-card-icon" aria-hidden="true"></span>
          <h3 class="set-card-title">${escapeHtml(set.title)}</h3>
        </div>
        <p class="set-card-meta">${ui().formatDateLabel(set.created_at)}</p>
        <div class="set-card-progress"><div class="set-card-progress-fill" style="width:${pct}%"></div></div>
        <div class="set-card-footer">
          <span class="set-card-count">${statusLabel} · %${pct}</span>
          <button type="button" class="btn btn-ghost btn-sm btn-danger-text set-delete">Sil</button>
        </div>`;
      card.querySelector(".set-delete").addEventListener("click", (e) => {
        e.stopPropagation();
        removeFlashcardSet(set.id, set.title);
      });
      card.addEventListener("click", () => openFlashcardSet(set.id));
      els["flashcard-set-list"].appendChild(card);
    });
  }

  function renderFlashcardStudy() {
    const s = state();
    if (!s.activeFlashcardSet) {
      renderFlashcardSets();
      return;
    }
    showFlashcardStudy();
    els["flashcard-detail-title"].textContent = s.activeFlashcardSet.title;

    const cards = s.activeFlashcardSet.cards || [];
    if (!cards.length) {
      ui().showToast("Bu sette kart yok.", "error");
      renderFlashcardSets();
      return;
    }

    const idx = Math.min(s.flashcardIndex, cards.length - 1);
    const card = cards[idx];
    const total = cards.length;

    els["flashcard-progress"].textContent = `${idx + 1} / ${total} · %${total > 0 ? Math.round(((idx + (s.flashcardFlipped ? 1 : 0)) / total) * 100) : 0}`;
    els["flashcard-inner"].classList.toggle("is-flipped", s.flashcardFlipped);

    els["flashcard-front"].innerHTML = `
      <p class="flashcard-face-text">${escapeHtml(card.front)}</p>`;
    els["flashcard-back"].innerHTML = `
      <p class="flashcard-face-label">Cevap</p>
      <p class="flashcard-face-text">${escapeHtml(card.back)}</p>`;

    els["flashcard-hint"].textContent = s.flashcardFlipped
      ? "Soruya dönmek için tıkla"
      : "Cevabı görmek için tıkla";
    els["flashcard-hint"].hidden = false;
    els["flashcard-actions"].classList.toggle("hidden", !s.flashcardFlipped);
    els["flashcard-actions"].hidden = !s.flashcardFlipped;

    if (els["btn-flashcard-prev"]) els["btn-flashcard-prev"].disabled = idx <= 0;
    if (els["btn-flashcard-next"]) els["btn-flashcard-next"].disabled = idx >= total - 1;
  }

  function stepFlashcard(delta) {
    const s = state();
    if (!s.activeFlashcardSet) return;
    const cards = s.activeFlashcardSet.cards || [];
    const next = s.flashcardIndex + delta;
    if (next < 0 || next >= cards.length) return;
    s.flashcardIndex = next;
    s.flashcardFlipped = false;
    persistFlashProgress();
    renderFlashcardStudy();
  }

  function flipFlashcard() {
    const s = state();
    if (!s.activeFlashcardSet) return;

    const turningToBack = !s.flashcardFlipped;
    s.flashcardFlipped = !s.flashcardFlipped;

    if (turningToBack) {
      const cards = s.activeFlashcardSet.cards || [];
      const card = cards[s.flashcardIndex];
      if (card && !s.activeFlashcardSet.studiedMap) s.activeFlashcardSet.studiedMap = {};
      if (card && !s.activeFlashcardSet.studiedMap[String(card.id)]) {
        s.activeFlashcardSet.studiedMap[String(card.id)] = true;
        recordActivity({ flashcard_studied: 1 });
      }
    }

    renderFlashcardStudy();
  }

  function advanceFlashcard(knew) {
    const s = state();
    if (!s.activeFlashcardSet) return;
    const cards = s.activeFlashcardSet.cards || [];
    const total = cards.length;
    const card = cards[s.flashcardIndex];

    if (!s.activeFlashcardSet.results) s.activeFlashcardSet.results = {};
    if (card) s.activeFlashcardSet.results[String(card.id)] = !!knew;

    if (s.flashcardIndex >= total - 1) {
      s.activeFlashcardSet.phase = "summary";
      persistFlashProgress();
      renderFlashcardSummary();
      syncStudyTimer();
      return;
    }
    s.flashcardIndex += 1;
    s.flashcardFlipped = false;
    persistFlashProgress();
    renderFlashcardStudy();
  }

  function renderFlashcardSummary() {
    const s = state();
    if (!s.activeFlashcardSet || !els["flashcard-summary"]) {
      renderFlashcardSets();
      return;
    }

    const cards = s.activeFlashcardSet.cards || [];
    const results = s.activeFlashcardSet.results || {};
    let known = 0;
    let unknown = 0;
    cards.forEach((card) => {
      if (results[String(card.id)] === true) known += 1;
      else if (results[String(card.id)] === false) unknown += 1;
    });
    const answered = known + unknown;
    const pct = answered > 0 ? Math.round((known / answered) * 100) : 0;

    if (els["flashcard-study"]) {
      els["flashcard-study"].hidden = true;
      els["flashcard-study"].classList.add("hidden");
    }
    els["flashcard-summary"].hidden = false;
    els["flashcard-summary"].classList.remove("hidden");
    if (els["flashcard-overlay"]) els["flashcard-overlay"].hidden = false;
    if (els["flashcard-progress"]) els["flashcard-progress"].textContent = "Özet";
    syncBodyOverlayLock();

    els["flashcard-summary"].innerHTML = `
      <h3>Set tamamlandı</h3>
      <div id="flashcard-donut-container"></div>
      <div class="quiz-summary-stats">
        <div class="quiz-summary-stat is-correct"><strong>${known}</strong><span>Bildim</span></div>
        <div class="quiz-summary-stat is-wrong"><strong>${unknown}</strong><span>Bilemedim</span></div>
      </div>
      <button type="button" class="btn btn-secondary" style="margin-top:1.25rem" id="btn-flashcard-summary-back">Setlere dön</button>`;

    charts().renderDonutChart(document.getElementById("flashcard-donut-container"), pct, {
      label: "Bildim",
    });

    document.getElementById("btn-flashcard-summary-back").addEventListener("click", () => {
      renderFlashcardSets();
    });
  }

  async function loadFlashcards() {
    const s = state();
    if (s.activeCourseId == null) {
      s.flashcardSets = [];
      renderFlashcardSets();
      return;
    }
    s.flashcardSets = await api().listFlashcardSets(s.activeCourseId);
    const overlayOpen = els["flashcard-overlay"] && !els["flashcard-overlay"].hidden;
    if (!overlayOpen || !s.activeFlashcardSet) {
      renderFlashcardSets();
    }
  }

  async function openFlashcardSet(setId) {
    if (state().busy) return;
    setBusy(true);
    try {
      const setItem = await api().getFlashcardSet(state().activeCourseId, setId);
      const cards = setItem.cards || [];
      const progress = ui().getFlashProgress(state().activeCourseId, setId);
      const total = cards.length;
      const cardIds = new Set(cards.map((card) => String(card.id)));
      const results = {};
      Object.entries(progress.results || {}).forEach(([id, value]) => {
        if (cardIds.has(String(id))) results[String(id)] = value;
      });
      const answered = Object.keys(results).length;
      const reallyCompleted = total > 0 && answered >= total;
      let startIndex = 0;
      let phase = "study";

      if (reallyCompleted) {
        phase = "summary";
        startIndex = Math.max(0, total - 1);
      } else if (total > 0) {
        startIndex = Math.min(Math.max(0, progress.index || 0), total - 1);
      }

      state().activeFlashcardSet = {
        ...setItem,
        studiedMap: {},
        results,
        phase,
      };
      state().flashcardIndex = startIndex;
      state().flashcardFlipped = false;

      if (phase === "summary") {
        renderFlashcardSummary();
      } else {
        renderFlashcardStudy();
      }
      syncStudyTimer();
    } catch (e) {
      notifyError(e);
    } finally {
      setBusy(false);
    }
  }

  async function removeFlashcardSet(setId, title) {
    const ok = await ui().showConfirm({
      title: "Seti sil",
      message: `"${title}" setini silmek istiyor musunuz?`,
    });
    if (!ok) return;
    setBusy(true);
    try {
      await api().deleteFlashcardSet(state().activeCourseId, setId);
      ui().clearFlashProgress(state().activeCourseId, setId);
      await loadFlashcards();
    } catch (e) {
      notifyError(e);
    } finally {
      setBusy(false);
    }
  }

  // —— Test ——

  function showQuizList() {
    const s = state();
    s.activeQuiz = null;
    s.quizIndex = 0;
    s.quizPhase = "question";
    if (els["quiz-overlay"]) els["quiz-overlay"].hidden = true;
    if (els["quiz-flow"]) {
      els["quiz-flow"].classList.add("hidden");
      els["quiz-flow"].hidden = true;
    }
    if (els["quiz-summary"]) {
      els["quiz-summary"].classList.add("hidden");
      els["quiz-summary"].hidden = true;
    }
    syncBodyOverlayLock();
  }

  function showQuizFlow() {
    if (els["quiz-overlay"]) els["quiz-overlay"].hidden = false;
    if (els["quiz-flow"]) {
      els["quiz-flow"].classList.remove("hidden");
      els["quiz-flow"].hidden = false;
    }
    if (els["quiz-summary"]) {
      els["quiz-summary"].classList.add("hidden");
      els["quiz-summary"].hidden = true;
    }
    syncBodyOverlayLock();
  }

  function closeQuizOverlay() {
    flushStudyTime(true).catch(() => {});
    persistQuizProgress();
    showQuizList();
    renderQuizSets();
    syncStudyTimer();
  }

  function persistQuizProgress() {
    const s = state();
    if (!s.activeQuiz || s.activeCourseId == null) return;
    const questions = s.activeQuiz.questions || [];
    const answers = s.activeQuiz.answers || {};
    ui().saveQuizProgress(s.activeCourseId, s.activeQuiz.id, {
      index: s.quizIndex,
      phase: s.quizPhase,
      answers,
      total: questions.length,
      completed: s.quizPhase === "summary",
    });
  }

  function renderQuizSets() {
    const s = state();
    showQuizList();
    els["quiz-set-list"].innerHTML = "";
    const has = s.quizSets.length > 0;
    els["quiz-empty"].hidden = has;

    s.quizSets.forEach((quiz, index) => {
      const progress = ui().getQuizProgress(s.activeCourseId, quiz.id);
      const score = ui().getQuizScore(s.activeCourseId, quiz.id);
      const total = quiz.question_count || progress.total || 0;
      const answered = Math.min(progress.answered || 0, total);
      const resumeIndex = Math.min(progress.index || 0, Math.max(0, total - 1));
      let pct = 0;
      let statusLabel = `${total} soru`;

      if (progress.completed || score) {
        pct = score ? score.percent : 100;
        statusLabel = score ? `Tamamlandı · başarı %${score.percent}` : "Tamamlandı";
      } else if (answered > 0 || resumeIndex > 0) {
        pct = total > 0 ? Math.round((Math.max(answered, resumeIndex) / total) * 100) : 0;
        statusLabel = `Kaldığın yer · ${Math.min(resumeIndex + 1, total)}/${total}`;
      }

      const card = document.createElement("button");
      card.type = "button";
      card.className = `set-card quiz-set-card set-card--tone-${index % 4}`;
      card.innerHTML = `
        <div class="set-card-header">
          <span class="set-card-icon set-card-icon--quiz" aria-hidden="true"></span>
          <h3 class="set-card-title">${escapeHtml(quiz.title)}</h3>
        </div>
        <p class="set-card-meta">${ui().formatDateLabel(quiz.created_at)}</p>
        <div class="set-card-progress"><div class="set-card-progress-fill" style="width:${pct}%"></div></div>
        <div class="set-card-footer">
          <span class="set-card-count">${statusLabel}${progress.completed || score ? "" : ` · %${pct}`}</span>
          <button type="button" class="btn btn-ghost btn-sm btn-danger-text set-delete">Sil</button>
        </div>`;
      card.querySelector(".set-delete").addEventListener("click", (e) => {
        e.stopPropagation();
        removeQuiz(quiz.id, quiz.title);
      });
      card.addEventListener("click", () => openQuiz(quiz.id));
      els["quiz-set-list"].appendChild(card);
    });
  }

  function renderQuizQuestion() {
    const s = state();
    if (!s.activeQuiz) {
      renderQuizSets();
      return;
    }

    const questions = s.activeQuiz.questions || [];
    if (s.quizPhase === "summary") {
      renderQuizSummary();
      return;
    }

    showQuizFlow();
    els["quiz-detail-title"].textContent = s.activeQuiz.title;
    els["quiz-summary"].classList.add("hidden");
    els["quiz-summary"].hidden = true;

    if (!questions.length) {
      ui().showToast("Bu testte soru yok.", "error");
      renderQuizSets();
      return;
    }

    const idx = s.quizIndex;
    const q = questions[idx];
    const total = questions.length;
    const answeredCount = Object.keys(s.activeQuiz.answers || {}).length;
    const displayPct = total > 0
      ? Math.round(((Math.max(answeredCount, idx) + (s.quizPhase === "feedback" ? 1 : 0)) / total) * 100)
      : 0;

    els["quiz-progress-fill"].style.width = `${Math.min(100, displayPct)}%`;
    els["quiz-progress-label"].textContent = `Soru ${idx + 1} / ${total} · %${Math.min(100, displayPct)}`;
    els["quiz-question-area"].innerHTML = "";

    const prompt = document.createElement("p");
    prompt.className = "quiz-question-prompt";
    prompt.textContent = q.question;
    els["quiz-question-area"].appendChild(prompt);

    const options = document.createElement("div");
    options.className = "quiz-options";
    const answered = s.quizPhase === "feedback";
    const selected = s.activeQuiz.answers[String(q.id)];

    (q.options || []).forEach((opt, i) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "quiz-option";
      btn.textContent = opt;
      btn.disabled = answered;
      if (answered) {
        if (i === q.correct_index) btn.classList.add("is-correct");
        else if (i === selected) btn.classList.add("is-wrong");
      }
      btn.addEventListener("click", () => answerQuiz(i));
      options.appendChild(btn);
    });
    els["quiz-question-area"].appendChild(options);

    if (answered) {
      const fb = document.createElement("p");
      fb.className = "quiz-feedback";
      const ok = selected === q.correct_index;
      fb.textContent = (ok ? "Doğru. " : "Yanlış. ") + (q.explanation || "");
      els["quiz-question-area"].appendChild(fb);

      const next = document.createElement("button");
      next.type = "button";
      next.className = "btn btn-primary";
      next.style.marginTop = "1rem";
      next.textContent = idx >= total - 1 ? "Özeti gör" : "Sonraki soru";
      next.addEventListener("click", advanceQuiz);
      els["quiz-question-area"].appendChild(next);
    }
  }

  function answerQuiz(optIndex) {
    const s = state();
    const questions = s.activeQuiz.questions || [];
    const q = questions[s.quizIndex];
    if (!s.activeQuiz.answers) s.activeQuiz.answers = {};

    s.activeQuiz.answers[String(q.id)] = optIndex;
    const isCorrect = optIndex === q.correct_index;
    recordActivity(isCorrect ? { quiz_correct: 1 } : { quiz_incorrect: 1 });
    s.quizPhase = "feedback";
    persistQuizProgress();
    renderQuizQuestion();
  }

  function advanceQuiz() {
    const s = state();
    const questions = s.activeQuiz.questions || [];
    if (s.quizIndex >= questions.length - 1) {
      if (!s.activeQuiz.completionRecorded) {
        s.activeQuiz.completionRecorded = true;
        recordActivity({ quiz_completed: 1 });
      }
      s.quizPhase = "summary";
      persistQuizProgress();
      renderQuizSummary();
      syncStudyTimer();
      return;
    }
    s.quizIndex += 1;
    s.quizPhase = "question";
    persistQuizProgress();
    renderQuizQuestion();
  }

  function renderQuizSummary() {
    const s = state();
    const questions = s.activeQuiz.questions || [];
    let correct = 0;
    const wrongList = [];

    questions.forEach((q) => {
      const sel = s.activeQuiz.answers[String(q.id)];
      if (sel === q.correct_index) correct += 1;
      else wrongList.push({ question: q.question, explanation: q.explanation });
    });

    const total = questions.length;
    const pct = total > 0 ? Math.round((correct / total) * 100) : 0;
    ui().saveQuizScore(s.activeCourseId, s.activeQuiz.id, correct, total);
    ui().saveQuizProgress(s.activeCourseId, s.activeQuiz.id, {
      index: Math.max(0, total - 1),
      phase: "summary",
      answers: s.activeQuiz.answers || {},
      total,
      completed: true,
    });

    els["quiz-flow"].classList.add("hidden");
    els["quiz-flow"].hidden = true;
    els["quiz-summary"].classList.remove("hidden");
    els["quiz-summary"].hidden = false;
    if (els["quiz-overlay"]) els["quiz-overlay"].hidden = false;
    syncBodyOverlayLock();

    let wrongHtml = "";
    if (wrongList.length) {
      wrongHtml = `<h4 style="margin:1rem 0 0.5rem;font-size:0.9rem;font-weight:700">Yanlış cevaplar</h4>
        <ul class="quiz-wrong-list">${wrongList.map((w) => `<li><strong>${escapeHtml(w.question)}</strong>${escapeHtml(w.explanation || "")}</li>`).join("")}</ul>`;
    }

    els["quiz-summary"].innerHTML = `
      <h3>Test tamamlandı</h3>
      <div id="quiz-donut-container"></div>
      <div class="quiz-summary-stats">
        <div class="quiz-summary-stat is-correct"><strong>${correct}</strong><span>Doğru</span></div>
        <div class="quiz-summary-stat is-wrong"><strong>${total - correct}</strong><span>Yanlış</span></div>
      </div>
      ${wrongHtml}
      <button type="button" class="btn btn-secondary" style="margin-top:1.25rem" id="btn-quiz-summary-back">Testlere dön</button>`;

    charts().renderDonutChart(document.getElementById("quiz-donut-container"), pct);

    document.getElementById("btn-quiz-summary-back").addEventListener("click", () => {
      renderQuizSets();
    });
  }

  async function loadQuizzes() {
    const s = state();
    if (s.activeCourseId == null) {
      s.quizSets = [];
      renderQuizSets();
      return;
    }
    s.quizSets = await api().listQuizzes(s.activeCourseId);
    renderQuizSets();
  }

  async function openQuiz(quizId) {
    if (state().busy) return;
    setBusy(true);
    try {
      const quiz = await api().getQuiz(state().activeCourseId, quizId);
      const questions = quiz.questions || [];
      const progress = ui().getQuizProgress(state().activeCourseId, quizId);
      const answers = { ...(progress.answers || {}) };
      const total = questions.length;
      let startIndex = 0;
      let phase = "question";
      let completionRecorded = false;

      if (progress.completed && total > 0) {
        phase = "summary";
        startIndex = Math.max(0, total - 1);
        completionRecorded = true;
      } else if (total > 0) {
        startIndex = Math.min(Math.max(0, progress.index || 0), total - 1);
        if (progress.phase === "feedback" && answers[String(questions[startIndex].id)] != null) {
          phase = "feedback";
        } else {
          phase = "question";
        }
      }

      state().activeQuiz = {
        ...quiz,
        answers,
        completionRecorded,
      };
      state().quizIndex = startIndex;
      state().quizPhase = phase;

      if (phase === "summary") {
        renderQuizSummary();
      } else {
        renderQuizQuestion();
      }
      syncStudyTimer();
    } catch (e) {
      notifyError(e);
    } finally {
      setBusy(false);
    }
  }

  async function removeQuiz(quizId, title) {
    const ok = await ui().showConfirm({
      title: "Testi sil",
      message: `"${title}" testini silmek istiyor musunuz?`,
    });
    if (!ok) return;
    setBusy(true);
    try {
      await api().deleteQuiz(state().activeCourseId, quizId);
      ui().clearQuizProgress(state().activeCourseId, quizId);
      ui().clearQuizScore(state().activeCourseId, quizId);
      await loadQuizzes();
    } catch (e) {
      notifyError(e);
    } finally {
      setBusy(false);
    }
  }

  // —— Özetler ——

  const SUMMARY_LENGTH_LABELS = {
    short: "Kısa",
    medium: "Orta",
    long: "Uzun",
  };

  function showSummaryList() {
    state().activeSummary = null;
    if (els["summary-overlay"]) els["summary-overlay"].hidden = true;
    if (els["summary-view"]) els["summary-view"].innerHTML = "";
    syncBodyOverlayLock();
  }

  function closeSummaryOverlay() {
    showSummaryList();
    renderSummarySets();
  }

  function renderSummarySets() {
    const s = state();
    showSummaryList();
    if (!els["summary-set-list"]) return;
    els["summary-set-list"].innerHTML = "";
    const has = s.summarySets.length > 0;
    if (els["summary-empty"]) els["summary-empty"].hidden = has;

    s.summarySets.forEach((summary, index) => {
      const lengthLabel = SUMMARY_LENGTH_LABELS[summary.length] || "Orta";
      const sectionCount = summary.section_count || 0;
      const docs = (summary.document_names || []).slice(0, 2);
      const extra = (summary.document_names || []).length - docs.length;
      const docsLabel = docs.length
        ? docs.join(", ") + (extra > 0 ? ` +${extra}` : "")
        : "Belge";

      const card = document.createElement("button");
      card.type = "button";
      card.className = `set-card set-card--tone-${index % 4}`;
      card.innerHTML = `
        <div class="set-card-header">
          <span class="set-card-icon set-card-icon--summary" aria-hidden="true"></span>
          <h3 class="set-card-title">${escapeHtml(summary.title)}</h3>
        </div>
        <p class="set-card-meta">${ui().formatDateLabel(summary.created_at)}</p>
        <div class="set-card-footer">
          <span class="set-card-count">${lengthLabel} · ${sectionCount} bölüm · ${escapeHtml(docsLabel)}</span>
          <button type="button" class="btn btn-ghost btn-sm btn-danger-text set-delete">Sil</button>
        </div>`;
      card.querySelector(".set-delete").addEventListener("click", (e) => {
        e.stopPropagation();
        removeSummary(summary.id, summary.title);
      });
      card.addEventListener("click", () => openSummary(summary.id));
      els["summary-set-list"].appendChild(card);
    });
  }

  function renderSummaryView() {
    const s = state();
    const summary = s.activeSummary;
    if (!summary) {
      renderSummarySets();
      return;
    }

    const lengthLabel = SUMMARY_LENGTH_LABELS[summary.length] || "Orta";
    const sections = summary.sections || [];
    els["summary-detail-title"].textContent = summary.title;
    els["summary-detail-meta"].textContent =
      `${lengthLabel} özet · ${sections.length} bölüm · ${ui().formatDateLabel(summary.created_at)}`;

    const docs = summary.document_names || [];
    let docsHtml = "";
    if (docs.length) {
      docsHtml = `<div class="summary-docs-chip-row">${docs
        .map((name) => `<span class="summary-docs-chip">${escapeHtml(name)}</span>`)
        .join("")}</div>`;
    }

    const sectionsHtml = sections.length
      ? sections
          .map((section) => {
            const source = section.source_ref || section.filename || "";
            return `
            <article class="summary-section">
              <h3 class="summary-section-heading">${escapeHtml(section.heading || "Özet")}</h3>
              <p class="summary-section-text">${escapeHtml(section.text || "")}</p>
              ${source ? `<span class="summary-section-source">${escapeHtml(source)}</span>` : ""}
            </article>`;
          })
          .join("")
      : `<p class="empty-state">Bu özette bölüm yok.</p>`;

    els["summary-view"].innerHTML = docsHtml + sectionsHtml;
    els["summary-overlay"].hidden = false;
    syncBodyOverlayLock();
  }

  async function loadSummaries() {
    const s = state();
    if (s.activeCourseId == null) {
      s.summarySets = [];
      renderSummarySets();
      return;
    }
    s.summarySets = await api().listSummaries(s.activeCourseId);
    renderSummarySets();
  }

  async function openSummary(summaryId) {
    if (state().busy) return;
    setBusy(true);
    try {
      const summary = await api().getSummary(state().activeCourseId, summaryId);
      state().activeSummary = summary;
      renderSummaryView();
    } catch (e) {
      notifyError(e);
    } finally {
      setBusy(false);
    }
  }

  async function removeSummary(summaryId, title) {
    const ok = await ui().showConfirm({
      title: "Özeti sil",
      message: `"${title}" özetini silmek istiyor musunuz?`,
    });
    if (!ok) return;
    setBusy(true);
    try {
      await api().deleteSummary(state().activeCourseId, summaryId);
      await loadSummaries();
    } catch (e) {
      notifyError(e);
    } finally {
      setBusy(false);
    }
  }


  function renderStatistics() {
    const grid = els["stats-grid"];
    if (!grid) return;

    const stats = state().courseStatistics;
    if (!stats) {
      grid.innerHTML = "<p class='empty-state'>İstatistikler yüklenemedi.</p>";
      return;
    }

    const streak = stats.streak_days || 0;
    const successText = stats.success_percentage == null ? "—" : `%${stats.success_percentage}`;

    const cards = [
      { label: "Çalışma Süresi", value: ui().formatStudyDuration(stats.total_study_seconds), mark: "sn", accent: "#6f6bf0", hero: true },
      { label: "Başarı", value: successText, mark: "%", accent: "#4fbf95", accentValue: true, hero: true },
      { label: "Seri", value: `${streak} Gün`, mark: "sr", accent: "#f5b942", hero: true },
      { label: "Belgeler", value: String(stats.document_count ?? 0), mark: "pdf", accent: "#9a96f5", hero: true },
      { label: "Flashcard", value: stats.flashcard_count ?? 0, mark: "fc" },
      { label: "Test", value: stats.quiz_count ?? 0, mark: "qz" },
      { label: "Sorulan Soru", value: stats.questions_asked ?? 0, mark: "q" },
      { label: "Çözülen Test", value: stats.quizzes_completed ?? 0, mark: "ok" },
      { label: "Çalışılan Kart", value: stats.flashcards_studied ?? 0, mark: "st" },
      { label: "Doğru", value: stats.correct_answers ?? 0, mark: "+" },
      { label: "Yanlış", value: stats.incorrect_answers ?? 0, mark: "−" },
      { label: "Son Çalışma", value: ui().daysAgoLabel(stats.last_study_at), mark: "·" },
    ];

    grid.innerHTML = cards
      .map(
        (c) => `<article class="stat-card${c.hero ? " is-hero" : ""}"${
          c.hero ? ` style="--stat-accent:${c.accent};--stat-icon-bg:${c.accent}22"` : ""
        }>
          <div class="stat-card-header">
            <p class="stat-label">${c.label}</p>
            <span class="stat-icon" aria-hidden="true">${c.mark}</span>
          </div>
          <p class="stat-value${c.accentValue ? " is-success" : ""}">${c.value}</p>
        </article>`
      )
      .join("");
  }

  async function loadStatistics() {
    const s = state();
    if (s.activeCourseId == null) {
      s.courseStatistics = null;
      renderStatistics();
      return;
    }
    s.courseStatistics = await api().getStatistics(s.activeCourseId);
    s.courseStatsMap[s.activeCourseId] = s.courseStatistics;
    renderStatistics();
    renderCourseList();
  }

  // —— Oluşturma modalı ——

  function closeGenerateModal() {
    state().generateMode = null;
    els["generate-modal"].hidden = true;
    els["generate-form-error"].hidden = true;
    syncBodyOverlayLock();
  }

  function openGenerateModal(mode) {
    if (state().busy || state().activeCourseId == null) return;
    state().generateMode = mode;
    const isFlash = mode === "flashcards";
    const isQuiz = mode === "quizzes";
    const isSummary = mode === "summaries";

    els["generate-modal-title"].textContent = isFlash
      ? "Yeni Flashcard Seti"
      : isQuiz
        ? "Yeni Test"
        : "Yeni Özet";
    els["generate-title-label"].textContent = isFlash
      ? "Set adı"
      : isQuiz
        ? "Test adı"
        : "Özet adı";
    els["generate-title"].value = isFlash ? "Yeni Set" : isQuiz ? "Yeni Test" : "Yeni Özet";

    if (els["generate-count-group"]) els["generate-count-group"].hidden = isSummary;
    if (els["generate-difficulty-group"]) els["generate-difficulty-group"].hidden = isSummary;
    if (els["generate-length-group"]) els["generate-length-group"].hidden = !isSummary;

    if (!isSummary) {
      els["generate-count-label"].textContent = isFlash ? "Kart sayısı" : "Soru sayısı";
      els["generate-count"].value = isFlash ? "8" : "5";
      els["generate-count"].max = isFlash ? "30" : "20";
      els["generate-count"].required = true;
      const medium = document.querySelector('input[name="generate-difficulty"][value="medium"]');
      if (medium) medium.checked = true;
    } else {
      els["generate-count"].required = false;
      const mediumLen = document.querySelector('input[name="generate-length"][value="medium"]');
      if (mediumLen) mediumLen.checked = true;
    }

    els["generate-form-error"].hidden = true;
    els["generate-modal"].hidden = false;
    syncBodyOverlayLock();
    els["generate-title"].focus();
  }

  function getSelectedDifficulty() {
    const checked = document.querySelector('input[name="generate-difficulty"]:checked');
    const value = checked && checked.value;
    if (value === "easy" || value === "hard" || value === "medium") return value;
    return "medium";
  }

  function getSelectedLength() {
    const checked = document.querySelector('input[name="generate-length"]:checked');
    const value = checked && checked.value;
    if (value === "short" || value === "long" || value === "medium") return value;
    return "medium";
  }

  async function submitGenerateForm(e) {
    e.preventDefault();
    const s = state();
    if (s.busy || !s.generateMode) return;

    const title = (els["generate-title"].value || "").trim();
    const mode = s.generateMode;
    const isSummary = mode === "summaries";
    const count = Number(els["generate-count"].value);
    const max = mode === "flashcards" ? 30 : 20;
    const docIds = window.AppState.getSelectedReadyDocuments().map((doc) => doc.id);
    const difficulty = getSelectedDifficulty();
    const length = getSelectedLength();

    if (!title) {
      els["generate-form-error"].textContent = "Başlık zorunludur.";
      els["generate-form-error"].hidden = false;
      return;
    }
    if (!isSummary && (!Number.isFinite(count) || count < 1 || count > max)) {
      els["generate-form-error"].textContent = `Sayı 1–${max} arasında olmalı.`;
      els["generate-form-error"].hidden = false;
      return;
    }
    if (!docIds.length) {
      els["generate-form-error"].textContent = "Sağdaki Kaynaklar’dan en az bir hazır belge seç.";
      els["generate-form-error"].hidden = false;
      return;
    }

    setBusy(true);
    els["generate-submit"].textContent = "Oluşturuluyor…";
    try {
      if (mode === "flashcards") {
        const created = await api().generateFlashcards(s.activeCourseId, {
          count,
          title,
          documentIds: docIds,
          difficulty,
        });
        closeGenerateModal();
        if (created && created.id != null) {
          ui().clearFlashProgress(s.activeCourseId, created.id);
        }
        state().activeTab = "flashcards";
        els.tabs.forEach((tab) => {
          const active = tab.dataset.tab === "flashcards";
          tab.classList.toggle("is-active", active);
          tab.setAttribute("aria-selected", active ? "true" : "false");
        });
        els.panels.forEach((panel) => {
          const active = panel.dataset.panel === "flashcards";
          panel.classList.toggle("is-active", active);
          panel.hidden = !active;
        });
        await loadFlashcards();
        if (created && created.id) await openFlashcardSet(created.id);
      } else if (mode === "quizzes") {
        const created = await api().generateQuiz(s.activeCourseId, {
          count,
          title,
          documentIds: docIds,
          difficulty,
        });
        closeGenerateModal();
        await loadQuizzes();
        setTab("quizzes");
        if (created && created.id) await openQuiz(created.id);
      } else if (mode === "summaries") {
        const created = await api().generateSummary(s.activeCourseId, {
          title,
          documentIds: docIds,
          length,
        });
        closeGenerateModal();
        await loadSummaries();
        setTab("summaries");
        if (created && created.id) await openSummary(created.id);
      }
    } catch (err) {
      els["generate-form-error"].textContent = (err && err.message) || "Oluşturma başarısız.";
      els["generate-form-error"].hidden = false;
    } finally {
      setBusy(false);
      els["generate-submit"].textContent = "Oluştur";
    }
  }

  // —— Ders CRUD ——

  function openNewCourseModal() {
    els["new-course-input"].value = "";
    const pickerHost = els["new-course-color-picker"];
    if (pickerHost) {
      pickerHost.innerHTML = "";
      const defaultColor = colors().PALETTE[state().courses.length % colors().PALETTE.length].hex;
      pickerHost.appendChild(colors().renderColorPicker(defaultColor, "course_color"));
    }
    els["new-course-modal"].hidden = false;
    els["new-course-input"].focus();
  }

  function closeNewCourseModal() {
    els["new-course-modal"].hidden = true;
  }

  async function createCourse() {
    const name = (els["new-course-input"].value || "").trim();
    if (!name) return;
    const colorInput = els["new-course-color-picker"].querySelector('input[name="course_color"]');
    const chosenColor = colorInput ? colorInput.value : colors().getDefaultColor();
    setBusy(true);
    try {
      const created = await api().createCourse(name);
      colors().setCourseColor(created.id, chosenColor);
      closeNewCourseModal();
      await loadCourses(created.id);
    } catch (e) {
      notifyError(e);
    } finally {
      setBusy(false);
    }
  }

  function openColorModal() {
    const course = window.AppState.getActiveCourse();
    if (!course) return;
    const current = getCourseColorHex(course.id);
    const pickerHost = els["color-modal-picker"];
    pickerHost.innerHTML = "";
    pickerHost.appendChild(colors().renderColorPicker(current, "edit_course_color"));
    els["color-modal"].hidden = false;
  }

  function closeColorModal() {
    els["color-modal"].hidden = true;
  }

  async function saveCourseColor() {
    const course = window.AppState.getActiveCourse();
    if (!course) return;
    const colorInput = els["color-modal-picker"].querySelector('input[name="edit_course_color"]');
    if (!colorInput) return;
    colors().setCourseColor(course.id, colorInput.value);
    applyActiveCourseTheme();
    renderCourseList();
    if (state().activeTab === "statistics") renderStatistics();
    closeColorModal();
    ui().showToast("Ders rengi güncellendi.", "success");
  }

  async function renameCourse() {
    const course = window.AppState.getActiveCourse();
    if (!course) return;
    const name = await ui().showPrompt({
      title: "Dersi yeniden adlandır",
      label: "Yeni ders adı",
      defaultValue: course.name,
    });
    if (!name) return;
    setBusy(true);
    try {
      await api().updateCourse(course.id, name);
      await loadCourses(course.id);
    } catch (e) {
      notifyError(e);
    } finally {
      setBusy(false);
    }
  }

  async function deleteCourse() {
    const course = window.AppState.getActiveCourse();
    if (!course) return;
    const ok = await ui().showConfirm({
      title: "Dersi sil",
      message: `"${course.name}" dersini ve tüm içeriğini silmek istiyor musunuz?`,
      confirmLabel: "Sil",
    });
    if (!ok) return;
    setBusy(true);
    try {
      await api().deleteCourse(course.id);
      colors().removeCourseColor(course.id);
      state().activeCourseId = null;
      await loadCourses();
    } catch (e) {
      notifyError(e);
    } finally {
      setBusy(false);
    }
  }

  async function loadCourses(preferId) {
    state().courses = await api().listCourses();
    state().courses.forEach((c, i) => {
      if (!colors().getCourseColor(c.id)) {
        colors().assignColorForCourse(c.id, i);
      }
    });
    await loadCourseStatsForSidebar();
    if (preferId != null && state().courses.some((c) => c.id === preferId)) {
      await selectCourse(preferId);
      return;
    }
    if (state().activeCourseId != null && state().courses.some((c) => c.id === state().activeCourseId)) {
      await showCourseView(state().activeTab);
      return;
    }
    showHome();
  }



  function bindEvents() {
    if (els["sources-overlay"]) {
      els["sources-overlay"].addEventListener("click", () => toggleSourcesDrawer(false));
    }
    if (els["btn-toggle-sources"]) {
      els["btn-toggle-sources"].addEventListener("click", () => toggleSourcesDrawer());
    }
    if (els["nav-brand"]) {
      els["nav-brand"].addEventListener("click", () => navigate("home"));
    }

    els.navItems.forEach((item) => {
      item.addEventListener("click", () => navigate(item.dataset.nav));
    });

    els["btn-new-course"].addEventListener("click", openNewCourseModal);
    els["new-course-cancel"].addEventListener("click", closeNewCourseModal);
    els["new-course-ok"].addEventListener("click", createCourse);
    els["new-course-input"].addEventListener("keydown", (e) => {
      if (e.key === "Enter") createCourse();
    });

    els["btn-change-color"].addEventListener("click", openColorModal);
    els["color-modal-cancel"].addEventListener("click", closeColorModal);
    els["color-modal-ok"].addEventListener("click", saveCourseColor);

    els["btn-rename-course"].addEventListener("click", renameCourse);
    els["btn-delete-course"].addEventListener("click", deleteCourse);

    els.tabs.forEach((tab) => {
      tab.addEventListener("click", () => {
        setTab(tab.dataset.tab);
        setActiveNav("courses");
      });
    });

    if (els["btn-clear-chat"]) {
      els["btn-clear-chat"].addEventListener("click", () => clearChatHistory());
    }

    els["chat-form"].addEventListener("submit", (e) => {
      e.preventDefault();
      sendChatMessage();
    });
    els["chat-input"].addEventListener("input", () => {
      ui().autoResizeTextarea(els["chat-input"]);
    });
    els["chat-input"].addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendChatMessage();
      }
    });

    if (els["btn-upload-pdf"] && els["document-file-input"]) {
      els["btn-upload-pdf"].addEventListener("click", () => {
        if (state().busy) return;
        els["document-file-input"].click();
      });
    }

    els["document-file-input"].addEventListener("change", () => {
      const file = els["document-file-input"].files && els["document-file-input"].files[0];
      if (file) uploadDocument(file);
    });

    const dropZone = els["drop-zone"];
    if (dropZone) {
      ["dragenter", "dragover"].forEach((ev) => {
        dropZone.addEventListener(ev, (e) => {
          e.preventDefault();
          dropZone.classList.add("is-dragover");
        });
      });
      ["dragleave", "drop"].forEach((ev) => {
        dropZone.addEventListener(ev, (e) => {
          e.preventDefault();
          dropZone.classList.remove("is-dragover");
        });
      });
      dropZone.addEventListener("drop", (e) => {
        const file = e.dataTransfer.files && e.dataTransfer.files[0];
        if (file) uploadDocument(file);
      });
    }

    els["btn-generate-flashcards"].addEventListener("click", () => openGenerateModal("flashcards"));
    els["btn-generate-quiz"].addEventListener("click", () => openGenerateModal("quizzes"));
    if (els["btn-generate-summary"]) {
      els["btn-generate-summary"].addEventListener("click", () => openGenerateModal("summaries"));
    }
    els["btn-flashcard-back"].addEventListener("click", () => closeFlashcardOverlay());
    els["btn-quiz-back"].addEventListener("click", () => closeQuizOverlay());
    if (els["btn-summary-back"]) {
      els["btn-summary-back"].addEventListener("click", () => closeSummaryOverlay());
    }

    if (els["flashcard-overlay"]) {
      els["flashcard-overlay"].addEventListener("click", (e) => {
        if (e.target === els["flashcard-overlay"]) closeFlashcardOverlay();
      });
    }
    if (els["quiz-overlay"]) {
      els["quiz-overlay"].addEventListener("click", (e) => {
        if (e.target === els["quiz-overlay"]) closeQuizOverlay();
      });
    }
    if (els["summary-overlay"]) {
      els["summary-overlay"].addEventListener("click", (e) => {
        if (e.target === els["summary-overlay"]) closeSummaryOverlay();
      });
    }

    els["flashcard-3d"].addEventListener("click", flipFlashcard);
    els["btn-flashcard-known"].addEventListener("click", () => advanceFlashcard(true));
    els["btn-flashcard-unknown"].addEventListener("click", () => advanceFlashcard(false));
    if (els["btn-flashcard-prev"]) {
      els["btn-flashcard-prev"].addEventListener("click", (e) => {
        e.stopPropagation();
        stepFlashcard(-1);
      });
    }
    if (els["btn-flashcard-next"]) {
      els["btn-flashcard-next"].addEventListener("click", (e) => {
        e.stopPropagation();
        stepFlashcard(1);
      });
    }

    els["generate-form"].addEventListener("submit", submitGenerateForm);
    els["generate-cancel"].addEventListener("click", closeGenerateModal);
    els["generate-modal-close"].addEventListener("click", closeGenerateModal);
    els["generate-modal"].addEventListener("click", (e) => {
      if (e.target === els["generate-modal"]) closeGenerateModal();
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        if (els["generate-modal"] && !els["generate-modal"].hidden) {
          closeGenerateModal();
          return;
        }
        if (els["flashcard-overlay"] && !els["flashcard-overlay"].hidden) {
          closeFlashcardOverlay();
          return;
        }
        if (els["quiz-overlay"] && !els["quiz-overlay"].hidden) {
          closeQuizOverlay();
          return;
        }
        if (els["summary-overlay"] && !els["summary-overlay"].hidden) {
          closeSummaryOverlay();
          return;
        }
        closeNewCourseModal();
        closeColorModal();
      }
    });

    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "hidden") {
        flushStudyTime(true).catch(() => {});
        stopStudyFlushTimer();
      } else {
        syncStudyTimer();
      }
    });

    window.addEventListener("pagehide", () => {
      const s = state();
      if (!s.studyTimer || s.activeCourseId == null) return;
      const elapsed = Math.floor((Date.now() - s.studyTimer.startedAt) / 1000);
      if (elapsed < 1) return;
      navigator.sendBeacon(
        `/api/courses/${s.studyTimer.courseId}/statistics/activity`,
        new Blob([JSON.stringify({ study_seconds: elapsed })], { type: "application/json" })
      );
    });
  }

  async function init() {
    cacheElements();
    ui().init();
    colors().applyCourseTheme(colors().getDefaultColor());
    bindEvents();
    await loadCourses();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
