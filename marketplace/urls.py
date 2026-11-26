"""URL routes for marketplace app."""

from django.urls import path

from .views import (
    home_view,
    order_status_update_view,
    orders_view,
    product_create_view,
    product_delete_view,
    product_detail_view,
    product_edit_view,
    product_list_view,
)

app_name = 'marketplace'

urlpatterns = [
    path('', home_view, name='home'),
    path('products/', product_list_view, name='product_list'),
    path('products/create/', product_create_view, name='product_create'),
    path('products/<int:pk>/', product_detail_view, name='product_detail'),
    path('products/<int:pk>/edit/', product_edit_view, name='product_edit'),
    path('products/<int:pk>/delete/', product_delete_view, name='product_delete'),
    path('orders/', orders_view, name='orders'),
    path('orders/<int:pk>/status/', order_status_update_view, name='order_status_update'),
]
