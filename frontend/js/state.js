(function (global) {
  "use strict";

  const SELECTED_DOCS_KEY = "ogrenci_selected_docs";

  const state = {
    courses: [],
    courseStatsMap: {},
    documents: [],
    selectedDocumentIds: [],
    chatMessages: [],
    flashcardSets: [],
    activeFlashcardSet: null,
    flashcardIndex: 0,
    flashcardFlipped: false,
    quizSets: [],
    activeQuiz: null,
    quizIndex: 0,
    quizPhase: "question",
    summarySets: [],
    activeSummary: null,
    courseStatistics: null,
    activeCourseId: null,
    activeTab: "chat",
    activeView: "home",
    activeNav: "home",
    busy: false,
    generateMode: null,
    documentPollTimer: null,
    studyTimer: null,
    studyFlushTimer: null,
    sidebarOpen: false,
  };

  const STUDY_FLUSH_INTERVAL_MS = 30000;

  function getActiveCourse() {
    return state.courses.find((c) => c.id === state.activeCourseId) || null;
  }

  function getReadyDocuments() {
    return state.documents.filter((doc) => doc.status === "ready");
  }

  function loadSelectedMap() {
    try {
      return JSON.parse(localStorage.getItem(SELECTED_DOCS_KEY) || "{}");
    } catch {
      return {};
    }
  }

  function saveSelectedMap(map) {
    localStorage.setItem(SELECTED_DOCS_KEY, JSON.stringify(map));
  }

  function getSelectedDocumentIds() {
    return state.selectedDocumentIds.slice();
  }

  function setSelectedDocumentIds(ids) {
    const unique = [...new Set((ids || []).map(Number).filter((id) => id > 0))];
    state.selectedDocumentIds = unique;
    if (state.activeCourseId == null) return;
    const map = loadSelectedMap();
    map[String(state.activeCourseId)] = unique;
    saveSelectedMap(map);
  }

  function syncSelectedDocuments() {
    const readyIds = getReadyDocuments().map((d) => d.id);
    const readySet = new Set(readyIds);
    const map = loadSelectedMap();
    const stored = map[String(state.activeCourseId)];
    let next;
    if (Array.isArray(stored)) {
      next = stored.map(Number).filter((id) => readySet.has(id));
      if (!next.length && readyIds.length) next = readyIds.slice();
    } else {
      next = readyIds.slice();
    }
    state.selectedDocumentIds = next;
    if (state.activeCourseId != null) {
      map[String(state.activeCourseId)] = next;
      saveSelectedMap(map);
    }
    return next;
  }

  function getSelectedReadyDocuments() {
    const selected = new Set(state.selectedDocumentIds);
    return getReadyDocuments().filter((doc) => selected.has(doc.id));
  }

  function resetCourseData() {
    state.documents = [];
    state.selectedDocumentIds = [];
    state.chatMessages = [];
    state.flashcardSets = [];
    state.activeFlashcardSet = null;
    state.flashcardIndex = 0;
    state.flashcardFlipped = false;
    state.quizSets = [];
    state.activeQuiz = null;
    state.quizIndex = 0;
    state.quizPhase = "question";
    state.summarySets = [];
    state.activeSummary = null;
    state.courseStatistics = null;
  }

  global.AppState = {
    get: () => state,
    getActiveCourse,
    getReadyDocuments,
    getSelectedDocumentIds,
    setSelectedDocumentIds,
    syncSelectedDocuments,
    getSelectedReadyDocuments,
    resetCourseData,
    STUDY_FLUSH_INTERVAL_MS,
  };
})(window);
