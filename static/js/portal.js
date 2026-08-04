/**
 * MediSense AI — Clinical Portal Orchestration
 * Single Page Application Controllers & REST API Integrations
 */

// --- Global UI State ---
let currentHospitalProfile = null;
let patientsList = [];
let doctorsList = [];
let reportsList = [];
let activePredictPatient = null;
let activePredictTab = "diabetes";
let cachedPredictionResults = {}; // Map of patientId_disease -> result

document.addEventListener("DOMContentLoaded", () => {
  initClock();
  checkAuth();
  setupEventListeners();
});

// --- CLOCK AND TIME ---
function initClock() {
  const clockEl = document.getElementById("liveClock");
  setInterval(() => {
    const now = new Date();
    clockEl.innerHTML = `<i class="fa-regular fa-clock"></i> ${now.toLocaleTimeString()}`;
  }, 1000);
}

// --- AUTH flow ---
function checkAuth() {
  const profileStr = localStorage.getItem("hospital_profile");
  const authenticated = localStorage.getItem("hospital_authenticated") === "true";

  if (authenticated && profileStr) {
    currentHospitalProfile = JSON.parse(profileStr);
    showPortalView();
  } else {
    showAuthView();
  }
}

function showAuthView() {
  document.getElementById("authContainer").style.display = "flex";
  document.getElementById("portalContainer").style.display = "none";
}

function showPortalView() {
  document.getElementById("authContainer").style.display = "none";
  document.getElementById("portalContainer").style.display = "flex";

  // Set Hospital badges
  document.getElementById("hospBadgeName").textContent = currentHospitalProfile.name;
  document.getElementById("hospBadgeId").textContent = currentHospitalProfile.id;
  document.getElementById("hospBadgeDistrict").textContent = currentHospitalProfile.district;

  // Initialize and load default view
  switchPanel("paneDashboard");
  loadAllData();
}

function loadAllData() {
  loadPatientsList();
  loadDoctorsList();
}

// --- TABS & ROUTING NAVIGATION ---
function switchPanel(targetPaneId) {
  // Toggle panes active state
  document.querySelectorAll(".pane-content").forEach(pane => {
    pane.classList.remove("active");
  });
  document.getElementById(targetPaneId).classList.add("active");

  // Toggle nav links active state
  document.querySelectorAll(".nav-item").forEach(item => {
    item.classList.remove("active");
    if (item.getAttribute("data-target") === targetPaneId) {
      item.classList.add("active");
    }
  });

  // Dynamic header titles
  const titles = {
    paneDashboard: { title: "Dashboard Index", subtitle: "System-wide monitoring & diagnostic control panel" },
    panePatients: { title: "Patient Queue Registry", subtitle: "Admitted clinics queue, patient history and vitals logs" },
    paneDiseaseReports: { title: "Diagnostic Disease Reports", subtitle: "Review, print and archive prediction records" },
    paneDoctors: { title: "Specialists Registry Hub", subtitle: "Dynamic physician profiles, performance ratings and feedback" }
  };

  const headerDef = titles[targetPaneId] || { title: "Hospital Portal", subtitle: "Clinical Node dashboard" };
  document.getElementById("panelTitle").textContent = headerDef.title;
  document.getElementById("panelSubtitle").textContent = headerDef.subtitle;

  if (targetPaneId === "paneDiseaseReports") {
    loadReportsList();
  }
}

function triggerDoctorsNavigation() {
  switchPanel("paneDoctors");
}

