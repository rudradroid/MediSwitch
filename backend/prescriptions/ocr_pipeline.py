"""
MediSwitch Module C - OpenCV Preprocessing + Tesseract OCR + Cautious Medicine Matching Pipeline
Single Source of Truth: docs/Projec.docx (Section 5.3)
"""
import difflib
import os
import re
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
import pymupdf
import pytesseract
from pytesseract import Output

from core.models import Medicine

PRESCRIPTION_DISCLAIMER = (
    "OCR output may contain errors, especially for handwriting, abbreviations, or low-quality images. "
    "MediSwitch does not infer missing dosage details, approve prescriptions, or replace a prescribing "
    "clinician or licensed pharmacist. Review and confirm every field before saving."
)

HEADER_SKIP_PATTERNS = [
    r"^(dr\.?|doctor|clinic|hospital|medical\s+centre|health\s+care)",
    r"^(patient|name|age|sex|gender|date|phone|mobile|address|reg\.?\s*no|mrn|opd)",
    r"^(diagnosis|chief\s+complaint|symptoms|vitals|bp|pulse|temp|weight|advice|follow\s*up)",
    r"^(signature|stamp|lucknow|uttar\s+pradesh|india|sample\s+prescription)",
    r"^(rx\s*:?)$",
]

STRENGTH_REGEX = re.compile(
    r"\b(\d+(?:\.\d+)?\s*(?:mg/5\s*ml|mg/ml|mg|mcg|g|gm|ml|iu))\b",
    re.IGNORECASE,
)

FREQUENCY_REGEX = re.compile(
    r"\b(\d-\d-\d(?:-\d)?|OD|BD|BID|TDS|TID|QID|HS|SOS|PRN|"
    r"once\s+daily|twice\s+daily|thrice\s+daily|"
    r"(?:1|one|2|two)\s+tab(?:let)?s?\s+(?:once|twice|thrice)?\s*(?:daily)?|"
    r"after\s+(?:food|meals|dinner|lunch|breakfast)|before\s+(?:food|meals|breakfast)|at\s+night)\b",
    re.IGNORECASE,
)

DURATION_REGEX = re.compile(
    r"\b((?:for\s+)?\d+\s*(?:days?|weeks?|months?|d|wks?)|x\s*\d+\s*(?:days?|d))\b",
    re.IGNORECASE,
)


