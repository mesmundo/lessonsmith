// Populate model dropdowns from the provider selection, and drive standards search.
(function () {
  const PROVIDER_MODELS = window.PROVIDER_MODELS || {};

  function fillModels(select) {
    const targetId = select.dataset.target;
    const target = document.getElementById(targetId);
    if (!target) return;
    const models = PROVIDER_MODELS[select.value] || [];
    target.innerHTML = "";
    for (const m of models) {
      const opt = document.createElement("option");
      opt.value = m;
      opt.textContent = m;
      target.appendChild(opt);
    }
  }

  document.querySelectorAll(".provider-select").forEach((sel) => {
    fillModels(sel);
    sel.addEventListener("change", () => fillModels(sel));
  });

  // ---- Standards search (only on the create form) ----
  const search = document.getElementById("std-search");
  if (!search) return;

  const fw = document.getElementById("std-framework");
  const grade = document.getElementById("std-grade");
  const results = document.getElementById("std-results");
  const chips = document.getElementById("std-chips");
  const form = document.getElementById("lesson-form");
  const selected = new Map(); // id -> standard

  let timer = null;
  function debounce(fn) {
    clearTimeout(timer);
    timer = setTimeout(fn, 220);
  }

  async function runSearch() {
    const params = new URLSearchParams({
      q: search.value,
      framework: fw.value,
      grade: grade.value,
    });
    const res = await fetch("/api/standards?" + params.toString());
    const data = await res.json();
    renderResults(data);
  }

  function renderResults(items) {
    results.innerHTML = "";
    if (!items.length) {
      const li = document.createElement("li");
      li.textContent = "No matching standards.";
      li.style.cursor = "default";
      results.appendChild(li);
      return;
    }
    for (const s of items.slice(0, 40)) {
      const li = document.createElement("li");
      li.innerHTML =
        '<span class="code">' + s.code + "</span> " +
        '<span class="fw">· ' + s.framework + " · Grade " + s.grade + "</span><br>" +
        escapeHtml(s.description);
      li.addEventListener("click", () => addStandard(s));
      results.appendChild(li);
    }
  }

  function addStandard(s) {
    if (selected.has(s.id)) return;
    selected.set(s.id, s);
    renderChips();
  }

  function removeStandard(id) {
    selected.delete(id);
    renderChips();
  }

  function renderChips() {
    chips.innerHTML = "";
    // Clear old hidden inputs
    form.querySelectorAll('input[name="standard_ids"]').forEach((el) => el.remove());
    for (const [id, s] of selected) {
      const chip = document.createElement("span");
      chip.className = "chip";
      chip.innerHTML = "<span>" + s.code + "</span>";
      const btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = "×";
      btn.addEventListener("click", () => removeStandard(id));
      chip.appendChild(btn);
      chips.appendChild(chip);

      const hidden = document.createElement("input");
      hidden.type = "hidden";
      hidden.name = "standard_ids";
      hidden.value = id;
      form.appendChild(hidden);
    }
  }

  function escapeHtml(str) {
    const d = document.createElement("div");
    d.textContent = str;
    return d.innerHTML;
  }

  search.addEventListener("input", () => debounce(runSearch));
  fw.addEventListener("change", runSearch);
  grade.addEventListener("change", runSearch);
  runSearch();

  // Guard against double submits
  form.addEventListener("submit", () => {
    const btn = document.getElementById("submit-btn");
    if (btn) {
      btn.disabled = true;
      btn.textContent = "Generating… this can take a moment";
    }
  });
})();
