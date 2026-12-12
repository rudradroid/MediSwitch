"""
MediSwitch Phase 6 - Generate 5 Clean Test Prescription Samples (4 PNGs + 1 PDF)
Saved into backend/sample_prescriptions/ for reliable live VS Code college demos.
"""
from pathlib import Path
import random

import pymupdf
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = Path(__file__).resolve().parent


def load_font(size: int, bold: bool = False):
    candidates = (
        [r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\calibrib.ttf", r"C:\Windows\Fonts\segoeui.ttf"]
        if bold
        else [r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\calibri.ttf", r"C:\Windows\Fonts\segoeui.ttf"]
    )
    for fp in candidates:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def render_prescription_image(
    clinic_title: str,
    doctor_line: str,
    patient_line: str,
    date_line: str,
    rx_lines: list,
    footer_note: str,
    tilt_deg: float = 0.0,
    add_noise: bool = False,
    blur_radius: float = 0.0,
) -> Image.Image:
    width, height = 1100, 900
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)

    f_title = load_font(34, bold=True)
    f_sub = load_font(22, bold=False)
    f_rx = load_font(32, bold=True)
    f_body = load_font(26, bold=False)
    f_foot = load_font(19, bold=False)

    draw.rectangle([30, 30, width - 30, height - 30], outline="#222222", width=3)
    draw.text((65, 55), clinic_title, fill="#111111", font=f_title)
    draw.text((65, 102), doctor_line, fill="#333333", font=f_sub)
    draw.line([55, 145, width - 55, 145], fill="#333333", width=2)

    draw.text((65, 165), patient_line, fill="#111111", font=f_sub)
    draw.text((65, 200), date_line, fill="#111111", font=f_sub)
    draw.line([55, 240, width - 55, 240], fill="#888888", width=1)
    draw.text((65, 265), "Rx", fill="#111111", font=f_rx)

    y = 325
    for line in rx_lines:
        draw.text((80, y), line, fill="#000000", font=f_body)
        y += 68

    draw.line([55, height - 135, width - 55, height - 135], fill="#888888", width=1)
    draw.text((65, height - 115), footer_note, fill="#444444", font=f_foot)
    draw.text((65, height - 80), "SAMPLE PRESCRIPTION FOR MEDISWITCH BCA PROTOTYPE TESTING ONLY", fill="#555555", font=f_foot)

    if add_noise:
        rng = random.Random(42)
        px = img.load()
        for _ in range(9000):
            nx, ny = rng.randint(0, width - 1), rng.randint(0, height - 1)
            val = rng.randint(150, 225)
            px[nx, ny] = (val, val, val)

    if tilt_deg != 0.0:
        img = img.rotate(tilt_deg, resample=Image.BICUBIC, expand=False, fillcolor="white")
    if blur_radius > 0:
        img = img.filter(ImageFilter.GaussianBlur(radius=blur_radius))

    return img


def generate_pdf_sample(pdf_path: Path):
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    lines = [
        ("LUCKNOW DIGITAL CARE CLINIC", 20, 60),
        ("Dr. A. K. Mishra, MBBS, MD (Sample Prototype Record)", 12, 90),
        ("Patient: Rudra Pratap Srivastava   |   Age: 21   |   Date: 11-12-2026", 12, 130),
        ("Rx", 18, 175),
        ("1. Tab Dolo 650 mg - 1-0-1 after food for 5 days", 14, 215),
        ("2. Tab Pan 40 mg - OD before breakfast for 7 days", 14, 255),
        ("3. Tab Azithral 500 mg - OD for 3 days", 14, 295),
        ("Advice: Hydrate well. Verify medicines with a licensed pharmacist.", 11, 370),
        ("SAMPLE PDF PRESCRIPTION FOR MEDISWITCH PROTOTYPE TESTING ONLY", 10, 410),
    ]
    for text, size, y in lines:
        page.insert_text((50, y), text, fontsize=size, fontname="helv", color=(0, 0, 0))
    doc.save(str(pdf_path))
    doc.close()


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    render_prescription_image(
        clinic_title="HAZRATGANJ HEALTHCARE CLINIC, LUCKNOW",
        doctor_line="Dr. R. K. Verma, MBBS, MD (General Medicine)",
        patient_line="Patient: Rudra Pratap   |   Age/Sex: 21 / M",
        date_line="Date: 10-12-2026   |   OPD Ref: LKO-2026-101",
        rx_lines=[
            "1. Tab Dolo 650 mg - 1-0-1 after food for 5 days",
            "2. Tab Augmentin 625 Duo 625 mg - BD after food for 5 days",
            "3. Tab Pan 40 mg - OD before breakfast for 7 days",
        ],
        footer_note="Advice: Rest and drink plenty of fluids. Confirm dosage with pharmacist.",
    ).save(OUT_DIR / "sample_rx_fever_infection.png")

    render_prescription_image(
        clinic_title="GOMTI NAGAR FAMILY CLINIC, LUCKNOW",
        doctor_line="Dr. S. Sharma, MBBS (Sample Prototype Doctor)",
        patient_line="Patient: Ayush Jaiswal   |   Age/Sex: 21 / M",
        date_line="Date: 11-12-2026   |   OPD Ref: LKO-2026-102",
        rx_lines=[
            "1. Tab Combiflam 400 mg - 1-0-1 after meals for 3 days",
            "2. Tab Cetzine 10 mg - 0-0-1 at night for 5 days",
            "3. Electral ORS Powder 21.8 g - SOS for 2 days",
        ],
        footer_note="Advice: Avoid cold drinks. Review with pharmacist before use.",
    ).save(OUT_DIR / "sample_rx_allergy_pain.png")

    render_prescription_image(
        clinic_title="ALIGANJ DIABETES & GENERAL CLINIC",
        doctor_line="Dr. N. Gupta, MD Medicine (Sample Prototype)",
        patient_line="Patient: Sample Patient   |   Age/Sex: 52 / M",
        date_line="Date: 09-12-2026   |   OPD Ref: LKO-2026-103",
        rx_lines=[
            "1. Tab Glycomet 500 SR 500 mg - 1-0-1 after meals for 30 days",
            "2. Tab Azithral 500 mg - OD after food for 5 days",
        ],
        footer_note="Advice: Check fasting blood sugar after 30 days.",
        tilt_deg=4.2,
        add_noise=True,
    ).save(OUT_DIR / "sample_rx_tilted_diabetes.png")

    render_prescription_image(
        clinic_title="SAMPLE BLURRY SCAN TEST",
        doctor_line="Dr. Demo Physician",
        patient_line="Patient: Demo User",
        date_line="Date: 11-12-2026",
        rx_lines=["1. Tab Dolo650 - take as advised", "2. Tab UnkwnMedXyz - 1 tab"],
        footer_note="Intentionally blurred & incomplete to test MediSwitch uncertainty warnings.",
        blur_radius=2.1,
    ).save(OUT_DIR / "sample_rx_blurry_uncertain.png")

    generate_pdf_sample(OUT_DIR / "sample_rx_digital.pdf")
    print("Generated 5 sample prescriptions in:", OUT_DIR)


if __name__ == "__main__":
    main()
