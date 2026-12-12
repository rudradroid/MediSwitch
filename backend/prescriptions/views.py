"""Module C REST API Views: Prescription Upload, OpenCV/OCR Extraction, Review & Confirmation."""
import uuid
from pathlib import Path

from django.conf import settings
from django.db import transaction
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import log_audit
from core.models import Medicine, Prescription, PrescriptionItem
from core.permissions import IsAuthenticatedUser

from .ocr_pipeline import (
    PRESCRIPTION_DISCLAIMER,
    extract_ocr_lines,
    load_image_or_pdf,
    parse_and_match_lines,
    preprocess_prescription_image,
)
from .serializers import PrescriptionConfirmSerializer, PrescriptionSerializer

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".pdf"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


def _get_scoped_prescription(user, prescription_id: int):
    qs = Prescription.objects.prefetch_related(
        "items__matched_medicine__medicine_ingredients__ingredient"
    )
    if user.role == "admin":
        return qs.filter(prescription_id=prescription_id).first()
    return qs.filter(prescription_id=prescription_id, user=user).first()


class PrescriptionListView(APIView):
    permission_classes = [IsAuthenticatedUser]

    def get(self, request):
        qs = Prescription.objects.prefetch_related(
            "items__matched_medicine__medicine_ingredients__ingredient"
        )
        if request.user.role != "admin":
            qs = qs.filter(user=request.user)
        records = qs.order_by("-upload_date", "-prescription_id")[:50]
        return Response(
            {
                "count": len(records),
                "results": PrescriptionSerializer(
                    records, many=True, context={"request": request}
                ).data,
                "disclaimer": PRESCRIPTION_DISCLAIMER,
            },
            status=status.HTTP_200_OK,
        )


