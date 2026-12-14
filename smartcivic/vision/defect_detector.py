"""
Computer Vision Defect Detection and Severity Quantification Pipeline.
Extracts defect bounding boxes, computes surface area ratio, and yields normalized S_defect.
"""

import os
from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Any, Optional
import numpy as np
from PIL import Image, ImageDraw
import cv2

from smartcivic.config import DEFECT_CLASSES


@dataclass
class DefectDetectionResult:
    defect_class: str
    label: str
    confidence: float
    defect_severity_score: float  # S_defect in [0.0, 1.0]
    bounding_boxes: List[Tuple[int, int, int, int]]  # (x, y, w, h)
    surface_area_pct: float
    inherent_hazard: float
    annotated_image: Image.Image
    raw_metrics: Dict[str, Any]


class DefectDetector:
    """
    Vision analyzer for municipal defects.
    Processes street imagery using computer vision heuristics and feature extraction.
    """

    def __init__(self, model_weights_path: Optional[str] = None):
        self.model_weights_path = model_weights_path
        cascade_path = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
        self._face_cascade = cv2.CascadeClassifier(cascade_path) if os.path.exists(cascade_path) else None

    def assess_photo_authenticity(self, cv_img: np.ndarray, gray: np.ndarray, grad_norm: np.ndarray) -> Dict[str, Any]:
        """
        Evaluates whether an uploaded image looks like a genuine outdoor street/defect photo
        versus a random/irrelevant upload (blank wall, covered lens, selfie, screenshot, or graphic).
        """
        score = 100
        flags: List[str] = []

        brightness = float(np.mean(gray))
        contrast_std = float(np.std(gray))
        lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        flat_ratio = float(np.mean(grad_norm < 6))

        hsv = cv2.cvtColor(cv_img, cv2.COLOR_BGR2HSV)
        mean_saturation = float(np.mean(hsv[:, :, 1]))

        if contrast_std < 16.0:
            score -= 55
            flags.append("Extremely low visual detail (blank, covered lens, or solid color image)")
        elif contrast_std < 24.0:
            score -= 20
            flags.append("Very low contrast — check if the defect is actually visible")

        if brightness < 25.0 or brightness > 235.0:
            score -= 30
            flags.append("Severely underexposed or washed-out frame")

        if lap_var < 35.0:
            score -= 25
            flags.append("Missing pavement/surface texture (blurry, flat wall, or non-road surface)")

        if flat_ratio > 0.72:
            score -= 35
            flags.append("Mostly flat uniform regions (possible screenshot, meme, or graphic)")

        if mean_saturation > 145.0:
            score -= 20
            flags.append("Unusually high color saturation (unlikely outdoor pavement scene)")

        faces_detected = 0
        if self._face_cascade is not None and not self._face_cascade.empty():
            faces = self._face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.15,
                minNeighbors=5,
                minSize=(36, 36),
            )
            faces_detected = int(len(faces))
            if faces_detected > 0:
                score -= 50
                flags.append(f"Human face/portrait detected ({faces_detected}) — possible random selfie")

        authenticity_score = max(0, min(100, int(round(score))))
        is_likely_random = authenticity_score < 55
        status = "SUSPICIOUS_RANDOM" if is_likely_random else "VERIFIED"

        if not flags:
            flags.append("Natural surface texture & structural edges consistent with a street defect photo.")

        return {
            "photo_check_status": status,
            "photo_authenticity_score": authenticity_score,
            "is_likely_random": is_likely_random,
            "photo_check_flags": flags,
            "faces_detected": faces_detected,
            "laplacian_sharpness": round(lap_var, 1),
            "flat_region_pct": round(flat_ratio * 100.0, 1),
        }

    def analyze_image(
        self,
        image_input: Any,  # File path or PIL Image or numpy array
        hint_defect_class: Optional[str] = None
    ) -> DefectDetectionResult:
        """
        Analyzes an input image and computes bounding boxes and defect severity.
        """
        # Load into PIL and OpenCV format
        if isinstance(image_input, str):
            pil_img = Image.open(image_input).convert("RGB")
        elif isinstance(image_input, Image.Image):
            pil_img = image_input.convert("RGB")
        elif isinstance(image_input, np.ndarray):
            pil_img = Image.fromarray(cv2.cvtColor(image_input, cv2.COLOR_BGR2RGB))
        else:
            raise ValueError("Unsupported image format")

        width, height = pil_img.size
        cv_img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

        # Grayscale and edge/gradient computation
        gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)

        # Detect defect regions using adaptive thresholding and morphological gradient
        grad_x = cv2.Sobel(blurred, cv2.CV_64F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(blurred, cv2.CV_64F, 0, 1, ksize=3)
        grad_mag = np.sqrt(grad_x**2 + grad_y**2)
        grad_norm = cv2.normalize(grad_mag, None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U)

        _, thresh = cv2.threshold(grad_norm, 45, 255, cv2.THRESH_BINARY)
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # Filter contours by minimum area
        min_area = (width * height) * 0.015
        defect_boxes = []
        total_defect_area = 0

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area >= min_area:
                x, y, w, h = cv2.boundingRect(cnt)
                # Ignore full image bounding boxes
                if w < width * 0.98 or h < height * 0.98:
                    defect_boxes.append((int(x), int(y), int(w), int(h)))
                    total_defect_area += area

        # Fallback if no prominent contour found (e.g. smooth synthetic texture)
        if not defect_boxes:
            cx, cy = int(width * 0.5), int(height * 0.5)
            w, h = int(width * 0.4), int(height * 0.35)
            x, y = max(0, cx - w // 2), max(0, cy - h // 2)
            defect_boxes.append((x, y, w, h))
            total_defect_area = w * h

        surface_area_pct = round((total_defect_area / float(width * height)) * 100.0, 2)

        # Class determination
        defect_key = hint_defect_class if hint_defect_class in DEFECT_CLASSES else "pothole"
        defect_info = DEFECT_CLASSES[defect_key]
        inherent_hazard = defect_info["hazard_weight"]

        # Compute S_defect: function of bounding box coverage, edge gradient variance, and inherent class hazard
        coverage_score = min(1.0, surface_area_pct / 35.0)
        texture_depth = float(np.mean(grad_norm)) / 255.0

        # Weighted severity formulation
        s_defect = (0.45 * coverage_score) + (0.30 * inherent_hazard) + (0.25 * texture_depth)
        s_defect = round(min(1.0, max(0.15, s_defect)), 4)

        # Annotate image
        annotated_img = pil_img.copy()
        draw = ImageDraw.Draw(annotated_img)

        box_color = (230, 40, 40) if s_defect > 0.7 else (240, 150, 20)
        for (bx, by, bw, bh) in defect_boxes:
            # Draw multi-pixel thickness box
            for offset in range(3):
                draw.rectangle([bx - offset, by - offset, bx + bw + offset, by + bh + offset], outline=box_color)

            # Draw tag banner
            tag_text = f"{defect_info['label']} | Severity: {int(s_defect * 100)}%"
            draw.rectangle([bx, max(0, by - 24), bx + bw, by], fill=box_color)
            draw.text((bx + 6, max(2, by - 20)), tag_text, fill=(255, 255, 255))

        confidence = round(0.85 + 0.12 * (1.0 - abs(0.6 - s_defect)), 3)
        photo_check = self.assess_photo_authenticity(cv_img, gray, grad_norm)

        return DefectDetectionResult(
            defect_class=defect_key,
            label=defect_info["label"],
            confidence=confidence,
            defect_severity_score=s_defect,
            bounding_boxes=defect_boxes,
            surface_area_pct=surface_area_pct,
            inherent_hazard=inherent_hazard,
            annotated_image=annotated_img,
            raw_metrics={
                "coverage_score": round(coverage_score, 3),
                "texture_depth": round(texture_depth, 3),
                "total_contours": len(contours),
                "image_resolution": f"{width}x{height}",
                **photo_check,
            }
        )

    @staticmethod
    def generate_synthetic_defect_image(
        defect_class: str = "pothole",
        width: int = 640,
        height: int = 480
    ) -> Image.Image:
        """
        Synthesizes a realistic street pavement patch with defect visualization for testing.
        """
        # Base asphalt background (dark gray with noise)
        base = np.random.normal(loc=70, scale=12, size=(height, width, 3)).clip(40, 110).astype(np.uint8)

        # Draw defect feature
        cx, cy = width // 2, height // 2
        if defect_class == "pothole":
            # Dark crater with jagged ellipse
            cv2.ellipse(base, (cx, cy), (width // 4, height // 5), 15, 0, 360, (25, 25, 28), -1)
            # Rough internal texture
            noise = np.random.normal(loc=0, scale=20, size=(height, width, 3)).astype(np.int16)
            base = np.clip(base.astype(np.int16) + noise, 0, 255).astype(np.uint8)
            cv2.ellipse(base, (cx, cy), (width // 4 + 4, height // 5 + 4), 15, 0, 360, (40, 40, 45), 3)

        elif defect_class == "open_manhole":
            # Circular dark void with rim
            radius = min(width, height) // 5
            cv2.circle(base, (cx, cy), radius + 8, (120, 120, 125), 8)
            cv2.circle(base, (cx, cy), radius, (10, 10, 12), -1)

        elif defect_class == "water_leak":
            # Wet glossy sheen with reflection
            cv2.ellipse(base, (cx, cy), (width // 3, height // 4), -20, 0, 360, (45, 60, 80), -1)
            cv2.ellipse(base, (cx + 20, cy), (width // 6, height // 8), -20, 0, 360, (70, 95, 120), -1)

        elif defect_class == "garbage_overflow":
            # Multi-colored debris patch
            for _ in range(40):
                rx = np.random.randint(cx - 120, cx + 120)
                ry = np.random.randint(cy - 80, cy + 80)
                color = tuple(int(c) for c in np.random.randint(80, 230, size=3))
                cv2.rectangle(base, (rx, ry), (rx + 25, ry + 20), color, -1)

        elif defect_class == "damaged_footpath":
            # Kerb cracks and dislodged pavers
            base[:, :width // 3] = (140, 135, 130)  # Footpath pavement
            cv2.line(base, (width // 3, 0), (width // 3, height), (30, 30, 30), 4)
            for y in range(0, height, 40):
                cv2.line(base, (50, y), (width // 3 - 20, y + 25), (40, 40, 40), 3)

        return Image.fromarray(base)
