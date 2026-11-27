"use strict";

const SECTIONS = [
  { id: "site", prefix: "site_", title: "Site", required: ["site_plot_width", "site_plot_depth", "site_unit", "site_shape", "site_land_level", "site_soil_type", "site_road_access"] },
  { id: "building", prefix: "building_", title: "Building", required: ["building_type", "building_num_floors"] },
  { id: "kitchen_living", prefix: "kitchen_living_", title: "Kitchen & Living", required: ["kitchen_living_num_kitchens", "kitchen_living_kitchen_arrangement"] },
  { id: "architecture", prefix: "architecture_", title: "Architecture", required: ["architecture_style", "architecture_roof_type"] },
  { id: "windows", prefix: "windows_", title: "Windows & Lighting", required: [] },
  { id: "construction", prefix: "construction_", title: "Construction Preferences", required: [] },
  { id: "budget", prefix: null, title: "Budget & Additional", required: [] },
  { id: "custom_instructions", prefix: null, title: "Custom Design Instructions", required: [] },
];

const FLOOR_MAP = {
  ground_only: ["Ground"],
  g_plus_1: ["Ground", "First"],
  g_plus_2: ["Ground", "First", "Second"],
  g_plus_3: ["Ground", "First", "Second", "Third"],
  other_custom: ["Ground", "First", "Second", "Third", "Other"],
};

const FLOOR_ALLOCATION_FIELDS = [
  "building_floor_master_bedroom",
  "building_floor_guest_bedroom",
  "building_floor_living_room",
  "building_floor_kitchen",
];

// Track building floor count from Section 2 for Section 3 floor filtering
let buildingFloorCount = null;

const KITCHEN_FLOOR_FIELDS = [
  "kitchen_living_preferred_location",
  "kitchen_living_main_living_floor",
];

const STEP_COUNT = SECTIONS.length;
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

let currentStep = 1;
let briefData = {};
const formError = $("#form-error");

function showError(msg) {
  formError.textContent = msg;
  formError.style.display = msg ? "block" : "none";
}

function showStep(step) {
  $$(".step").forEach((el, i) => {
    el.classList.toggle("active", i + 1 === step);
  });
  $$(".step-cap").forEach((el, i) => {
    el.classList.toggle("active", i + 1 === step);
    el.classList.toggle("done", i + 1 < step);
  });
  const pct = ((step - 1) / (STEP_COUNT - 1)) * 100;
  $("#progress-fill").style.width = pct + "%";
  const section = SECTIONS[step - 1];
  $("#progress-label").textContent = `Section ${step} of ${STEP_COUNT} — ${section.title}`;
  window.scrollTo({ top: 0, behavior: "smooth" });
  showError("");

  // Capture building floor count when entering Section 2
  if (step === 2) {
    const floorSelect = $("select[name='building_num_floors']");
    if (floorSelect && floorSelect.value) {
      buildingFloorCount = floorSelect.value;
    }
  }

  // Populate floor dropdowns and kitchen details when entering Section 3
  if (step === 3) {
    const floorSelect = $("select[name='building_num_floors']");
    if (floorSelect && floorSelect.value) {
      buildingFloorCount = floorSelect.value;
    }
    updateFloorSelects();
    const numKitchens = $("input[name='kitchen_living_num_kitchens']");
    if (numKitchens) updateKitchenDetails(numKitchens);
  }
}

function toggleSlope(select) {
  const field = $("#field_site_slope_direction");
  if (!field) return;
  field.style.display = select.value === "sloping" ? "block" : "none";
}

function updateFloorOptions(select) {
  const value = select.value;
  const floorLabels = FLOOR_MAP[value] || [];
  const allocSection = $("#field_building_floor_allocation");
  if (allocSection) {
    allocSection.style.display = value ? "block" : "none";
  }
  if (!value) return;
  FLOOR_ALLOCATION_FIELDS.forEach((name) => {
    const s = $(`select[name="${name}"]`);
    if (!s) return;
    const currentVal = s.value;
    s.innerHTML = '<option value="">Not specified</option>';
    floorLabels.forEach((floor) => {
      const opt = document.createElement("option");
      opt.value = floor.toLowerCase().replace(/\s+/g, "_");
      opt.textContent = floor;
      if (opt.value === currentVal) opt.selected = true;
      s.appendChild(opt);
    });
  });
}

function toggleParkingFields(select) {
  const show = select.value === "yes";
  const carsField = $("#field_building_parking_cars");
  const typeField = $("#field_building_parking_type");
  if (carsField) carsField.style.display = show ? "block" : "none";
  if (typeField) typeField.style.display = show ? "block" : "none";
}