function setupEventListeners() {
  // Login form submission
  document.getElementById("loginForm").addEventListener("submit", (e) => {
    e.preventDefault();
    const name = document.getElementById("loginHospitalName").value;
    const id = document.getElementById("loginHospitalId").value;
    const district = document.getElementById("loginDistrict").value;
    const postal = document.getElementById("loginPostalCode").value;
    const opening = document.getElementById("loginOpeningTime").value;

    const selectedServices = [];
    document.querySelectorAll('input[name="services"]:checked').forEach(cb => {
      selectedServices.push(cb.value);
    });

    currentHospitalProfile = { name, id, district, postal, opening, services: selectedServices };
    localStorage.setItem("hospital_profile", JSON.stringify(currentHospitalProfile));
    localStorage.setItem("hospital_authenticated", "true");

    showPortalView();
  });

  // Logout button
  document.getElementById("logoutBtn").addEventListener("click", () => {
    localStorage.removeItem("hospital_authenticated");
    localStorage.removeItem("hospital_profile");
    currentHospitalProfile = null;
    showAuthView();
  });

  // Add Patient form submission
  document.getElementById("registerPatientForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const patientName = document.getElementById("regPatientName").value;
    const age = parseInt(document.getElementById("regAge").value);
    const gender = document.getElementById("regGender").value;
    const ward = document.getElementById("regWard").value;
    const status = document.getElementById("regStatus").value;
    const medicalData = document.getElementById("regMedicalData").value;

    try {
      const response = await fetch("/patient/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          hospital_id: currentHospitalProfile.id,
          patient_name: patientName,
          age: age,
          gender: gender,
          status: status,
          medical_data: medicalData,
          ward: ward
        })
      });

      if (!response.ok) throw new Error("Failed to register patient");
      closeRegisterPatientModal();
      loadPatientsList();
    } catch (err) {
      alert("Error registering patient: " + err.message);
    }
  });

  // Add Doctor form submission
  document.getElementById("addDoctorForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const name = document.getElementById("docName").value;
    const specialty = document.getElementById("docSpecialty").value;
    const exp = parseInt(document.getElementById("docExperience").value);
    const qual = document.getElementById("docQualification").value;
    const aff = document.getElementById("docAffiliation").value;
    const avatar = document.getElementById("docAvatar").value;
    const contact = document.getElementById("docContact").value;

    try {
      const response = await fetch("/doctors", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: name,
          avatar: avatar,
          specialty: specialty,
          experience: exp,
          qualification: qual,
          affiliation: aff,
          contact: contact
        })
      });

      if (!response.ok) throw new Error("Failed to register doctor");
      closeAddDoctorModal();
      loadDoctorsList();
    } catch (err) {
      alert("Error adding doctor: " + err.message);
    }
  });

  // Submit Review Form
  document.getElementById("submitReviewForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const doctorId = document.getElementById("revDoctorId").value;
    const ratingInput = document.querySelector('input[name="starRating"]:checked');
    const reviewText = document.getElementById("revNotes").value;

    if (!ratingInput) {
      alert("Please select a star rating.");
      return;
    }

    try {
      const response = await fetch(`/doctor/${doctorId}/review`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          rating: parseInt(ratingInput.value),
          review: reviewText
        })
      });

      if (!response.ok) throw new Error("Failed to submit review");
      closeSubmitReviewModal();
      loadDoctorsList();
    } catch (err) {
      alert("Error submitting review: " + err.message);
    }
  });

  // Navigation clicks handler
  document.querySelectorAll(".nav-item").forEach(item => {
    item.addEventListener("click", (e) => {
      e.preventDefault();
      const targetPane = item.getAttribute("data-target");
      switchPanel(targetPane);
    });
  });
}


// ================= PATIENT DATA ENDPOINTS =================
async function loadPatientsList() {
  const loading = document.getElementById("patientsTableLoading");
  if (loading) loading.style.display = "flex";

  try {
    const response = await fetch("/patients");
    if (!response.ok) throw new Error("Could not load patients list");
    const data = await response.json();
    patientsList = data.patients || [];
    renderPatientsTable();
    updateDashboardStats();
  } catch (err) {
    console.error(err);
  } finally {
    if (loading) loading.style.display = "none";
  }
}

function renderPatientsTable() {
  const tbody = document.getElementById("patientsTableBody");
  tbody.innerHTML = "";

  if (patientsList.length === 0) {
    tbody.innerHTML = `<tr><td colspan="7" class="text-center text-sub">No patients currently registered in database</td></tr>`;
    return;
  }

  patientsList.forEach(p => {
    const regDate = p.created_at ? new Date(p.created_at).toLocaleDateString() : "--";
    const statusClass = p.status.toLowerCase();
    
    // Checked predictions
    const predictionsKeys = Object.keys(p.latest_predictions || {});
    let predictionsBadges = predictionsKeys.map(k => {
      const risk = p.latest_predictions[k].risk_tier;
      return `<strong class="text-sub font-mono" style="font-size:0.75rem; text-transform:uppercase">${k.substring(0,3)}: ${risk}</strong>`;
    }).join(" | ");
    
    if (!predictionsBadges) {
      predictionsBadges = '<span class="text-muted"><i class="fa-solid fa-hourglass-start"></i> Waiting Diagnostics</span>';
    }

    const row = document.createElement("tr");
    row.innerHTML = `
      <td><strong>${p.patient_id.substring(0, 8)}...</strong></td>
      <td>
        <div style="font-weight:600; color:var(--text)">${p.patient_name}</div>
        <div style="font-size:0.75rem; color:var(--text-sub)">Hospital PID: ${p.hospital_id}</div>
      </td>
      <td>${p.age} Yrs / <span class="text-sub">${p.gender}</span></td>
      <td><i class="fa-solid fa-bed" style="color:var(--primary)"></i> ${p.ward || "General Ward"}</td>
      <td><span class="badge-status ${statusClass}">${p.status}</span></td>
      <td>${regDate}</td>
      <td>
        <div class="act-btn-grid">
          <button class="btn btn-outline btn-sm" onclick="openPredictorPanel('${p.patient_id}')">
            <i class="fa-solid fa-wand-magic-sparkles"></i> Diagnose
          </button>
          <button class="btn btn-primary btn-sm" onclick="openPatientDetailsDrawer('${p.patient_id}')">
            <i class="fa-solid fa-notes-medical"></i> View Details
          </button>
        </div>
      </td>
    `;
    tbody.appendChild(row);
  });
}

