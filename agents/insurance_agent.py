class InsuranceAgent:
    """Milestone 3 Agent: Insurance Risk Assessment & Claims Intelligence."""

    def evaluate(self, m1_result, m2_result, m3_compliance, site_zone="General Construction Zone"):
        site_risk = m1_result["site_risk_score"]
        safety_risk = m2_result["safety_risk_score"]
        compliance_gap = 100.0 - m3_compliance["compliance_score"]
        violations_cnt = len(m2_result["violations"])
        high_hazards = sum(1 for h in m1_result["hazards"] if h["severity"] in ("High", "Critical"))

        raw_score = (
            site_risk * 0.35
            + safety_risk * 0.40
            + compliance_gap * 0.25
            + high_hazards * 3.5
        )
        insurance_risk_score = round(min(100.0, max(6.0, raw_score)), 1)

        if insurance_risk_score >= 75.0:
            exposure_tier = "Severe Exposure"
            claim_prob = round(min(68.0, 28.0 + (insurance_risk_score - 75.0) * 1.4), 1)
            est_exposure_usd = round(95000 + violations_cnt * 18500 + high_hazards * 24000, 2)
            premium_impact = "+18.5% Surcharge Risk"
            claim_readiness = "Action Required — Defensible Audit Gaps"
        elif insurance_risk_score >= 50.0:
            exposure_tier = "Elevated Exposure"
            claim_prob = round(14.0 + (insurance_risk_score - 50.0) * 0.55, 1)
            est_exposure_usd = round(42000 + violations_cnt * 11000 + high_hazards * 14500, 2)
            premium_impact = "+8.5% Renewal Loading"
            claim_readiness = "Conditional — Corrective Evidence Needed"
        elif insurance_risk_score >= 28.0:
            exposure_tier = "Moderate Exposure"
            claim_prob = round(5.5 + (insurance_risk_score - 28.0) * 0.38, 1)
            est_exposure_usd = round(14500 + violations_cnt * 4500 + high_hazards * 6000, 2)
            premium_impact = "Neutral (0.0% Base Rate)"
            claim_readiness = "Verified — Standard Underwriting Log"
        else:
            exposure_tier = "Low Exposure"
            claim_prob = round(max(1.5, insurance_risk_score * 0.19), 1)
            est_exposure_usd = round(4500 + high_hazards * 2000, 2)
            premium_impact = "-6.0% Safety Credit Eligible"
            claim_readiness = "Audit-Ready — Full Evidentiary Trail"

        recommendations = [
            (
                f"Attach timestamped remediation photos for {site_zone} to preserve carrier defensibility."
                if insurance_risk_score >= 50.0
                else f"Archive annotated inspection record in carrier loss-control dossier for {site_zone}."
            )
        ]

        summary = (
            f"Insurance Agent rated {site_zone} at {insurance_risk_score}/100 ({exposure_tier}) | "
            f"30-Day Claim Likelihood: {claim_prob}% | Est. Liability Exposure: ${est_exposure_usd:,.0f}."
        )

        return {
            "insurance_risk_score": insurance_risk_score,
            "exposure_tier": exposure_tier,
            "claim_probability": claim_prob,
            "estimated_exposure_usd": est_exposure_usd,
            "premium_impact": premium_impact,
            "claim_readiness": claim_readiness,
            "recommendations": recommendations,
            "summary": summary,
        }