function toggleOtherRoomsDesc(input) {
  const descField = $("#field_building_other_rooms_desc");
  if (!descField) return;
  const show = parseInt(input.value, 10) > 0;
  descField.style.display = show ? "block" : "none";
}

function updateKitchenDetails(input) {
  const count = parseInt(input.value, 10) || 1;
  const container = $("#kitchen_details_container");
  const group = $("#field_kitchen_multiple_details");
  if (!container || !group) return;
  group.style.display = count > 1 ? "block" : "none";

  // Preserve existing values when rebuilding
  const existingValues = {};
  container.querySelectorAll("input, select").forEach((el) => {
    if (el.name) existingValues[el.name] = el.value;
  });

  container.innerHTML = "";
  for (let i = 1; i <= count; i++) {
    const card = document.createElement("div");
    card.className = "field-group";
    card.style.marginBottom = "12px";
    card.style.padding = "12px 16px";
    card.style.border = "1px solid var(--line)";
    card.style.borderRadius = "var(--radius)";
    card.style.background = "var(--surface)";
    card.innerHTML = `
      <h4 class="group-title" style="margin:0 0 10px; font-size:12px; text-transform:uppercase; letter-spacing:0.08em; color:var(--ink); border-bottom:1px solid var(--line); padding-bottom:6px;">Kitchen ${i}</h4>
      <div class="grid grid-2">
        <div class="field">
          <label>Kitchen ${i} Arrangement</label>
          <select name="kitchen_living_kitchen_${i}_arrangement">
            <option value="">Same as general</option>
            <option value="open">Open kitchen</option>
            <option value="closed">Closed kitchen</option>
            <option value="semi_open">Semi-open kitchen</option>
            <option value="mixed">Mixed arrangements</option>
          </select>
        </div>
        <div class="field">
          <label>Kitchen ${i} Floor</label>
          <select name="kitchen_living_kitchen_${i}_floor">
            <option value="">Not specified</option>
          </select>
        </div>
        <div class="field">
          <label>Kitchen ${i} Purpose</label>
          <input type="text" name="kitchen_living_kitchen_${i}_purpose" placeholder="e.g. Main cooking, prep only, catering">
        </div>
        <div class="field">
          <label>Kitchen ${i} Size Notes</label>
          <input type="text" name="kitchen_living_kitchen_${i}_size" placeholder="e.g. Compact, standard, large">
        </div>
      </div>
    `;
    container.appendChild(card);

    // Restore saved values for this kitchen's fields
    const cardInputs = card.querySelectorAll("input, select");
    cardInputs.forEach((el) => {
      if (el.name && existingValues[el.name] !== undefined) {
        el.value = existingValues[el.name];
      }
    });
  }
  updateFloorSelects();
}

function toggleDirtyKitchenDetails(select) {
  const field = $("#field_kitchen_dirty_details");
  if (!field) return;
  field.style.display = select.value === "yes" ? "block" : "none";
}

function togglePantryDetails(select) {
  const field = $("#field_kitchen_pantry_details");
  if (!field) return;
  field.style.display = select.value === "yes" ? "block" : "none";
}

function updateFloorSelects() {
  const floorLabels = buildingFloorCount ? FLOOR_MAP[buildingFloorCount] || [] : [];
  const floorSelects = $$("select[name^='kitchen_living_kitchen_'][name$='_floor']");
  KITCHEN_FLOOR_FIELDS.forEach((name) => {
    const s = $(`select[name="${name}"]`);
    if (s) populateFloorSelect(s, floorLabels);
  });
  floorSelects.forEach((s) => populateFloorSelect(s, floorLabels));
}

function populateFloorSelect(select, floorLabels) {
  const currentVal = select.value;
  select.innerHTML = '<option value="">Not specified</option>';
  floorLabels.forEach((floor) => {
    const opt = document.createElement("option");
    opt.value = floor.toLowerCase().replace(/\s+/g, "_");
    opt.textContent = floor;
    if (opt.value === currentVal) opt.selected = true;
    select.appendChild(opt);
  });
}

function collectFormData() {
  const data = {};
  const inputs = $$("#questionnaire input, #questionnaire select, #questionnaire textarea");
  inputs.forEach((input) => {
    const name = input.name;
    if (!name) return;
    if (input.type === "checkbox") {
      data[name] = input.checked ? "true" : "false";
    } else if (input.tagName === "SELECT" && input.multiple) {
      data[name] = Array.from(input.selectedOptions).map((o) => o.value);
    } else {
      data[name] = input.value;
    }
  });
  return data;
}

