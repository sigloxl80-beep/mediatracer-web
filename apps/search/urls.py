from django.urls import path
from . import views

app_name = 'search'

urlpatterns = [
    path('', views.search_home, name='home'),
    path('buscar/', views.search_submit, name='submit'),
    path('resultado/<uuid:pk>/', views.search_results, name='results'),
    path('resultado/<uuid:pk>/estado/', views.search_status_api, name='status_api'),
    path('historial/', views.search_history, name='history'),
    path('historial/<uuid:pk>/eliminar/', views.search_delete, name='delete'),
]
