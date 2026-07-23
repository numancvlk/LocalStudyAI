(function (global) {
  "use strict";
  const USE_MOCK = false;
  const API_BASE = "";

  async function request(path, options = {}) {
    const url = `${API_BASE}${path}`;
    const headers = { ...(options.headers || {}) };

    if (options.body && !(options.body instanceof FormData)) {
      headers["Content-Type"] = "application/json";
    }

    let response;
    try {
      response = await fetch(url, { ...options, headers });
    } catch (error) {
      const networkError = new Error(
        "çalıştığından emin olun."
      );
      networkError.cause = error;
      throw networkError;
    }

    if (response.status === 204) {
      if (!response.ok) {
        const apiError = new Error(`İstek başarısız`);
        apiError.status = response.status;
        throw apiError;
      }
      return null;
    }

    const contentType = response.headers.get("content-type") || "";
    const isJson = contentType.includes("application/json");
    const payload = isJson ? await response.json() : await response.text();

    if (!response.ok) {
      const detail =
        payload && typeof payload === "object"
          ? payload.detail || JSON.stringify(payload)
          : String(payload);
      const apiError = new Error(`İstek başarısız`);
      apiError.status = response.status;
      apiError.payload = payload;
      throw apiError;
    }

    return payload;
  }

  const realApi = {
    listCourses() {
      return request("/api/courses");
    },
    createCourse(name) {
      return request("/api/courses", {
        method: "POST",
        body: JSON.stringify({ name }),
      });
    },
    updateCourse(courseId, name) {
      return request(`/api/courses/${courseId}`, {
        method: "PUT",
        body: JSON.stringify({ name }),
      });
    },
    deleteCourse(courseId) {
      return request(`/api/courses/${courseId}`, { method: "DELETE" });
    },
    listDocuments(courseId) {
      return request(`/api/courses/${courseId}/documents`);
    },
    uploadDocument(courseId, file) {
      const formData = new FormData();
      formData.append("file", file);
      return request(`/api/courses/${courseId}/documents`, {
        method: "POST",
        body: formData,
      });
    },
    deleteDocument(courseId, documentId) {
      return request(`/api/courses/${courseId}/documents/${documentId}`, {
        method: "DELETE",
      });
    },
    reindexDocument(courseId, documentId) {
      return request(`/api/courses/${courseId}/documents/${documentId}/reindex`, {
        method: "POST",
      });
    },
    sendChat(courseId, message, documentIds = []) {
      const body = { message };
      if (documentIds && documentIds.length) {
        body.document_ids = documentIds;
      }
      return request(`/api/courses/${courseId}/chat`, {
        method: "POST",
        body: JSON.stringify(body),
      });
    },
    listChat(courseId) {
      return request(`/api/courses/${courseId}/chat`);
    },
    clearChat(courseId) {
      return request(`/api/courses/${courseId}/chat`, {
        method: "DELETE",
      });
    },
    listFlashcardSets(courseId) {
      return request(`/api/courses/${courseId}/flashcards`);
    },
    getFlashcardSet(courseId, setId) {
      return request(`/api/courses/${courseId}/flashcards/${setId}`);
    },
    generateFlashcards(courseId, { count = 6, title = null, documentIds = [], difficulty = "medium" } = {}) {
      const body = { count, document_ids: documentIds, difficulty };
      if (title) body.title = title;
      return request(`/api/courses/${courseId}/flashcards/generate`, {
        method: "POST",
        body: JSON.stringify(body),
      });
    },
    deleteFlashcardSet(courseId, setId) {
      return request(`/api/courses/${courseId}/flashcards/${setId}`, {
        method: "DELETE",
      });
    },
    listQuizzes(courseId) {
      return request(`/api/courses/${courseId}/quizzes`);
    },
    getQuiz(courseId, quizId) {
      return request(`/api/courses/${courseId}/quizzes/${quizId}`);
    },
    generateQuiz(courseId, { count = 5, title = null, documentIds = [], difficulty = "medium" } = {}) {
      const body = { count, document_ids: documentIds, difficulty };
      if (title) body.title = title;
      return request(`/api/courses/${courseId}/quizzes/generate`, {
        method: "POST",
        body: JSON.stringify(body),
      });
    },
    deleteQuiz(courseId, quizId) {
      return request(`/api/courses/${courseId}/quizzes/${quizId}`, {
        method: "DELETE",
      });
    },
    listSummaries(courseId) {
      return request(`/api/courses/${courseId}/summaries`);
    },
    getSummary(courseId, summaryId) {
      return request(`/api/courses/${courseId}/summaries/${summaryId}`);
    },
    generateSummary(courseId, { title = null, documentIds = [], length = "medium" } = {}) {
      const body = { document_ids: documentIds, length };
      if (title) body.title = title;
      return request(`/api/courses/${courseId}/summaries/generate`, {
        method: "POST",
        body: JSON.stringify(body),
      });
    },
    deleteSummary(courseId, summaryId) {
      return request(`/api/courses/${courseId}/summaries/${summaryId}`, {
        method: "DELETE",
      });
    },
    getStatistics(courseId) {
      return request(`/api/courses/${courseId}/statistics`);
    },
    recordStatisticsActivity(courseId, activity) {
      return request(`/api/courses/${courseId}/statistics/activity`, {
        method: "POST",
        body: JSON.stringify(activity || {}),
      });
    },
  };

  const api = USE_MOCK && global.MockData ? global.MockData.api : realApi;

  global.AppB = api;
  global.AppBConfig = { USE_MOCK };
})(window);
