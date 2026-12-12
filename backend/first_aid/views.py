"""Module B REST API Views: Bilingual Emergency First-Aid Library."""
from django.db import transaction
from django.db.models import Q
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import log_audit
from core.models import FirstAidGuide, FirstAidStep
from core.permissions import IsAdminRole

from .serializers import FirstAidGuideSerializer, FirstAidGuideWriteSerializer

FIRST_AID_CATEGORIES = [
    {"key": "burns", "label_en": "Burns & Scalds", "label_hi": "जलना और झुलसना"},
    {"key": "bleeding", "label_en": "Severe Bleeding", "label_hi": "अधिक रक्तस्राव"},
    {"key": "choking", "label_en": "Choking", "label_hi": "गला घुटना (चोकिंग)"},
    {"key": "cardiac_arrest", "label_en": "Cardiac Arrest (CPR)", "label_hi": "कार्डियक अरेस्ट (CPR)"},
    {"key": "stroke", "label_en": "Stroke (FAST)", "label_hi": "ब्रेन स्ट्रोक (FAST)"},
    {"key": "seizures", "label_en": "Seizures (Fits)", "label_hi": "मिर्गी या दौरे"},
    {"key": "poisoning", "label_en": "Poisoning", "label_hi": "विषाक्तता (जहर)"},
    {"key": "injuries", "label_en": "Fractures & Injuries", "label_hi": "हड्डी टूटना व चोट"},
]

EMERGENCY_DISCLAIMER = (
    "First-aid guidance is for emergency informational assistance based on standard guidelines "
    "and does not replace professional medical care or certified first-aid training. "
    "In serious or life-threatening emergencies, call India's National Emergency Number 112 immediately."
)


class FirstAidCategoryListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        counts = {}
        for row in FirstAidGuide.objects.filter(review_status="approved").values("category", "language"):
            counts.setdefault(row["category"], set()).add(row["language"])

        categories = [
            {
                **cat,
                "languages_available": sorted(counts.get(cat["key"], set())),
            }
            for cat in FIRST_AID_CATEGORIES
        ]
        return Response(
            {
                "emergency_number": "112",
                "count": len(categories),
                "categories": categories,
                "disclaimer": EMERGENCY_DISCLAIMER,
            },
            status=status.HTTP_200_OK,
        )


class FirstAidGuideListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdminRole()]
        return [AllowAny()]

    def get(self, request):
        language = (request.query_params.get("language") or "").strip().lower()
        category = (request.query_params.get("category") or "").strip().lower()
        q = (request.query_params.get("q") or "").strip()

        qs = FirstAidGuide.objects.prefetch_related("steps").filter(review_status="approved")
        if language in ("en", "hi"):
            qs = qs.filter(language=language)
        if category:
            qs = qs.filter(category=category)
        if q:
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(category__icontains=q)
                | Q(warning__icontains=q)
                | Q(emergency_help_note__icontains=q)
                | Q(steps__instruction__icontains=q)
                | Q(steps__avoid_note__icontains=q)
            ).distinct()

        guides = list(qs.order_by("category", "language", "-version"))
        return Response(
            {
                "emergency_number": "112",
                "count": len(guides),
                "language": language or "all",
                "results": FirstAidGuideSerializer(guides, many=True).data,
                "disclaimer": EMERGENCY_DISCLAIMER,
            },
            status=status.HTTP_200_OK,
        )

    @transaction.atomic
    def post(self, request):
        serializer = FirstAidGuideWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        guide = FirstAidGuide.objects.create(
            title=data["title"],
            category=data["category"],
            language=data["language"],
            warning=data["warning"],
            emergency_help_note=data["emergency_help_note"],
            illustration_key=data.get("illustration_key") or data["category"],
            review_date=data["review_date"],
            version=data["version"],
            review_status=data["review_status"],
        )

        for step in data["steps"]:
            FirstAidStep.objects.create(
                guide=guide,
                sequence_no=step["sequence_no"],
                instruction=step["instruction"],
                avoid_note=step.get("avoid_note"),
            )

        log_audit(
            user=request.user,
            action="FIRST_AID_GUIDE_CREATE",
            record_type="First_Aid_Guides",
            record_id=guide.guide_id,
            details=f"Created first-aid guide '{guide.title}' ({guide.category}/{guide.language} v{guide.version}).",
        )

        fresh = FirstAidGuide.objects.prefetch_related("steps").get(guide_id=guide.guide_id)
        return Response(
            {"message": "First-aid guide created.", "guide": FirstAidGuideSerializer(fresh).data},
            status=status.HTTP_201_CREATED,
        )


class FirstAidGuideDetailView(APIView):
    def get_permissions(self):
        if self.request.method == "PATCH":
            return [IsAdminRole()]
        return [AllowAny()]

    def get(self, request, guide_id: int):
        try:
            guide = FirstAidGuide.objects.prefetch_related("steps").get(
                guide_id=guide_id, review_status="approved"
            )
        except FirstAidGuide.DoesNotExist:
            return Response({"detail": "First-aid guide not found."}, status=status.HTTP_404_NOT_FOUND)

        return Response(
            {
                "emergency_number": "112",
                "guide": FirstAidGuideSerializer(guide).data,
                "disclaimer": EMERGENCY_DISCLAIMER,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, guide_id: int):
        try:
            guide = FirstAidGuide.objects.get(guide_id=guide_id)
        except FirstAidGuide.DoesNotExist:
            return Response({"detail": "First-aid guide not found."}, status=status.HTTP_404_NOT_FOUND)

        allowed = ["title", "warning", "emergency_help_note", "review_date", "version", "review_status"]
        updated_fields = []
        for field in allowed:
            if field in request.data:
                setattr(guide, field, request.data[field])
                updated_fields.append(field)

        if not updated_fields:
            return Response(
                {"detail": "Provide at least one updatable field."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        guide.save()
        log_audit(
            user=request.user,
            action="FIRST_AID_GUIDE_UPDATE",
            record_type="First_Aid_Guides",
            record_id=guide.guide_id,
            details=f"Updated fields {updated_fields} on guide #{guide.guide_id}.",
        )
        fresh = FirstAidGuide.objects.prefetch_related("steps").get(guide_id=guide.guide_id)
        return Response(
            {"message": "Guide updated.", "guide": FirstAidGuideSerializer(fresh).data},
            status=status.HTTP_200_OK,
        )