function flattenToNested(flat) {
  const brief = {
    site: {},
    building: {},
    kitchen_living: {},
    architecture: {},
    windows: {},
    construction: {},
    budget: {},
  };

  const sectionMap = {
    site_: "site",
    building_: "building",
    kitchen_living_: "kitchen_living",
    architecture_: "architecture",
    windows_: "windows",
    construction_: "construction",
  };

  for (const [key, value] of Object.entries(flat)) {
    let placed = false;
    for (const [prefix, section] of Object.entries(sectionMap)) {
      if (key.startsWith(prefix)) {
        brief[section][key.slice(prefix.length)] = value;
        placed = true;
        break;
      }
    }
    if (!placed) {
      // budget or additional fields
      if (key.startsWith("budget_")) {
        brief.budget[key.slice("budget_".length)] = value;
      } else if (key === "additional_requirements") {
        brief.additional_requirements = value;
      } else if (key === "custom_design_instructions") {
        brief.custom_instructions = brief.custom_instructions || {};
        brief.custom_instructions.custom_design_instructions = value;
      } else {
        brief[key] = value;
      }
    }
  }
  return brief;
}

function validateStep(step) {
  const section = SECTIONS[step - 1];

  for (const req of section.required) {
    const el = $(`[name="${req}"]`);
    if (!el) continue;
    const val = el.type === "checkbox" ? (el.checked ? "true" : "false") : String(el.value ?? "").trim();
    if (val === "") {
      showError(`Please fill in: ${el.closest(".field").querySelector("label").textContent.trim().replace(/\*$/, "")}`);
      el.focus();
      return false;
    }
  }
  showError("");
  return true;
}

async function submitBrief() {
  const flat = collectFormData();
  const brief = flattenToNested(flat);
  briefData = brief;

  try {
    const res = await fetch("/api/brief", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(brief),
    });
    const json = await res.json();
    if (!res.ok) throw new Error(json.error || "Failed to submit brief");
    window.location.href = "/result";
  } catch (err) {
    showError(err.message);
  }
}

// Navigation wiring
function initQuestionnaire() {
  const stepEls = $$(".step");
  stepEls.forEach((el, i) => {
    const stepNum = i + 1;
    const nextBtn = $(`#btn-next-${stepNum}`);
    const prevBtn = $(`#btn-prev-${stepNum}`);
    const finishBtn = $("#btn-finish");

    if (nextBtn && stepNum < STEP_COUNT) {
      nextBtn.addEventListener("click", () => {
        if (validateStep(stepNum)) {
          currentStep = stepNum + 1;
          showStep(currentStep);
        }
      });
    }
    if (stepNum === 2) {
      const floorSelect = $("select[name='building_num_floors']");
      if (floorSelect) {
        floorSelect.addEventListener("change", (e) => {
          buildingFloorCount = e.target.value;
          updateFloorOptions(e.target);
        });
      }
    }

    if (prevBtn && stepNum > 1) {
      prevBtn.addEventListener("click", () => {
        currentStep = stepNum - 1;
        showStep(currentStep);
      });
    }
    if (finishBtn && stepNum === STEP_COUNT) {
      finishBtn.addEventListener("click", () => {
        if (validateStep(stepNum)) submitBrief();
      });
    }

    // Example chip click handler for Section 8
    if (stepNum === 8) {
      $$(".example-chip").forEach((chip) => {
        chip.addEventListener("click", () => {
          const text = chip.getAttribute("data-text");
          const ta = $("textarea[name='custom_design_instructions']");
          if (ta && text) {
            ta.value = text;
            ta.dispatchEvent(new Event("input", { bubbles: true }));
          }
        });
      });
    }
  });

  window.toggleSlope = toggleSlope;
  window.updateFloorOptions = updateFloorOptions;
  window.toggleParkingFields = toggleParkingFields;
  window.toggleOtherRoomsDesc = toggleOtherRoomsDesc;
  window.updateKitchenDetails = updateKitchenDetails;
  window.toggleDirtyKitchenDetails = toggleDirtyKitchenDetails;
  window.togglePantryDetails = togglePantryDetails;
  showStep(1);
}

