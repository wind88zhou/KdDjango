"""Root URL configuration for the TestDev Platform."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('admin/', admin.site.urls),
    path('api-test/', include('api_test.urls')),
    path('ui-test/', include('ui_test.urls')),
    path('perf-test/', include('perf_test.urls')),
    path('case/', include('case_mgmt.urls')),
    path('ai-test/', include('ai_test.urls')),
    path('label/', include('data_label.urls')),
    path('reports/', include('reports.urls')),
    path('openapi/', include('openapi.urls')),
    path('allure/', include('allure_reports.urls')),
    path('scheduler/', include('scheduler_app.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# NOTE: The original learning apps (kdapp / funLife / KdTestApp) are preserved
# under legacy_src/ and at the project root as reference source code. They are
# not mounted here because their historical migrations conflict (two apps map
# to the same `bookinfo` table) and the platform does not depend on their data.
