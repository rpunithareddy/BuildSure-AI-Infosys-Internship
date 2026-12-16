import os
import cv2
import numpy as np
from config import Config


class ConstructionVisionDetector:
    """
    Computer Vision Detector for BuildSure AI (Milestones 1 & 2).
    Detects workers, heavy machinery, and PPE (Hard Hats / Helmets and Safety Vests),
    renders tight primary + sub-component bounding boxes on the annotated image,
    and extracts structural/environmental metrics for the Site Risk Agent.
    """

    COCO_PERSON_CLASS = 0
    COCO_EQUIPMENT_CLASSES = {
        2: "Site Vehicle / Car",
        5: "Heavy Bus / Transport",
        7: "Heavy Construction Truck",
    }

    def __init__(self):
        self.yolo_model = None
        self.ppe_model = None
        self.backend_label = "OpenCV CV + HSV/Structural Analyzer"
        self._load_models()

    def _load_models(self):
        try:
            from ultralytics import YOLO

            if os.path.exists(Config.YOLO_PPE_WEIGHTS):
                self.ppe_model = YOLO(Config.YOLO_PPE_WEIGHTS)
                self.backend_label = "YOLOv8 PPE + OpenCV Hybrid"
            elif os.path.exists(Config.YOLO_PERSON_WEIGHTS):
                self.yolo_model = YOLO(Config.YOLO_PERSON_WEIGHTS)
                self.backend_label = "YOLOv8n + OpenCV PPE Verification"
        except Exception:
            self.yolo_model = None
            self.ppe_model = None
            self.backend_label = "OpenCV CV + HSV/Structural Analyzer"

    def analyze_image(self, image_path, annotated_output_path):
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Unable to read image file: {image_path}")

        h, w = img.shape[:2]
        annotated = img.copy()

        # 1. Detect workers and heavy machinery with tight bounding boxes
        workers, equipment_boxes = self._detect_entities(img)

        # 2. Verify PPE (Hard Hat / Helmet & High-Visibility Vest) for each detected worker
        evaluated_workers = []
        for idx, bbox in enumerate(workers, start=1):
            x1, y1, x2, y2, conf = bbox
            ppe_status = self._verify_worker_ppe(img, (x1, y1, x2, y2))
            worker_record = {
                "worker_id": f"W-{idx:02d}",
                "bbox": [int(x1), int(y1), int(x2), int(y2)],
                "head_bbox": ppe_status["head_bbox"],
                "torso_bbox": ppe_status["torso_bbox"],
                "confidence": round(float(conf), 2),
                "has_helmet": ppe_status["has_helmet"],
                "helmet_conf": ppe_status["helmet_conf"],
                "has_vest": ppe_status["has_vest"],
                "vest_conf": ppe_status["vest_conf"],
                "compliant": ppe_status["has_helmet"] and ppe_status["has_vest"],
            }
            evaluated_workers.append(worker_record)
            self._draw_worker_box(annotated, worker_record)

        # 3. Analyze environmental, structural & equipment cues (Milestone 1)
        site_metrics = self._analyze_site_conditions(img, equipment_boxes, evaluated_workers)
        for eq in equipment_boxes:
            ex1, ey1, ex2, ey2, label, econf = eq
            eq_color = (0, 140, 255)  # BGR Amber-Orange
            cv2.rectangle(annotated, (ex1, ey1), (ex2, ey2), eq_color, 3)
            eq_tag = f"{label} ({int(econf * 100)}%)"
            (tw, th), _ = cv2.getTextSize(eq_tag, cv2.FONT_HERSHEY_SIMPLEX, 0.52, 2)
            tag_y = max(th + 10, ey1)
            cv2.rectangle(annotated, (ex1, tag_y - th - 8), (ex1 + tw + 10, tag_y), eq_color, -1)
            cv2.putText(
                annotated,
                eq_tag,
                (ex1 + 5, tag_y - 4),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.52,
                (255, 255, 255),
                2,
                cv2.LINE_AA,
            )

        # Draw top HUD banner on annotated image
        overlay = annotated.copy()
        cv2.rectangle(overlay, (0, 0), (w, 36), (15, 23, 42), -1)
        cv2.addWeighted(overlay, 0.82, annotated, 0.18, 0, annotated)
        hud_text = (
            f"BuildSure AI | Workers: {len(evaluated_workers)} | "
            f"PPE Compliant: {sum(1 for wk in evaluated_workers if wk['compliant'])} | "
            f"Equipment: {len(equipment_boxes)} | {self.backend_label}"
        )
        cv2.putText(
            annotated,
            hud_text,
            (12, 24),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

        os.makedirs(os.path.dirname(annotated_output_path), exist_ok=True)
        ok = cv2.imwrite(annotated_output_path, annotated)
        if not ok:
            raise IOError(f"Failed to write annotated image to {annotated_output_path}")

        return {
            "image_width": w,
            "image_height": h,
            "vision_backend": self.backend_label,
            "workers": evaluated_workers,
            "equipment": [
                {
                    "bbox": [int(e[0]), int(e[1]), int(e[2]), int(e[3])],
                    "label": e[4],
                    "confidence": round(float(e[5]), 2),
                }
                for e in equipment_boxes
            ],
            "site_metrics": site_metrics,
        }

    def _detect_entities(self, img):
        h, w = img.shape[:2]
        workers = []
        equipment = []

        # Path A: Ultralytics YOLOv8 model if loaded
        active_model = self.ppe_model or self.yolo_model
        if active_model is not None:
            try:
                results = active_model(img, verbose=False, conf=0.30)
                for r in results:
                    if r.boxes is None:
                        continue
                    for box in r.boxes:
                        cls_id = int(box.cls[0].item())
                        conf = float(box.conf[0].item())
                        x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
                        if cls_id == self.COCO_PERSON_CLASS:
                            workers.append((x1, y1, x2, y2, conf))
                        elif cls_id in self.COCO_EQUIPMENT_CLASSES:
                            equipment.append(
                                (x1, y1, x2, y2, self.COCO_EQUIPMENT_CLASSES[cls_id], conf)
                            )
                if workers or equipment:
                    workers = self._suppress_duplicate_boxes(workers)
                    return sorted(workers, key=lambda b: b[0]), equipment
            except Exception:
                pass

        # Path B: OpenCV HOG Pedestrian Detector (with inner-margin trimming) + Workwear/PPE Cluster Detector
        hog = cv2.HOGDescriptor()
        hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
        scale_w = min(w, 800)
        scale = scale_w / float(w)
        resized = cv2.resize(img, (scale_w, int(h * scale)))
        rects, weights = hog.detectMultiScale(
            resized, winStride=(8, 8), padding=(8, 8), scale=1.05
        )
        raw_boxes = []
        for (rx, ry, rw, rh), wt in zip(rects, weights):
            if float(wt) < 0.40:
                continue
            # OpenCV HOG windows include ~16% background padding around the person; trim to tight person bounds
            pad_x = int(rw * 0.16)
            pad_y_top = int(rh * 0.11)
            pad_y_bot = int(rh * 0.10)
            x1 = max(0, int((rx + pad_x) / scale))
            y1 = max(0, int((ry + pad_y_top) / scale))
            x2 = min(w - 1, int((rx + rw - pad_x) / scale))
            y2 = min(h - 1, int((ry + rh - pad_y_bot) / scale))
            if (x2 - x1) >= 24 and (y2 - y1) >= 55:
                raw_boxes.append((x1, y1, x2, y2, min(0.95, float(wt))))

        # Supplement with vertical human-silhouette / PPE-cluster localization for workers missed by HOG
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        mask_hi_vis = cv2.inRange(hsv, np.array([16, 115, 125]), np.array([38, 255, 255]))
        mask_orange = cv2.inRange(hsv, np.array([4, 125, 125]), np.array([15, 255, 255]))
        mask_workwear = cv2.inRange(hsv, np.array([95, 70, 55]), np.array([130, 255, 230]))
        combined = cv2.bitwise_or(cv2.bitwise_or(mask_hi_vis, mask_orange), mask_workwear)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 17))
        closed = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in contours:
            cx, cy, cw, ch = cv2.boundingRect(cnt)
            area = cw * ch
            if area < (w * h * 0.008) or area > (w * h * 0.40):
                continue
            aspect = ch / float(max(cw, 1))
            if 1.15 <= aspect <= 4.2:
                # Expand torso/clothing cluster upward for head/helmet and downward for legs
                head_pad = int(ch * 0.34)
                leg_pad = int(ch * 0.35)
                wx1 = max(0, cx - int(cw * 0.14))
                wy1 = max(0, cy - head_pad)
                wx2 = min(w - 1, cx + cw + int(cw * 0.14))
                wy2 = min(h - 1, cy + ch + leg_pad)
                raw_boxes.append((wx1, wy1, wx2, wy2, 0.74))

        workers = self._suppress_duplicate_boxes(raw_boxes)
        workers = sorted(workers, key=lambda b: b[0])  # Order left-to-right (W-01, W-02, ...)

        # Detect heavy yellow/amber construction machinery blobs (excavators, cranes, loaders)
        machinery_mask = cv2.inRange(hsv, np.array([16, 130, 110]), np.array([32, 255, 255]))
        m_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (19, 19))
        m_closed = cv2.morphologyEx(machinery_mask, cv2.MORPH_CLOSE, m_kernel)
        m_contours, _ = cv2.findContours(m_closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in m_contours:
            mx, my, mw, mh = cv2.boundingRect(cnt)
            m_area = mw * mh
            if m_area >= (w * h * 0.045) and (mw / float(max(mh, 1))) >= 0.85:
                overlaps_worker = any(
                    self._compute_iou((mx, my, mx + mw, my + mh), wb[:4]) > 0.35
                    for wb in workers
                )
                if not overlaps_worker:
                    equipment.append(
                        (mx, my, mx + mw, my + mh, "Heavy Machinery / Equipment", 0.81)
                    )

        return workers, equipment

    def _verify_worker_ppe(self, img, bbox):
        x1, y1, x2, y2 = bbox
        bh = max(1, y2 - y1)
        bw = max(1, x2 - x1)

        # Head ROI: top 24% of tight worker bounding box
        head_y1 = max(0, y1)
        head_y2 = max(head_y1 + 6, y1 + int(bh * 0.24))
        head_x1 = max(0, x1 + int(bw * 0.12))
        head_x2 = max(head_x1 + 6, x2 - int(bw * 0.12))
        head_roi = img[head_y1:head_y2, head_x1:head_x2]

        # Torso ROI: 24% to 64% of tight worker bounding box
        torso_y1 = head_y2
        torso_y2 = max(torso_y1 + 6, y1 + int(bh * 0.64))
        torso_x1 = max(0, x1 + int(bw * 0.08))
        torso_x2 = max(torso_x1 + 6, x2 - int(bw * 0.08))
        torso_roi = img[torso_y1:torso_y2, torso_x1:torso_x2]

        has_helmet, helmet_conf = self._check_helmet_roi(head_roi)
        has_vest, vest_conf = self._check_vest_roi(torso_roi)

        return {
            "head_bbox": [int(head_x1), int(head_y1), int(head_x2), int(head_y2)],
            "torso_bbox": [int(torso_x1), int(torso_y1), int(torso_x2), int(torso_y2)],
            "has_helmet": has_helmet,
            "helmet_conf": helmet_conf,
            "has_vest": has_vest,
            "vest_conf": vest_conf,
        }

    def _check_helmet_roi(self, roi):
        if roi is None or roi.size == 0:
            return False, 0.50
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        total_px = float(roi.shape[0] * roi.shape[1])

        # Hard hat colors: safety yellow, orange, pure bright white, safety blue
        yellow = cv2.inRange(hsv, np.array([18, 110, 120]), np.array([36, 255, 255]))
        orange = cv2.inRange(hsv, np.array([4, 120, 120]), np.array([17, 255, 255]))
        white = cv2.inRange(hsv, np.array([0, 0, 225]), np.array([180, 25, 255]))
        blue = cv2.inRange(hsv, np.array([95, 110, 100]), np.array([128, 255, 255]))

        helmet_mask = cv2.bitwise_or(
            cv2.bitwise_or(yellow, orange), cv2.bitwise_or(white, blue)
        )
        ratio = cv2.countNonZero(helmet_mask) / total_px
        has_helmet = ratio >= 0.14
        conf = (
            min(0.96, round(0.58 + ratio * 1.1, 2))
            if has_helmet
            else min(0.92, round(0.64 + (0.14 - ratio) * 1.5, 2))
        )
        return has_helmet, conf

    def _check_vest_roi(self, roi):
        if roi is None or roi.size == 0:
            return False, 0.50
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        total_px = float(roi.shape[0] * roi.shape[1])

        neon_yellow = cv2.inRange(hsv, np.array([18, 115, 125]), np.array([42, 255, 255]))
        safety_orange = cv2.inRange(hsv, np.array([4, 125, 125]), np.array([17, 255, 255]))
        vest_mask = cv2.bitwise_or(neon_yellow, safety_orange)

        ratio = cv2.countNonZero(vest_mask) / total_px
        has_vest = ratio >= 0.16
        conf = (
            min(0.96, round(0.58 + ratio * 1.15, 2))
            if has_vest
            else min(0.92, round(0.65 + (0.16 - ratio) * 1.5, 2))
        )
        return has_vest, conf

    def _analyze_site_conditions(self, img, equipment_boxes, evaluated_workers):
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        h, w = gray.shape[:2]
        total_px = float(h * w)

        mean_brightness = float(np.mean(gray))
        contrast_std = float(np.std(gray))

        edges = cv2.Canny(gray, 80, 180)
        edge_density = float(cv2.countNonZero(edges)) / total_px

        low_sat = cv2.inRange(hsv, np.array([0, 0, 110]), np.array([180, 48, 225]))
        dust_haze_ratio = float(cv2.countNonZero(low_sat)) / total_px

        hazard_red1 = cv2.inRange(hsv, np.array([0, 135, 110]), np.array([8, 255, 255]))
        hazard_red2 = cv2.inRange(hsv, np.array([170, 135, 110]), np.array([180, 255, 255]))
        red_mask = cv2.bitwise_or(hazard_red1, hazard_red2)
        hazard_marker_ratio = float(cv2.countNonZero(red_mask)) / total_px

        earth_mask = cv2.inRange(hsv, np.array([8, 55, 35]), np.array([24, 210, 145]))
        excavation_ratio = float(cv2.countNonZero(earth_mask)) / total_px

        close_proximity_count = 0
        for wk in evaluated_workers:
            wx1, wy1, wx2, wy2 = wk["bbox"]
            w_cx, w_cy = (wx1 + wx2) / 2.0, (wy1 + wy2) / 2.0
            for eq in equipment_boxes:
                ex1, ey1, ex2, ey2 = eq[:4]
                e_cx, e_cy = (ex1 + ex2) / 2.0, (ey1 + ey2) / 2.0
                dist = np.hypot(w_cx - e_cx, w_cy - e_cy)
                diag = np.hypot(w, h)
                if dist < diag * 0.24:
                    close_proximity_count += 1

        return {
            "mean_brightness": round(mean_brightness, 1),
            "contrast_std": round(contrast_std, 1),
            "edge_density": round(edge_density, 4),
            "dust_haze_ratio": round(dust_haze_ratio, 4),
            "hazard_marker_ratio": round(hazard_marker_ratio, 4),
            "excavation_ratio": round(excavation_ratio, 4),
            "equipment_count": len(equipment_boxes),
            "close_proximity_count": close_proximity_count,
        }

    def _draw_worker_box(self, img, worker):
        x1, y1, x2, y2 = worker["bbox"]
        hx1, hy1, hx2, hy2 = worker["head_bbox"]
        tx1, ty1, tx2, ty2 = worker["torso_bbox"]
        compliant = worker["compliant"]

        # BGR colors: Green for compliant, Crimson Red for non-compliant
        main_color = (34, 150, 34) if compliant else (38, 38, 225)
        helmet_color = (210, 140, 20) if worker["has_helmet"] else (38, 38, 225)
        vest_color = (190, 115, 15) if worker["has_vest"] else (38, 38, 225)

        # 1. Outer Worker Bounding Box
        cv2.rectangle(img, (x1, y1), (x2, y2), main_color, 3)

        # 2. Inner PPE Region Sub-Boxes (Head/Helmet & Torso/Vest)
        cv2.rectangle(img, (hx1, hy1), (hx2, hy2), helmet_color, 2)
        cv2.rectangle(img, (tx1, ty1), (tx2, ty2), vest_color, 2)

        # 3. Top Worker Status Banner
        missing = []
        if not worker["has_helmet"]:
            missing.append("No Helmet")
        if not worker["has_vest"]:
            missing.append("No Vest")

        status_txt = "PPE OK" if compliant else "VIOLATION: " + ", ".join(missing)
        label = f"{worker['worker_id']} | {status_txt}"

        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.48, 1)
        top_y = max(th + 44, y1)
        cv2.rectangle(img, (x1, top_y - th - 8), (x1 + tw + 8, top_y), main_color, -1)
        cv2.putText(
            img,
            label,
            (x1 + 4, top_y - 4),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

        # 4. Compact Sub-Badges for Helmet & Vest
        h_tag = "Helmet: OK" if worker["has_helmet"] else "Helmet: MISSING"
        v_tag = "Vest: OK" if worker["has_vest"] else "Vest: MISSING"
        cv2.putText(
            img,
            h_tag,
            (hx1 + 2, min(hy2 - 3, hy1 + 13)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.36,
            helmet_color,
            1,
            cv2.LINE_AA,
        )
        cv2.putText(
            img,
            v_tag,
            (tx1 + 2, min(ty2 - 3, ty1 + 14)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.36,
            vest_color,
            1,
            cv2.LINE_AA,
        )

    @staticmethod
    def _compute_iou(boxA, boxB):
        xA = max(boxA[0], boxB[0])
        yA = max(boxA[1], boxB[1])
        xB = min(boxA[2], boxB[2])
        yB = min(boxA[3], boxB[3])
        inter = max(0, xB - xA) * max(0, yB - yA)
        if inter <= 0:
            return 0.0
        areaA = max(1, (boxA[2] - boxA[0]) * (boxA[3] - boxA[1]))
        areaB = max(1, (boxB[2] - boxB[0]) * (boxB[3] - boxB[1]))
        return inter / float(areaA + areaB - inter)

    @staticmethod
    def _containment_ratio(inner, outer):
        xA = max(inner[0], outer[0])
        yA = max(inner[1], outer[1])
        xB = min(inner[2], outer[2])
        yB = min(inner[3], outer[3])
        inter = max(0, xB - xA) * max(0, yB - yA)
        area_inner = max(1, (inner[2] - inner[0]) * (inner[3] - inner[1]))
        return inter / float(area_inner)

    def _suppress_duplicate_boxes(self, boxes, iou_thresh=0.28):
        if not boxes:
            return []
        sorted_boxes = sorted(boxes, key=lambda b: b[4], reverse=True)
        kept = []
        while sorted_boxes:
            current = sorted_boxes.pop(0)
            kept.append(current)
            filtered = []
            for b in sorted_boxes:
                iou = self._compute_iou(current[:4], b[:4])
                inside_curr = self._containment_ratio(b[:4], current[:4])
                curr_inside = self._containment_ratio(current[:4], b[:4])
                if iou >= iou_thresh or inside_curr >= 0.55 or curr_inside >= 0.55:
                    continue
                filtered.append(b)
            sorted_boxes = filtered
        return kept
