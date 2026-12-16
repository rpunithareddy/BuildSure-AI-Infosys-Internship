import os
import cv2
import numpy as np


def _draw_worker(img, cx, top_y, scale=1.0, helmet=True, vest=True, helmet_color=(0, 215, 255)):
    """Draws a realistic articulated construction worker silhouette with optional helmet and high-vis vest."""
    h_head = int(28 * scale)
    w_head = int(24 * scale)
    h_torso = int(72 * scale)
    w_torso = int(42 * scale)
    h_legs = int(78 * scale)

    # Legs (work denim/navy trousers)
    leg_w = int(16 * scale)
    cv2.rectangle(img, (cx - w_torso // 2 + 2, top_y + h_head + h_torso), (cx - 3, top_y + h_head + h_torso + h_legs), (75, 52, 38), -1)
    cv2.rectangle(img, (cx + 3, top_y + h_head + h_torso), (cx + w_torso // 2 - 2, top_y + h_head + h_torso + h_legs), (75, 52, 38), -1)

    # Torso base shirt (dark grey/navy)
    torso_top = top_y + h_head
    torso_bot = torso_top + h_torso
    cv2.rectangle(img, (cx - w_torso // 2, torso_top), (cx + w_torso // 2, torso_bot), (65, 65, 72), -1)

    # Arms
    arm_w = int(11 * scale)
    cv2.rectangle(img, (cx - w_torso // 2 - arm_w, torso_top + 4), (cx - w_torso // 2, torso_bot - 8), (65, 65, 72), -1)
    cv2.rectangle(img, (cx + w_torso // 2, torso_top + 4), (cx + w_torso // 2 + arm_w, torso_bot - 8), (65, 65, 72), -1)

    # High-Visibility Vest (neon yellow-green with silver reflective stripes)
    if vest:
        cv2.rectangle(img, (cx - w_torso // 2 + 2, torso_top + 2), (cx + w_torso // 2 - 2, torso_bot - 2), (25, 235, 215), -1)
        cv2.rectangle(img, (cx - w_torso // 2 + 2, torso_top + int(h_torso * 0.45)), (cx + w_torso // 2 - 2, torso_top + int(h_torso * 0.56)), (220, 225, 230), -1)
        cv2.rectangle(img, (cx - w_torso // 2 + 2, torso_top + int(h_torso * 0.72)), (cx + w_torso // 2 - 2, torso_top + int(h_torso * 0.82)), (220, 225, 230), -1)

    # Head / Face
    head_center = (cx, top_y + h_head // 2 + 4)
    cv2.ellipse(img, head_center, (w_head // 2, h_head // 2), 0, 0, 360, (145, 175, 215), -1)

    # Hard Hat / Helmet
    if helmet:
        cv2.ellipse(img, (cx, top_y + int(h_head * 0.35)), (int(w_head * 0.65), int(h_head * 0.45)), 0, 180, 360, helmet_color, -1)
        cv2.rectangle(img, (cx - int(w_head * 0.78), top_y + int(h_head * 0.30)), (cx + int(w_head * 0.78), top_y + int(h_head * 0.42)), helmet_color, -1)


def generate_all_samples(output_dir):
    os.makedirs(output_dir, exist_ok=True)
    w, h = 900, 540

    # Sample 1: Compliant Crew in Structural Core
    img1 = np.full((h, w, 3), (218, 224, 230), dtype=np.uint8)
    cv2.rectangle(img1, (0, 360), (w, h), (155, 160, 165), -1)  # Concrete slab
    for gx in range(80, w, 180):
        cv2.rectangle(img1, (gx, 60), (gx + 24, 360), (130, 138, 146), -1)
    _draw_worker(img1, 240, 210, scale=1.15, helmet=True, vest=True)
    _draw_worker(img1, 470, 215, scale=1.12, helmet=True, vest=True, helmet_color=(245, 245, 245))
    _draw_worker(img1, 690, 208, scale=1.15, helmet=True, vest=True)
    cv2.imwrite(os.path.join(output_dir, "zone_a_compliant_crew.jpg"), img1)

    # Sample 2: Missing PPE near Open Excavation Trench
    img2 = np.full((h, w, 3), (205, 216, 226), dtype=np.uint8)
    cv2.rectangle(img2, (0, 320), (w, h), (48, 78, 118), -1)  # Earthwork / excavation zone
    cv2.rectangle(img2, (460, 355), (860, 500), (30, 48, 76), -1)  # Deep trench
    # Red hazard barrier tape
    cv2.rectangle(img2, (450, 330), (870, 344), (25, 30, 220), -1)
    _draw_worker(img2, 220, 195, scale=1.18, helmet=False, vest=False)  # Missing both!
    _draw_worker(img2, 410, 200, scale=1.15, helmet=False, vest=True)   # Missing helmet!
    _draw_worker(img2, 620, 190, scale=1.15, helmet=True, vest=False)   # Missing vest!
    cv2.imwrite(os.path.join(output_dir, "zone_b_missing_ppe_excavation.jpg"), img2)

    # Sample 3: Heavy Machinery & Swing-Zone Proximity
    img3 = np.full((h, w, 3), (210, 220, 228), dtype=np.uint8)
    cv2.rectangle(img3, (0, 370), (w, h), (135, 140, 145), -1)
    # Heavy yellow excavator body + boom
    cv2.rectangle(img3, (360, 230), (640, 365), (18, 185, 235), -1)
    cv2.rectangle(img3, (345, 355), (655, 395), (45, 45, 48), -1)
    cv2.line(img3, (620, 250), (790, 135), (18, 185, 235), 22)
    cv2.line(img3, (790, 135), (835, 290), (18, 185, 235), 16)
    _draw_worker(img3, 275, 210, scale=1.15, helmet=True, vest=True)
    _draw_worker(img3, 695, 215, scale=1.15, helmet=False, vest=True)
    cv2.imwrite(os.path.join(output_dir, "zone_c_heavy_machinery_hazard.jpg"), img3)

    # Sample 4: Low-Light Dense Scaffolding & High-Rise Core
    img4 = np.full((h, w, 3), (58, 64, 72), dtype=np.uint8)
    cv2.rectangle(img4, (0, 380), (w, h), (42, 46, 52), -1)
    # Dense scaffolding lattice
    for sx in range(60, w - 40, 55):
        cv2.line(img4, (sx, 50), (sx, 390), (125, 132, 140), 3)
    for sy in range(80, 390, 52):
        cv2.line(img4, (50, sy), (w - 50, sy), (125, 132, 140), 3)
    for sx in range(60, w - 100, 110):
        cv2.line(img4, (sx, 80), (sx + 110, 290), (110, 118, 126), 2)
    _draw_worker(img4, 260, 215, scale=1.12, helmet=True, vest=False)
    _draw_worker(img4, 540, 215, scale=1.12, helmet=False, vest=False)
    cv2.imwrite(os.path.join(output_dir, "zone_d_low_light_scaffolding.jpg"), img4)


if __name__ == "__main__":
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    out = os.path.join(base, "sample_images")
    generate_all_samples(out)
    print("Sample images generated in:", out)
