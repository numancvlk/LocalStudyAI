(function (global) {
  "use strict";

  const STORAGE_KEY = "ogrenci_course_colors";

  const PALETTE = [
    { id: "zihin", hex: "#6F6BF0" },
    { id: "vurgu", hex: "#F5B942" },
    { id: "basari", hex: "#4FBF95" },
    { id: "uyari", hex: "#E2605A" },
    { id: "lavanta", hex: "#9A96F5" },
    { id: "bal", hex: "#E0A63A" },
    { id: "mint", hex: "#3DAA82" },
    { id: "somon", hex: "#C9544F" },
  ];

  function loadMap() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
    } catch {
      return {};
    }
  }

  function saveMap(map) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(map));
  }

  function hexToRgb(hex) {
    const h = String(hex).replace("#", "");
    const full = h.length === 3 ? h.split("").map((c) => c + c).join("") : h;
    const n = parseInt(full, 16);
    if (Number.isNaN(n)) return { r: 111, g: 107, b: 240 };
    return { r: (n >> 16) & 255, g: (n >> 8) & 255, b: n & 255 };
  }

  function rgba(hex, alpha) {
    const { r, g, b } = hexToRgb(hex);
    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
  }

  function applyCourseTheme(hex) {
    const root = document.documentElement;
    const color = hex || PALETTE[0].hex;
    root.style.setProperty("--course-color", color);
    root.style.setProperty("--course-color-soft", rgba(color, 0.12));
    root.style.setProperty("--course-color-10", rgba(color, 0.1));
    root.style.setProperty("--course-color-20", rgba(color, 0.2));
    root.style.setProperty("--course-color-40", rgba(color, 0.4));
    root.style.setProperty("--course-color-60", rgba(color, 0.6));
    root.style.setProperty("--course-color-80", rgba(color, 0.8));
  }

  function getCourseColor(courseId) {
    const map = loadMap();
    const stored = map[String(courseId)];
    if (stored) {
      const found = PALETTE.find((p) => p.hex === stored || p.id === stored);
      return found ? found.hex : stored;
    }
    return null;
  }

  function setCourseColor(courseId, hex) {
    const map = loadMap();
    map[String(courseId)] = hex;
    saveMap(map);
  }

  function assignColorForCourse(courseId, courseIndex) {
    const existing = getCourseColor(courseId);
    if (existing) return existing;
    const used = new Set(Object.values(loadMap()));
    let pick = PALETTE[courseIndex % PALETTE.length].hex;
    for (const p of PALETTE) {
      if (!used.has(p.hex)) {
        pick = p.hex;
        break;
      }
    }
    setCourseColor(courseId, pick);
    return pick;
  }

  function removeCourseColor(courseId) {
    const map = loadMap();
    delete map[String(courseId)];
    saveMap(map);
  }

  function renderColorPicker(selectedHex, inputName) {
    const wrap = document.createElement("div");
    wrap.className = "color-palette";
    wrap.setAttribute("role", "radiogroup");
    wrap.setAttribute("aria-label", "Ders rengi");

    PALETTE.forEach((p) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "color-swatch" + (p.hex === selectedHex ? " is-selected" : "");
      btn.style.setProperty("--swatch-color", p.hex);
      btn.setAttribute("aria-label", p.id);
      btn.dataset.color = p.hex;
      btn.addEventListener("click", () => {
        wrap.querySelectorAll(".color-swatch").forEach((s) => s.classList.remove("is-selected"));
        btn.classList.add("is-selected");
        const hidden = wrap.querySelector(`input[name="${inputName}"]`);
        if (hidden) hidden.value = p.hex;
      });
      wrap.appendChild(btn);
    });

    const hidden = document.createElement("input");
    hidden.type = "hidden";
    hidden.name = inputName;
    hidden.value = selectedHex || PALETTE[0].hex;
    wrap.appendChild(hidden);

    return wrap;
  }

  function getDefaultColor() {
    return PALETTE[0].hex;
  }

  global.AppColors = {
    PALETTE,
    getCourseColor,
    setCourseColor,
    assignColorForCourse,
    removeCourseColor,
    applyCourseTheme,
    renderColorPicker,
    getDefaultColor,
    rgba,
    hexToRgb,
  };
})(window);
