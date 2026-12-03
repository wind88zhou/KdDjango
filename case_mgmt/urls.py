from django.urls import path

from . import views

app_name = 'case_mgmt'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('cases/', views.case_list, name='case_list'),
    path('cases/new/', views.case_form, name='case_new'),
    path('cases/<int:pk>/edit/', views.case_form, name='case_edit'),
    path('cases/<int:pk>/delete/', views.case_delete, name='case_delete'),
    path('cases/<int:pk>/status/', views.case_status, name='case_status'),
    path('plan/new/', views.plan_create, name='plan_create'),
    path('report/generate/', views.generate_report, name='report_generate'),
]
