from django.urls import path

from . import views

app_name = 'data_label'

urlpatterns = [
    path('', views.index, name='index'),
    path('task/new/', views.task_create, name='task_create'),
    path('task/<int:pk>/', views.task_detail, name='task_detail'),
    path('task/<int:pk>/import/', views.import_items, name='import_items'),
    path('task/<int:pk>/export/', views.export_data, name='export'),
    path('item/<int:item_pk>/label/', views.submit_label, name='submit_label'),
]
