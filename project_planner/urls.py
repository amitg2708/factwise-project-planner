from django.urls import path
from . import views

urlpatterns = [
    # Users API
    path('api/users/create/', views.user_create, name='user_create'),
    path('api/users/list/', views.user_list, name='user_list'),
    path('api/users/describe/', views.user_describe, name='user_describe'),
    path('api/users/update/', views.user_update, name='user_update'),
    path('api/users/teams/', views.user_teams, name='user_teams'),

    # Teams API
    path('api/teams/create/', views.team_create, name='team_create'),
    path('api/teams/list/', views.team_list, name='team_list'),
    path('api/teams/describe/', views.team_describe, name='team_describe'),
    path('api/teams/update/', views.team_update, name='team_update'),
    path('api/teams/add_users/', views.team_add_users, name='team_add_users'),
    path('api/teams/remove_users/', views.team_remove_users, name='team_remove_users'),
    path('api/teams/users/', views.team_users, name='team_users'),

    # Boards & Tasks API
    path('api/boards/create/', views.board_create, name='board_create'),
    path('api/boards/close/', views.board_close, name='board_close'),
    path('api/boards/add_task/', views.board_add_task, name='board_add_task'),
    path('api/boards/update_task_status/', views.board_update_task_status, name='board_update_task_status'),
    path('api/boards/list/', views.board_list, name='board_list'),
    path('api/boards/export/', views.board_export, name='board_export'),
]
