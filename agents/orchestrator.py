import json
from agents.vision_detector import ConstructionVisionDetector
from agents.site_risk_agent import SiteRiskAgent
from agents.safety_agent import SafetyAgent
from agents.compliance_agent import ComplianceAgent
from agents.insurance_agent import InsuranceAgent
from agents.risk_intelligence_engine import ConstructionRiskIntelligenceEngine


class BuildSureOrchestrator:
    def __init__(self):
        self.detector = ConstructionVisionDetector()
        self.site_risk_agent = SiteRiskAgent()
        self.safety_agent = SafetyAgent()
        self.compliance_agent = ComplianceAgent()
        self.insurance_agent = InsuranceAgent()
        self.intelligence_engine = ConstructionRiskIntelligenceEngine()

    def run_assessment(
        self,
        image_path,
        annotated_output_path,
        project_id,
        site_zone,
        original_filename,
        annotated_filename,
        is_demo=0,
    ):
        vision_data = self.detector.analyze_image(image_path, annotated_output_path)
        m1_result = self.site_risk_agent.evaluate(vision_data, site_zone=site_zone)
        m2_result = self.safety_agent.evaluate(vision_data, site_zone=site_zone)
        m3_compliance = self.compliance_agent.evaluate(
            vision_data, m1_result, m2_result, site_zone=site_zone
        )
        m3_insurance = self.insurance_agent.evaluate(
            m1_result, m2_result, m3_compliance, site_zone=site_zone
        )
        m4_intel = self.intelligence_engine.consolidate(
            m1_result, m2_result, m3_compliance, m3_insurance, site_zone=site_zone
        )

        overall_risk_score = m4_intel["project_risk_score"]
        risk_level = self._classify_overall_risk(overall_risk_score)

        recommendations = []
        seen = set()
        for rec in m4_intel["exec_recommendations"]:
            if rec not in seen:
                seen.add(rec)
                recommendations.append({"source": "Risk Intelligence Engine (M4)", "text": rec})
        for v in m2_result["violations"]:
            rec = v["recommendation"]
            if rec not in seen:
                seen.add(rec)
                recommendations.append({"source": "Safety Agent (M2)", "text": rec})
        for h in m1_result["hazards"]:
            rec = h["recommendation"]
            if rec not in seen:
                seen.add(rec)
                recommendations.append({"source": "Site Risk Agent (M1)", "text": rec})
        for c in m3_compliance["checks"]:
            if c["status"] != "Compliant":
                rec = f"[{c['standard_code']}] {c['recommendation']}"
                if rec not in seen:
                    seen.add(rec)
                    recommendations.append({"source": "Compliance Agent (M3)", "text": rec})
        for rec in m3_insurance["recommendations"]:
            if rec not in seen:
                seen.add(rec)
                recommendations.append({"source": "Insurance Agent (M3)", "text": rec})

        combined_alerts = m2_result["alerts"] + m1_result["alerts"] + m3_compliance["alerts"]

        return {
            "project_id": int(project_id),
            "site_zone": site_zone,
            "original_filename": original_filename,
            "annotated_filename": annotated_filename,
            "vision_backend": vision_data["vision_backend"],
            "site_risk_score": m1_result["site_risk_score"],
            "safety_risk_score": m2_result["safety_risk_score"],
            "compliance_score": m3_compliance["compliance_score"],
            "insurance_risk_score": m3_insurance["insurance_risk_score"],
            "overall_risk_score": overall_risk_score,
            "incident_likelihood": m4_intel["incident_likelihood"],
            "health_status": m4_intel["health_status"],
            "risk_level": risk_level,
            "workers_detected": m2_result["workers_detected"],
            "compliant_workers": m2_result["compliant_workers"],
            "non_compliant_workers": m2_result["non_compliant_workers"],
            "ppe_compliance_rate": m2_result["ppe_compliance_rate"],
            "ppe_violations_count": len(m2_result["violations"]),
            "hazards_count": len(m1_result["hazards"]),
            "site_summary": m1_result["summary"],
            "safety_summary": m2_result["summary"],
            "compliance_summary": m3_compliance["summary"],
            "insurance_summary": m3_insurance["summary"],
            "intelligence_summary": m4_intel["summary"],
            "hazards": m1_result["hazards"],
            "violations": m2_result["violations"],
            "compliance_checks": m3_compliance["checks"],
            "insurance_assessment": m3_insurance,
            "recurring_patterns": m4_intel["recurring_patterns"],
            "alerts": combined_alerts,
            "workers": vision_data["workers"],
            "equipment": vision_data["equipment"],
            "site_metrics": vision_data["site_metrics"],
            "recommendations": recommendations,
            "recommendations_json": json.dumps(recommendations),
            "is_demo": int(is_demo),
        }

    @staticmethod
    def _classify_overall_risk(score):
        if score >= 75.0:
            return "Critical"
        if score >= 50.0:
            return "High"
        if score >= 28.0:
            return "Medium"
        return "Low"
