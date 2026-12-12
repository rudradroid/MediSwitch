"""Serializers for Module A Admin Medicine & Price Management."""
from rest_framework import serializers


class IngredientInputSerializer(serializers.Serializer):
    ingredient_name = serializers.CharField(max_length=180, trim_whitespace=True)
    strength = serializers.DecimalField(max_digits=10, decimal_places=3)
    unit = serializers.CharField(max_length=30, trim_whitespace=True)


class MedicinePriceCreateSerializer(serializers.Serializer):
    pack_size = serializers.CharField(max_length=100, trim_whitespace=True)
    unit_count = serializers.DecimalField(
        max_digits=10, decimal_places=2, required=False, allow_null=True
    )
    pack_unit = serializers.CharField(
        max_length=30, required=False, allow_blank=True, allow_null=True
    )
    price = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0)
    source = serializers.CharField(max_length=180, trim_whitespace=True)
    updated_at = serializers.DateField()

    def validate(self, attrs):
        unit_count = attrs.get("unit_count")
        pack_unit = (attrs.get("pack_unit") or "").strip() or None
        if unit_count is not None and unit_count <= 0:
            raise serializers.ValidationError({"unit_count": "unit_count must be greater than 0."})
        attrs["pack_unit"] = pack_unit
        return attrs


class MedicineCreateSerializer(serializers.Serializer):
    brand_name = serializers.CharField(max_length=180, trim_whitespace=True)
    generic_name = serializers.CharField(max_length=220, trim_whitespace=True)
    manufacturer = serializers.CharField(max_length=180, trim_whitespace=True)
    dosage_form = serializers.CharField(max_length=80, trim_whitespace=True)
    route = serializers.CharField(max_length=60, trim_whitespace=True)
    release_type = serializers.CharField(
        max_length=60, trim_whitespace=True, default="Immediate Release"
    )
    requires_prescription = serializers.BooleanField(default=False)
    common_uses = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    info_source = serializers.CharField(
        max_length=200, required=False, allow_blank=True, allow_null=True
    )
    ingredients = IngredientInputSerializer(many=True, min_length=1)
    initial_price = MedicinePriceCreateSerializer(required=False, allow_null=True)
