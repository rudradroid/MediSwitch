"""Serializers for Module C (Prescription Analyzer)."""
from rest_framework import serializers
from core.models import Prescription, PrescriptionItem
from medicines.matching import serialize_ingredients


class PrescriptionItemSerializer(serializers.ModelSerializer):
    matched_medicine_info = serializers.SerializerMethodField()

    class Meta:
        model = PrescriptionItem
        fields = [
            "item_id",
            "matched_medicine_id",
            "extracted_name",
            "confirmed_name",
            "strength",
            "dosage_text",
            "frequency",
            "duration",
            "is_uncertain",
            "confidence_note",
            "matched_medicine_info",
        ]

    def get_matched_medicine_info(self, obj):
        med = obj.matched_medicine
        if not med:
            return None
        return {
            "medicine_id": med.medicine_id,
            "brand_name": med.brand_name,
            "generic_name": med.generic_name,
            "dosage_form": med.dosage_form,
            "release_type": med.release_type,
            "requires_prescription": bool(med.requires_prescription),
            "common_uses": med.common_uses,
            "info_source": med.info_source,
            "ingredients": serialize_ingredients(med),
        }


class PrescriptionSerializer(serializers.ModelSerializer):
    items = PrescriptionItemSerializer(many=True, read_only=True)
    file_url = serializers.SerializerMethodField()
    preprocessed_url = serializers.SerializerMethodField()

    class Meta:
        model = Prescription
        fields = [
            "prescription_id",
            "user_id",
            "file_reference",
            "file_url",
            "preprocessed_url",
            "original_filename",
            "raw_ocr_text",
            "upload_date",
            "processing_status",
            "items",
        ]

    def _build_media_url(self, rel_path: str):
        if not rel_path:
            return None
        request = self.context.get("request")
        url = f"/media/{rel_path.lstrip('/')}"
        return request.build_absolute_uri(url) if request else url

    def get_file_url(self, obj):
        return self._build_media_url(obj.file_reference)

    def get_preprocessed_url(self, obj):
        if not obj.file_reference:
            return None
        stem = obj.file_reference.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        rel = f"prescriptions/preprocessed/preprocessed_{stem}.png"
        from django.conf import settings
        full = settings.MEDIA_ROOT / rel
        if full.exists():
            return self._build_media_url(rel)
        return None


class PrescriptionItemConfirmSerializer(serializers.Serializer):
    item_id = serializers.IntegerField(required=False, allow_null=True)
    matched_medicine_id = serializers.IntegerField(required=False, allow_null=True)
    extracted_name = serializers.CharField(max_length=220, required=False, allow_blank=True)
    confirmed_name = serializers.CharField(max_length=220, trim_whitespace=True)
    strength = serializers.CharField(max_length=80, required=False, allow_blank=True, allow_null=True)
    dosage_text = serializers.CharField(max_length=255, required=False, allow_blank=True, allow_null=True)
    frequency = serializers.CharField(max_length=120, required=False, allow_blank=True, allow_null=True)
    duration = serializers.CharField(max_length=120, required=False, allow_blank=True, allow_null=True)
    is_uncertain = serializers.BooleanField(default=False)
    confidence_note = serializers.CharField(max_length=255, required=False, allow_blank=True, allow_null=True)


class PrescriptionConfirmSerializer(serializers.Serializer):
    items = PrescriptionItemConfirmSerializer(many=True, min_length=1)
    user_acknowledged_disclaimer = serializers.BooleanField(default=True)
