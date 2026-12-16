@echo off
title BuildSure AI - Milestones 1 & 2 Server
echo ============================================================
echo   BuildSure AI - Agentic Construction Risk Intelligence
echo   Starting Setup & Local Web Server (Milestones 1 & 2)
echo ============================================================

if not exist venv (
    echo [1/4] Creating Python virtual environment...
    python -m venv venv
)

call venv\Scriptsctivate

echo [2/4] Installing dependencies from requirements.txt...
pip install -r requirements.txt

echo [3/4] Generating sample images & checking YOLOv8 weights...
python scripts\generate_sample_images.py
python scripts\setup_models.py

echo [4/4] Launching Flask dashboard on http://127.0.0.1:5000 ...
start http://127.0.0.1:5000
python app.py
pause
