"""MediSwitch Root URL Configuration."""
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

urlpatterns = [
    path("api/", include("core.urls")),
    path("api/medicines/", include("medicines.urls")),
    path("api/first-aid/", include("first_aid.urls")),
    path("api/prescriptions/", include("prescriptions.urls")),
    path("api/delivery/", include("delivery.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
