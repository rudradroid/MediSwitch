"""Module C URL routes (mounted under /api/prescriptions/)."""
from django.urls import path
from .views import (
    PrescriptionAnalyzeView,
    PrescriptionConfirmView,
    PrescriptionDetailView,
    PrescriptionListView,
)

urlpatterns = [
    path("", PrescriptionListView.as_view(), name="prescription-list"),
    path("analyze/", PrescriptionAnalyzeView.as_view(), name="prescription-analyze"),
    path("<int:prescription_id>/", PrescriptionDetailView.as_view(), name="prescription-detail"),
    path("<int:prescription_id>/confirm/", PrescriptionConfirmView.as_view(), name="prescription-confirm"),
]
