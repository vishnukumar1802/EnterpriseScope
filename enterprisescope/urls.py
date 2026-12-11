from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "EnterpriseScope Administration"
admin.site.site_title = "EnterpriseScope Admin"

urlpatterns = [
    path("admin/", admin.site.urls),       # user management (add / remove users)
    path("", include("core.urls")),
]
