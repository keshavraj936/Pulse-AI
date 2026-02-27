document.addEventListener('DOMContentLoaded', () => {

    const form = document.getElementById('triage-form');
    const submitBtn = document.getElementById('submit-btn');
    const btnText = submitBtn.querySelector('.btn-text');
    const btnLoader = submitBtn.querySelector('.btn-loader');

    const resultBox = document.getElementById('result-box');
    const matchBox = document.getElementById('match-box');

    // Result UI Elements
    const statusBanner = document.getElementById('status-banner');
    const statusIndicator = statusBanner.querySelector('.status-indicator');
    const severityText = document.getElementById('severity-text');
    const actionText = document.getElementById('action-text');
    const vectorsText = document.getElementById('vectors-text');

    // Match UI Elements
    const matchStatus = document.getElementById('match-status');
    const specialistName = document.getElementById('specialist-name');
    const specialistScore = document.getElementById('specialist-score');

    const API_BASE = 'http://127.0.0.1:8000/api/v1';

    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        // Reset UI
        resultBox.style.display = 'none';
        matchBox.style.display = 'none';
        statusIndicator.className = 'status-indicator'; // Reset classes
        actionText.style.color = 'var(--text-main)';

        // Get values
        const patientId = document.getElementById('patient-id').value;
        const language = document.getElementById('language').value;
        const symptoms = document.getElementById('symptoms').value;
        const imageFile = document.getElementById('patient-image').files[0];

        // Loading State
        submitBtn.disabled = true;
        btnText.style.display = 'none';
        btnLoader.style.display = 'block';

        try {
            // STEP 1: Process Triage (FormData for image upload)
            const formData = new FormData();
            formData.append('patient_id', patientId);
            formData.append('language', language);
            formData.append('symptom_text', symptoms);
            if (imageFile) {
                formData.append('image', imageFile);
            }

            const triageResponse = await fetch(`${API_BASE}/cases`, {
                method: 'POST',
                body: formData
            });

            if (!triageResponse.ok) throw new Error('Triage Engine Failure');

            const triageData = await triageResponse.json();

            // Populate Triage UI
            const severity = triageData.triage_result.severity.toUpperCase();
            severityText.innerText = `LEVEL: ${severity}`;
            actionText.innerText = triageData.triage_result.action.replace('_', ' ');
            vectorsText.innerText = JSON.stringify(triageData.extracted_symptoms, null, 2);

            const aiContainer = document.getElementById('patient-ai-container');
            const aiAnalysisText = document.getElementById('patient-ai-analysis');
            if (aiContainer && aiAnalysisText) {
                if (triageData.ai_analysis) {
                    aiContainer.style.display = 'block';
                    aiAnalysisText.innerText = triageData.ai_analysis;
                } else {
                    aiContainer.style.display = 'none';
                    aiAnalysisText.innerText = '--';
                }
            }

            if (severity === 'URGENT' || severity === 'EMERGENCY') {
                statusIndicator.classList.add('urgent');
                actionText.style.color = 'var(--danger-red)';
                statusBanner.style.color = 'var(--danger-red)';
            } else {
                statusIndicator.classList.add('routine');
                actionText.style.color = 'var(--acid-green)';
                statusBanner.style.color = 'var(--acid-green)';
            }

            // Reveal Triage Box
            resultBox.style.display = 'block';

            // STEP 2: Process Match
            const targetSpecialty = severity === 'URGENT' ? 'Pulmonologist' : 'General Physician'; // Demo logic based on hackathon specs

            setTimeout(async () => {
                matchBox.style.display = 'block';
                matchStatus.innerText = 'CALCULATING ORCHESTRATION ROUTES...';
                specialistName.innerText = 'Scanning Network...';
                specialistScore.innerText = '--';

                try {
                    const matchResponse = await fetch(`${API_BASE}/match/${triageData.case_id}?required_specialty=${targetSpecialty}&patient_language=${language}`);
                    if (!matchResponse.ok) throw new Error('Match Orchestrator Failure');

                    const matchData = await matchResponse.json();

                    if (matchData.best_match) {
                        matchStatus.innerText = 'MATCH ACQUIRED';
                        matchStatus.style.color = 'var(--acid-green)';
                        const doc = matchData.best_match.specialist;
                        specialistName.innerText = `Dr. User ${doc.id} [${doc.specialty}]`;
                        specialistScore.innerText = `${matchData.best_match.match_score} / 1.0 (Availability: ${Math.round(matchData.best_match.breakdown.availability * 100)}%)`;
                    } else {
                        matchStatus.innerText = 'ADDED TO QUEUE';
                        matchStatus.style.color = 'var(--text-muted)';
                        specialistName.innerText = matchData.message || 'No specialists currently active.';
                        specialistScore.innerText = 'WAIT TIME: ~120 MIN';
                    }

                } catch (err) {
                    matchStatus.innerText = 'MATCHING FAILED';
                    matchStatus.style.color = 'var(--danger-red)';
                    specialistName.innerText = 'Network error.';
                }

            }, 600); // Artificial delay to let the user parse the first box popping in

        } catch (error) {
            alert(`System Error: ${error.message}`);
        } finally {
            submitBtn.disabled = false;
            btnText.style.display = 'block';
            btnLoader.style.display = 'none';
        }
    });
});
