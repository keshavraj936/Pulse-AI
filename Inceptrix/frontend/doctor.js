document.addEventListener('DOMContentLoaded', () => {
  const fetchBtn = document.getElementById('fetch-cases-btn');
  const casesContainer = document.getElementById('cases-container');
  const API_BASE = 'http://127.0.0.1:8000/api/v1';

  // Modal Elements
  const modal = document.getElementById('review-modal');
  const closeModalBtn = document.getElementById('close-modal-btn');
  const modalCaseId = document.getElementById('modal-case-id');
  const modalPatientLang = document.getElementById('modal-patient-lang');
  const modalSymptoms = document.getElementById('modal-symptoms');
  const acceptCaseBtn = document.getElementById('accept-case-btn');
  const dismissCaseBtn = document.getElementById('dismiss-case-btn');

  let currentReviewingCaseId = null;

  // 1. Fetch Cases
  const loadCases = async () => {
    fetchBtn.innerText = 'LOADING...';
    fetchBtn.disabled = true;
    casesContainer.style.opacity = '0.5';

    try {
      const response = await fetch(`${API_BASE}/specialist/cases`);
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      const data = await response.json();

      casesContainer.innerHTML = '';
      casesContainer.style.opacity = '1';

      if (data.cases && data.cases.length > 0) {
        data.cases.forEach((c, index) => {
          const isUrgent = c.triage_severity === 'urgent' || c.triage_severity === 'emergency';
          const colorVar = isUrgent ? 'var(--danger-red)' : 'var(--signal-orange)';

          const el = document.createElement('div');
          el.className = 'hr-result-box';
          el.style.display = 'block';
          el.style.borderLeft = `4px solid ${colorVar}`;
          el.style.animationDelay = `${index * 0.1}s`;

          el.innerHTML = `
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom: 1rem; border-bottom: 1px solid var(--border-dim); padding-bottom: 0.5rem;">
                            <strong style="color: ${colorVar}; letter-spacing: 1px;">[SCORE: ${c.triage_score}] ${c.triage_severity.toUpperCase()}</strong>
                            <span style="color: var(--text-muted); font-size: 0.8rem;">ID: ${c.id.split('-')[0]}...</span>
                        </div>
                        <div style="font-family: var(--font-body); margin-bottom: 1rem;">
                            <span style="color: var(--text-muted); font-size: 0.8rem; display:block; margin-bottom: 0.25rem;">SYMPTOMS VECTORS</span>
                            <pre class="data-code" style="padding: 0.5rem; font-size: 0.8rem;">${JSON.stringify(c.symptoms, null, 2)}</pre>
                        </div>
                        <button class="hr-btn btn-review-case" data-case-id="${c.id}" style="padding: 0.5rem 1rem; min-width:unset; font-size: 0.8rem; background: transparent; border: 1px solid ${colorVar}; color: ${colorVar}; cursor: pointer; transition: all 0.2s;">REVIEW CASE</button>
                    `;
          casesContainer.appendChild(el);
        });

        // Attach Event Listeners to New Buttons
        document.querySelectorAll('.btn-review-case').forEach(btn => {
          btn.addEventListener('click', (e) => {
            const caseId = e.target.getAttribute('data-case-id');
            openReviewModal(caseId);
          });
        });

      } else {
        casesContainer.innerHTML = '<div style="color: var(--text-muted); font-family: var(--font-display); letter-spacing: 1px;">NO CASES CURRENTLY IN QUEUE.</div>';
      }
    } catch (error) {
      casesContainer.innerHTML = `<div style="color: var(--danger-red); font-family: var(--font-display); letter-spacing: 1px;">CONNECTION ERROR: ${error.message}</div>`;
    } finally {
      fetchBtn.innerText = 'REFRESH QUEUE';
      fetchBtn.disabled = false;
    }
  };

  fetchBtn.addEventListener('click', loadCases);

  // 2. Modal interactions
  const openReviewModal = async (caseId) => {
    currentReviewingCaseId = caseId;
    modalCaseId.innerText = caseId.split('-')[0] + '...';
    modalPatientLang.innerText = "LOADING...";
    modalSymptoms.innerText = "LOADING...";

    const doctorNotes = document.getElementById('modal-doctor-notes');
    if (doctorNotes) doctorNotes.value = ''; // Reset on open

    // Hide new fields initially
    document.getElementById('modal-image-container').style.display = 'none';
    document.getElementById('modal-ai-container').style.display = 'none';
    const patientImg = document.getElementById('modal-patient-image');
    const aiAnalysis = document.getElementById('modal-ai-analysis');

    modal.showModal();

    try {
      const response = await fetch(`${API_BASE}/cases/${caseId}`);
      if (response.ok) {
        const data = await response.json();
        modalPatientLang.innerText = "UNKNOWN (EXTRACTED MVP)"; // Simplified for MVP
        modalSymptoms.innerText = JSON.stringify(data.case.symptoms, null, 2);

        // Populate Image and AI if present
        if (data.case.image_url) {
          patientImg.src = 'http://127.0.0.1:8000' + data.case.image_url;
          document.getElementById('modal-image-container').style.display = 'block';
        }

        if (data.case.ai_analysis) {
          aiAnalysis.innerText = data.case.ai_analysis;
          document.getElementById('modal-ai-container').style.display = 'block';
        }
      } else {
        modalPatientLang.innerText = "ERROR LOADING";
        modalSymptoms.innerText = "ERROR LOADING";
        console.error("Failed to load case full details:", response.statusText);
      }
    } catch (e) {
      modalPatientLang.innerText = "ERROR LOADING";
      modalSymptoms.innerText = "ERROR LOADING";
      console.error("Failed to load case full details", e);
    }
  };

  closeModalBtn.addEventListener('click', () => {
    modal.close();
    currentReviewingCaseId = null;
  });

  // 3. CRUD API Calls
  acceptCaseBtn.addEventListener('click', async () => {
    if (!currentReviewingCaseId) return;

    const notesInput = document.getElementById('modal-doctor-notes');
    const doctorNotes = notesInput ? notesInput.value : "";

    acceptCaseBtn.innerText = "PROCESSING...";
    acceptCaseBtn.disabled = true;
    dismissCaseBtn.disabled = true;
    try {
      const response = await fetch(`${API_BASE}/cases/${currentReviewingCaseId}/status`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: 'resolved', notes: doctorNotes })
      });
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      modal.close();
      loadCases(); // Refresh queue
    } catch (e) {
      alert("Failed to update case: " + e.message);
    } finally {
      acceptCaseBtn.innerText = "ACCEPT & RESOLVE";
      acceptCaseBtn.disabled = false;
      dismissCaseBtn.disabled = false;
    }
  });

  dismissCaseBtn.addEventListener('click', async () => {
    if (!currentReviewingCaseId) return;
    dismissCaseBtn.innerText = "PROCESSING...";
    acceptCaseBtn.disabled = true;
    dismissCaseBtn.disabled = true;
    try {
      const response = await fetch(`${API_BASE}/cases/${currentReviewingCaseId}`, { method: 'DELETE' });
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      modal.close();
      loadCases(); // Refresh queue
    } catch (e) {
      alert("Failed to dismiss case: " + e.message);
    } finally {
      dismissCaseBtn.innerText = "DISMISS CASE";
      acceptCaseBtn.disabled = false;
      dismissCaseBtn.disabled = false;
    }
  });

  // Auto-fetch on load
  loadCases();
});
