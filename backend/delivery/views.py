"""Module D REST API Views: Pharmacy Discovery, Inventory, Orders & Fulfilment Workflow."""
from decimal import Decimal
from django.db import transaction
from django.db.models import Q
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import log_audit
from core.models import Delivery, Inventory, Medicine, Order, OrderItem, Pharmacy, Prescription
from core.permissions import IsAdminOrPharmacy, IsAdminRole, IsAuthenticatedUser

from .serializers import (
    InventoryItemSerializer,
    InventoryUpsertSerializer,
    OrderCreateSerializer,
    OrderDetailSerializer,
    OrderStatusUpdateSerializer,
    PharmacyRegisterSerializer,
    PharmacySerializer,
)

DELIVERY_COMPLIANCE_NOTE = (
    "MediSwitch demonstrates a pharmacy-partner coordination prototype using sample Lucknow pharmacies. "
    "Actual medicine sale and delivery require appropriately licensed pharmacies under Indian rules. "
    "Prescription-required (Rx) medicines are NEVER approved solely via OCR—pharmacist review is mandatory."
)

LUCKNOW_LOCATION_PRESETS = [
    {"name": "University of Lucknow (Babuganj)", "lat": 26.8639, "lng": 80.9355},
    {"name": "Hazratganj", "lat": 26.8467, "lng": 80.9462},
    {"name": "Gomti Nagar (Vibhuti Khand)", "lat": 26.8615, "lng": 81.0031},
    {"name": "Aliganj", "lat": 26.8920, "lng": 80.9445},
    {"name": "Indira Nagar (Munshi Pulia)", "lat": 26.8851, "lng": 80.9965},
    {"name": "Jankipuram", "lat": 26.9245, "lng": 80.9540},
]

ALLOWED_TRANSITIONS = {
    "requested": {"accepted", "clarification_needed", "rejected", "cancelled"},
    "verification_pending": {"accepted", "clarification_needed", "rejected", "cancelled"},
    "clarification_needed": {"accepted", "rejected", "cancelled"},
    "accepted": {"packed", "cancelled"},
    "packed": {"dispatched"},
    "dispatched": {"delivered"},
    "delivered": set(),
    "rejected": set(),
    "cancelled": set(),
}


def _parse_float(val):
    try:
        return float(val) if val not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _base_order_queryset():
    return Order.objects.select_related(
        "user", "pharmacy", "prescription", "delivery"
    ).prefetch_related("items__medicine", "prescription__items")


class PharmacyDiscoveryView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        area = (request.query_params.get("area") or "").strip()
        q = (request.query_params.get("q") or "").strip()
        lat = _parse_float(request.query_params.get("lat"))
        lng = _parse_float(request.query_params.get("lng"))

        qs = (
            Pharmacy.objects.select_related("owner_user")
            .prefetch_related("inventory_items__medicine")
            .filter(verification_status="verified")
        )
        if area:
            qs = qs.filter(Q(area_locality__icontains=area) | Q(address__icontains=area))
        if q:
            qs = qs.filter(
                Q(name__icontains=q)
                | Q(area_locality__icontains=q)
                | Q(inventory_items__medicine__brand_name__icontains=q)
                | Q(inventory_items__medicine__generic_name__icontains=q)
            ).distinct()

        pharmacies = list(qs)
        serialized = PharmacySerializer(
            pharmacies,
            many=True,
            context={
                "user_lat": lat,
                "user_lng": lng,
                "include_inventory": True,
                "medicine_query": q
                if q and not any(q.lower() in p.name.lower() or q.lower() in p.area_locality.lower() for p in pharmacies)
                else "",
            },
        ).data

        if lat is not None and lng is not None:
            serialized.sort(
                key=lambda p: (
                    p["distance_km"] is None,
                    p["distance_km"] if p["distance_km"] is not None else 9999.0,
                    p["name"].lower(),
                )
            )
        else:
            serialized.sort(key=lambda p: p["name"].lower())

        return Response(
            {
                "count": len(serialized),
                "location_presets": LUCKNOW_LOCATION_PRESETS,
                "results": serialized,
                "compliance_note": DELIVERY_COMPLIANCE_NOTE,
            },
            status=status.HTTP_200_OK,
        )


