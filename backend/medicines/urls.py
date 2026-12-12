"""Module A URL routes (mounted under /api/medicines/)."""
from django.urls import path
from .views import (
    MedicineDetailView,
    MedicineListCreateView,
    MedicinePriceCreateView,
    MedicineSubstitutesView,
)

urlpatterns = [
    path("", MedicineListCreateView.as_view(), name="medicine-list-create"),
    path("<int:medicine_id>/", MedicineDetailView.as_view(), name="medicine-detail"),
    path("<int:medicine_id>/substitutes/", MedicineSubstitutesView.as_view(), name="medicine-substitutes"),
    path("<int:medicine_id>/prices/", MedicinePriceCreateView.as_view(), name="medicine-price-create"),
]
