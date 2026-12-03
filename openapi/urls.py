from django.urls import path

from . import views

app_name = 'openapi'

urlpatterns = [
    path('', views.docs, name='docs'),
    path('tokens/', views.create_token, name='create_token'),
    path('tokens/<int:token_id>/revoke/', views.revoke_token, name='revoke_token'),
    path('status/', views.status, name='status'),
    path('cases/<str:module>/', views.cases, name='cases'),
    path('run/api/<int:case_id>/', views.run_api_case, name='run_api'),
    path('run/ui/<int:case_id>/', views.run_ui_case, name='run_ui'),
    path('run/perf/<int:task_id>/', views.run_perf_task, name='run_perf'),
]