class PharmacyRegisterView(APIView):
    permission_classes = [IsAdminOrPharmacy]

    def post(self, request):
        serializer = PharmacyRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        pharmacy = Pharmacy.objects.create(
            owner_user=request.user,
            name=data["name"],
            address=data["address"],
            area_locality=data["area_locality"],
            city=data["city"],
            latitude=data.get("latitude"),
            longitude=data.get("longitude"),
            contact=data["contact"],
            licence_reference=data["licence_reference"],
            verification_status="pending",
            estimated_fulfilment=data.get("estimated_fulfilment"),
        )

        log_audit(
            user=request.user,
            action="PHARMACY_REGISTER",
            record_type="Pharmacies",
            record_id=pharmacy.pharmacy_id,
            details=f"Registered pharmacy '{pharmacy.name}' pending admin review.",
        )

        return Response(
            {
                "message": "Pharmacy submitted for administrative verification.",
                "pharmacy": PharmacySerializer(pharmacy, context={"include_inventory": False}).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminPharmacyListView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        pharmacies = Pharmacy.objects.select_related("owner_user").all().order_by("pharmacy_id")
        return Response(
            {
                "count": pharmacies.count(),
                "results": PharmacySerializer(pharmacies, many=True, context={"include_inventory": False}).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminPharmacyVerifyView(APIView):
    permission_classes = [IsAdminRole]

    def patch(self, request, pharmacy_id: int):
        try:
            pharmacy = Pharmacy.objects.get(pharmacy_id=pharmacy_id)
        except Pharmacy.DoesNotExist:
            return Response({"detail": "Pharmacy not found."}, status=status.HTTP_404_NOT_FOUND)

        new_status = (request.data.get("verification_status") or "").strip().lower()
        if new_status not in ("verified", "rejected", "pending"):
            return Response(
                {"detail": "verification_status must be 'verified', 'rejected', or 'pending'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        pharmacy.verification_status = new_status
        if new_status == "verified" and (
            not pharmacy.estimated_fulfilment or "pending" in pharmacy.estimated_fulfilment.lower()
        ):
            pharmacy.estimated_fulfilment = "35-50 mins (sample estimate)"
        pharmacy.save(update_fields=["verification_status", "estimated_fulfilment"])

        log_audit(
            user=request.user,
            action="PHARMACY_VERIFY",
            record_type="Pharmacies",
            record_id=pharmacy.pharmacy_id,
            details=f"Admin set pharmacy '{pharmacy.name}' status to '{new_status}'.",
        )

        return Response(
            {
                "message": f"Pharmacy status updated to '{new_status}'.",
                "pharmacy": PharmacySerializer(pharmacy, context={"include_inventory": False}).data,
            },
            status=status.HTTP_200_OK,
        )


class MyPharmaciesDashboardView(APIView):
    permission_classes = [IsAdminOrPharmacy]

    def get(self, request):
        qs = Pharmacy.objects.select_related("owner_user").prefetch_related("inventory_items__medicine")
        if request.user.role != "admin":
            qs = qs.filter(owner_user=request.user)

        pharmacies = list(qs.order_by("pharmacy_id"))
        pharm_ids = [p.pharmacy_id for p in pharmacies]
        orders = list(_base_order_queryset().filter(pharmacy_id__in=pharm_ids).order_by("-created_at", "-order_id")[:50])

        return Response(
            {
                "pharmacies": PharmacySerializer(pharmacies, many=True, context={"include_inventory": True}).data,
                "orders": OrderDetailSerializer(orders, many=True, context={"request": request}).data,
                "compliance_note": DELIVERY_COMPLIANCE_NOTE,
            },
            status=status.HTTP_200_OK,
        )


class PharmacyInventoryUpsertView(APIView):
    permission_classes = [IsAdminOrPharmacy]

    def post(self, request, pharmacy_id: int):
        try:
            pharmacy = Pharmacy.objects.get(pharmacy_id=pharmacy_id)
        except Pharmacy.DoesNotExist:
            return Response({"detail": "Pharmacy not found."}, status=status.HTTP_404_NOT_FOUND)

        if request.user.role != "admin" and pharmacy.owner_user_id != request.user.user_id:
            return Response({"detail": "You can only update inventory for your own pharmacy."}, status=status.HTTP_403_FORBIDDEN)

        serializer = InventoryUpsertSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            med = Medicine.objects.get(medicine_id=data["medicine_id"])
        except Medicine.DoesNotExist:
            return Response({"detail": "Medicine not found."}, status=status.HTTP_404_NOT_FOUND)

        inv, created = Inventory.objects.update_or_create(
            pharmacy=pharmacy,
            medicine=med,
            defaults={"stock_quantity": data["stock_quantity"], "listed_price": data["listed_price"]},
        )

        log_audit(
            user=request.user,
            action="INVENTORY_UPDATE" if not created else "INVENTORY_ADD",
            record_type="Inventory",
            record_id=inv.inventory_id,
            details=f"{pharmacy.name}: set '{med.brand_name}' stock={inv.stock_quantity}, price=INR {inv.listed_price}.",
        )

        return Response(
            {"message": "Inventory saved.", "inventory_item": InventoryItemSerializer(inv).data},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class OrderListCreateView(APIView):
    permission_classes = [IsAuthenticatedUser]

    def get(self, request):
        qs = _base_order_queryset()
        if request.user.role == "admin":
            pass
        elif request.user.role == "pharmacy":
            qs = qs.filter(Q(user=request.user) | Q(pharmacy__owner_user=request.user))
        else:
            qs = qs.filter(user=request.user)

        orders = list(qs.order_by("-created_at", "-order_id")[:50])
        return Response(
            {
                "count": len(orders),
                "results": OrderDetailSerializer(orders, many=True, context={"request": request}).data,
                "compliance_note": DELIVERY_COMPLIANCE_NOTE,
            },
            status=status.HTTP_200_OK,
        )

    @transaction.atomic
    def post(self, request):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        pharmacy = Pharmacy.objects.filter(
            pharmacy_id=data["pharmacy_id"], verification_status="verified"
        ).first()
        if not pharmacy:
            return Response({"detail": "Selected pharmacy was not found or is not yet verified."}, status=status.HTTP_400_BAD_REQUEST)

        merged_qty = {}
        for entry in data["items"]:
            mid = entry["medicine_id"]
            merged_qty[mid] = merged_qty.get(mid, 0) + entry["quantity"]

        inv_map = {
            inv.medicine_id: inv
            for inv in Inventory.objects.select_related("medicine").filter(
                pharmacy=pharmacy, medicine_id__in=merged_qty.keys()
            )
        }

        order_lines = []
        total_amount = Decimal("0.00")
        needs_rx = False

        for mid, qty in merged_qty.items():
            inv = inv_map.get(mid)
            if not inv:
                return Response({"detail": f"Medicine ID #{mid} is not listed in {pharmacy.name}'s inventory."}, status=status.HTTP_400_BAD_REQUEST)
            if inv.stock_quantity < qty:
                return Response(
                    {"detail": f"Insufficient stock for '{inv.medicine.brand_name}' at {pharmacy.name}."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if inv.medicine.requires_prescription:
                needs_rx = True
            total_amount += Decimal(inv.listed_price) * qty
            order_lines.append((inv.medicine, qty, inv.listed_price))

        prescription = None
        rx_id = data.get("prescription_id")
        if rx_id:
            prescription = Prescription.objects.filter(prescription_id=rx_id, user=request.user).first()
            if not prescription:
                return Response({"detail": "Attached prescription was not found in your account."}, status=status.HTTP_400_BAD_REQUEST)

        if needs_rx and not prescription:
            return Response(
                {"detail": "Prescription Required (Rx): Attach a prescription so the pharmacy can manually verify it before accepting your order."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        initial_status = "verification_pending" if needs_rx else "requested"
        payment_method = data["payment_method"]
        payment_status = "paid_demo" if payment_method == "ONLINE_DEMO" else "cod_due"

        order = Order.objects.create(
            user=request.user,
            pharmacy=pharmacy,
            prescription=prescription,
            delivery_address=data["delivery_address"],
            total_amount=total_amount,
            payment_method=payment_method,
            payment_status=payment_status,
            order_status=initial_status,
        )

        for med, qty, unit_price in order_lines:
            OrderItem.objects.create(order=order, medicine=med, quantity=qty, unit_price=unit_price)

        Delivery.objects.create(
            order=order,
            delivery_partner=f"{pharmacy.name} Delivery (Prototype)",
            tracking_reference=f"MSW-LKO-{order.order_id:04d}",
            delivery_status="pending",
        )

        log_audit(
            user=request.user,
            action="ORDER_CREATE",
            record_type="Orders",
            record_id=order.order_id,
            details=f"Placed order #{order.order_id} at '{pharmacy.name}' (INR {total_amount}, status='{initial_status}').",
        )

        fresh = _base_order_queryset().get(order_id=order.order_id)
        return Response(
            {
                "message": "Order submitted.",
                "order": OrderDetailSerializer(fresh, context={"request": request}).data,
            },
            status=status.HTTP_201_CREATED,
        )


class OrderStatusUpdateView(APIView):
    permission_classes = [IsAuthenticatedUser]

    @transaction.atomic
    def patch(self, request, order_id: int):
        order = _base_order_queryset().filter(order_id=order_id).first()
        if not order:
            return Response({"detail": "Order not found."}, status=status.HTTP_404_NOT_FOUND)

        is_admin = request.user.role == "admin"
        is_pharmacy_owner = request.user.role == "pharmacy" and order.pharmacy.owner_user_id == request.user.user_id
        is_order_customer = order.user_id == request.user.user_id

        serializer = OrderStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["order_status"]
        note = serializer.validated_data.get("pharmacy_note")
        partner = serializer.validated_data.get("delivery_partner")
        tracking = serializer.validated_data.get("tracking_reference")

        if new_status == "cancelled":
            if not (is_order_customer or is_pharmacy_owner or is_admin):
                return Response({"detail": "Not authorized to cancel this order."}, status=status.HTTP_403_FORBIDDEN)
            if is_order_customer and not (is_pharmacy_owner or is_admin):
                if order.order_status not in ("requested", "verification_pending", "clarification_needed"):
                    return Response({"detail": "Orders can only be cancelled before acceptance/packing."}, status=status.HTTP_400_BAD_REQUEST)
        else:
            if not (is_pharmacy_owner or is_admin):
                return Response({"detail": "Only the fulfilling pharmacy or an admin can update order status."}, status=status.HTTP_403_FORBIDDEN)

        allowed_next = ALLOWED_TRANSITIONS.get(order.order_status, set())
        if new_status not in allowed_next:
            return Response({"detail": f"Invalid transition from '{order.order_status}' to '{new_status}'."}, status=status.HTTP_400_BAD_REQUEST)

        if new_status == "accepted":
            for oi in order.items.all():
                inv = Inventory.objects.select_for_update().filter(pharmacy=order.pharmacy, medicine=oi.medicine).first()
                if not inv or inv.stock_quantity < oi.quantity:
                    return Response({"detail": f"Insufficient stock for '{oi.medicine.brand_name}'."}, status=status.HTTP_400_BAD_REQUEST)
                inv.stock_quantity -= oi.quantity
                inv.save(update_fields=["stock_quantity"])

        old_status = order.order_status
        order.order_status = new_status
        if note is not None:
            order.pharmacy_note = note.strip() or None
        order.save(update_fields=["order_status", "pharmacy_note", "updated_at"])

        delivery, _ = Delivery.objects.get_or_create(
            order=order,
            defaults={
                "delivery_partner": f"{order.pharmacy.name} Delivery (Prototype)",
                "tracking_reference": f"MSW-LKO-{order.order_id:04d}",
            },
        )
        status_to_delivery = {
            "accepted": "assigned",
            "packed": "packed",
            "dispatched": "out_for_delivery",
            "delivered": "delivered",
            "rejected": "cancelled",
            "cancelled": "cancelled",
        }
        if new_status in status_to_delivery:
            delivery.delivery_status = status_to_delivery[new_status]
        if partner:
            delivery.delivery_partner = partner.strip()
        if tracking:
            delivery.tracking_reference = tracking.strip()
        delivery.save()

        log_audit(
            user=request.user,
            action="ORDER_STATUS_UPDATE",
            record_type="Orders",
            record_id=order.order_id,
            details=f"Order #{order.order_id}: '{old_status}' -> '{new_status}'.",
        )

        fresh = _base_order_queryset().get(order_id=order.order_id)
        return Response(
            {"message": f"Order status updated to '{new_status}'.", "order": OrderDetailSerializer(fresh, context={"request": request}).data},
            status=status.HTTP_200_OK,
        )
