# BuildSure AI – Agentic Construction Risk Intelligence Platform (Complete M1–M4)

End-to-end multi-agent construction risk, worker PPE safety, regulatory compliance, insurance exposure, and executive reporting platform built with **Flask**, **OpenCV**, **YOLOv8**, **SQLite**, and **Chart.js**.

## Completed Milestones
1. **Milestone 1 – Site Risk Monitoring & Hazard Detection (`agents/site_risk_agent.py`, `agents/vision_detector.py`):** Evaluates site imagery across equipment, environmental, excavation, falling-object, and structural condition hazards, calculates a 0–100 site risk score, and persists records in SQLite.
2. **Milestone 2 – Safety Intelligence & Worker Protection (`agents/safety_agent.py`, `agents/vision_detector.py`):** Detects workers and checks hard hat / helmet and high-visibility safety vest compliance, flags worker PPE violations, and creates safety alerts.
3. **Milestone 3 – Compliance Validation & Insurance Risk Intelligence (`agents/compliance_agent.py`, `agents/insurance_agent.py`):** Validates inspections against OSHA 1926 & IS safety standards with inspection due dates, computes a regulatory compliance score, and estimates insurance risk score, 30-day claim probability, financial liability exposure, and underwriting readiness.
4. **Milestone 4 – Construction Risk Intelligence Engine & Reporting Agent (`agents/risk_intelligence_engine.py`, `agents/reporting_agent.py`):** Consolidates M1–M3 into a unified project risk score, incident likelihood, project health status, and recurring risk patterns, and generates downloadable Daily Site Reports, Executive Risk Summaries, and Project Health Reports.

## Run Locally (Windows / VS Code)
```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python scripts\setup_models.py
python tests\test_pipeline.py
python app.py
```
Open `http://127.0.0.1:5000` in your browser.