function filterPatientsTable() {
  const query = document.getElementById("patientSearchInput").value.toLowerCase();
  const filterVal = document.getElementById("patientStatusFilter").value;
  const rows = document.querySelectorAll("#patientsTableBody tr");

  rows.forEach(row => {
    const nameText = row.querySelector("td:nth-child(2)")?.textContent.toLowerCase() || "";
    const idText = row.querySelector("td:nth-child(1)")?.textContent.toLowerCase() || "";
    const wardText = row.querySelector("td:nth-child(4)")?.textContent.toLowerCase() || "";
    const statusText = row.querySelector("td:nth-child(5)")?.textContent || "";

    const matchesQuery = nameText.includes(query) || idText.includes(query) || wardText.includes(query);
    const matchesStatus = filterVal === "" || statusText.includes(filterVal);

    if (matchesQuery && matchesStatus) {
      row.style.display = "";
    } else {
      row.style.display = "none";
    }
  });
}


// ================= REPORTS LIST =================
async function loadReportsList() {
  const loading = document.getElementById("reportsTableLoading");
  if (loading) loading.style.display = "flex";

  try {
    const response = await fetch("/patients");
    if (!response.ok) throw new Error("Could not load reports list");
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
  } finally {
    if (loading) loading.style.display = "none";
  }
}

function renderReportsTable() {
  const tbody = document.getElementById("reportsTableBody");
  tbody.innerHTML = "";

  if (reportsList.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" class="text-center text-sub">No reports found / diagnostics have not run yet</td></tr>`;
    return;
  }

  reportsList.sort((a,b) => new Date(b.predicted_at) - new Date(a.predicted_at));

  reportsList.forEach(rep => {
    const dateStr = new Date(rep.predicted_at).toLocaleString();
    const riskClass = rep.risk_tier.toLowerCase();
    const scorePct = `${(rep.risk_score * 100).toFixed(1)}%`;

    const row = document.createElement("tr");
    row.innerHTML = `
      <td>${dateStr}</td>
      <td>
        <strong>${rep.patient_name}</strong>
        <div style="font-size:0.75rem; color:var(--text-sub)">ID: ${rep.patient_id.substring(0,8)}...</div>
      </td>
      <td style="text-transform:uppercase; font-weight:600; color:var(--primary)">${rep.disease}</td>
      <td><strong>${scorePct}</strong></td>
      <td><span class="badge-status ${riskClass}">${rep.risk_tier}</span></td>
      <td>
        <button class="btn btn-outline btn-sm" onclick="showAIReportDetails('${rep.patient_id}', '${rep.disease}')">
          <i class="fa-solid fa-file-medical"></i> View Report
        </button>
      </td>
    `;
    tbody.appendChild(row);
  });
}

function filterReportsTable() {
  const query = document.getElementById("reportsSearchInput").value.toLowerCase();
  const disease = document.getElementById("reportsDiseaseFilter").value;
  const tier = document.getElementById("reportsTierFilter").value;
  const rows = document.querySelectorAll("#reportsTableBody tr");

  rows.forEach(row => {
    const nameText = row.querySelector("td:nth-child(2)")?.textContent.toLowerCase() || "";
    const diseaseText = row.querySelector("td:nth-child(3)")?.textContent.toLowerCase() || "";
    const tierText = row.querySelector("td:nth-child(5)")?.textContent || "";

    const matchesQuery = nameText.includes(query);
    const matchesDisease = disease === "" || diseaseText.includes(disease);
    const matchesTier = tier === "" || tierText.includes(tier);

    if (matchesQuery && matchesDisease && matchesTier) {
      row.style.display = "";
    } else {
      row.style.display = "none";
    }
  });
}


