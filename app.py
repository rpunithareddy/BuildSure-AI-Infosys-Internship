import os
import uuid
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename

from config import Config
from database.db import (
    init_db,
    get_projects,
    save_full_assessment,
    get_dashboard_analytics,
    resolve_alert,
    clear_all_assessments,
    save_generated_report,
    get_report_by_id,
)
from agents.orchestrator import BuildSureOrchestrator
from agents.reporting_agent import ReportingAgent


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS


def create_app(db_path=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    target_db = db_path or Config.DATABASE_PATH

    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(Config.ANNOTATED_FOLDER, exist_ok=True)
    os.makedirs(Config.REPORTS_FOLDER, exist_ok=True)
    init_db(target_db)

    orchestrator = BuildSureOrchestrator()
    reporting_agent = ReportingAgent()

    @app.route("/")
    def index():
        projects = get_projects(target_db)
        sample_files = (
            sorted([f for f in os.listdir(Config.SAMPLE_IMAGES_FOLDER) if allowed_file(f)])
            if os.path.exists(Config.SAMPLE_IMAGES_FOLDER)
            else []
        )
        return render_template(
            "index.html",
            projects=projects,
            sample_files=sample_files,
            engine_name=orchestrator.detector.backend_label,
        )

    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({
            "status": "ok",
            "platform": "BuildSure AI Complete (Milestones 1–4)",
            "vision_engine": orchestrator.detector.backend_label,
        })

    @app.route("/api/dashboard", methods=["GET"])
    def dashboard_data():
        analytics = get_dashboard_analytics(target_db)
        return jsonify({"success": True, **analytics})

    @app.route("/api/analyze", methods=["POST"])
    def analyze_site_image():
        project_id = request.form.get("project_id", "1")
        site_zone = (
            request.form.get("site_zone", "Zone A - Structural Core").strip()
            or "Zone A - Structural Core"
        )
        sample_name = request.form.get("sample_image", "").strip()
        is_demo = 0

        if "image" in request.files and request.files["image"].filename:
            file = request.files["image"]
            if not allowed_file(file.filename):
                return (
                    jsonify(
                        {
                            "success": False,
                            "error": "Unsupported file format. Upload PNG, JPG, JPEG, or WEBP.",
                        }
                    ),
                    400,
                )
            clean_name = secure_filename(file.filename)
            unique_prefix = datetime.now().strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:6]
            saved_name = f"{unique_prefix}_{clean_name}"
            input_path = os.path.join(Config.UPLOAD_FOLDER, saved_name)
            file.save(input_path)
            original_filename = clean_name
        elif sample_name:
            safe_sample = secure_filename(sample_name)
            sample_path = os.path.join(Config.SAMPLE_IMAGES_FOLDER, safe_sample)
            if not os.path.exists(sample_path):
                return (
                    jsonify(
                        {"success": False, "error": f"Sample image '{safe_sample}' not found."}
                    ),
                    404,
                )
            unique_prefix = datetime.now().strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:6]
            saved_name = f"{unique_prefix}_{safe_sample}"
            input_path = sample_path
            original_filename = f"[Sample] {safe_sample}"
            is_demo = 1
        else:
            return (
                jsonify(
                    {
                        "success": False,
                        "error": "Please upload a construction site image or select a sample image.",
                    }
                ),
                400,
            )

        annotated_filename = f"annotated_{saved_name}"
        annotated_path = os.path.join(Config.ANNOTATED_FOLDER, annotated_filename)

        try:
            result = orchestrator.run_assessment(
                image_path=input_path,
                annotated_output_path=annotated_path,
                project_id=int(project_id),
                site_zone=site_zone,
                original_filename=original_filename,
                annotated_filename=annotated_filename,
                is_demo=is_demo,
            )
            assessment_id = save_full_assessment(result, target_db)
            result["assessment_id"] = assessment_id
            result["annotated_url"] = f"/static/annotated/{annotated_filename}"
            return jsonify({"success": True, "assessment": result})
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc)}), 500

    @app.route("/api/seed-demo", methods=["POST"])
    def seed_demo_assessments():
        if not os.path.exists(Config.SAMPLE_IMAGES_FOLDER):
            return jsonify({"success": False, "error": "Sample images directory missing."}), 404

        demo_plan = [
            ("zone_a_compliant_crew.jpg", 1, "Zone A - Structural Core"),
            ("zone_b_missing_ppe_excavation.jpg", 1, "Zone B - Excavation & Trench"),
            ("zone_c_heavy_machinery_hazard.jpg", 2, "Zone C - Crane & Heavy Lift"),
            ("zone_d_low_light_scaffolding.jpg", 3, "Zone D - High-Rise Scaffolding"),
        ]

        created_ids = []
        for fname, proj_id, zone in demo_plan:
            fpath = os.path.join(Config.SAMPLE_IMAGES_FOLDER, fname)
            if not os.path.exists(fpath):
                continue
            unique_prefix = datetime.now().strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:6]
            annotated_filename = f"annotated_{unique_prefix}_{fname}"
            annotated_path = os.path.join(Config.ANNOTATED_FOLDER, annotated_filename)
            res = orchestrator.run_assessment(
                image_path=fpath,
                annotated_output_path=annotated_path,
                project_id=proj_id,
                site_zone=zone,
                original_filename=f"[Illustrative Demo] {fname}",
                annotated_filename=annotated_filename,
                is_demo=1,
            )
            aid = save_full_assessment(res, target_db)
            created_ids.append(aid)

        return jsonify(
            {"success": True, "created_count": len(created_ids), "assessment_ids": created_ids}
        )

    @app.route("/api/reports/generate", methods=["POST"])
    def generate_report_endpoint():
        payload = request.get_json(silent=True) or {}
        report_type = payload.get("report_type", "Executive Risk Summary").strip() or "Executive Risk Summary"
        analytics = get_dashboard_analytics(target_db)
        projects = get_projects(target_db)
        meta = reporting_agent.generate_report(
            report_type=report_type,
            analytics=analytics,
            projects=projects,
            reports_dir=Config.REPORTS_FOLDER,
        )
        report_id = save_generated_report(meta, target_db)
        return jsonify({
            "success": True,
            "report_id": report_id,
            "report_type": meta["report_type"],
            "filename": meta["filename"],
            "created_at": meta["created_at"],
            "preview_text": meta["preview_text"],
            "download_url": f"/api/reports/download/{report_id}",
        })

    @app.route("/api/reports/download/<int:report_id>", methods=["GET"])
    def download_report_endpoint(report_id):
        rep = get_report_by_id(report_id, target_db)
        if not rep or not os.path.exists(rep["filepath"]):
            return jsonify({"success": False, "error": "Report file not found."}), 404
        return send_file(rep["filepath"], as_attachment=True, download_name=rep["filename"])

    @app.route("/api/alerts/<int:alert_id>/resolve", methods=["POST"])
    def resolve_alert_endpoint(alert_id):
        ok = resolve_alert(alert_id, target_db)
        if not ok:
            return jsonify({"success": False, "error": "Alert not found."}), 404
        return jsonify({"success": True})

    @app.route("/api/assessments/reset", methods=["POST"])
    def reset_assessments_endpoint():
        clear_all_assessments(target_db)
        return jsonify({"success": True})

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="127.0.0.1", port=5000, debug=True)
