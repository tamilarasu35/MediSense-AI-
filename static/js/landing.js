/**
 * MediSense AI — Hospital Management System & Integrated AI Portal JS
 * Single-Page Unified Application Controller
 */

// Global State
let currentHospitalProfile = null;
let patientsList = [];
let doctorsList = [];
let reportsList = [];
let activePredictPatient = null;
let activePredictTab = "diabetes";
let cachedPredictionResults = {};

const DEFAULT_HOSPITAL = {
  name: "Metro General Hospital",
  district: "Central District",
  postalCode: "600001",
  hospitalId: "HP002",
  openingTime: "08:00 AM - 08:00 PM",
  services: [
    "Heart Disease Prediction",
    "Lung Disease Prediction",
    "Liver Disease Prediction",
    "Blood Disease Prediction",
    "Patient Medical Report Management",
    "AI Disease Prediction Dashboard"
  ]
};

document.addEventListener("DOMContentLoaded", () => {
  initHospitalProfile();
  initAppointmentModal();
  initMobileMenu();
  initSmoothScroll();

  // Load backend data for dashboard
  loadAllDashboardData();
});

// ═══════════════════════════════════════════════════════════════════════════
// 1. HOSPITAL PROFILE & AUTH INTEGRATION
// ═══════════════════════════════════════════════════════════════════════════
function initHospitalProfile() {
  const modal = document.getElementById("hospitalModal");
  const openBtns = document.querySelectorAll(".js-open-hospital-modal");
  const closeBtn = document.getElementById("closeHospitalModal");
  const form = document.getElementById("hospitalForm");

  currentHospitalProfile = getActiveHospital();
  renderHospitalBadges(currentHospitalProfile);
  populateHospitalForm(currentHospitalProfile);

  openBtns.forEach(btn => {
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      modal.classList.add("active");
    });
  });

  if (closeBtn) {
    closeBtn.addEventListener("click", () => modal.classList.remove("active"));
  }

  modal?.addEventListener("click", (e) => {
    if (e.target === modal) modal.classList.remove("active");
  });

  // Presets
  const presetChips = document.querySelectorAll(".js-preset-chip");
  presetChips.forEach(chip => {
    chip.addEventListener("click", () => {
      const presetType = chip.getAttribute("data-preset");
      applyHospitalPreset(presetType);
    });
  });

  if (form) {
    form.addEventListener("submit", (e) => {
      e.preventDefault();

      const name = document.getElementById("hpName").value.trim();
      const district = document.getElementById("hpDistrict").value.trim();
      const postalCode = document.getElementById("hpPostal").value.trim();
      const hospitalId = document.getElementById("hpId").value.trim();
      const openingTime = document.getElementById("hpOpening").value.trim();

      const selectedServices = [];
      document.querySelectorAll('input[name="hpServices"]:checked').forEach(cb => selectedServices.push(cb.value));

      currentHospitalProfile = {
        name: name || DEFAULT_HOSPITAL.name,
        district: district || DEFAULT_HOSPITAL.district,
        postalCode: postalCode || DEFAULT_HOSPITAL.postalCode,
        hospitalId: hospitalId || DEFAULT_HOSPITAL.hospitalId,
        openingTime: openingTime || DEFAULT_HOSPITAL.openingTime,
        services: selectedServices.length > 0 ? selectedServices : DEFAULT_HOSPITAL.services
      };

      localStorage.setItem("medisense_active_hospital", JSON.stringify(currentHospitalProfile));
      renderHospitalBadges(currentHospitalProfile);
      modal.classList.remove("active");

      showToast(`Hospital details updated for ID: ${currentHospitalProfile.hospitalId}`);
      
      // Scroll to dashboard
      const dashEl = document.getElementById("dashboard");
      if (dashEl) dashEl.scrollIntoView({ behavior: "smooth" });
    });
  }
}

function getActiveHospital() {
  const data = localStorage.getItem("medisense_active_hospital");
  if (data) {
    try { return JSON.parse(data); } catch (e) {}
  }
  return DEFAULT_HOSPITAL;
}

function renderHospitalBadges(h) {
  const ids = ['topHospitalId', 'btnHpId', 'dashHospitalId'];
  ids.forEach(id => {
    const el = document.getElementById(id);
    if (el) el.textContent = h.hospitalId;
  });

  const names = ['topHospitalName', 'bannerHospitalName', 'dashHospitalTitle'];
  names.forEach(id => {
    const el = document.getElementById(id);
    if (el) el.textContent = h.name;
  });

  if (document.getElementById('topHospitalDistrict')) document.getElementById('topHospitalDistrict').textContent = h.district;
  if (document.getElementById('dashHospitalDistrict')) document.getElementById('dashHospitalDistrict').textContent = h.district;
  if (document.getElementById('topHospitalHours')) document.getElementById('topHospitalHours').textContent = h.openingTime;
  if (document.getElementById('dashHospitalOpening')) document.getElementById('dashHospitalOpening').textContent = h.openingTime;
}