def configure_tesseract() -> str:
    candidates = [
        os.getenv("TESSERACT_CMD", ""),
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        str(Path.home() / "AppData" / "Local" / "Programs" / "Tesseract-OCR" / "tesseract.exe"),
        shutil.which("tesseract") or "",
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            pytesseract.pytesseract.tesseract_cmd = path
            return path
    raise RuntimeError(
        "Tesseract OCR binary not found. Please install Tesseract OCR into C:\\Program Files\\Tesseract-OCR."
    )


def load_image_or_pdf(file_path: Path) -> Tuple[np.ndarray, int]:
    ext = file_path.suffix.lower()
    if ext == ".pdf":
        doc = pymupdf.open(str(file_path))
        if len(doc) == 0:
            raise ValueError("Uploaded PDF contains no pages.")
        page_images = []
        for idx in range(min(len(doc), 2)):
            page = doc.load_page(idx)
            mat = pymupdf.Matrix(220 / 72.0, 220 / 72.0)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
            bgr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
            page_images.append(bgr)
        doc.close()

        if len(page_images) == 1:
            return page_images[0], 1

        max_w = max(im.shape[1] for im in page_images)
        padded = []
        for im in page_images:
            if im.shape[1] < max_w:
                pad = np.full((im.shape[0], max_w - im.shape[1], 3), 255, dtype=np.uint8)
                im = np.hstack([im, pad])
            padded.append(im)
        return np.vstack(padded), len(page_images)

    raw_bytes = np.fromfile(str(file_path), dtype=np.uint8)
    image = cv2.imdecode(raw_bytes, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Could not decode uploaded image file. Upload a valid PNG, JPG, WEBP, or PDF.")
    return image, 1


def _estimate_skew_angle(binary_inv: np.ndarray) -> float:
    coords = np.column_stack(np.where(binary_inv > 0))
    if len(coords) < 200:
        return 0.0
    pts = coords[:, ::-1].astype(np.float32)
    rect = cv2.minAreaRect(pts)
    angle = rect[-1]
    if angle < -45:
        angle = 90 + angle
    elif angle > 45:
        angle = angle - 90
    return float(angle)


def preprocess_prescription_image(bgr_image: np.ndarray, output_path: Path) -> Tuple[np.ndarray, Dict]:
    steps_applied: List[str] = []
    h, w = bgr_image.shape[:2]

    working = bgr_image
    if w < 1400:
        scale = min(2.0, 1400.0 / max(w, 1))
        new_w, new_h = int(w * scale), int(h * scale)
        working = cv2.resize(working, (new_w, new_h), interpolation=cv2.INTER_CUBIC)
        steps_applied.append(f"Resized from {w}x{h} to {new_w}x{new_h} for OCR clarity")
    else:
        steps_applied.append(f"Kept high-resolution dimensions ({w}x{h})")

    gray = cv2.cvtColor(working, cv2.COLOR_BGR2GRAY)
    denoised = cv2.fastNlMeansDenoising(gray, None, h=8, templateWindowSize=7, searchWindowSize=21)
    steps_applied.append("Converted to grayscale and applied Non-Local Means denoising")

    _, inv_thresh = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    skew_angle = _estimate_skew_angle(inv_thresh)
    deskewed = denoised
    if 0.6 <= abs(skew_angle) <= 15.0:
        ch, cw = denoised.shape[:2]
        center = (cw / 2.0, ch / 2.0)
        rot_mat = cv2.getRotationMatrix2D(center, skew_angle, 1.0)
        deskewed = cv2.warpAffine(
            denoised,
            rot_mat,
            (cw, ch),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=255,
        )
        steps_applied.append(f"Corrected document alignment (deskewed by {skew_angle:.1f}°)")
    else:
        steps_applied.append("Alignment verified (no significant skew detected)")

    _, binary = cv2.threshold(deskewed, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    steps_applied.append("Applied Otsu thresholding for text-background separation")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    ok, encoded = cv2.imencode(".png", binary)
    if ok:
        output_path.write_bytes(encoded.tobytes())

    return binary, {
        "steps_applied": steps_applied,
        "skew_angle_deg": round(skew_angle, 2),
        "processed_dimensions": f"{binary.shape[1]}x{binary.shape[0]}",
    }


def extract_ocr_lines(processed_image: np.ndarray) -> Tuple[str, List[Dict], float]:
    configure_tesseract()
    data = pytesseract.image_to_data(
        processed_image,
        output_type=Output.DICT,
        config="--oem 3 --psm 6",
    )

    line_buckets: Dict[Tuple[int, int, int], List[Tuple[str, float]]] = {}
    n_boxes = len(data["text"])
    for i in range(n_boxes):
        word = (data["text"][i] or "").strip()
        try:
            conf = float(data["conf"][i])
        except (ValueError, TypeError):
            conf = -1.0
        if not word or conf < 0:
            continue
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        line_buckets.setdefault(key, []).append((word, conf))

    lines: List[Dict] = []
    all_confs: List[float] = []
    for key in sorted(line_buckets.keys()):
        words_confs = line_buckets[key]
        text = " ".join(w for w, _ in words_confs).strip()
        avg_c = sum(c for _, c in words_confs) / max(len(words_confs), 1)
        all_confs.extend(c for _, c in words_confs)
        if text:
            lines.append({"text": text, "confidence": round(avg_c, 1)})

    raw_text = "\n".join(item["text"] for item in lines)
    overall_conf = round(sum(all_confs) / max(len(all_confs), 1), 1) if all_confs else 0.0
    return raw_text, lines, overall_conf


def _is_header_or_metadata_line(line_text: str) -> bool:
    cleaned = line_text.strip()
    if len(cleaned) < 3:
        return True
    for pat in HEADER_SKIP_PATTERNS:
        if re.match(pat, cleaned, re.IGNORECASE):
            return True
    return False


def _match_medicine_in_db(candidate_text: str, medicines: List[Medicine]) -> Tuple[Optional[Medicine], str, float]:
    low = candidate_text.lower()
    norm_line = re.sub(r"[^a-z0-9\s]", " ", low)
    norm_line = re.sub(r"\s+", " ", norm_line).strip()

    sorted_meds = sorted(medicines, key=lambda m: len(m.brand_name), reverse=True)
    for med in sorted_meds:
        brand_norm = re.sub(r"[^a-z0-9\s]", " ", med.brand_name.lower()).strip()
        brand_norm = re.sub(r"\s+", " ", brand_norm)
        if brand_norm and brand_norm in norm_line:
            return med, "exact", 1.0

    for med in sorted_meds:
        tokens = [t for t in re.split(r"[^a-z0-9]+", med.brand_name.lower()) if t]
        if len(tokens) >= 2 and all(t in norm_line.split() for t in tokens[:2]):
            return med, "exact", 0.96

    for med in sorted_meds:
        gen_norm = re.sub(r"[^a-z0-9\s]", " ", med.generic_name.lower()).strip()
        gen_norm = re.sub(r"\s+", " ", gen_norm)
        if gen_norm and gen_norm in norm_line:
            return med, "exact", 0.92

    stripped = re.sub(
        r"^(?:\d+[\.\)]\s*|[-•*]\s*)?(?:tab(?:let)?s?|cap(?:sule)?s?|syr(?:up)?|susp(?:ension)?|inj|ors)\.?\s*",
        "",
        norm_line,
        flags=re.IGNORECASE,
    )
    lead_phrase = " ".join(stripped.split()[:3])
    if len(lead_phrase) >= 4:
        best_med = None
        best_score = 0.0
        for med in medicines:
            brand_norm = re.sub(r"[^a-z0-9\s]", " ", med.brand_name.lower()).strip()
            score = difflib.SequenceMatcher(None, lead_phrase, brand_norm).ratio()
            first_word_score = difflib.SequenceMatcher(
                None, lead_phrase.split()[0], brand_norm.split()[0]
            ).ratio()
            combined = max(score, first_word_score * 0.9)
            if combined > best_score:
                best_score = combined
                best_med = med
        if best_med and best_score >= 0.72:
            return best_med, "fuzzy", round(best_score, 2)

    return None, "none", 0.0


def parse_and_match_lines(lines: List[Dict], medicines: List[Medicine]) -> List[Dict]:
    items: List[Dict] = []
    med_line_prefix = re.compile(
        r"^(?:\d+[\.\)]\s*|[-•*]\s*|(?:tab(?:let)?s?|cap(?:sule)?s?|syr(?:up)?|susp(?:ension)?|ors|inj)\b)",
        re.IGNORECASE,
    )

    for line in lines:
        text = line["text"].strip()
        conf = float(line["confidence"])
        if _is_header_or_metadata_line(text):
            continue

        matched_med, match_quality, match_score = _match_medicine_in_db(text, medicines)
        strength_match = STRENGTH_REGEX.search(text)
        freq_match = FREQUENCY_REGEX.search(text)
        dur_match = DURATION_REGEX.search(text)

        looks_like_med_line = bool(
            matched_med or med_line_prefix.search(text) or strength_match or freq_match
        )
        if not looks_like_med_line:
            continue

        name_part = re.sub(r"^(?:\d+[\.\)]\s*|[-•*]\s*)", "", text).strip()
        split_name = re.split(
            r"\s+[-|–]\s+|\s+x\s+\d+|\s+(?:OD|BD|TDS|SOS|1-0-1|1-1-1|0-0-1)\b",
            name_part,
            maxsplit=1,
            flags=re.IGNORECASE,
        )[0].strip()
        extracted_name = (split_name or name_part)[:220]

        strength_val = strength_match.group(1).strip() if strength_match else None
        freq_val = freq_match.group(1).strip() if freq_match else None
        dur_val = dur_match.group(1).strip() if dur_match else None

        dosage_parts = [p for p in [freq_val, dur_val] if p]
        dosage_text = " | ".join(dosage_parts) if dosage_parts else None

        notes: List[str] = [f"OCR confidence: {conf:.0f}%"]
        is_uncertain = False

        if conf < 78.0:
            is_uncertain = True
            notes.append("LOW OCR CONFIDENCE — verify spelling and numbers carefully")

        if match_quality == "exact" and matched_med:
            notes.append(f"Possible DB match: {matched_med.brand_name}")
        elif match_quality == "fuzzy" and matched_med:
            is_uncertain = True
            notes.append(
                f"Uncertain fuzzy match ({int(match_score * 100)}%) to '{matched_med.brand_name}' — manual confirmation required"
            )
        else:
            is_uncertain = True
            notes.append("No exact match in local MediSwitch database — verify with doctor/pharmacist")

        if not strength_val:
            is_uncertain = True
            notes.append("Strength not clearly detected (not inferred)")
        if not freq_val:
            is_uncertain = True
            notes.append("Frequency/dosage not clearly detected (not inferred)")

        items.append(
            {
                "matched_medicine": matched_med,
                "extracted_name": extracted_name,
                "confirmed_name": matched_med.brand_name
                if (match_quality == "exact" and matched_med)
                else extracted_name,
                "strength": strength_val,
                "dosage_text": dosage_text,
                "frequency": freq_val,
                "duration": dur_val,
                "is_uncertain": is_uncertain,
                "confidence_note": " | ".join(notes)[:255],
            }
        )

    return items
