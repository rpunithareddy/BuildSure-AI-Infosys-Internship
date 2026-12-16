from datetime import datetime, timedelta


class ComplianceAgent:
    """Milestone 3 Agent: Regulatory Compliance Validation (OSHA 1926 & IS Standards)."""

    def evaluate(self, vision_data, m1_result, m2_result, site_zone="General Construction Zone"):
        workers = vision_data["workers"]
        metrics = vision_data["site_metrics"]
        hazards = m1_result["hazards"]
        violations = m2_result["violations"]

        today = datetime.now()
        urgent_due = (today + timedelta(days=1)).strftime("%Y-%m-%d")
        routine_due = (today + timedelta(days=7)).strftime("%Y-%m-%d")

        checks = []

        missing_helmets = [v for v in violations if "Helmet" in v["violation_type"]]
        checks.append({
            "standard_code": "OSHA 1926.100 / IS 2925",
            "policy_name": "Head Protection & Hard Hat Mandate",
            "status": "Non-Compliant" if missing_helmets else "Compliant",
            "severity": "Critical" if missing_helmets else "Low",
            "findings": (
                f"{len(missing_helmets)} worker(s) without certified hard hats in {site_zone}."
                if missing_helmets
                else f"All {len(workers)} worker(s) verified with head protection."
            ),
            "recommendation": (
                "Immediate stop-work corrective action; issue ANSI/IS-certified hard hats."
                if missing_helmets
                else "Maintain daily pre-shift PPE sign-off logs."
            ),
            "due_date": urgent_due if missing_helmets else routine_due,
        })

        missing_vests = [v for v in violations if "Vest" in v["violation_type"]]
        checks.append({
            "standard_code": "OSHA 1926.201 / ANSI 107",
            "policy_name": "High-Visibility Safety Vest Requirement",
            "status": "Non-Compliant" if missing_vests else "Compliant",
            "severity": "High" if missing_vests else "Low",
            "findings": (
                f"{len(missing_vests)} worker(s) missing high-visibility safety vest in {site_zone}."
                if missing_vests
                else "High-visibility apparel verified across active personnel."
            ),
            "recommendation": (
                "Issue ANSI/ISEA 107 Class 2/3 reflective vests before re-entry."
                if missing_vests
                else "Continue periodic visibility checks near haul routes."
            ),
            "due_date": urgent_due if missing_vests else routine_due,
        })

        structural_hazards = [
            h for h in hazards
            if h["category"] in ("Excavation Risks", "Falling Objects", "Unsafe Site Conditions")
            and h["severity"] in ("Medium", "High", "Critical")
        ]
        checks.append({
            "standard_code": "OSHA 1926.25 / IS 3764",
            "policy_name": "Excavation Shoring, Guardrails & Site Housekeeping",
            "status": "Review Required" if structural_hazards else "Compliant",
            "severity": (
                "High" if any(h["severity"] == "High" for h in structural_hazards)
                else ("Medium" if structural_hazards else "Low")
            ),
            "findings": (
                "; ".join(h["hazard_title"] for h in structural_hazards)
                if structural_hazards
                else "Work zone housekeeping and perimeter conditions within normal thresholds."
            ),
            "recommendation": (
                "Complete competent-person trench/scaffold inspection and verify perimeter barriers."
                if structural_hazards
                else "Retain weekly competent-person inspection checklist."
            ),
            "due_date": urgent_due if structural_hazards else routine_due,
        })

        low_light = metrics["mean_brightness"] < 82.0
        checks.append({
            "standard_code": "OSHA 1926.56",
            "policy_name": "Minimum Construction Area Illumination",
            "status": "Non-Compliant" if low_light else "Compliant",
            "severity": "High" if low_light else "Low",
            "findings": (
                f"Ambient luminance ({metrics['mean_brightness']}/255) below safe visibility threshold."
                if low_light
                else f"Adequate ambient lighting measured ({metrics['mean_brightness']}/255)."
            ),
            "recommendation": (
                "Deploy portable LED floodlighting to meet safe illumination standards."
                if low_light
                else "Maintain lighting fixture inspection log."
            ),
            "due_date": urgent_due if low_light else routine_due,
        })

        equip_breach = metrics["equipment_count"] > 0 and metrics["close_proximity_count"] > 0
        equip_review = metrics["equipment_count"] > 0 and not equip_breach
        checks.append({
            "standard_code": "OSHA 1926.600 / 1926.1400",
            "policy_name": "Heavy Machinery Swing-Radius Exclusion Zone",
            "status": "Non-Compliant" if equip_breach else ("Review Required" if equip_review else "Compliant"),
            "severity": "Critical" if equip_breach else ("Medium" if equip_review else "Low"),
            "findings": (
                f"{metrics['close_proximity_count']} worker(s) detected inside active equipment swing radius."
                if equip_breach
                else (
                    f"{metrics['equipment_count']} heavy equipment unit(s) active; buffer zone maintained."
                    if equip_review
                    else "No unguarded heavy machinery encroachment detected."
                )
            ),
            "recommendation": (
                "Erect physical swing-radius barricades and enforce spotter-controlled entry."
                if equip_breach
                else "Log daily pre-operation machinery brake/alarm inspection."
            ),
            "due_date": urgent_due if equip_breach else routine_due,
        })

        points = sum(1.0 if c["status"] == "Compliant" else (0.5 if c["status"] == "Review Required" else 0.0) for c in checks)
        compliance_score = round((points / float(len(checks))) * 100.0, 1)
        non_compliant_count = sum(1 for c in checks if c["status"] == "Non-Compliant")
        review_count = sum(1 for c in checks if c["status"] == "Review Required")

        alerts = [
            {
                "source_agent": "Compliance Agent (M3)",
                "alert_type": f"Policy Breach: {c['standard_code']}",
                "severity": c["severity"],
                "message": f"[{site_zone}] {c['policy_name']} — {c['findings']} (Due: {c['due_date']})",
            }
            for c in checks if c["status"] == "Non-Compliant"
        ]

        summary = (
            f"Compliance Agent audited {len(checks)} OSHA/IS standards in {site_zone}: "
            f"Compliance Score {compliance_score}% ({non_compliant_count} non-compliant, {review_count} review required)."
        )

        return {
            "compliance_score": compliance_score,
            "non_compliant_count": non_compliant_count,
            "review_required_count": review_count,
            "checks": checks,
            "alerts": alerts,
            "summary": summary,
        }
