class ConstructionRiskIntelligenceEngine:
    """Milestone 4 Engine: Consolidates M1-M4 agents into unified project risk & incident intelligence."""

    def consolidate(self, m1_result, m2_result, m3_compliance, m3_insurance, site_zone="General Construction Zone"):
        site_risk = m1_result["site_risk_score"]
        safety_risk = m2_result["safety_risk_score"]
        compliance_risk = round(100.0 - m3_compliance["compliance_score"], 1)
        insurance_risk = m3_insurance["insurance_risk_score"]

        project_risk_score = round(
            min(100.0, max(5.0, site_risk * 0.28 + safety_risk * 0.34 + compliance_risk * 0.20 + insurance_risk * 0.18)),
            1,
        )
        incident_likelihood = round(
            min(
                92.0,
                max(
                    4.0,
                    project_risk_score * 0.62
                    + len(m2_result["violations"]) * 5.5
                    + sum(1 for h in m1_result["hazards"] if h["severity"] in ("High", "Critical")) * 6.0,
                ),
            ),
            1,
        )

        if project_risk_score >= 75.0:
            health_status = "Critical Intervention Required"
        elif project_risk_score >= 50.0:
            health_status = "Elevated Risk — Supervisor Hold"
        elif project_risk_score >= 28.0:
            health_status = "Moderate Risk — Active Monitoring"
        else:
            health_status = "Healthy & Audit-Ready"

        patterns = []
        if any("Helmet" in v["violation_type"] for v in m2_result["violations"]):
            patterns.append("Recurring Head-Protection Non-Compliance")
        if any("Vest" in v["violation_type"] for v in m2_result["violations"]):
            patterns.append("High-Visibility Apparel Deficit")
        if any(h["category"] == "Equipment Hazards" for h in m1_result["hazards"]):
            patterns.append("Heavy Machinery Proximity Exposure")
        if any(h["category"] == "Excavation Risks" for h in m1_result["hazards"]):
            patterns.append("Open Trench / Earthwork Perimeter Risk")
        if any(h["category"] == "Environmental Hazards" for h in m1_result["hazards"]):
            patterns.append("Low-Visibility / Environmental Stress")
        if not patterns:
            patterns.append("Nominal Operating Baseline — No Recurring Anomaly")

        exec_recommendations = []
        if project_risk_score >= 50.0:
            exec_recommendations.append(
                f"Issue immediate Zone Hold in {site_zone} until PPE violations ({len(m2_result['violations'])}) and non-compliant OSHA checks ({m3_compliance['non_compliant_count']}) are closed."
            )
        exec_recommendations.append(f"Prioritize supervisory focus on: {', '.join(patterns[:2])}.")

        summary = (
            f"Risk Intelligence Engine (M4): Project Risk {project_risk_score}/100 | "
            f"Incident Likelihood {incident_likelihood}% | Status: {health_status}."
        )

        return {
            "project_risk_score": project_risk_score,
            "incident_likelihood": incident_likelihood,
            "health_status": health_status,
            "recurring_patterns": patterns,
            "exec_recommendations": exec_recommendations,
            "summary": summary,
        }

    @staticmethod
    def analyze_portfolio_intelligence(assessments, hazards, violations, compliance_rows, insurance_rows):
        if not assessments:
            return {
                "portfolio_risk_score": 0.0,
                "predicted_incident_rate": 0.0,
                "portfolio_health": "Awaiting First Inspection",
                "avg_compliance_score": 0.0,
                "avg_insurance_score": 0.0,
                "total_exposure_usd": 0.0,
                "top_recurring_patterns": [],
                "priority_actions": ["Run a site inspection or illustrative demo scans to initialize M1–M4 intelligence."],
            }

        n = float(len(assessments))
        avg_overall = round(sum(a["overall_risk_score"] for a in assessments) / n, 1)
        avg_compliance = round(sum(a.get("compliance_score", 100.0) for a in assessments) / n, 1)
        avg_insurance = round(sum(a.get("insurance_risk_score", 0.0) for a in assessments) / n, 1)
        avg_incident_prob = round(sum(a.get("incident_likelihood", 0.0) for a in assessments) / n, 1)
        total_exposure = round(sum(ins.get("estimated_exposure_usd", 0.0) for ins in insurance_rows), 2)

        if avg_overall >= 70.0:
            health = "Critical — Portfolio Stand-Down Advised"
        elif avg_overall >= 48.0:
            health = "Elevated Risk — Targeted Audits Required"
        elif avg_overall >= 26.0:
            health = "Controlled — Routine Field Governance"
        else:
            health = "Healthy & Audit-Ready"

        pattern_counts = {}
        for v in violations:
            key = f"PPE: {v['violation_type']}"
            pattern_counts[key] = pattern_counts.get(key, 0) + v["count"]
        for h in hazards:
            key = f"Hazard: {h['category']}"
            pattern_counts[key] = pattern_counts.get(key, 0) + h["count"]

        sorted_patterns = sorted(pattern_counts.items(), key=lambda kv: kv[1], reverse=True)
        top_patterns = [{"pattern": k, "occurrences": v} for k, v in sorted_patterns[:5]]

        actions = []
        if top_patterns:
            actions.append(f"Address top recurring risk driver '{top_patterns[0]['pattern']}' ({top_patterns[0]['occurrences']} occurrences).")
        if avg_compliance < 85.0:
            actions.append(f"Raise portfolio OSHA/IS compliance score from {avg_compliance}% to >=90% before next insurance audit.")
        if not actions:
            actions.append("Maintain current PPE and zone inspection cadence across all active projects.")

        return {
            "portfolio_risk_score": avg_overall,
            "predicted_incident_rate": avg_incident_prob,
            "portfolio_health": health,
            "avg_compliance_score": avg_compliance,
            "avg_insurance_score": avg_insurance,
            "total_exposure_usd": total_exposure,
            "top_recurring_patterns": top_patterns,
            "priority_actions": actions,
        }
