class SiteRiskAgent:
    """
    Milestone 1 Agent: Site Risk Monitoring & Hazard Detection.
    Evaluates computer vision metrics for equipment hazards, environmental risks,
    excavation exposure, falling-object structural density, and unsafe site conditions.
    """

    def evaluate(self, vision_data, site_zone="General Construction Zone"):
        metrics = vision_data["site_metrics"]
        equipment = vision_data["equipment"]
        workers = vision_data["workers"]

        hazards = []
        score = 18.0  # Baseline operational construction site risk

        # 1. Equipment Hazards & Machinery Proximity
        if metrics["equipment_count"] > 0:
            if metrics["close_proximity_count"] > 0:
                score += 24.0
                hazards.append({
                    "category": "Equipment Hazards",
                    "hazard_title": "Worker-Machinery Swing Zone Proximity",
                    "severity": "High",
                    "confidence": 0.84,
                    "description": (
                        f"Detected {metrics['equipment_count']} active equipment unit(s) with "
                        f"{metrics['close_proximity_count']} worker(s) inside immediate operating radius in {site_zone}."
                    ),
                    "recommendation": "Establish physical exclusion barriers and assign a dedicated spotter around active machinery.",
                })
            else:
                score += 12.0
                hazards.append({
                    "category": "Equipment Hazards",
                    "hazard_title": "Active Heavy Machinery Operation",
                    "severity": "Medium",
                    "confidence": 0.80,
                    "description": f"Detected {metrics['equipment_count']} heavy equipment unit(s) operating in {site_zone}.",
                    "recommendation": "Verify audible backup alarms, blind-spot mirrors, and marked haul routes.",
                })

        # 2. Environmental Risks (Low Visibility / Lighting / Dust & Haze)
        if metrics["mean_brightness"] < 82.0:
            score += 18.0
            hazards.append({
                "category": "Environmental Hazards",
                "hazard_title": "Low Ambient Visibility / Inadequate Site Lighting",
                "severity": "High",
                "confidence": 0.86,
                "description": f"Mean frame luminance measured at {metrics['mean_brightness']}/255, impairing hazard perception.",
                "recommendation": "Deploy portable LED floodlight towers and require reflective Class-3 high-visibility gear.",
            })
        elif metrics["dust_haze_ratio"] > 0.42 and metrics["contrast_std"] < 46.0:
            score += 15.0
            hazards.append({
                "category": "Environmental Hazards",
                "hazard_title": "Elevated Airborne Dust / Reduced Visual Contrast",
                "severity": "Medium",
                "confidence": 0.78,
                "description": (
                    f"Low-saturation haze ratio ({metrics['dust_haze_ratio']*100:.1f}%) with reduced contrast "
                    f"({metrics['contrast_std']}) indicates airborne particulates or glare."
                ),
                "recommendation": "Activate water-mist dust suppression and issue ANSI Z87.1 protective eyewear.",
            })

        # 3. Excavation & Earthwork Risks
        if metrics["excavation_ratio"] > 0.24:
            sev = "High" if metrics["excavation_ratio"] > 0.36 else "Medium"
            score += 17.0 if sev == "High" else 11.0
            hazards.append({
                "category": "Excavation Risks",
                "hazard_title": "Exposed Earthwork / Open Trench Perimeter",
                "severity": sev,
                "confidence": 0.79,
                "description": (
                    f"Earthwork and trench surface coverage estimated at {metrics['excavation_ratio']*100:.1f}% "
                    f"of inspected frame in {site_zone}."
                ),
                "recommendation": "Inspect trench shoring/sloping, keep spoil piles >= 2 ft from edge, and verify perimeter guardrails.",
            })

        # 4. Falling Objects / Overhead Structural & Scaffolding Density
        if metrics["edge_density"] > 0.145:
            sev = "High" if metrics["edge_density"] > 0.19 else "Medium"
            score += 16.0 if sev == "High" else 10.0
            hazards.append({
                "category": "Falling Objects",
                "hazard_title": "Dense Overhead Scaffolding / Elevated Work Exposure",
                "severity": sev,
                "confidence": 0.77,
                "description": (
                    f"High structural edge density ({metrics['edge_density']*100:.1f}%) indicates dense scaffolding, "
                    "rebar, or overhead rigging zones."
                ),
                "recommendation": "Install toe-boards, debris netting, and tool tethers on all elevated platforms.",
            })

        # 5. Unsafe Site Conditions (Restricted Warning Markers / Crowding)
        if metrics["hazard_marker_ratio"] > 0.035 or len(workers) >= 5:
            score += 12.0
            hazards.append({
                "category": "Unsafe Site Conditions",
                "hazard_title": "Congested Active Work Zone / Red-Zone Barrier Alert",
                "severity": "Medium",
                "confidence": 0.81,
                "description": (
                    f"Detected {len(workers)} personnel and red hazard boundary indicators "
                    f"({metrics['hazard_marker_ratio']*100:.2f}% frame share) in {site_zone}."
                ),
                "recommendation": "Audit housekeeping walkways, enforce access permits, and stagger trade crew schedules.",
            })

        # Guarantee at least one baseline inspection record when site is clear
        if not hazards:
            hazards.append({
                "category": "Unsafe Site Conditions",
                "hazard_title": "Routine Site Condition Baseline Check",
                "severity": "Low",
                "confidence": 0.82,
                "description": f"No acute structural, lighting, or unguarded machinery anomalies detected in {site_zone}.",
                "recommendation": "Maintain standard daily toolbox talks and perimeter housekeeping checks.",
            })

        site_risk_score = round(min(100.0, max(5.0, score)), 1)
        site_risk_level = self._classify_risk(site_risk_score)

        alerts = []
        for h in hazards:
            if h["severity"] in ("High", "Critical"):
                alerts.append({
                    "source_agent": "Site Risk Agent (M1)",
                    "alert_type": h["hazard_title"],
                    "severity": h["severity"],
                    "message": f"[{site_zone}] {h['description']}",
                })

        summary = (
            f"Site Risk Agent identified {len(hazards)} site condition item(s) in {site_zone} "
            f"with a Site Risk Score of {site_risk_score}/100 ({site_risk_level})."
        )

        return {
            "site_risk_score": site_risk_score,
            "site_risk_level": site_risk_level,
            "hazards": hazards,
            "alerts": alerts,
            "summary": summary,
        }

    @staticmethod
    def _classify_risk(score):
        if score >= 75.0:
            return "Critical"
        if score >= 50.0:
            return "High"
        if score >= 28.0:
            return "Medium"
        return "Low"
