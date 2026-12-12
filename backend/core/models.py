"""
MediSwitch Core ORM Models
Mapped 1:1 to the 15 MySQL tables defined in backend/database/schema.sql
and docs/Projec.docx (Section 6.1).
"""
from django.contrib.auth.hashers import check_password as django_check_password
from django.contrib.auth.hashers import make_password as django_make_password
from django.db import models


class User(models.Model):
    ROLE_USER = "user"
    ROLE_PHARMACY = "pharmacy"
    ROLE_ADMIN = "admin"
    ROLE_CHOICES = [
        (ROLE_USER, "User"),
        (ROLE_PHARMACY, "Pharmacy"),
        (ROLE_ADMIN, "Admin"),
    ]

    user_id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=120)
    email = models.EmailField(max_length=191, unique=True, null=True, blank=True)
    mobile = models.CharField(max_length=20, unique=True, null=True, blank=True)
    password_hash = models.CharField(max_length=255)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_USER)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "users"

    @property
    def is_authenticated(self) -> bool:
        return True

    @property
    def is_anonymous(self) -> bool:
        return False

    def set_password(self, raw_password: str) -> None:
        self.password_hash = django_make_password(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return django_check_password(raw_password, self.password_hash)

    def __str__(self) -> str:
        return f"{self.name} ({self.role})"


class Medicine(models.Model):
    medicine_id = models.BigAutoField(primary_key=True)
    brand_name = models.CharField(max_length=180)
    generic_name = models.CharField(max_length=220)
    manufacturer = models.CharField(max_length=180)
    dosage_form = models.CharField(max_length=80)
    route = models.CharField(max_length=60)
    release_type = models.CharField(max_length=60, default="Immediate Release")
    requires_prescription = models.BooleanField(default=False)
    common_uses = models.TextField(null=True, blank=True)
    info_source = models.CharField(max_length=200, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "medicines"

    def __str__(self) -> str:
        return f"{self.brand_name} ({self.generic_name})"


class Ingredient(models.Model):
    ingredient_id = models.BigAutoField(primary_key=True)
    ingredient_name = models.CharField(max_length=180, unique=True)

    class Meta:
        managed = False
        db_table = "ingredients"

    def __str__(self) -> str:
        return self.ingredient_name


class MedicineIngredient(models.Model):
    medicine_ingredient_id = models.BigAutoField(primary_key=True)
    medicine = models.ForeignKey(
        Medicine, on_delete=models.CASCADE, db_column="medicine_id", related_name="medicine_ingredients"
    )
    ingredient = models.ForeignKey(
        Ingredient, on_delete=models.RESTRICT, db_column="ingredient_id", related_name="medicine_links"
    )
    strength = models.DecimalField(max_digits=10, decimal_places=3)
    unit = models.CharField(max_length=30)

    class Meta:
        managed = False
        db_table = "medicine_ingredients"
        unique_together = (("medicine", "ingredient"),)


class MedicinePrice(models.Model):
    price_id = models.BigAutoField(primary_key=True)
    medicine = models.ForeignKey(
        Medicine, on_delete=models.CASCADE, db_column="medicine_id", related_name="prices"
    )
    pack_size = models.CharField(max_length=100)
    unit_count = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    pack_unit = models.CharField(max_length=30, null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    source = models.CharField(max_length=180)
    updated_at = models.DateField()

    class Meta:
        managed = False
        db_table = "medicine_prices"


class FirstAidGuide(models.Model):
    guide_id = models.BigAutoField(primary_key=True)
    title = models.CharField(max_length=200)
    category = models.CharField(max_length=40)
    language = models.CharField(max_length=5, default="en")
    warning = models.TextField()
    emergency_help_note = models.TextField()
    illustration_key = models.CharField(max_length=80, null=True, blank=True)
    review_date = models.DateField()
    version = models.CharField(max_length=20, default="1.0")
    review_status = models.CharField(max_length=20, default="approved")

    class Meta:
        managed = False
        db_table = "first_aid_guides"


class FirstAidStep(models.Model):
    step_id = models.BigAutoField(primary_key=True)
    guide = models.ForeignKey(
        FirstAidGuide, on_delete=models.CASCADE, db_column="guide_id", related_name="steps"
    )
    sequence_no = models.PositiveIntegerField()
    instruction = models.TextField()
    avoid_note = models.TextField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "first_aid_steps"
        ordering = ["sequence_no"]


class Prescription(models.Model):
    prescription_id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, db_column="user_id", related_name="prescriptions"
    )
    file_reference = models.CharField(max_length=500)
    original_filename = models.CharField(max_length=255, null=True, blank=True)
    raw_ocr_text = models.TextField(null=True, blank=True)
    upload_date = models.DateTimeField(auto_now_add=True)
    processing_status = models.CharField(max_length=30, default="uploaded")

    class Meta:
        managed = False
        db_table = "prescriptions"


class PrescriptionItem(models.Model):
    item_id = models.BigAutoField(primary_key=True)
    prescription = models.ForeignKey(
        Prescription, on_delete=models.CASCADE, db_column="prescription_id", related_name="items"
    )
    matched_medicine = models.ForeignKey(
        Medicine, on_delete=models.SET_NULL, db_column="matched_medicine_id", null=True, blank=True
    )
    extracted_name = models.CharField(max_length=220)
    confirmed_name = models.CharField(max_length=220, null=True, blank=True)
    strength = models.CharField(max_length=80, null=True, blank=True)
    dosage_text = models.CharField(max_length=255, null=True, blank=True)
    frequency = models.CharField(max_length=120, null=True, blank=True)
    duration = models.CharField(max_length=120, null=True, blank=True)
    is_uncertain = models.BooleanField(default=True)
    confidence_note = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "prescription_items"


class Pharmacy(models.Model):
    pharmacy_id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey(
        User, on_delete=models.RESTRICT, db_column="owner_user_id", related_name="pharmacies"
    )
    name = models.CharField(max_length=180)
    address = models.TextField()
    area_locality = models.CharField(max_length=120)
    city = models.CharField(max_length=80, default="Lucknow")
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    contact = models.CharField(max_length=30)
    licence_reference = models.CharField(max_length=120, unique=True)
    verification_status = models.CharField(max_length=20, default="pending")
    estimated_fulfilment = models.CharField(max_length=100, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "pharmacies"


class Inventory(models.Model):
    inventory_id = models.BigAutoField(primary_key=True)
    pharmacy = models.ForeignKey(
        Pharmacy, on_delete=models.CASCADE, db_column="pharmacy_id", related_name="inventory_items"
    )
    medicine = models.ForeignKey(
        Medicine, on_delete=models.CASCADE, db_column="medicine_id", related_name="pharmacy_stocks"
    )
    stock_quantity = models.PositiveIntegerField(default=0)
    listed_price = models.DecimalField(max_digits=10, decimal_places=2)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = "inventory"
        unique_together = (("pharmacy", "medicine"),)


class Order(models.Model):
    order_id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(
        User, on_delete=models.RESTRICT, db_column="user_id", related_name="orders"
    )
    pharmacy = models.ForeignKey(
        Pharmacy, on_delete=models.RESTRICT, db_column="pharmacy_id", related_name="orders"
    )
    prescription = models.ForeignKey(
        Prescription, on_delete=models.SET_NULL, db_column="prescription_id", null=True, blank=True
    )
    delivery_address = models.TextField()
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=20, default="COD")
    payment_status = models.CharField(max_length=20, default="cod_due")
    order_status = models.CharField(max_length=30, default="requested")
    pharmacy_note = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = "orders"


class OrderItem(models.Model):
    order_item_id = models.BigAutoField(primary_key=True)
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, db_column="order_id", related_name="items"
    )
    medicine = models.ForeignKey(
        Medicine, on_delete=models.RESTRICT, db_column="medicine_id"
    )
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        managed = False
        db_table = "order_items"


class Delivery(models.Model):
    delivery_id = models.BigAutoField(primary_key=True)
    order = models.OneToOneField(
        Order, on_delete=models.CASCADE, db_column="order_id", related_name="delivery"
    )
    delivery_partner = models.CharField(max_length=150, default="Pharmacy Self-Delivery (Prototype)")
    tracking_reference = models.CharField(max_length=100, null=True, blank=True)
    delivery_status = models.CharField(max_length=30, default="pending")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = "deliveries"


class AuditLog(models.Model):
    log_id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, db_column="user_id", null=True, blank=True, related_name="audit_logs"
    )
    action = models.CharField(max_length=120)
    record_type = models.CharField(max_length=80)
    record_id = models.CharField(max_length=80, null=True, blank=True)
    details = models.TextField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "audit_logs"
        ordering = ["-timestamp", "-log_id"]
