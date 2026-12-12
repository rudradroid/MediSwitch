"""Module D URL routes (mounted under /api/delivery/)."""
from django.urls import path
from .views import (
    AdminPharmacyListView,
    AdminPharmacyVerifyView,
    MyPharmaciesDashboardView,
    OrderListCreateView,
    OrderStatusUpdateView,
    PharmacyDiscoveryView,
    PharmacyInventoryUpsertView,
    PharmacyRegisterView,
)

urlpatterns = [
    path("pharmacies/", PharmacyDiscoveryView.as_view(), name="delivery-pharmacies"),
    path("pharmacies/register/", PharmacyRegisterView.as_view(), name="delivery-pharmacy-register"),
    path("pharmacy/mine/", MyPharmaciesDashboardView.as_view(), name="delivery-pharmacy-mine"),
    path("pharmacy/<int:pharmacy_id>/inventory/", PharmacyInventoryUpsertView.as_view(), name="delivery-pharmacy-inventory"),
    path("orders/", OrderListCreateView.as_view(), name="delivery-orders"),
    path("orders/<int:order_id>/status/", OrderStatusUpdateView.as_view(), name="delivery-order-status"),
    path("admin/pharmacies/", AdminPharmacyListView.as_view(), name="admin-pharmacies"),
    path("admin/pharmacies/<int:pharmacy_id>/verify/", AdminPharmacyVerifyView.as_view(), name="admin-pharmacy-verify"),
]
