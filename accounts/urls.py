"""URL routes for accounts app."""

from django.urls import path

from .views import (
    CustomLoginView,
    CustomLogoutView,
    artisan_detail_view,
    artisan_list_view,
    dashboard_view,
    register_view,
)

app_name = 'accounts'

urlpatterns = [
    path('register/', register_view, name='register'),
    path('login/', CustomLoginView.as_view(), name='login'),
    path('logout/', CustomLogoutView.as_view(), name='logout'),
    path('dashboard/', dashboard_view, name='dashboard'),
    path('artisans/', artisan_list_view, name='artisan_list'),
    path('artisans/<int:pk>/', artisan_detail_view, name='artisan_detail'),
]
