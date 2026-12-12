"""Module B URL routes (mounted under /api/first-aid/)."""
from django.urls import path
from .views import (
    FirstAidCategoryListView,
    FirstAidGuideDetailView,
    FirstAidGuideListCreateView,
)

urlpatterns = [
    path("categories/", FirstAidCategoryListView.as_view(), name="first-aid-categories"),
    path("guides/", FirstAidGuideListCreateView.as_view(), name="first-aid-guides"),
    path("guides/<int:guide_id>/", FirstAidGuideDetailView.as_view(), name="first-aid-guide-detail"),
]
