"""Root URL configuration for Muras Market."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = 'Мурас Market — Панель управления'
admin.site.site_title = 'Мурас Market Admin'
admin.site.index_title = 'Управление платформой культурного наследия'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('accounts.urls')),
    path('', include('marketplace.urls')),
    path('', include('heritage.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
