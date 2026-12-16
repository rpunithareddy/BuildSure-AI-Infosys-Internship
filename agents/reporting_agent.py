import os
from datetime import datetime


class ReportingAgent:
    """Milestone 4 Agent: Automated Documentation & Executive Reporting."""

    def generate_report(self, report_type, analytics, projects, reports_dir):
        os.makedirs(reports_dir, exist_ok=True)
        now = datetime.now()
        stamp = now.strftime("%Y%m%d_%H%M%S")
        safe_type = report_type.lower().replace(" ", "_")
        filename = f"BuildSureAI_{safe_type}_Report_{stamp}.txt"
        filepath = os.path.join(reports_dir, filename)

        k = analytics["kpis"]
        intel = analytics["portfolio_intelligence"]
        assessments = analytics["recent_assessments"]
        alerts = analytics["recent_alerts"]
        compliance_logs = analytics["compliance_checks"]
        insurance_logs = analytics["insurance_assessments"]

        lines = [
            "=" * 78,
            f"BUILDSURE AI - {report_type.upper()} REPORT (MILESTONES 1-4)",
            "=" * 78,
            f"Generated At       : {now.strftime('%Y-%m-%d %H:%M:%S')}",
            f"Active Projects    : {len(projects)}",
            f"Total Assessments  : {k['total_assessments']}",
            f"Portfolio Health   : {intel['portfolio_health']}",
            "-" * 78,
            "1. EXECUTIVE RISK & INTELLIGENCE SUMMARY (MILESTONES 1-4)",
            "-" * 78,
            f"  * Overall Project Risk Score : {k['avg_overall_risk']} / 100",
            f"  * Site Risk Score (M1)       : {k['avg_site_risk']} / 100 ({k['total_hazards']} site hazards)",
            f"  * PPE Compliance Rate (M2)   : {k['avg_ppe_compliance']}% ({k['total_violations']} violations across {k['total_workers']} workers)",
            f"  * Regulatory Compliance (M3) : {intel['avg_compliance_score']}%",
            f"  * Insurance Risk Score (M3)  : {intel['avg_insurance_score']} / 100 (Est. Exposure: ${intel['total_exposure_usd']:,.2f})",
            f"  * Predicted Incident Rate    : {intel['predicted_incident_rate']}%",
            f"  * Open Safety/Policy Alerts  : {k['open_alerts']}",
            "",
            "2. RECURRING RISK PATTERNS & PRIORITY ACTIONS (M4 ENGINE)",
            "-" * 78,
        ]
        for p in intel["top_recurring_patterns"]:
            lines.append(f"  - {p['pattern']} : {p['occurrences']} occurrence(s)")
        for act in intel["priority_actions"]:
            lines.append(f"  -> Action: {act}")

        lines.extend(["", "3. REGULATORY COMPLIANCE & INSURANCE AUDIT TRAIL (M3)", "-" * 78])
        for c in compliance_logs[:12]:
            lines.append(f"  [{c['status']}] {c['standard_code']} | {c['site_zone']} | Due: {c['due_date']} - {c['findings']}")
        for ins in insurance_logs[:8]:
            lines.append(
                f"  Assessment #{ins['assessment_id']} ({ins['site_zone']}): Score {ins['insurance_risk_score']}/100 "
                f"[{ins['exposure_tier']}] | Claim Prob: {ins['claim_probability']}% | Exposure: ${ins['estimated_exposure_usd']:,.2f}"
            )

        lines.extend(["", "4. RECENT SITE & SAFETY INSPECTIONS (M1 & M2)", "-" * 78])
        for a in assessments[:10]:
            lines.append(
                f"  #{a['assessment_id']} | {a['created_at']} | {a['project_name']} ({a['site_zone']}) | "
                f"Overall Risk: {a['overall_risk_score']}/100 ({a['risk_level']}) | PPE: {a['ppe_compliance_rate']}%"
            )

        lines.extend(["", "5. OPEN ALERTS LOG", "-" * 78])
        open_alerts = [al for al in alerts if al["status"] == "Open"]
        for al in open_alerts[:12]:
            lines.append(f"  [{al['severity']}] {al['source_agent']} | {al['alert_type']} - {al['message']}")

        lines.extend(["", "=" * 78, "END OF BUILDSURE AI AUDIT REPORT", "=" * 78])
        report_text = chr(10).join(lines)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(report_text)

        return {
            "report_type": report_type,
            "filename": filename,
            "filepath": filepath,
            "preview_text": report_text,
            "created_at": now.strftime("%Y-%m-%d %H:%M:%S"),
        }