function populateHospitalForm(h) {
  if (document.getElementById('hpName')) document.getElementById('hpName').value = h.name;
  if (document.getElementById('hpDistrict')) document.getElementById('hpDistrict').value = h.district;
  if (document.getElementById('hpPostal')) document.getElementById('hpPostal').value = h.postalCode;
  if (document.getElementById('hpId')) document.getElementById('hpId').value = h.hospitalId;
  if (document.getElementById('hpOpening')) document.getElementById('hpOpening').value = h.openingTime;

  document.querySelectorAll('input[name="hpServices"]').forEach(cb => {
    cb.checked = h.services.includes(cb.value);
  });
}

function applyHospitalPreset(presetType) {
  let preset = DEFAULT_HOSPITAL;
  if (presetType === "preset1") {
    preset = {
      name: "Apollo Health City",
      district: "South District",
      postalCode: "600006",
      hospitalId: "HP001",
      openingTime: "24/7 Emergency & Outpatient 08:00 - 20:00",
      services: DEFAULT_HOSPITAL.services
    };
  } else if (presetType === "preset3") {
    preset = {
      name: "St. Jude Medical Center",
      district: "North Metro",
      postalCode: "600028",
      hospitalId: "HP003",
      openingTime: "07:30 AM - 09:00 PM",
      services: DEFAULT_HOSPITAL.services
    };
  }
  populateHospitalForm(preset);
}

// ═══════════════════════════════════════════════════════════════════════════
// 2. DASHBOARD DATA FETCHING & TAB SWITCHING
// ═══════════════════════════════════════════════════════════════════════════
function loadAllDashboardData() {
  loadPatientsList();
  loadDoctorsList();
}

function switchDashTab(paneId) {
  document.querySelectorAll(".dash-content-pane").forEach(pane => pane.classList.remove("active"));
  document.querySelectorAll(".dash-tab-btn").forEach(btn => btn.classList.remove("active"));

  const targetPane = document.getElementById(paneId);
  if (targetPane) targetPane.classList.add("active");

  if (paneId === "panePatients") document.getElementById("tabPatientsBtn")?.classList.add("active");
  if (paneId === "paneReports") {
    document.getElementById("tabReportsBtn")?.classList.add("active");
    loadReportsList();
  }
  if (paneId === "paneDoctors") document.getElementById("tabDoctorsBtn")?.classList.add("active");
}

// ═══════════════════════════════════════════════════════════════════════════
// 3. PATIENTS QUEUE TABLE & CONTROLS
// ═══════════════════════════════════════════════════════════════════════════
async function loadPatientsList() {
  try {
    const response = await fetch("/patients");
    if (!response.ok) throw new Error("Failed loading patient queue");
    const data = await response.json();
    patientsList = data.patients || [];
    renderPatientsTable();
    updateDashboardStats();
  } catch (err) {
    console.error(err);
    document.getElementById("patientsTableBody").innerHTML = `<tr><td colspan="7" style="text-align:center; color:var(--color-danger)">Error loading queue: ${err.message}</td></tr>`;
  }
}

