from django.urls import path

from . import views

app_name = 'allure_reports'

urlpatterns = [
    path('', views.index, name='index'),
    path('generate/', views.generate, name='generate'),
    path('<int:pk>/', views.detail, name='detail'),
    path('<int:pk>/view/', views.view_html, name='view_html'),
    path('<int:pk>/results.zip/', views.download_results, name='download_results'),
    path('<int:pk>/report.html/', views.download_html, name='download_html'),
    path('<int:pk>/delete/', views.delete, name='delete'),
]
