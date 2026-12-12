"""Serializers & Distance Helpers for Module D (Medicine Delivery System)."""
from decimal import Decimal
import math
from rest_framework import serializers
from core.models import Delivery, Inventory, Order, OrderItem, Pharmacy


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2.0) ** 2
    return round(r * 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a)), 1)


class InventoryItemSerializer(serializers.ModelSerializer):
    medicine_id = serializers.IntegerField(source="medicine.medicine_id", read_only=True)
    brand_name = serializers.CharField(source="medicine.brand_name", read_only=True)
    generic_name = serializers.CharField(source="medicine.generic_name", read_only=True)
    dosage_form = serializers.CharField(source="medicine.dosage_form", read_only=True)
    release_type = serializers.CharField(source="medicine.release_type", read_only=True)
    requires_prescription = serializers.BooleanField(source="medicine.requires_prescription", read_only=True)

    class Meta:
        model = Inventory
        fields = [
            "inventory_id",
            "pharmacy_id",
            "medicine_id",
            "brand_name",
            "generic_name",
            "dosage_form",
            "release_type",
            "requires_prescription",
            "stock_quantity",
            "listed_price",
            "updated_at",
        ]


class PharmacySerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source="owner_user.name", read_only=True)
    distance_km = serializers.SerializerMethodField()
    inventory = serializers.SerializerMethodField()

    class Meta:
        model = Pharmacy
        fields = [
            "pharmacy_id",
            "owner_user_id",
            "owner_name",
            "name",
            "address",
            "area_locality",
            "city",
            "latitude",
            "longitude",
            "contact",
            "licence_reference",
            "verification_status",
            "estimated_fulfilment",
            "distance_km",
            "inventory",
            "created_at",
        ]

    def get_distance_km(self, obj):
        user_lat, user_lng = self.context.get("user_lat"), self.context.get("user_lng")
        if user_lat is not None and user_lng is not None and obj.latitude is not None and obj.longitude is not None:
            return haversine_km(float(user_lat), float(user_lng), float(obj.latitude), float(obj.longitude))
        return None

    def get_inventory(self, obj):
        if not self.context.get("include_inventory", True):
            return []
        q = (self.context.get("medicine_query") or "").strip().lower()
        items = list(obj.inventory_items.all())
        if q:
            items = [
                inv for inv in items
                if q in inv.medicine.brand_name.lower() or q in inv.medicine.generic_name.lower()
            ]
        items.sort(key=lambda inv: inv.medicine.brand_name.lower())
        return InventoryItemSerializer(items, many=True).data


class PharmacyRegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=180, trim_whitespace=True)
    address = serializers.CharField(trim_whitespace=True)
    area_locality = serializers.CharField(max_length=120, trim_whitespace=True)
    city = serializers.CharField(max_length=80, default="Lucknow")
    latitude = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)
    longitude = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)
    contact = serializers.CharField(max_length=30, trim_whitespace=True)
    licence_reference = serializers.CharField(max_length=120, trim_whitespace=True)
    estimated_fulfilment = serializers.CharField(max_length=100, required=False, default="45-60 mins (sample estimate)")

    def validate_licence_reference(self, value):
        if Pharmacy.objects.filter(licence_reference__iexact=value).exists():
            raise serializers.ValidationError("A pharmacy with this licence reference already exists.")
        return value


class InventoryUpsertSerializer(serializers.Serializer):
    medicine_id = serializers.IntegerField()
    stock_quantity = serializers.IntegerField(min_value=0)
    listed_price = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))


class OrderItemInputSerializer(serializers.Serializer):
    medicine_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1, max_value=100)


class OrderCreateSerializer(serializers.Serializer):
    pharmacy_id = serializers.IntegerField()
    delivery_address = serializers.CharField(min_length=5, trim_whitespace=True)
    payment_method = serializers.ChoiceField(choices=["COD", "ONLINE_DEMO"], default="COD")
    prescription_id = serializers.IntegerField(required=False, allow_null=True)
    items = OrderItemInputSerializer(many=True, min_length=1)


class OrderStatusUpdateSerializer(serializers.Serializer):
    order_status = serializers.ChoiceField(
        choices=["accepted", "clarification_needed", "packed", "dispatched", "delivered", "rejected", "cancelled"]
    )
    pharmacy_note = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    delivery_partner = serializers.CharField(max_length=150, required=False, allow_blank=True, allow_null=True)
    tracking_reference = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)


class OrderItemDetailSerializer(serializers.ModelSerializer):
    brand_name = serializers.CharField(source="medicine.brand_name", read_only=True)
    generic_name = serializers.CharField(source="medicine.generic_name", read_only=True)
    requires_prescription = serializers.BooleanField(source="medicine.requires_prescription", read_only=True)
    line_total = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = ["order_item_id", "medicine_id", "brand_name", "generic_name", "requires_prescription", "quantity", "unit_price", "line_total"]

    def get_line_total(self, obj):
        return float(obj.quantity * obj.unit_price)


class DeliveryDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Delivery
        fields = ["delivery_id", "delivery_partner", "tracking_reference", "delivery_status", "updated_at"]


class OrderDetailSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.name", read_only=True)
    user_mobile = serializers.CharField(source="user.mobile", read_only=True)
    pharmacy_name = serializers.CharField(source="pharmacy.name", read_only=True)
    pharmacy_area = serializers.CharField(source="pharmacy.area_locality", read_only=True)
    pharmacy_contact = serializers.CharField(source="pharmacy.contact", read_only=True)
    items = OrderItemDetailSerializer(many=True, read_only=True)
    delivery = DeliveryDetailSerializer(read_only=True)
    requires_prescription = serializers.SerializerMethodField()
    prescription_info = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "order_id",
            "user_id",
            "user_name",
            "user_mobile",
            "pharmacy_id",
            "pharmacy_name",
            "pharmacy_area",
            "pharmacy_contact",
            "prescription_id",
            "prescription_info",
            "requires_prescription",
            "delivery_address",
            "total_amount",
            "payment_method",
            "payment_status",
            "order_status",
            "pharmacy_note",
            "created_at",
            "updated_at",
            "items",
            "delivery",
        ]

    def get_requires_prescription(self, obj):
        return any(item.medicine.requires_prescription for item in obj.items.all())

    def get_prescription_info(self, obj):
        rx = obj.prescription
        if not rx:
            return None
        request = self.context.get("request")
        file_url = f"/media/{rx.file_reference.lstrip('/')}"
        if request:
            file_url = request.build_absolute_uri(file_url)
        return {
            "prescription_id": rx.prescription_id,
            "original_filename": rx.original_filename,
            "processing_status": rx.processing_status,
            "file_url": file_url,
            "items": [
                {
                    "confirmed_name": it.confirmed_name or it.extracted_name,
                    "strength": it.strength,
                    "frequency": it.frequency,
                    "duration": it.duration,
                }
                for it in rx.items.all()
            ],
        }