function renderPatientsTable() {
  const tbody = document.getElementById("patientsTableBody");
  tbody.innerHTML = "";

  if (patientsList.length === 0) {
    tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; color:var(--color-text-muted)">No patients in queue</td></tr>`;
    return;
  }

  patientsList.forEach(p => {
    const regDate = p.created_at ? new Date(p.created_at).toLocaleDateString() : "--";
    const statusClass = (p.status || "pending").toLowerCase();

    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><code>${p.patient_id.substring(0, 8)}...</code></td>
      <td>
        <strong style="color:var(--color-navy)">${p.patient_name}</strong>
        <div style="font-size:0.75rem; color:var(--color-text-muted)">Hospital ID: ${p.hospital_id}</div>
      </td>
      <td>${p.age} Yrs / ${p.gender}</td>
      <td><i class="fa-solid fa-bed" style="color:var(--color-primary)"></i> ${p.ward || "General Ward"}</td>
      <td><span class="status-pill ${statusClass}">${p.status || "Pending"}</span></td>
      <td>${regDate}</td>
      <td>
        <div style="display:flex; gap:8px;">
          <button class="btn btn-outline-primary" style="height:32px; padding:0 10px; font-size:0.78rem;" onclick="openPredictorPanel('${p.patient_id}')">
            <i class="fa-solid fa-wand-magic-sparkles"></i> Diagnose AI
          </button>
          <button class="btn btn-primary" style="height:32px; padding:0 10px; font-size:0.78rem;" onclick="openPatientDetailsDrawer('${p.patient_id}')">
            <i class="fa-solid fa-notes-medical"></i> View Details
          </button>
        </div>
      </td>
    `;
    tbody.appendChild(tr);
  });
}

function filterPatientsTable() {
  const query = document.getElementById("searchPatientInput").value.toLowerCase();
  const statusFilter = document.getElementById("filterPatientStatus").value;
  const rows = document.querySelectorAll("#patientsTableBody tr");

  rows.forEach(row => {
    const text = row.textContent.toLowerCase();
    const statusText = row.querySelector("td:nth-child(5)")?.textContent || "";
    
    const matchesQuery = text.includes(query);
    const matchesStatus = !statusFilter || statusText.includes(statusFilter);

    if (matchesQuery && matchesStatus) {
      row.style.display = "";
    } else {
      row.style.display = "none";
    }
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// 4. DIAGNOSTIC REPORTS TABLE & CONTROLS
// ═══════════════════════════════════════════════════════════════════════════
async function loadReportsList() {
  try {
    const response = await fetch("/patients");
    if (!response.ok) throw new Error("Could not load reports");
    const data = await response.json();
    const patients = data.patients || [];
    
    reportsList = [];
    patients.forEach(p => {
      const preds = p.latest_predictions || {};
      Object.keys(preds).forEach(disease => {
        reportsList.push({
          patient_id: p.patient_id,
          patient_name: p.patient_name,
          disease: disease,
          risk_score: preds[disease].risk_score,
          risk_tier: preds[disease].risk_tier,
          predicted_at: preds[disease].predicted_at,
          patient_obj: p
        });
      });
    });

    renderReportsTable();
  } catch (err) {
    console.error(err);
  }
}

function renderReportsTable() {
  const tbody = document.getElementById("reportsTableBody");
  tbody.innerHTML = "";

  if (reportsList.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" style="text-align:center; color:var(--color-text-muted)">No prediction reports generated yet</td></tr>`;
    return;
  }

  reportsList.sort((a,b) => new Date(b.predicted_at) - new Date(a.predicted_at));

  reportsList.forEach(rep => {
    const dateStr = new Date(rep.predicted_at).toLocaleString();
    const riskClass = rep.risk_tier.toLowerCase();
    const scorePct = `${(rep.risk_score * 100).toFixed(1)}%`;

    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${dateStr}</td>
      <td>
        <strong style="color:var(--color-navy)">${rep.patient_name}</strong>
        <div style="font-size:0.75rem; color:var(--color-text-muted)">ID: ${rep.patient_id.substring(0,8)}...</div>
      </td>
      <td style="text-transform:uppercase; font-weight:700; color:var(--color-primary)">${rep.disease}</td>
      <td><strong>${scorePct}</strong></td>
      <td><span class="status-pill ${riskClass}">${rep.risk_tier}</span></td>
      <td>
        <button class="btn btn-outline-primary" style="height:32px; padding:0 12px; font-size:0.78rem;" onclick="showAIReportDetails('${rep.patient_id}', '${rep.disease}')">
          <i class="fa-solid fa-file-medical"></i> View Report
        </button>
      </td>
    `;
    tbody.appendChild(tr);
  });
}

function filterReportsTable() {
  const query = document.getElementById("searchReportInput").value.toLowerCase();
  const disease = document.getElementById("filterReportDisease").value;
  const tier = document.getElementById("filterReportTier").value;
  const rows = document.querySelectorAll("#reportsTableBody tr");

  rows.forEach(row => {
    const nameText = row.querySelector("td:nth-child(2)")?.textContent.toLowerCase() || "";
    const diseaseText = row.querySelector("td:nth-child(3)")?.textContent.toLowerCase() || "";
    const tierText = row.querySelector("td:nth-child(5)")?.textContent || "";

    const matchesQuery = nameText.includes(query);
    const matchesDisease = !disease || diseaseText.includes(disease);
    const matchesTier = !tier || tierText.includes(tier);

    if (matchesQuery && matchesDisease && matchesTier) {
      row.style.display = "";
    } else {
      row.style.display = "none";
    }
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// 5. SPECIALIST DOCTORS REGISTRY & CONTROLS
// ═══════════════════════════════════════════════════════════════════════════
async function loadDoctorsList() {
  const sorting = document.getElementById("sortDoctorSelect")?.value || "highest_rating";
  let url = `/doctors?sort_by=${sorting}`;

  try {
    const response = await fetch(url);
    if (!response.ok) throw new Error("Failed fetching specialists");
    doctorsList = await response.json();
    renderDoctorsGrid();
    updateDashboardStats();
  } catch (err) {
    console.error(err);
  }
}

function renderDoctorsGrid() {
  const container = document.getElementById("doctorsGridContainer");
  container.innerHTML = "";

  if (doctorsList.length === 0) {
    container.innerHTML = `<div style="grid-column:1/-1; text-align:center; padding:30px; color:var(--color-text-muted)">No specialists listed yet</div>`;
    return;
  }

  doctorsList.forEach(doc => {
    const stars = getRatingStarsHTML(doc.average_rating);
    const card = document.createElement("div");
    card.className = "dash-doctor-card";
    
    let avatarIcon = "👨‍⚕️";
    if (doc.specialty.includes("Cardio") || doc.specialty.includes("Heart")) avatarIcon = "👩‍⚕️";
    if (doc.specialty.includes("Endo")) avatarIcon = "👨‍⚕️";
    if (doc.specialty.includes("Pulm")) avatarIcon = "🩺";

    card.innerHTML = `
      <div class="doc-avatar-header">${avatarIcon}</div>
      <div class="doc-card-body">
        <span class="doc-spec-badge">${doc.specialty}</span>
        <h3>${doc.name}</h3>
        <p style="font-size:0.82rem; color:var(--color-text-muted); margin-bottom:12px;">${doc.qualification} · ${doc.affiliation}</p>
        
        <div style="display:flex; justify-content:space-between; font-size:0.85rem; margin-bottom:12px;">
          <span>Exp: <strong>${doc.experience} Yrs</strong></span>
          <span>Reviews: <strong>${doc.total_reviews}</strong></span>
        </div>

        <div style="color:#F59E0B; font-size:0.9rem; margin-bottom:16px;">
          ${stars} <span style="color:var(--color-text-muted); font-size:0.8rem">(${doc.average_rating.toFixed(1)} / 5)</span>
        </div>

        <div style="display:flex; gap:8px;">
          <button class="btn btn-outline-primary" style="height:36px; padding:0 12px; font-size:0.8rem; width:100%" onclick="showSubmitReviewModal('${doc.doctor_id}', '${doc.name}')">
            ⭐ Rate
          </button>
          <button class="btn btn-primary" style="height:36px; padding:0 12px; font-size:0.8rem; width:100%" onclick="alert('Contact: ${doc.contact}')">
            ✉️ Contact
          </button>
        </div>
      </div>
    `;
    container.appendChild(card);
  });
}

function getRatingStarsHTML(rating) {
  let stars = "";
  const floor = Math.floor(rating);
  for (let i = 1; i <= 5; i++) {
    if (i <= floor) stars += `<i class="fa-solid fa-star"></i>`;
    else if (i - 0.5 <= rating) stars += `<i class="fa-solid fa-star-half-stroke"></i>`;
    else stars += `<i class="fa-regular fa-star"></i>`;
  }
  return stars;
}

function updateDashboardStats() {
  if (document.getElementById("dashStatPatients")) document.getElementById("dashStatPatients").textContent = patientsList.length;
  if (document.getElementById("dashStatDoctors")) document.getElementById("dashStatDoctors").textContent = doctorsList.length;
  if (document.getElementById("countPatBadge")) document.getElementById("countPatBadge").textContent = patientsList.length;
  if (document.getElementById("countDocBadge")) document.getElementById("countDocBadge").textContent = doctorsList.length;

  let totalPreds = 0;
  patientsList.forEach(p => {
    totalPreds += Object.keys(p.latest_predictions || {}).length;
  });

  if (document.getElementById("dashStatPredictions")) document.getElementById("dashStatPredictions").textContent = totalPreds;
  if (document.getElementById("countRepBadge")) document.getElementById("countRepBadge").textContent = totalPreds;
}

// ═══════════════════════════════════════════════════════════════════════════
// 6. INTAKE PATIENT & DOCTOR MODALS
// ═══════════════════════════════════════════════════════════════════════════
function openRegisterPatientModal() {
  document.getElementById("registerPatientForm").reset();
  document.getElementById("registerPatientModal").classList.add("active");
}
function closeRegisterPatientModal() {
  document.getElementById("registerPatientModal").classList.remove("active");
}

document.getElementById("registerPatientForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const name = document.getElementById("regPatientName").value;
  const age = parseInt(document.getElementById("regAge").value);
  const gender = document.getElementById("regGender").value;
  const ward = document.getElementById("regWard").value;
  const status = document.getElementById("regStatus").value;
  const medicalData = document.getElementById("regMedicalData").value;

  try {
    const res = await fetch("/patient/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        hospital_id: currentHospitalProfile.hospitalId,
        patient_name: name,
        age: age,
        gender: gender,
        status: status,
        medical_data: medicalData,
        ward: ward
      })
    });
    if (!res.ok) throw new Error("Intake registration failed");
    closeRegisterPatientModal();
    showToast(`Patient ${name} successfully registered in queue!`);
    loadPatientsList();
  } catch (err) {
    alert("Error registering patient: " + err.message);
  }
});

function openAddDoctorModal() {
  document.getElementById("addDoctorForm").reset();
  document.getElementById("addDoctorModal").classList.add("active");
}
function closeAddDoctorModal() {
  document.getElementById("addDoctorModal").classList.remove("active");
}

document.getElementById("addDoctorForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const name = document.getElementById("docName").value;
  const specialty = document.getElementById("docSpecialty").value;
  const exp = parseInt(document.getElementById("docExperience").value);
  const qual = document.getElementById("docQualification").value;
  const aff = document.getElementById("docAffiliation").value;
  const contact = document.getElementById("docContact").value;

  try {
    const res = await fetch("/doctors", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: name,
        avatar: "doctor_male_neurology",
        specialty: specialty,
        experience: exp,
        qualification: qual,
        affiliation: aff,
        contact: contact
      })
    });
    if (!res.ok) throw new Error("Doctor registration failed");
    closeAddDoctorModal();
    showToast(`Specialist ${name} registered successfully!`);
    loadDoctorsList();
  } catch (err) {
    alert("Error adding doctor: " + err.message);
  }
});

function showSubmitReviewModal(doctorId, docName) {
  document.getElementById("submitReviewForm").reset();
  document.getElementById("revDoctorId").value = doctorId;
  document.getElementById("revDocName").textContent = docName;
  document.getElementById("submitReviewModal").classList.add("active");
}
function closeSubmitReviewModal() {
  document.getElementById("submitReviewModal").classList.remove("active");
}

document.getElementById("submitReviewForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const docId = document.getElementById("revDoctorId").value;
  const ratingInput = document.querySelector('input[name="starRating"]:checked');
  const reviewText = document.getElementById("revNotes").value;

  try {
    const res = await fetch(`/doctor/${docId}/review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        rating: parseInt(ratingInput.value),
        review: reviewText
      })
    });
    if (!res.ok) throw new Error("Review submission failed");
    closeSubmitReviewModal();
    showToast("Specialist review recorded!");
    loadDoctorsList();
  } catch (err) {
    alert("Error submitting review: " + err.message);
  }
});

