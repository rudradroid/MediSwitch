"""Module A REST API Views: Medicine Search, Strict Substitutes, and Admin Management."""
from django.db import transaction
from django.db.models import Q
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import log_audit
from core.models import Ingredient, Medicine, MedicineIngredient, MedicinePrice
from core.permissions import IsAdminRole

from .matching import (
    CONSULTATION_NOTICE,
    compute_strict_substitutes,
    serialize_latest_price,
    serialize_medicine_summary,
)
from .serializers import MedicineCreateSerializer, MedicinePriceCreateSerializer


def _base_medicine_queryset():
    return Medicine.objects.prefetch_related(
        "medicine_ingredients__ingredient",
        "prices",
    )


class MedicineListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdminRole()]
        return [AllowAny()]

    def get(self, request):
        q = (request.query_params.get("q") or "").strip()
        dosage_form = (request.query_params.get("dosage_form") or "").strip()
        release_type = (request.query_params.get("release_type") or "").strip()
        requires_rx = request.query_params.get("requires_prescription")

        qs = _base_medicine_queryset()
        if q:
            qs = qs.filter(
                Q(brand_name__icontains=q)
                | Q(generic_name__icontains=q)
                | Q(manufacturer__icontains=q)
                | Q(medicine_ingredients__ingredient__ingredient_name__icontains=q)
            ).distinct()
        if dosage_form:
            qs = qs.filter(dosage_form__iexact=dosage_form)
        if release_type:
            qs = qs.filter(release_type__iexact=release_type)
        if requires_rx in ("true", "1", "yes"):
            qs = qs.filter(requires_prescription=True)
        elif requires_rx in ("false", "0", "no"):
            qs = qs.filter(requires_prescription=False)

        medicines = list(qs.order_by("brand_name"))
        results = [serialize_medicine_summary(med) for med in medicines]

        all_forms = sorted(set(Medicine.objects.values_list("dosage_form", flat=True)))
        all_releases = sorted(set(Medicine.objects.values_list("release_type", flat=True)))

        return Response(
            {
                "count": len(results),
                "query": q,
                "filters": {
                    "dosage_forms": all_forms,
                    "release_types": all_releases,
                },
                "results": results,
                "consultation_notice": CONSULTATION_NOTICE,
            },
            status=status.HTTP_200_OK,
        )

    @transaction.atomic
    def post(self, request):
        serializer = MedicineCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        medicine = Medicine.objects.create(
            brand_name=data["brand_name"],
            generic_name=data["generic_name"],
            manufacturer=data["manufacturer"],
            dosage_form=data["dosage_form"],
            route=data["route"],
            release_type=data["release_type"],
            requires_prescription=data["requires_prescription"],
            common_uses=data.get("common_uses"),
            info_source=data.get("info_source"),
        )

        for ing_data in data["ingredients"]:
            ing_obj, _ = Ingredient.objects.get_or_create(
                ingredient_name=ing_data["ingredient_name"]
            )
            MedicineIngredient.objects.create(
                medicine=medicine,
                ingredient=ing_obj,
                strength=ing_data["strength"],
                unit=ing_data["unit"],
            )

        if data.get("initial_price"):
            p = data["initial_price"]
            MedicinePrice.objects.create(
                medicine=medicine,
                pack_size=p["pack_size"],
                unit_count=p.get("unit_count"),
                pack_unit=p.get("pack_unit"),
                price=p["price"],
                source=p["source"],
                updated_at=p["updated_at"],
            )

        log_audit(
            user=request.user,
            action="MEDICINE_CREATE",
            record_type="Medicines",
            record_id=medicine.medicine_id,
            details=f"Admin added medicine '{medicine.brand_name}' ({medicine.generic_name}).",
        )

        fresh = _base_medicine_queryset().get(medicine_id=medicine.medicine_id)
        return Response(
            {"message": "Medicine created.", "medicine": serialize_medicine_summary(fresh)},
            status=status.HTTP_201_CREATED,
        )


class MedicineDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, medicine_id: int):
        try:
            med = _base_medicine_queryset().get(medicine_id=medicine_id)
        except Medicine.DoesNotExist:
            return Response({"detail": "Medicine not found."}, status=status.HTTP_404_NOT_FOUND)

        prices = sorted(med.prices.all(), key=lambda p: (p.updated_at, p.price_id), reverse=True)
        payload = serialize_medicine_summary(med)
        payload["price_history"] = [
            {
                "price_id": p.price_id,
                "pack_size": p.pack_size,
                "unit_count": float(p.unit_count) if p.unit_count is not None else None,
                "pack_unit": p.pack_unit,
                "price": float(p.price),
                "source": p.source,
                "updated_at": p.updated_at.isoformat(),
            }
            for p in prices
        ]
        return Response(
            {"medicine": payload, "consultation_notice": CONSULTATION_NOTICE},
            status=status.HTTP_200_OK,
        )


class MedicineSubstitutesView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, medicine_id: int):
        all_meds = list(_base_medicine_queryset().all())
        target = next((m for m in all_meds if m.medicine_id == medicine_id), None)
        if not target:
            return Response({"detail": "Medicine not found."}, status=status.HTTP_404_NOT_FOUND)

        result = compute_strict_substitutes(target, all_meds)
        return Response(result, status=status.HTTP_200_OK)


class MedicinePriceCreateView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, medicine_id: int):
        try:
            med = Medicine.objects.get(medicine_id=medicine_id)
        except Medicine.DoesNotExist:
            return Response({"detail": "Medicine not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = MedicinePriceCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        p = serializer.validated_data

        price_obj = MedicinePrice.objects.create(
            medicine=med,
            pack_size=p["pack_size"],
            unit_count=p.get("unit_count"),
            pack_unit=p.get("pack_unit"),
            price=p["price"],
            source=p["source"],
            updated_at=p["updated_at"],
        )

        log_audit(
            user=request.user,
            action="MEDICINE_PRICE_ADD",
            record_type="Medicine_Prices",
            record_id=price_obj.price_id,
            details=f"Added price INR {price_obj.price} ({price_obj.source}) for '{med.brand_name}'.",
        )

        fresh = _base_medicine_queryset().get(medicine_id=medicine_id)
        return Response(
            {
                "message": "Price record added.",
                "latest_price": serialize_latest_price(fresh),
            },
            status=status.HTTP_201_CREATED,
        )
