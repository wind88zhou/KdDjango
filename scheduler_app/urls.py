from django.urls import path

from . import views

app_name = 'scheduler_app'

urlpatterns = [
    path('', views.index, name='index'),
    path('targets/<str:task_type>/', views.targets, name='targets'),
    path('create/', views.create, name='create'),
    path('<int:pk>/toggle/', views.toggle, name='toggle'),
    path('<int:pk>/run/', views.run_now, name='run_now'),
    path('<int:pk>/delete/', views.delete, name='delete'),
    path('<int:pk>/logs/', views.logs_json, name='logs'),
]