// ═══════════════════════════════════════════════════════════════════════════
// 7. DIAGNOSTIC INFERENCE PREDICTOR PANEL MODAL
// ═══════════════════════════════════════════════════════════════════════════
function openPredictorPanel(patientId) {
  const patient = patientsList.find(p => p.patient_id === patientId);
  if (!patient) return;

  activePredictPatient = patient;

  document.getElementById("predPanelPatName").textContent = patient.patient_name;
  document.getElementById("predPanelPatId").textContent = patient.patient_id.substring(0, 8) + "...";
  document.getElementById("predPanelPatInfo").textContent = `(Age: ${patient.age} · ${patient.gender})`;

  if (document.getElementById("diab_Age")) document.getElementById("diab_Age").value = patient.age;
  if (document.getElementById("heart_age")) document.getElementById("heart_age").value = patient.age;
  if (document.getElementById("heart_sex")) document.getElementById("heart_sex").value = patient.gender.toLowerCase() === "male" ? 1 : 0;
  if (document.getElementById("liver_Age")) document.getElementById("liver_Age").value = patient.age;
  if (document.getElementById("liver_Gender")) document.getElementById("liver_Gender").value = patient.gender.toLowerCase() === "male" ? 1 : 0;
  if (document.getElementById("lung_Age")) document.getElementById("lung_Age").value = patient.age;
  if (document.getElementById("blood_Age")) document.getElementById("blood_Age").value = patient.age;

  document.getElementById("predictResultBox").style.display = "none";
  document.getElementById("predictResultBox").innerHTML = "";
  document.getElementById("predictAnimation").style.display = "none";

  document.getElementById("predictParamsModal").classList.add("active");
  switchPredictTab("diabetes");
}

