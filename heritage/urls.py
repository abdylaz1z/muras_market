"""URL routes for the cultural library and workshops."""

from django.urls import path

from .views import article_detail_view, article_list_view, workshop_detail_view, workshop_list_view

app_name = 'heritage'

urlpatterns = [
    path('heritage/', article_list_view, name='article_list'),
    path('heritage/<int:pk>/', article_detail_view, name='article_detail'),
    path('workshops/', workshop_list_view, name='workshop_list'),
    path('workshops/<int:pk>/', workshop_detail_view, name='workshop_detail'),
]