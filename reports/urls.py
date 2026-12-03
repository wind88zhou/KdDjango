from django.urls import path

from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.index, name='index'),
    path('export/json/', views.export_json, name='export_json'),
    path('export/html/', views.export_html, name='export_html'),
]
