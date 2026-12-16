import os
import sqlite3
from datetime import datetime
from config import Config
from agents.risk_intelligence_engine import ConstructionRiskIntelligenceEngine


def get_connection(db_path=None):
    target_path = db_path or Config.DATABASE_PATH
    os.makedirs(os.path.dirname(target_path), exist_ok=True)
    conn = sqlite3.connect(target_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path=None):
    conn = get_connection(db_path)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            project_id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_name TEXT NOT NULL UNIQUE,
            location TEXT NOT NULL,
            start_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Active'
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS assessments (
            assessment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            site_zone TEXT NOT NULL,
            original_filename TEXT NOT NULL,
            annotated_filename TEXT NOT NULL,
            vision_backend TEXT NOT NULL,
            site_risk_score REAL NOT NULL,
            safety_risk_score REAL NOT NULL,
            compliance_score REAL NOT NULL DEFAULT 100.0,
            insurance_risk_score REAL NOT NULL DEFAULT 0.0,
            overall_risk_score REAL NOT NULL,
            incident_likelihood REAL NOT NULL DEFAULT 0.0,
            health_status TEXT NOT NULL DEFAULT 'Healthy & Audit-Ready',
            risk_level TEXT NOT NULL,
            workers_detected INTEGER NOT NULL DEFAULT 0,
            compliant_workers INTEGER NOT NULL DEFAULT 0,
            non_compliant_workers INTEGER NOT NULL DEFAULT 0,
            ppe_compliance_rate REAL NOT NULL DEFAULT 100.0,
            ppe_violations_count INTEGER NOT NULL DEFAULT 0,
            hazards_count INTEGER NOT NULL DEFAULT 0,
            site_summary TEXT,
            safety_summary TEXT,
            compliance_summary TEXT,
            insurance_summary TEXT,
            intelligence_summary TEXT,
            recommendations_json TEXT,
            is_demo INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            FOREIGN KEY (project_id) REFERENCES projects(project_id)
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS site_risks (
            risk_id INTEGER PRIMARY KEY AUTOINCREMENT,
            assessment_id INTEGER NOT NULL,
            project_id INTEGER NOT NULL,
            site_zone TEXT NOT NULL,
            category TEXT NOT NULL,
            hazard_title TEXT NOT NULL,
            severity TEXT NOT NULL,
            confidence REAL NOT NULL,
            description TEXT,
            recommendation TEXT,
            detected_at TEXT NOT NULL,
            FOREIGN KEY (assessment_id) REFERENCES assessments(assessment_id) ON DELETE CASCADE,
            FOREIGN KEY (project_id) REFERENCES projects(project_id)
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS ppe_violations (
            violation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            assessment_id INTEGER NOT NULL,
            project_id INTEGER NOT NULL,
            site_zone TEXT NOT NULL,
            worker_label TEXT NOT NULL,
            violation_type TEXT NOT NULL,
            severity TEXT NOT NULL,
            confidence REAL NOT NULL,
            recommendation TEXT,
            timestamp TEXT NOT NULL,
            FOREIGN KEY (assessment_id) REFERENCES assessments(assessment_id) ON DELETE CASCADE,
            FOREIGN KEY (project_id) REFERENCES projects(project_id)
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS compliance_checks (
            check_id INTEGER PRIMARY KEY AUTOINCREMENT,
            assessment_id INTEGER NOT NULL,
            project_id INTEGER NOT NULL,
            site_zone TEXT NOT NULL,
            standard_code TEXT NOT NULL,
            policy_name TEXT NOT NULL,
            status TEXT NOT NULL,
            severity TEXT NOT NULL,
            findings TEXT,
            recommendation TEXT,
            due_date TEXT NOT NULL,
            checked_at TEXT NOT NULL,
            FOREIGN KEY (assessment_id) REFERENCES assessments(assessment_id) ON DELETE CASCADE,
            FOREIGN KEY (project_id) REFERENCES projects(project_id)
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS insurance_assessments (
            insurance_id INTEGER PRIMARY KEY AUTOINCREMENT,
            assessment_id INTEGER NOT NULL,
            project_id INTEGER NOT NULL,
            site_zone TEXT NOT NULL,
            insurance_risk_score REAL NOT NULL,
            exposure_tier TEXT NOT NULL,
            claim_probability REAL NOT NULL,
            estimated_exposure_usd REAL NOT NULL,
            premium_impact TEXT NOT NULL,
            claim_readiness TEXT NOT NULL,
            assessed_at TEXT NOT NULL,
            FOREIGN KEY (assessment_id) REFERENCES assessments(assessment_id) ON DELETE CASCADE,
            FOREIGN KEY (project_id) REFERENCES projects(project_id)
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS generated_reports (
            report_id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_type TEXT NOT NULL,
            filename TEXT NOT NULL,
            filepath TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
            assessment_id INTEGER NOT NULL,
            project_id INTEGER NOT NULL,
            site_zone TEXT NOT NULL,
            source_agent TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            severity TEXT NOT NULL,
            message TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open',
            created_at TEXT NOT NULL,
            resolved_at TEXT,
            FOREIGN KEY (assessment_id) REFERENCES assessments(assessment_id) ON DELETE CASCADE,
            FOREIGN KEY (project_id) REFERENCES projects(project_id)
        );
    """)

    cur.execute("SELECT COUNT(*) AS cnt FROM projects;")
    if cur.fetchone()["cnt"] == 0:
        default_projects = [
            ("Metro Tower Phase II", "Downtown Commercial Sector", "2026-01-15", "Active"),
            ("Harbor Bridge Expansion", "North Waterfront Corridor", "2026-02-01", "Active"),
            ("Solar Tech Campus Block B", "East Industrial Park", "2026-03-10", "Active"),
        ]
        cur.executemany(
            "INSERT INTO projects (project_name, location, start_date, status) VALUES (?, ?, ?, ?);",
            default_projects,
        )

    conn.commit()
    conn.close()


def get_projects(db_path=None):
    conn = get_connection(db_path)
    rows = conn.execute("SELECT * FROM projects ORDER BY project_id ASC;").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def save_full_assessment(payload, db_path=None):
    conn = get_connection(db_path)
    cur = conn.cursor()
    now = payload.get("created_at") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cur.execute(
        """
        INSERT INTO assessments (
            project_id, site_zone, original_filename, annotated_filename,
            vision_backend, site_risk_score, safety_risk_score, compliance_score,
            insurance_risk_score, overall_risk_score, incident_likelihood, health_status,
            risk_level, workers_detected, compliant_workers, non_compliant_workers,
            ppe_compliance_rate, ppe_violations_count, hazards_count,
            site_summary, safety_summary, compliance_summary, insurance_summary,
            intelligence_summary, recommendations_json, is_demo, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            payload["project_id"],
            payload["site_zone"],
            payload["original_filename"],
            payload["annotated_filename"],
            payload["vision_backend"],
            payload["site_risk_score"],
            payload["safety_risk_score"],
            payload["compliance_score"],
            payload["insurance_risk_score"],
            payload["overall_risk_score"],
            payload["incident_likelihood"],
            payload["health_status"],
            payload["risk_level"],
            payload["workers_detected"],
            payload["compliant_workers"],
            payload["non_compliant_workers"],
            payload["ppe_compliance_rate"],
            payload["ppe_violations_count"],
            payload["hazards_count"],
            payload["site_summary"],
            payload["safety_summary"],
            payload["compliance_summary"],
            payload["insurance_summary"],
            payload["intelligence_summary"],
            payload["recommendations_json"],
            int(payload.get("is_demo", 0)),
            now,
        ),
    )
    assessment_id = cur.lastrowid

    for h in payload.get("hazards", []):
        cur.execute(
            """
            INSERT INTO site_risks (
                assessment_id, project_id, site_zone, category, hazard_title,
                severity, confidence, description, recommendation, detected_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                assessment_id,
                payload["project_id"],
                payload["site_zone"],
                h["category"],
                h["hazard_title"],
                h["severity"],
                h["confidence"],
                h["description"],
                h["recommendation"],
                now,
            ),
        )

    for v in payload.get("violations", []):
        cur.execute(
            """
            INSERT INTO ppe_violations (
                assessment_id, project_id, site_zone, worker_label,
                violation_type, severity, confidence, recommendation, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                assessment_id,
                payload["project_id"],
                payload["site_zone"],
                v["worker_label"],
                v["violation_type"],
                v["severity"],
                v["confidence"],
                v["recommendation"],
                now,
            ),
        )

    for c in payload.get("compliance_checks", []):
        cur.execute(
            """
            INSERT INTO compliance_checks (
                assessment_id, project_id, site_zone, standard_code, policy_name,
                status, severity, findings, recommendation, due_date, checked_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                assessment_id,
                payload["project_id"],
                payload["site_zone"],
                c["standard_code"],
                c["policy_name"],
                c["status"],
                c["severity"],
                c["findings"],
                c["recommendation"],
                c["due_date"],
                now,
            ),
        )

    ins = payload.get("insurance_assessment")
    if ins:
        cur.execute(
            """
            INSERT INTO insurance_assessments (
                assessment_id, project_id, site_zone, insurance_risk_score,
                exposure_tier, claim_probability, estimated_exposure_usd,
                premium_impact, claim_readiness, assessed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                assessment_id,
                payload["project_id"],
                payload["site_zone"],
                ins["insurance_risk_score"],
                ins["exposure_tier"],
                ins["claim_probability"],
                ins["estimated_exposure_usd"],
                ins["premium_impact"],
                ins["claim_readiness"],
                now,
            ),
        )

    for a in payload.get("alerts", []):
        cur.execute(
            """
            INSERT INTO alerts (
                assessment_id, project_id, site_zone, source_agent,
                alert_type, severity, message, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Open', ?);
            """,
            (
                assessment_id,
                payload["project_id"],
                payload["site_zone"],
                a["source_agent"],
                a["alert_type"],
                a["severity"],
                a["message"],
                now,
            ),
        )

    conn.commit()
    conn.close()
    return assessment_id


def save_generated_report(report_meta, db_path=None):
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO generated_reports (report_type, filename, filepath, created_at) VALUES (?, ?, ?, ?);",
        (
            report_meta["report_type"],
            report_meta["filename"],
            report_meta["filepath"],
            report_meta["created_at"],
        ),
    )
    rid = cur.lastrowid
    conn.commit()
    conn.close()
    return rid


def get_report_by_id(report_id, db_path=None):
    conn = get_connection(db_path)
    row = conn.execute(
        "SELECT * FROM generated_reports WHERE report_id = ?;", (report_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def resolve_alert(alert_id, db_path=None):
    conn = get_connection(db_path)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur = conn.cursor()
    cur.execute(
        "UPDATE alerts SET status = 'Resolved', resolved_at = ? WHERE alert_id = ?;",
        (now, alert_id),
    )
    updated = cur.rowcount > 0
    conn.commit()
    conn.close()
    return updated


def clear_all_assessments(db_path=None):
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("DELETE FROM alerts;")
    cur.execute("DELETE FROM insurance_assessments;")
    cur.execute("DELETE FROM compliance_checks;")
    cur.execute("DELETE FROM ppe_violations;")
    cur.execute("DELETE FROM site_risks;")
    cur.execute("DELETE FROM assessments;")
    conn.commit()
    conn.close()


def get_dashboard_analytics(db_path=None):
    conn = get_connection(db_path)
    cur = conn.cursor()

    kpi_row = cur.execute("""
        SELECT
            COUNT(*) AS total_assessments,
            COALESCE(ROUND(AVG(overall_risk_score), 1), 0) AS avg_overall_risk,
            COALESCE(ROUND(AVG(site_risk_score), 1), 0) AS avg_site_risk,
            COALESCE(ROUND(AVG(safety_risk_score), 1), 0) AS avg_safety_risk,
            COALESCE(ROUND(AVG(compliance_score), 1), 0) AS avg_compliance_score,
            COALESCE(ROUND(AVG(insurance_risk_score), 1), 0) AS avg_insurance_risk,
            COALESCE(ROUND(AVG(ppe_compliance_rate), 1), 0) AS avg_ppe_compliance,
            COALESCE(SUM(workers_detected), 0) AS total_workers,
            COALESCE(SUM(compliant_workers), 0) AS total_compliant_workers,
            COALESCE(SUM(non_compliant_workers), 0) AS total_non_compliant_workers,
            COALESCE(SUM(ppe_violations_count), 0) AS total_violations,
            COALESCE(SUM(hazards_count), 0) AS total_hazards
        FROM assessments;
    """).fetchone()

    open_alerts_row = cur.execute(
        "SELECT COUNT(*) AS cnt FROM alerts WHERE status = 'Open';"
    ).fetchone()

    kpis = dict(kpi_row)
    kpis["open_alerts"] = open_alerts_row["cnt"] if open_alerts_row else 0

    hazard_rows = cur.execute("""
        SELECT category, COUNT(*) AS count
        FROM site_risks
        GROUP BY category
        ORDER BY count DESC;
    """).fetchall()
    hazard_distribution = [dict(r) for r in hazard_rows]

    violation_rows = cur.execute("""
        SELECT violation_type, COUNT(*) AS count
        FROM ppe_violations
        GROUP BY violation_type
        ORDER BY count DESC;
    """).fetchall()
    violation_distribution = [dict(r) for r in violation_rows]

    history_rows = cur.execute("""
        SELECT
            a.assessment_id,
            a.project_id,
            p.project_name,
            a.site_zone,
            a.original_filename,
            a.annotated_filename,
            a.vision_backend,
            a.site_risk_score,
            a.safety_risk_score,
            a.compliance_score,
            a.insurance_risk_score,
            a.overall_risk_score,
            a.incident_likelihood,
            a.health_status,
            a.risk_level,
            a.workers_detected,
            a.compliant_workers,
            a.non_compliant_workers,
            a.ppe_compliance_rate,
            a.ppe_violations_count,
            a.hazards_count,
            a.is_demo,
            a.created_at
        FROM assessments a
        JOIN projects p ON a.project_id = p.project_id
        ORDER BY a.assessment_id ASC;
    """).fetchall()
    chronological_assessments = [dict(r) for r in history_rows]
    recent_assessments = list(reversed(chronological_assessments))

    zone_rows = cur.execute("""
        SELECT
            site_zone,
            COUNT(*) AS scans,
            ROUND(AVG(site_risk_score), 1) AS avg_site_risk,
            ROUND(AVG(overall_risk_score), 1) AS avg_overall_risk,
            ROUND(AVG(ppe_compliance_rate), 1) AS avg_compliance,
            ROUND(AVG(compliance_score), 1) AS avg_regulatory_compliance,
            ROUND(AVG(insurance_risk_score), 1) AS avg_insurance_risk,
            COALESCE(SUM(ppe_violations_count), 0) AS total_violations,
            COALESCE(SUM(hazards_count), 0) AS total_hazards
        FROM assessments
        GROUP BY site_zone
        ORDER BY avg_overall_risk DESC;
    """).fetchall()
    zone_analytics = [dict(r) for r in zone_rows]

    compliance_rows = cur.execute("""
        SELECT
            cc.check_id,
            cc.assessment_id,
            p.project_name,
            cc.site_zone,
            cc.standard_code,
            cc.policy_name,
            cc.status,
            cc.severity,
            cc.findings,
            cc.recommendation,
            cc.due_date,
            cc.checked_at
        FROM compliance_checks cc
        JOIN projects p ON cc.project_id = p.project_id
        ORDER BY cc.check_id DESC
        LIMIT 60;
    """).fetchall()
    compliance_checks = [dict(r) for r in compliance_rows]

    insurance_rows = cur.execute("""
        SELECT
            ia.insurance_id,
            ia.assessment_id,
            p.project_name,
            ia.site_zone,
            ia.insurance_risk_score,
            ia.exposure_tier,
            ia.claim_probability,
            ia.estimated_exposure_usd,
            ia.premium_impact,
            ia.claim_readiness,
            ia.assessed_at
        FROM insurance_assessments ia
        JOIN projects p ON ia.project_id = p.project_id
        ORDER BY ia.insurance_id DESC
        LIMIT 40;
    """).fetchall()
    insurance_assessments = [dict(r) for r in insurance_rows]

    report_rows = cur.execute("""
        SELECT report_id, report_type, filename, created_at
        FROM generated_reports
        ORDER BY report_id DESC
        LIMIT 25;
    """).fetchall()
    generated_reports = [dict(r) for r in report_rows]

    alert_rows = cur.execute("""
        SELECT
            al.alert_id,
            al.assessment_id,
            p.project_name,
            al.site_zone,
            al.source_agent,
            al.alert_type,
            al.severity,
            al.message,
            al.status,
            al.created_at,
            al.resolved_at
        FROM alerts al
        JOIN projects p ON al.project_id = p.project_id
        ORDER BY
            CASE WHEN al.status = 'Open' THEN 0 ELSE 1 END,
            al.alert_id DESC
        LIMIT 60;
    """).fetchall()
    recent_alerts = [dict(r) for r in alert_rows]

    portfolio_intelligence = ConstructionRiskIntelligenceEngine.analyze_portfolio_intelligence(
        chronological_assessments,
        hazard_distribution,
        violation_distribution,
        compliance_checks,
        insurance_assessments,
    )

    conn.close()
    return {
        "kpis": kpis,
        "hazard_distribution": hazard_distribution,
        "violation_distribution": violation_distribution,
        "chronological_assessments": chronological_assessments,
        "recent_assessments": recent_assessments,
        "zone_analytics": zone_analytics,
        "compliance_checks": compliance_checks,
        "insurance_assessments": insurance_assessments,
        "generated_reports": generated_reports,
        "portfolio_intelligence": portfolio_intelligence,
        "recent_alerts": recent_alerts,
    }