function openGlobalPredictor(disease) {
  if (patientsList.length > 0) {
    openPredictorPanel(patientsList[0].patient_id);
    switchPredictTab(disease);
  } else {
    showToast("Please intake a patient record first before running diagnostics.");
  }
}

function closePredictParamsModal() {
  document.getElementById("predictParamsModal").classList.remove("active");
  activePredictPatient = null;
}

function switchPredictTab(disease) {
  activePredictTab = disease;

  document.querySelectorAll(".js-disease-tab").forEach(btn => {
    btn.classList.remove("active");
    if (btn.getAttribute("data-disease") === disease) btn.classList.add("active");
  });

  document.querySelectorAll(".disease-inputs").forEach(block => block.style.display = "none");
  const targetForm = document.getElementById(`inputs-${disease}`);
  if (targetForm) targetForm.style.display = "block";
}

async function runDiagnosticInference() {
  if (!activePredictPatient) return;

  const runBtn = document.getElementById("runInferenceBtn");
  const animation = document.getElementById("predictAnimation");
  const resultBox = document.getElementById("predictResultBox");

  runBtn.disabled = true;
  resultBox.style.display = "none";
  animation.style.display = "block";

  try {
    const payload = { patient_id: activePredictPatient.patient_id };

    if (activePredictTab === "diabetes") {
      payload.Pregnancies = parseFloat(document.getElementById("diab_Pregnancies").value);
      payload.Glucose = parseFloat(document.getElementById("diab_Glucose").value);
      payload.BloodPressure = parseFloat(document.getElementById("diab_BloodPressure").value);
      payload.SkinThickness = parseFloat(document.getElementById("diab_SkinThickness").value);
      payload.Insulin = parseFloat(document.getElementById("diab_Insulin").value);
      payload.BMI = parseFloat(document.getElementById("diab_BMI").value);
      payload.DiabetesPedigreeFunction = parseFloat(document.getElementById("diab_DiabetesPedigreeFunction").value);
      payload.Age = parseFloat(document.getElementById("diab_Age").value);
    } else if (activePredictTab === "heart") {
      payload.age = parseFloat(document.getElementById("heart_age").value);
      payload.sex = parseFloat(document.getElementById("heart_sex").value);
      payload.cp = parseFloat(document.getElementById("heart_cp").value);
      payload.trestbps = parseFloat(document.getElementById("heart_trestbps").value);
      payload.chol = parseFloat(document.getElementById("heart_chol").value);
      payload.fbs = parseFloat(document.getElementById("heart_fbs").value);
      payload.restecg = parseFloat(document.getElementById("heart_restecg").value);
      payload.thalach = parseFloat(document.getElementById("heart_thalach").value);
      payload.exang = parseFloat(document.getElementById("heart_exang").value);
      payload.oldpeak = parseFloat(document.getElementById("heart_oldpeak").value);
      payload.slope = parseFloat(document.getElementById("heart_slope").value);
      payload.ca = parseFloat(document.getElementById("heart_ca").value);
      payload.thal = parseFloat(document.getElementById("heart_thal").value);
    } else if (activePredictTab === "liver") {
      payload.Age = parseFloat(document.getElementById("liver_Age").value);
      payload.Gender = parseFloat(document.getElementById("liver_Gender").value);
      payload.Total_Bilirubin = parseFloat(document.getElementById("liver_Total_Bilirubin").value);
      payload.Direct_Bilirubin = parseFloat(document.getElementById("liver_Direct_Bilirubin").value);
      payload.Alkaline_Phosphotase = parseFloat(document.getElementById("liver_Alkaline_Phosphotase").value);
      payload.Alamine_Aminotransferase = parseFloat(document.getElementById("liver_Alamine_Aminotransferase").value);
      payload.Aspartate_Aminotransferase = parseFloat(document.getElementById("liver_Aspartate_Aminotransferase").value);
      payload.Total_Protiens = parseFloat(document.getElementById("liver_Total_Protiens").value);
      payload.Albumin = parseFloat(document.getElementById("liver_Albumin").value);
      payload.Albumin_and_Globulin_Ratio = parseFloat(document.getElementById("liver_Albumin_and_Globulin_Ratio").value);
    } else if (activePredictTab === "lung") {
      payload.Age = parseFloat(document.getElementById("lung_Age").value);
      payload.Smoking_Pack_Years = parseFloat(document.getElementById("lung_Smoking_Pack_Years").value);
      payload.Cough_Severity = parseFloat(document.getElementById("lung_Cough_Severity").value);
      payload.Shortness_of_Breath = parseFloat(document.getElementById("lung_Shortness_of_Breath").value);
      payload.FVC = parseFloat(document.getElementById("lung_FVC").value);
      payload.FEV1 = parseFloat(document.getElementById("lung_FEV1").value);
      payload.Oxygen_Saturation = parseFloat(document.getElementById("lung_Oxygen_Saturation").value);
    } else if (activePredictTab === "blood") {
      payload.Age = parseFloat(document.getElementById("blood_Age").value);
      payload.Hemoglobin = parseFloat(document.getElementById("blood_Hemoglobin").value);
      payload.White_Blood_Cell_Count = parseFloat(document.getElementById("blood_White_Blood_Cell_Count").value);
      payload.Platelet_Count = parseFloat(document.getElementById("blood_Platelet_Count").value);
      payload.Red_Blood_Cell_Count = parseFloat(document.getElementById("blood_Red_Blood_Cell_Count").value);
    }

    const response = await fetch(`/predict/${activePredictTab}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });

    if (!response.ok) throw new Error("FastAPI Model Inference Error");
    const result = await response.json();

    cachedPredictionResults[`${activePredictPatient.patient_id}_${activePredictTab}`] = result;
    renderPredictionInferenceResult(result);
    loadPatientsList();
  } catch (err) {
    resultBox.innerHTML = `<div style="text-align:center; color:var(--color-danger)"><h4>Diagnostic Failed</h4><p>${err.message}</p></div>`;
    resultBox.style.display = "block";
  } finally {
    animation.style.display = "none";
    runBtn.disabled = false;
  }
}

function renderPredictionInferenceResult(res) {
  const resultBox = document.getElementById("predictResultBox");
  resultBox.innerHTML = "";

  const riskPct = `${(res.risk_score * 100).toFixed(1)}%`;
  const riskClass = res.risk_tier.toLowerCase();

  let featuresHTML = "";
  if (res.top_features && res.top_features.length > 0) {
    featuresHTML = `<div style="background:#F8FAFC; border:1px solid var(--color-border); border-radius:12px; padding:20px; margin-bottom:20px;">
      <h4 style="color:var(--color-navy); margin-bottom:12px;"><i class="fa-solid fa-microscope"></i> Top SHAP Feature Importance Rankings:</h4>
      <ul style="list-style:none; display:flex; flex-direction:column; gap:8px;">`;
    res.top_features.forEach(f => {
      const arrow = f.shap_value > 0 ? "↑" : "↓";
      const color = f.shap_value > 0 ? "var(--color-danger)" : "var(--color-success)";
      featuresHTML += `<li>
        <strong style="color:${color}">${arrow} ${f.feature}: ${f.value.toFixed(1)}${f.unit}</strong> — 
        <span style="color:var(--color-text-body); font-style:italic">${f.sentence}</span>
      </li>`;
    });
    featuresHTML += `</ul></div>`;
  }

  let waterfallHTML = "";
  if (res.shap_waterfall_plot) {
    waterfallHTML = `
      <div style="text-align:center; margin-top:20px;">
        <h4 style="color:var(--color-navy); margin-bottom:8px;">SHAP Waterfall Feature Contribution Plot</h4>
        <img src="data:image/png;base64,${res.shap_waterfall_plot}" alt="SHAP Waterfall" style="max-width:100%; border-radius:12px; border:1px solid var(--color-border);" />
      </div>
    `;
  }

  resultBox.innerHTML = `
    <div style="background:#FFFFFF; border:1px solid var(--color-border); border-radius:16px; padding:28px; text-align:center; box-shadow:var(--shadow-card); margin-bottom:20px;">
      <span class="status-pill ${riskClass}" style="font-size:0.85rem; padding:6px 16px;">${res.risk_tier} RISK CATEGORY</span>
      <h2 style="font-size:3.5rem; font-weight:800; color:var(--color-navy); margin:12px 0 4px">${riskPct}</h2>
      <p style="color:var(--color-text-muted); font-size:0.9rem">Validated Model Confidence Score</p>
    </div>
    ${featuresHTML}
    ${waterfallHTML}
    <div style="text-align:center; margin-top:24px;">
      <button class="btn btn-primary" onclick="showAIReportDetails('${res.patient_id}', '${res.disease}')">
        <i class="fa-solid fa-file-invoice"></i> Generate Printable Clinical Report
      </button>
    </div>
  `;
  resultBox.style.display = "block";
}

function openPatientDetailsDrawer(patientId) {
  const patient = patientsList.find(p => p.patient_id === patientId);
  if (!patient) return;

  openPredictorPanel(patientId);
}

// ═══════════════════════════════════════════════════════════════════════════
// 8. PRINTABLE MEDICAL LABORATORY REPORT GENERATOR
// ═══════════════════════════════════════════════════════════════════════════
async function showAIReportDetails(patientId, disease) {
  const patient = patientsList.find(p => p.patient_id === patientId) || reportsList.find(r => r.patient_id === patientId)?.patient_obj;
  if (!patient) return;

  closePredictParamsModal();

  let predDetails = cachedPredictionResults[`${patientId}_${disease}`];
  if (!predDetails && patient.latest_predictions && patient.latest_predictions[disease]) {
    const info = patient.latest_predictions[disease];
    predDetails = {
      risk_score: info.risk_score,
      risk_tier: info.risk_tier,
      disease: disease,
      patient_id: patientId,
      top_features: []
    };
  }

  const repId = "REP-" + Math.floor(10000000 + Math.random() * 90000000);
  if (document.getElementById("rMetaId")) document.getElementById("rMetaId").textContent = repId;
  if (document.getElementById("rMetaDate")) document.getElementById("rMetaDate").textContent = new Date().toLocaleString();
  if (document.getElementById("rPatHospital")) document.getElementById("rPatHospital").textContent = currentHospitalProfile?.name || "Metro General Hospital";

  if (document.getElementById("rPatName")) document.getElementById("rPatName").textContent = patient.patient_name;
  if (document.getElementById("rPatId")) document.getElementById("rPatId").textContent = patient.patient_id;
  if (document.getElementById("rPatAge")) document.getElementById("rPatAge").textContent = patient.age;
  if (document.getElementById("rPatGender")) document.getElementById("rPatGender").textContent = patient.gender;
  if (document.getElementById("rPatWard")) document.getElementById("rPatWard").textContent = patient.ward || "General Ward";

  if (document.getElementById("rDiseaseName")) document.getElementById("rDiseaseName").textContent = `${disease.toUpperCase()} DIAGNOSTIC REPORT`;

  const riskScore = predDetails ? predDetails.risk_score : 0;
  const riskTier = predDetails ? predDetails.risk_tier : "PENDING";
  
  if (document.getElementById("rRiskPct")) document.getElementById("rRiskPct").textContent = `${(riskScore * 100).toFixed(1)}%`;
  if (document.getElementById("rRiskTier")) document.getElementById("rRiskTier").textContent = `${riskTier} RISK LEVEL`;

  const alertCard = document.getElementById("rAlertCard");
  if (alertCard) alertCard.className = `report-alert-card ${riskTier.toLowerCase()}`;

  const recList = document.getElementById("rRecommendationsList");
  if (recList) {
    if (riskTier === "CRITICAL") {
      recList.innerHTML = `
        <li>⚠️ <strong>Immediate Medical Intervention:</strong> Patient demonstrates acute biomarker escalation. Transfer to intensive clinical monitoring.</li>
        <li>📋 <strong>Complete Laboratory Screening:</strong> Run full arterial blood gas and cardiac/liver histology panels immediately.</li>
        <li>💊 <strong>Supervised Pharmacotherapy:</strong> Initiate immediate medical stabilization protocol.</li>
      `;
    } else if (riskTier === "HIGH") {
      recList.innerHTML = `
        <li>🚨 <strong>Specialist Consultation:</strong> Refer patient to attending specialist within 24 hours.</li>
        <li>📈 <strong>Repeat Vitals Evaluation:</strong> Schedule follow-up blood vitals re-test within 3 days.</li>
      `;
    } else {
      recList.innerHTML = `
        <li>✓ <strong>Routine Monitoring:</strong> Maintain standard clinical monitoring and annual preventive checkups.</li>
        <li>🍏 <strong>Wellness Guidelines:</strong> Advise patient on standard exercise and nutritional guidelines.</li>
      `;
    }
  }

  const tbody = document.getElementById("rFeaturesTableBody");
  if (tbody) {
    tbody.innerHTML = "";
    if (predDetails && predDetails.top_features && predDetails.top_features.length > 0) {
      predDetails.top_features.forEach(f => {
        const tr = document.createElement("tr");
        const impact = f.shap_value > 0 ? "Increases Risk (+)" : "Decreases Risk (-)";
        tr.innerHTML = `
          <td><strong>${f.feature}</strong></td>
          <td><code>${f.value.toFixed(1)}${f.unit}</code></td>
          <td>${impact}</td>
          <td>${f.sentence}</td>
        `;
        tbody.appendChild(tr);
      });
    } else {
      tbody.innerHTML = `
        <tr>
          <td><strong>Patient Age Metric</strong></td>
          <td><code>${patient.age} Yrs</code></td>
          <td>Baseline Vector</td>
          <td>Age profile evaluated in predictive baseline.</td>
        </tr>
      `;
    }
  }

  document.getElementById("medicalReportModal").classList.add("active");
}

function closeMedicalReportModal() {
  document.getElementById("medicalReportModal").classList.remove("active");
}

function printMedicalReport() {
  window.print();
}

// ═══════════════════════════════════════════════════════════════════════════
// 9. APPOINTMENT MODAL & UI UTILITIES
// ═══════════════════════════════════════════════════════════════════════════
function initAppointmentModal() {
  const modal = document.getElementById('appointmentModal');
  const openBtns = document.querySelectorAll('.js-open-appointment-modal');
  const closeBtn = document.getElementById('closeAppointmentModal');
  const form = document.getElementById('appointmentForm');

  openBtns.forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      const currentHp = getActiveHospital();
      const hpField = document.getElementById('aptHospitalName');
      if (hpField) hpField.value = `${currentHp.name} (${currentHp.hospitalId})`;
      modal.classList.add('active');
    });
  });

  if (closeBtn) closeBtn.addEventListener('click', () => modal.classList.remove('active'));

  modal?.addEventListener('click', (e) => {
    if (e.target === modal) modal.classList.remove('active');
  });

  if (form) {
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const patientName = document.getElementById('aptPatientName').value;
      const dept = document.getElementById('aptDept').value;
      modal.classList.remove('active');
      showToast(`Appointment requested for ${patientName} in ${dept}! We will confirm via SMS.`);
      form.reset();
    });
  }
}

function initMobileMenu() {
  const toggleBtn = document.getElementById('mobileToggle');
  const navMenu = document.getElementById('navMenu');

  if (toggleBtn && navMenu) {
    toggleBtn.addEventListener('click', () => {
      navMenu.classList.toggle('active');
    });
  }
}

function initSmoothScroll() {
  const links = document.querySelectorAll('.nav-link[href^="#"]');
  links.forEach(link => {
    link.addEventListener('click', function(e) {
      const targetId = this.getAttribute('href');
      if (targetId === '#') return;

      const targetEl = document.querySelector(targetId);
      if (targetEl) {
        e.preventDefault();
        links.forEach(l => l.classList.remove('active'));
        this.classList.add('active');

        const headerOffset = 90;
        const elementPosition = targetEl.getBoundingClientRect().top;
        const offsetPosition = elementPosition + window.pageYOffset - headerOffset;

        window.scrollTo({ top: offsetPosition, behavior: 'smooth' });
        document.getElementById('navMenu')?.classList.remove('active');
      }
    });
  });
}

function showToast(message) {
  let container = document.getElementById('toastContainer');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toastContainer';
    container.style.cssText = `
      position: fixed;
      bottom: 24px;
      right: 24px;
      z-index: 3000;
      display: flex;
      flex-direction: column;
      gap: 10px;
    `;
    document.body.appendChild(container);
  }

  const toast = document.createElement('div');
  toast.style.cssText = `
    background: #13294B;
    color: #FFFFFF;
    padding: 14px 20px;
    border-radius: 12px;
    box-shadow: 0 10px 30px rgba(15, 60, 138, 0.2);
    border-left: 4px solid #1E6FE8;
    font-size: 0.9rem;
    font-weight: 500;
    max-width: 380px;
    animation: slideInRight 0.3s ease forwards;
  `;
  toast.innerHTML = `<span>🏥</span> <span>${message}</span>`;

  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(50px)';
    toast.style.transition = 'all 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, 4000);
}
