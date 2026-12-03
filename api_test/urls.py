from django.urls import path

from . import views

app_name = 'api_test'

urlpatterns = [
    path('', views.index, name='index'),
    path('case/new/', views.case_form, name='case_new'),
    path('case/<int:pk>/edit/', views.case_form, name='case_edit'),
    path('case/<int:pk>/delete/', views.case_delete, name='case_delete'),
    path('case/<int:pk>/run/', views.run_case, name='case_run'),
    path('run-all/', views.run_all, name='run_all'),
    path('report.json', views.export_report, name='report'),
]
