from django.urls import path

from . import views

app_name = 'tasks'

urlpatterns = [
    path('', views.task_list, name='task_list'),
    path('create/', views.task_create, name='task_create'),
    path('<int:pk>/', views.task_detail, name='task_detail'),
    path('<int:pk>/edit/', views.task_edit, name='task_edit'),
    path('<int:pk>/delete/', views.task_delete, name='task_delete'),
    path('<int:pk>/assign/', views.task_assign, name='task_assign'),
    path('<int:pk>/status/', views.task_change_status, name='task_change_status'),
    path('<int:pk>/comment/', views.task_add_comment, name='task_add_comment'),
]