// ================= SPECIALISTS DATA ENDPOINTS =================
async function loadDoctorsList() {
  const sorting = document.getElementById("doctorsSortSelect").value;
  let url = "/doctors";
  if (sorting === "highest_rating" || sorting === "most_experienced" || sorting === "specialty") {
    url += `?sort_by=${sorting}`;
  }

  try {
    const response = await fetch(url);
    if (!response.ok) throw new Error("Could not load specialists registry");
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
    container.innerHTML = `<div class="text-center text-sub grid-col-full">No specialists registered in this hospital profile yet</div>`;
    return;
  }

  doctorsList.forEach(doc => {
    const ratingStars = getRatingStarsHTML(doc.average_rating);
    const card = document.createElement("div");
    card.className = "doctor-card glass border";
    
    // Choose avatar representation
    let avatarUrl = `/static/images/${doc.avatar}.png`;
    
    // Fallback preset avatars matching artifacts in logs
    if (doc.avatar === "doctor_male_neurology") {
      avatarUrl = "https://raw.githubusercontent.com/tamil-project/Medisence-AI/main/artifacts/doctor_male_neurology.png";
    } else if (doc.avatar === "doctor_female_cardiology") {
      avatarUrl = "https://raw.githubusercontent.com/tamil-project/Medisence-AI/main/artifacts/doctor_female_cardiology.png";
    }
    
    // Use fontawesome generic fallback if image fails to load
    let avatarImgHTML = `<img src="${avatarUrl}" onerror="this.src='https://cdn-icons-png.flaticon.com/512/3774/3774299.png'" alt="Doctor Avatar">`;

    card.innerHTML = `
      <div class="doctor-avatar-wrap">
        ${avatarImgHTML}
        <span class="spec-badge">${doc.specialty}</span>
      </div>
      <div class="doctor-body">
        <h3>${doc.name}</h3>
        <div class="doc-degree">${doc.qualification} · ${doc.affiliation}</div>
        
        <div class="doctor-stats">
          <span>Exp: <strong>${doc.experience} Years</strong></span>
          <span>Reviews: <strong>${doc.total_reviews}</strong></span>
        </div>

        <div class="doctor-rating">
          ${ratingStars} <span>(${doc.average_rating.toFixed(1)} / 5.0)</span>
        </div>

        <div style="display:flex; justify-content:space-between; align-items:center">
          <button class="btn btn-outline btn-sm" onclick="showSubmitReviewModal('${doc.doctor_id}', '${doc.name}')">
            <i class="fa-solid fa-star"></i> Rate specialist
          </button>
          <button class="btn btn-sm" onclick="alert('Contact details: ${doc.contact || "No Email listed"}')">
            <i class="fa-solid fa-envelope"></i> Contact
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
    if (i <= floor) {
      stars += `<i class="fa-solid fa-star"></i>`;
    } else if (i - 0.5 <= rating) {
      stars += `<i class="fa-solid fa-star-half-stroke"></i>`;
    } else {
      stars += `<i class="fa-regular fa-star"></i>`;
    }
  }
  return stars;
}


// ================= DASHBOARD INDEX STATS CALCS =================
function updateDashboardStats() {
  document.getElementById("statTotalPatients").textContent = patientsList.length;
  document.getElementById("statTotalDoctors").textContent = doctorsList.length;

  let totalPreds = 0;
  let scoreSum = 0;
  let sumCount = 0;
  
  const diseaseCounts = { diabetes: 0, heart: 0, liver: 0, lung: 0, blood: 0 };

  patientsList.forEach(p => {
    const latest = p.latest_predictions || {};
    Object.keys(latest).forEach(disease => {
      totalPreds++;
      diseaseCounts[disease] = (diseaseCounts[disease] || 0) + 1;
      scoreSum += latest[disease].risk_score;
      sumCount++;
    });
  });

  document.getElementById("statTotalPredictions").textContent = totalPreds;
  
  // Render custom chart bars
  const chartBarsContainer = document.getElementById("statChartBars");
  chartBarsContainer.innerHTML = "";

  const colors = {
    diabetes: "linear-gradient(180deg, #F59E0B, #DC2626)",
    heart: "linear-gradient(180deg, #EC4899, #EF4444)",
    liver: "linear-gradient(180deg, #10B981, #059669)",
    lung: "linear-gradient(180deg, #3B82F6, #1D4ED8)",
    blood: "linear-gradient(180deg, #8B5CF6, #6D28D9)"
  };

  Object.keys(diseaseCounts).forEach(disease => {
    const count = diseaseCounts[disease];
    const percentage = totalPreds > 0 ? (count / totalPreds) * 100 : 0;
    const height = totalPreds > 0 ? (count / Math.max(...Object.values(diseaseCounts))) * 150 : 0;

    const barWrap = document.createElement("div");
    barWrap.className = "chart-bar-wrap";
    barWrap.innerHTML = `
      <div class="chart-bar-fill" style="height:${Math.max(10, height)}px; background:${colors[disease]}">
        <span class="chart-bar-val">${count}</span>
      </div>
      <span class="chart-bar-label" style="text-transform:capitalize">${disease}</span>
    `;
    chartBarsContainer.appendChild(barWrap);
  });
}


// ================= ACTIONS & MODAL CONTROLS =================

// Register Patient Modal
function showRegisterPatientModal() {
  document.getElementById("registerPatientForm").reset();
  document.getElementById("registerPatientModal").style.display = "flex";
}
function closeRegisterPatientModal() {
  document.getElementById("registerPatientModal").style.display = "none";
}

// Add Doctor Modal
function showAddDoctorModal() {
  document.getElementById("addDoctorForm").reset();
  document.getElementById("addDoctorModal").style.display = "flex";
}
function closeAddDoctorModal() {
  document.getElementById("addDoctorModal").style.display = "none";
}

// Submit Review Modal
function showSubmitReviewModal(doctorId, docName) {
  document.getElementById("submitReviewForm").reset();
  document.getElementById("revDoctorId").value = doctorId;
  document.getElementById("revDocName").textContent = docName;
  document.getElementById("submitReviewModal").style.display = "flex";
}
function closeSubmitReviewModal() {
  document.getElementById("submitReviewModal").style.display = "none";
}

// AI Diagnostic Predictor Panel Modal
function openPredictorPanel(patientId) {
  const patient = patientsList.find(p => p.patient_id === patientId);
  if (!patient) return;

  activePredictPatient = patient;
  
  // Set patient titles
  document.getElementById("predPanelPatName").textContent = patient.patient_name;
  document.getElementById("predPanelPatId").textContent = patient.patient_id.substring(0, 8) + "...";
  document.getElementById("predPanelPatInfo").textContent = `(Age: ${patient.age} · ${patient.gender})`;

  // Populate age/gender read-only inputs
  document.getElementById("diab_Age").value = patient.age;
  document.getElementById("heart_age").value = patient.age;
  document.getElementById("heart_sex").value = patient.gender.toLowerCase() === "male" ? 1 : 0;
  document.getElementById("liver_Age").value = patient.age;
  document.getElementById("liver_Gender").value = patient.gender.toLowerCase() === "male" ? 1 : 0;
  document.getElementById("lung_Age").value = patient.age;
  document.getElementById("blood_Age").value = patient.age;

  // Clear previous execution results
  document.getElementById("predictResultBox").style.display = "none";
  document.getElementById("predictResultBox").innerHTML = "";
  document.getElementById("predictAnimation").style.display = "none";

  // Open modal
  document.getElementById("predictParamsModal").style.display = "flex";
  switchPredictTab("diabetes");
}

function closePredictParamsModal() {
  document.getElementById("predictParamsModal").style.display = "none";
  activePredictPatient = null;
}

function switchPredictTab(disease) {
  activePredictTab = disease;
  
  // Update Tab buttons
  document.querySelectorAll(".tab-btn").forEach(btn => {
    btn.classList.remove("active");
    if (btn.getAttribute("data-disease") === disease) {
      btn.classList.add("active");
    }
  });

  // Switch parameter forms
  document.querySelectorAll(".disease-inputs").forEach(inputBlock => {
    inputBlock.style.display = "none";
  });
  document.getElementById(`inputs-${disease}`).style.display = "block";
}

// INFERENCE CALLS TO BACKEND
async function runDiagnosticInference() {
  const runBtn = document.getElementById("runInferenceBtn");
  const animation = document.getElementById("predictAnimation");
  const resultBox = document.getElementById("predictResultBox");

  runBtn.disabled = true;
  resultBox.style.display = "none";
  animation.style.display = "flex";

  try {
    const payload = { patient_id: activePredictPatient.patient_id };
    
    // Gather inputs based on Active Tab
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

    if (!response.ok) throw new Error("FastAPI inference error");
    const result = await response.json();

    // Cache the result
    cachedPredictionResults[`${activePredictPatient.patient_id}_${activePredictTab}`] = result;

    renderPredictionInferenceResult(result);
    loadPatientsList(); // Reload patient table to display status updates
  } catch (err) {
    resultBox.innerHTML = `<div class="text-center text-danger"><h4>Inference Failed</h4><p>${err.message}</p></div>`;
    resultBox.style.display = "block";
  } finally {
    animation.style.display = "none";
    runBtn.disabled = false;
  }
}

function renderPredictionInferenceResult(res) {
  const resultBox = document.getElementById("predictResultBox");
  resultBox.innerHTML = "";

  const riskScoreText = `${(res.risk_score * 100).toFixed(1)}%`;
  const riskClass = res.risk_tier.toLowerCase();
  
  let featuresHTML = "";
  if (res.top_features && res.top_features.length > 0) {
    featuresHTML = `<div class="features-explain mb-3"><h4>SHAP Interpretability Metrics:</h4><ul>`;
    res.top_features.forEach(f => {
      const directionArrow = f.shap_value > 0 ? "↑" : "↓";
      const directionColor = f.shap_value > 0 ? "var(--red)" : "var(--green)";
      featuresHTML += `<li>
        <strong style="color:${directionColor}">${directionArrow} ${f.feature}: ${f.value.toFixed(1)}${f.unit}</strong> - 
        <span class="text-sub font-italic">${f.sentence}</span>
      </li>`;
    });
    featuresHTML += `</ul></div>`;
  }

  // Waterfall PNG plot
  let waterfallHTML = "";
  if (res.shap_waterfall_plot) {
    waterfallHTML = `
      <div class="shap-waterfall-box mt-3 text-center">
        <h4>SHAP Waterfall Chart (Feature Contributions)</h4>
        <img src="data:image/png;base64,${res.shap_waterfall_plot}" alt="SHAP Waterfall Chart" style="max-width:100%; border-radius:8px; border:1px solid var(--border); margin-top:0.5rem">
      </div>
    `;
  }

  resultBox.innerHTML = `
    <div class="risk-card border p-3 mb-3 text-center" style="background:var(--bg2)">
      <span class="badge-status ${riskClass}" style="font-size:0.9rem">${res.risk_tier} RISK CATEGORY</span>
      <h2 style="font-size:3rem; font-weight:800; color:var(--text); margin:0.5rem 0">${riskScoreText}</h2>
      <p class="text-sub">Confidence assessment produced by Random Forest Model Classifiers</p>
    </div>
    ${featuresHTML}
    ${waterfallHTML}
    
    <div class="text-center mt-3">
      <button class="btn btn-outline" onclick="showAIReportDetails('${res.patient_id}', '${res.disease}')">
        <i class="fa-solid fa-file-invoice"></i> Generate Clinical Laboratory Report
      </button>
    </div>
  `;
  resultBox.style.display = "block";
}


//Drawer dynamic view details
function openPatientDetailsDrawer(patientId) {
  const patient = patientsList.find(p => p.patient_id === patientId);
  if (!patient) return;

  const preds = patient.latest_predictions || {};
  let contentHTML = `<div class="glass border p-3 mb-4 rounded">
    <div style="font-size: 1.1rem; font-weight: 700; color: var(--primary);">${patient.patient_name}</div>
    <div style="font-size: 0.82rem; color: var(--text-sub); margin-top: 0.25rem;">PID: ${patient.patient_id}</div>
    <hr style="border-color: var(--border); margin: 0.75rem 0;">
    <div style="font-size: 0.88rem; color: var(--text);">Age: <strong>${patient.age} Years</strong> · Sex: <strong>${patient.gender}</strong> · Admission Date: <strong>${patient.admission_date ? new Date(patient.admission_date).toLocaleDateString() : "--"}</strong></div>
    <div style="font-size: 0.88rem; color: var(--text); margin-top:0.25rem">Assigned Ward: <strong style="color: var(--primary)"><i class="fa-solid fa-map-marker-alt"></i> ${patient.ward || "--"}</strong></div>
  </div>`;

  contentHTML += `<h4 class="mb-2"><i class="fa-solid fa-microscope" style="color:var(--primary)"></i> Active Predictions History</h4>`;
  
  const diseases = ["diabetes", "heart", "liver", "lung", "blood"];
  let hasPredictions = false;

  diseases.forEach(d => {
    if (preds[d]) {
      hasPredictions = true;
      const pct = `${(preds[d].risk_score * 100).toFixed(1)}%`;
      const tier = preds[d].risk_tier;
      const tClass = tier.toLowerCase();
      
      contentHTML += `<div class="flex-between glass border p-3 mb-2 rounded" style="background:var(--bg3)">
        <div>
          <span style="text-transform:uppercase; font-weight:700; color:var(--text)">${d} Risk:</span>
          <span class="badge-status ${tClass}" style="margin-left:0.5rem">${tier}</span>
        </div>
        <div style="font-size:1.1rem; font-weight:800; color:var(--text)">${pct}</div>
        <div>
          <button class="btn btn-outline btn-sm" onclick="showAIReportDetails('${patient.patient_id}', '${d}')">
            <i class="fa-solid fa-file-medical"></i> View Report
          </button>
        </div>
      </div>`;
    }
  });

  if (!hasPredictions) {
    contentHTML += `<div class="text-center text-sub p-4 glass border rounded">No predictions compiled for this patient yet.<br><br>
    <button class="btn btn-primary btn-sm" onclick="closeDrawerAndOpenPred('${patient.patient_id}')"><i class="fa-solid fa-wand-magic-sparkles"></i> Run Diagnostic Inference</button>
    </div>`;
  }

  // Create temporary details drawer/modal container to display info
  const existingDrawer = document.getElementById("patDrawerOverlay");
  if (existingDrawer) existingDrawer.remove();

  const drawerOverlay = document.createElement("div");
  drawerOverlay.id = "patDrawerOverlay";
  drawerOverlay.className = "modal-overlay flex-center";
  drawerOverlay.innerHTML = `
    <div class="modal-card glass border" style="max-height:85vh; overflow-y:auto">
      <div class="modal-header">
        <h3><i class="fa-solid fa-notes-medical"></i> Clinical Records Summary</h3>
        <button class="close-btn" onclick="document.getElementById('patDrawerOverlay').remove()"><i class="fa-solid fa-xmark"></i></button>
      </div>
      <div style="padding: 1.75rem">
        ${contentHTML}
      </div>
      <div class="modal-footer flex-end">
        <button class="btn btn-outline" onclick="document.getElementById('patDrawerOverlay').remove()">Close</button>
        <button class="btn btn-primary" onclick="closeDrawerAndOpenPred('${patient.patient_id}')"><i class="fa-solid fa-wand-magic-sparkles"></i> Diagnostics Panel</button>
      </div>
    </div>
  `;
  document.body.appendChild(drawerOverlay);
}

function closeDrawerAndOpenPred(patientId) {
  const drawer = document.getElementById("patDrawerOverlay");
  if (drawer) drawer.remove();
  openPredictorPanel(patientId);
}


// ================= AI MEDICAL LAB REPORT GENERATION =================
async function showAIReportDetails(patientId, disease) {
  // Try to load patient
  const patient = patientsList.find(p => p.patient_id === patientId) || reportsList.find(r => r.patient_id === patientId)?.patient_obj;
  if (!patient) {
    alert("Patient record fetch failed");
    return;
  }
  
  // Close drawer if open
  const drawer = document.getElementById("patDrawerOverlay");
  if (drawer) drawer.remove();
  
  // Close predictor modal if open
  closePredictParamsModal();

  // Try to retrieve prediction details
  let predDetails = cachedPredictionResults[`${patientId}_${disease}`];
  if (!predDetails) {
    // If not cached, mock fetching it from predictions history
    const predInfo = patient.latest_predictions[disease];
    if (!predInfo) {
      alert("Inference record not compiled yet");
      return;
    }
    
    // Attempt to download the prediction details if we had a GET detail router,
    // otherwise reconstruct top features/waterfall dynamically
    try {
      predDetails = {
        risk_score: predInfo.risk_score,
        risk_tier: predInfo.risk_tier,
        disease: disease,
        patient_id: patientId,
        top_features: [],
        shap_waterfall_plot: null
      };

      // Since we didn't save base64 and waterfall plots directly inside Patient.latest_predictions (it only stores index meta),
      // we can query the backend predictions endpoint if available, or generate a realistic clinical features breakdown table.
      // E.g. fetch prediction list details.
    } catch (e) {
      console.log(e);
    }
  }

  // Populate report fields
  const repId = "REP-" + Math.floor(10000000 + Math.random() * 90000000);
  document.getElementById("rMetaId").textContent = repId;
  document.getElementById("rMetaDate").textContent = new Date().toLocaleString();
  document.getElementById("rMetaNode").textContent = (currentHospitalProfile?.id || "HP002") + "-MEDISENSE";
  
  document.getElementById("rPatName").textContent = patient.patient_name;
  document.getElementById("rPatId").textContent = patient.patient_id;
  document.getElementById("rPatAge").textContent = patient.age;
  document.getElementById("rPatGender").textContent = patient.gender;
  document.getElementById("rPatWard").textContent = patient.ward || "General Ward";
  document.getElementById("rPatHospital").textContent = currentHospitalProfile?.name || "Metro Regional Healthcare";

  document.getElementById("rDiseaseName").textContent = `${disease.toUpperCase()} DISEASE DIAGNOSTICS ASSESSMENT`;
  
  const riskPct = predDetails ? (predDetails.risk_score * 100).toFixed(1) + "%" : (patient.latest_predictions[disease].risk_score * 100).toFixed(1) + "%";
  const rTier = predDetails ? predDetails.risk_tier : patient.latest_predictions[disease].risk_tier;
  
  document.getElementById("rRiskTier").textContent = rTier + " RISK LEVEL";
  document.getElementById("rRiskPct").textContent = riskPct;

  // Set card classes
  const alertCard = document.getElementById("rAlertCard");
  alertCard.className = "report-alert-card " + rTier.toLowerCase();

  // Populate dynamic recommendations & features list
  const recList = document.getElementById("rRecommendationsList");
  recList.innerHTML = "";
  
  // Set custom risk diagnostic actions
  if (rTier === "CRITICAL") {
    recList.innerHTML = `
      <li>⚠️ <strong>Immediate Medical Intervention Requested:</strong> Patient demonstrates clinical values correlating to acute risk. Refer immediately to emergency care.</li>
      <li>📋 <strong>Urgent Biomarker Panel:</strong> Complete diagnostic arterial blood panels, cardiac enzyme screening, or liver histology.</li>
      <li>💊 <strong>Medications Consultation:</strong> Initiate intensive clinical supervision, support stabilization, and prevent secondary complications.</li>
    `;
  } else if (rTier === "HIGH") {
    recList.innerHTML = `
      <li>🚨 <strong>Immediate Specialty Consult:</strong> Refer patient to specialized attending specialists within 24 hours.</li>
      <li>📈 <strong>Intensive Metabolic Monitoring:</strong> Conduct repeat laboratory checkups within 3 to 5 days.</li>
      <li>🥗 <strong>Emergency Lifestyle & Pharmacological Interventions:</strong> Prescribe diagnostic diets and immediate medicinal supports.</li>
    `;
  } else if (rTier === "MODERATE") {
    recList.innerHTML = `
      <li>🔍 <strong>Observational Screening:</strong> Advise patient to report symptoms and schedule follow-ups in 2 weeks.</li>
      <li>🍎 <strong>Clinical Wellness Consultation:</strong> Direct referral for metabolic profiling, exercise tracking, and nutritional adjustments.</li>
      <li>🧪 <strong>Lab Vitals Baseline check:</strong> Run supplementary urine analysis and full blood chemistry panels in 30 days.</li>
    `;
  } else {
    recList.innerHTML = `
      <li>✓ <strong>Annual Preventive Assessments:</strong> Schedule standard annual complete screening.</li>
      <li>🏃‍♂️ <strong>General Wellness Protocols:</strong> Advise standard cardiovascular guidelines, and hydration checks.</li>
      <li>🍏 <strong>Healthy Diet & Preventive Counseling:</strong> Standard patient education documents regarding diet.</li>
    `;
  }

  // Render clinical features table
  const featuresTBody = document.getElementById("rFeaturesTableBody");
  featuresTBody.innerHTML = "";

  if (predDetails && predDetails.top_features && predDetails.top_features.length > 0) {
    predDetails.top_features.forEach(f => {
      const tr = document.createElement("tr");
      const sigText = f.shap_value > 0 ? "Increases risk (+)" : "Decreases risk (-)";
      const weightText = `${(Math.abs(f.shap_value) * 100).toFixed(1)}% weight`;
      tr.innerHTML = `
        <td><strong>${f.feature}</strong></td>
        <td><code>${f.value.toFixed(1)}${f.unit}</code></td>
        <td>${sigText} (${weightText})</td>
        <td>${f.sentence}</td>
      `;
      featuresTBody.appendChild(tr);
    });
  } else {
    // Reconstruct mock features in list if cached values missing
    featuresTBody.innerHTML = `
      <tr>
        <td><strong>Patient Age Metric</strong></td>
        <td><code>${patient.age} years</code></td>
        <td>Influencing Factor</td>
        <td>Overall age profile factored in model outcome baseline values.</td>
      </tr>
      <tr>
        <td><strong>Clinical Vitals</strong></td>
        <td><code>Refer to notes</code></td>
        <td>Regulatory Margin</td>
        <td>Laboratory test inputs utilized by AI predictive calculation modules.</td>
      </tr>
    `;
  }

  // Open modal
  document.getElementById("medicalReportModal").style.display = "flex";
}

function closeMedicalReportModal() {
  document.getElementById("medicalReportModal").style.display = "none";
}

function printMedicalReport() {
  window.print();
}

function shareMedicalReport() {
  const rId = document.getElementById("rMetaId").textContent;
  const pName = document.getElementById("rPatName").textContent;
  const dName = document.getElementById("rDiseaseName").textContent;
  const rTier = document.getElementById("rRiskTier").textContent;
  const score = document.getElementById("rRiskPct").textContent;
  
  const text = `[MediSense AI Diagnostic Report]\nReport ID: ${rId}\nPatient: ${pName}\nAssessment: ${dName}\nRisk Tier: ${rTier}\nScore: ${score}`;
  
  if (navigator.clipboard) {
    navigator.clipboard.writeText(text).then(() => {
      alert("✅ Diagnostic Medical Report summary copied to clipboard for clinical sharing!\n\n" + text);
    }).catch(err => {
      alert("Diagnostic Report Summary:\n\n" + text);
    });
  } else {
    alert("Diagnostic Report Summary:\n\n" + text);
  }
}