class PrescriptionAnalyzeView(APIView):
    permission_classes = [IsAuthenticatedUser]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        uploaded = request.FILES.get("file")
        if not uploaded:
            return Response(
                {"detail": "Please upload a prescription image (PNG, JPG, WEBP) or PDF file."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        orig_name = Path(uploaded.name).name
        ext = Path(orig_name).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            return Response(
                {"detail": f"Unsupported file type '{ext}'. Allowed formats: PNG, JPG, JPEG, WEBP, PDF."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if uploaded.size > MAX_UPLOAD_BYTES:
            return Response(
                {"detail": "File exceeds the 10 MB maximum upload limit."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        unique_stem = f"rx_u{request.user.user_id}_{uuid.uuid4().hex[:12]}"
        rel_path = f"prescriptions/{unique_stem}{ext}"
        full_path = settings.MEDIA_ROOT / rel_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        with open(full_path, "wb") as dest:
            for chunk in uploaded.chunks():
                dest.write(chunk)

        prescription = Prescription.objects.create(
            user=request.user,
            file_reference=rel_path,
            original_filename=orig_name,
            processing_status="uploaded",
        )

        try:
            bgr_img, pages_rendered = load_image_or_pdf(full_path)
            pre_rel = f"prescriptions/preprocessed/preprocessed_{unique_stem}.png"
            pre_full = settings.MEDIA_ROOT / pre_rel
            processed_img, pre_meta = preprocess_prescription_image(bgr_img, pre_full)
            prescription.processing_status = "preprocessed"
            prescription.save(update_fields=["processing_status"])

            raw_text, lines, avg_conf = extract_ocr_lines(processed_img)
            prescription.raw_ocr_text = raw_text
            prescription.processing_status = "ocr_completed"
            prescription.save(update_fields=["raw_ocr_text", "processing_status"])

            all_meds = list(
                Medicine.objects.prefetch_related("medicine_ingredients__ingredient").all()
            )
            parsed_items = parse_and_match_lines(lines, all_meds)

            with transaction.atomic():
                for item in parsed_items:
                    PrescriptionItem.objects.create(
                        prescription=prescription,
                        matched_medicine=item["matched_medicine"],
                        extracted_name=item["extracted_name"],
                        confirmed_name=item["confirmed_name"],
                        strength=item["strength"],
                        dosage_text=item["dosage_text"],
                        frequency=item["frequency"],
                        duration=item["duration"],
                        is_uncertain=item["is_uncertain"],
                        confidence_note=item["confidence_note"],
                    )
                prescription.processing_status = "needs_review"
                prescription.save(update_fields=["processing_status"])

            log_audit(
                user=request.user,
                action="PRESCRIPTION_UPLOAD",
                record_type="Prescriptions",
                record_id=prescription.prescription_id,
                details=(
                    f"Analyzed '{orig_name}' ({pages_rendered} page(s)), "
                    f"avg OCR confidence {avg_conf}%, extracted {len(parsed_items)} draft item(s)."
                ),
            )

            fresh = _get_scoped_prescription(request.user, prescription.prescription_id)
            return Response(
                {
                    "message": "Prescription preprocessed and analyzed. Please review and confirm every field before saving.",
                    "prescription": PrescriptionSerializer(
                        fresh, context={"request": request}
                    ).data,
                    "ocr_summary": {
                        "pages_rendered": pages_rendered,
                        "average_confidence": avg_conf,
                        "line_count": len(lines),
                        "uncertain_item_count": sum(1 for i in parsed_items if i["is_uncertain"]),
                        "preprocessing": pre_meta,
                    },
                    "disclaimer": PRESCRIPTION_DISCLAIMER,
                },
                status=status.HTTP_201_CREATED,
            )

        except Exception as exc:
            prescription.processing_status = "failed"
            prescription.save(update_fields=["processing_status"])
            log_audit(
                user=request.user,
                action="PRESCRIPTION_OCR_FAILED",
                record_type="Prescriptions",
                record_id=prescription.prescription_id,
                details=f"OCR failed for '{orig_name}': {exc}",
            )
            return Response(
                {"detail": f"Prescription analysis failed: {exc}"},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )


class PrescriptionDetailView(APIView):
    permission_classes = [IsAuthenticatedUser]

    def get(self, request, prescription_id: int):
        rx = _get_scoped_prescription(request.user, prescription_id)
        if not rx:
            return Response(
                {"detail": "Prescription not found or access denied."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(
            {
                "prescription": PrescriptionSerializer(rx, context={"request": request}).data,
                "disclaimer": PRESCRIPTION_DISCLAIMER,
            },
            status=status.HTTP_200_OK,
        )

    def delete(self, request, prescription_id: int):
        rx = _get_scoped_prescription(request.user, prescription_id)
        if not rx:
            return Response(
                {"detail": "Prescription not found or access denied."},
                status=status.HTTP_404_NOT_FOUND,
            )

        orig_full = settings.MEDIA_ROOT / rx.file_reference
        if orig_full.exists():
            orig_full.unlink(missing_ok=True)
        stem = rx.file_reference.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        pre_full = settings.MEDIA_ROOT / f"prescriptions/preprocessed/preprocessed_{stem}.png"
        if pre_full.exists():
            pre_full.unlink(missing_ok=True)

        rx_id = rx.prescription_id
        rx.delete()
        log_audit(
            user=request.user,
            action="PRESCRIPTION_DELETE",
            record_type="Prescriptions",
            record_id=rx_id,
            details="User deleted prescription record and uploaded files.",
        )
        return Response({"message": "Prescription deleted cleanly."}, status=status.HTTP_200_OK)


class PrescriptionConfirmView(APIView):
    permission_classes = [IsAuthenticatedUser]
    parser_classes = [JSONParser]

    @transaction.atomic
    def put(self, request, prescription_id: int):
        rx = _get_scoped_prescription(request.user, prescription_id)
        if not rx:
            return Response(
                {"detail": "Prescription not found or access denied."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = PrescriptionConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data

        if not validated.get("user_acknowledged_disclaimer", False):
            return Response(
                {"detail": "Please confirm that you have reviewed the extracted items and will verify with a doctor or pharmacist."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        rx.items.all().delete()
        for entry in validated["items"]:
            matched_med = None
            mid = entry.get("matched_medicine_id")
            if mid:
                matched_med = Medicine.objects.filter(medicine_id=mid).first()

            PrescriptionItem.objects.create(
                prescription=rx,
                matched_medicine=matched_med,
                extracted_name=entry.get("extracted_name") or entry["confirmed_name"],
                confirmed_name=entry["confirmed_name"],
                strength=(entry.get("strength") or "").strip() or None,
                dosage_text=(entry.get("dosage_text") or "").strip() or None,
                frequency=(entry.get("frequency") or "").strip() or None,
                duration=(entry.get("duration") or "").strip() or None,
                is_uncertain=bool(entry.get("is_uncertain", False)),
                confidence_note=(
                    (entry.get("confidence_note") or "").strip()
                    or "Confirmed by user after manual review"
                )[:255],
            )

        rx.processing_status = "confirmed"
        rx.save(update_fields=["processing_status"])

        log_audit(
            user=request.user,
            action="PRESCRIPTION_CONFIRM",
            record_type="Prescriptions",
            record_id=rx.prescription_id,
            details=f"User reviewed and confirmed {len(validated['items'])} prescription item(s).",
        )

        fresh = _get_scoped_prescription(request.user, rx.prescription_id)
        return Response(
            {
                "message": "Structured prescription summary confirmed and saved.",
                "prescription": PrescriptionSerializer(
                    fresh, context={"request": request}
                ).data,
                "disclaimer": PRESCRIPTION_DISCLAIMER,
            },
            status=status.HTTP_200_OK,
        )