// ---------- Result page ----------
async function initResult() {
  const promptEdit = $("#prompt-edit");
  const promptSource = $("#prompt-source");
  const btnReset = $("#btn-reset-prompt");
  const btnRegenerate = $("#btn-regenerate");
  const imageMessage = $("#image-message");
  const imageContainer = $("#image-container");
  const resultImage = $("#result-image");
  const downloadPdf = $("#download-pdf");
  const downloadDocx = $("#download-docx");
  const statusNote = $("#image-status");
  const btnGenerateImage = $("#btn-generate-image");
  const state = window.APP_STATE || {};

  let originalPrompt = "";
  let currentPrompt = "";

  try {
    // Fetch stored brief for regeneration
    const briefRes = await fetch("/api/brief", {
      method: "GET",
      headers: { "Content-Type": "application/json" },
    });
    if (briefRes.ok) {
      const briefJson = await briefRes.json();
      state.brief = briefJson.brief;
    }

    const res = await fetch("/api/prompt", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
    });
    if (!res.ok) throw new Error("Failed to load prompt");
    const json = await res.json();
    originalPrompt = json.prompt;
    currentPrompt = originalPrompt;
    promptEdit.value = originalPrompt;
    state.original_prompt = originalPrompt;
    state.edited_prompt = originalPrompt;

    // Generate reports with original prompt
    const repRes = await fetch("/api/reports", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt: originalPrompt }),
    });
    if (!repRes.ok) throw new Error("Failed to generate reports");
    const rep = await repRes.json();
    state.pdf = rep.pdf;
    state.docx = rep.docx;
    state.image = rep.image;

    downloadPdf.style.display = "inline-flex";
    downloadDocx.style.display = "inline-flex";
    downloadPdf.href = `/download/${rep.pdf}`;
    downloadDocx.href = `/download/${rep.docx}`;

    if (state.image && state.image.filename) {
      resultImage.src = `/image/${state.image.filename}`;
      resultImage.style.display = "block";
      imageContainer.style.display = "none";
      imageMessage.textContent = "";
    } else {
      imageContainer.style.display = "grid";
      imageMessage.textContent = state.image && state.image.message ? state.image.message : "No image provider connected.";
    }
    statusNote.textContent = state.image && state.image.demo ? "Demo state: no image generated." : "";
  } catch (err) {
    promptEdit.value = "Error loading prompt.";
    promptSource.textContent = err.message;
  }

  // Reset prompt to original
  if (btnReset) {
    btnReset.addEventListener("click", () => {
      promptEdit.value = originalPrompt;
      currentPrompt = originalPrompt;
      state.edited_prompt = originalPrompt;
    });
  }

  // Track edits
  if (promptEdit) {
    promptEdit.addEventListener("input", () => {
      currentPrompt = promptEdit.value;
      state.edited_prompt = currentPrompt;
    });
  }

  // Regenerate reports with edited prompt
  if (btnRegenerate) {
    btnRegenerate.addEventListener("click", async () => {
      const btnText = btnRegenerate.textContent;
      btnRegenerate.textContent = "Regenerating&hellip;";
      btnRegenerate.disabled = true;
      try {
      const repRes = await fetch("/api/reports", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt: currentPrompt, brief: state.brief || {} }),
      });
        if (!repRes.ok) throw new Error("Failed to regenerate reports");
        const rep = await repRes.json();
        state.pdf = rep.pdf;
        state.docx = rep.docx;
        state.image = rep.image;

        downloadPdf.href = `/download/${rep.pdf}`;
        downloadDocx.href = `/download/${rep.docx}`;

        if (state.image && state.image.filename) {
          resultImage.src = `/image/${state.image.filename}`;
          resultImage.style.display = "block";
          imageContainer.style.display = "none";
          imageMessage.textContent = "";
        } else {
          imageContainer.style.display = "grid";
          imageMessage.textContent = state.image && state.image.message ? state.image.message : "No image provider connected.";
        }
        statusNote.textContent = state.image && state.image.demo ? "Demo state: no image generated." : "";
      } catch (err) {
        statusNote.textContent = err.message;
      } finally {
        btnRegenerate.textContent = btnText;
        btnRegenerate.disabled = false;
      }
    });
  }

  // Generate architectural image via Cloudflare FLUX.1 Schnell
  if (btnGenerateImage) {
    btnGenerateImage.addEventListener("click", async () => {
      const btnText = btnGenerateImage.textContent;
      btnGenerateImage.textContent = "Generating Image&hellip;";
      btnGenerateImage.disabled = true;
      try {
        const imgRes = await fetch("/api/generate-image", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ prompt: currentPrompt, brief: state.brief || {} }),
        });
        const imgJson = await imgRes.json();

        if (!imgRes.ok || !imgJson.image.generated) {
          throw new Error(imgJson.image.message || "Image generation failed.");
        }

        const filename = imgJson.image.filename;
        resultImage.src = `/image/${filename}`;
        resultImage.style.display = "block";
        imageContainer.style.display = "none";
        imageMessage.textContent = "";
        statusNote.textContent = "Concept image generated successfully.";
      } catch (err) {
        imageContainer.style.display = "grid";
        imageMessage.textContent = err.message || "Failed to generate image.";
        statusNote.textContent = err.message || "Image generation failed.";
      } finally {
        btnGenerateImage.textContent = btnText;
        btnGenerateImage.disabled = false;
      }
    });
  }

  window.APP_STATE = state;
}

// ---------- Entrypoint ----------
document.addEventListener("DOMContentLoaded", () => {
  if ($("#questionnaire")) initQuestionnaire();
  if ($("#prompt-edit")) initResult();
});
