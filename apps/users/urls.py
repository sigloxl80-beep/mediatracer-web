from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    path('login/', views.user_login, name='login'),
    path('registro/', views.user_register, name='register'),
    path('salir/', views.user_logout, name='logout'),
    path('perfil/', views.user_profile, name='profile'),
]
