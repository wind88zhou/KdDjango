from django.urls import path

from . import views

app_name = 'ai_test'

urlpatterns = [
    path('', views.index, name='index'),
    path('dataset/<int:pk>/', views.dataset_detail, name='dataset_detail'),
    path('dataset/new/', views.dataset_create, name='dataset_create'),
    path('dataset/<int:pk>/case/add/', views.case_add, name='case_add'),
    path('dataset/<int:pk>/run/', views.run_eval, name='run_eval'),
    path('run/<int:pk>/', views.run_detail, name='run_detail'),
]
