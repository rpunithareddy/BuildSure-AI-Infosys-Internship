class SafetyAgent:
    """
    Milestone 2 Agent: Safety Intelligence & Worker Protection.
    Evaluates detected workers, checks Hard Hat (Helmet) & High-Visibility Safety Vest
    compliance, records individual PPE violations, computes PPE compliance rate,
    and generates actionable safety alerts and recommendations.
    """

    def evaluate(self, vision_data, site_zone="General Construction Zone"):
        workers = vision_data["workers"]
        total_workers = len(workers)

        violations = []
        compliant_workers = 0

        for w in workers:
            if w["compliant"]:
                compliant_workers += 1
                continue

            if not w["has_helmet"]:
                violations.append({
                    "worker_label": w["worker_id"],
                    "violation_type": "Missing Hard Hat / Helmet",
                    "severity": "Critical",
                    "confidence": w["helmet_conf"],
                    "recommendation": f"Stop work for {w['worker_id']} immediately and issue an ANSI Z89.1 Type I/II hard hat.",
                })

            if not w["has_vest"]:
                violations.append({
                    "worker_label": w["worker_id"],
                    "violation_type": "Missing Safety Vest",
                    "severity": "High",
                    "confidence": w["vest_conf"],
                    "recommendation": f"Require {w['worker_id']} to wear an ANSI/ISEA 107 Class 2/3 high-visibility safety vest.",
                })

        non_compliant_workers = total_workers - compliant_workers

        if total_workers == 0:
            ppe_compliance_rate = 100.0
            safety_risk_score = 12.0
        else:
            ppe_compliance_rate = round((compliant_workers / float(total_workers)) * 100.0, 1)
            helmet_missing = sum(1 for v in violations if "Helmet" in v["violation_type"])
            vest_missing = sum(1 for v in violations if "Vest" in v["violation_type"])
            non_compliance_ratio = non_compliant_workers / float(total_workers)
            raw_risk = (
                non_compliance_ratio * 65.0
                + helmet_missing * 14.0
                + vest_missing * 9.0
            )
            safety_risk_score = round(min(100.0, max(8.0, raw_risk)), 1)

        alerts = []
        for v in violations:
            alerts.append({
                "source_agent": "Safety Agent (M2)",
                "alert_type": v["violation_type"],
                "severity": v["severity"],
                "message": (
                    f"[{site_zone}] Worker {v['worker_label']} detected with {v['violation_type']} "
                    f"(confidence {int(v['confidence'] * 100)}%)."
                ),
            })

        if total_workers == 0:
            summary = f"Safety Agent detected 0 workers in {site_zone}; area currently unmanned."
        elif len(violations) == 0:
            summary = (
                f"Safety Agent verified {total_workers} worker(s) in {site_zone}: "
                "100% compliant with hard hats and safety vests."
            )
        else:
            summary = (
                f"Safety Agent detected {len(violations)} PPE violation(s) across "
                f"{non_compliant_workers}/{total_workers} non-compliant worker(s) in {site_zone} "
                f"(PPE Compliance: {ppe_compliance_rate}%)."
            )

        return {
            "workers_detected": total_workers,
            "compliant_workers": compliant_workers,
            "non_compliant_workers": non_compliant_workers,
            "ppe_compliance_rate": ppe_compliance_rate,
            "safety_risk_score": safety_risk_score,
            "violations": violations,
            "alerts": alerts,
            "summary": summary,
        }
