from django.urls import path

from . import views

app_name = 'perf_test'

urlpatterns = [
    path('', views.index, name='index'),
    path('task/new/', views.task_form, name='task_new'),
    path('task/<int:pk>/edit/', views.task_form, name='task_edit'),
    path('task/<int:pk>/delete/', views.task_delete, name='task_delete'),
    path('task/<int:pk>/run/', views.run_task, name='task_run'),
    path('task/<int:pk>/locustfile.py', views.locust_script, name='locust'),
]
