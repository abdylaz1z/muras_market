"""Admin configuration for accounts app."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import ArtisanProfile, User


class ArtisanProfileInline(admin.StackedInline):
    model = ArtisanProfile
    can_delete = False
    extra = 0


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'is_staff', 'is_active')
    list_filter = ('role', 'is_staff', 'is_active')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'phone')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Роль и контакты в Мурас Market', {'fields': ('role', 'phone')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Роль и контакты в Мурас Market', {'fields': ('role', 'phone')}),
    )
    inlines = [ArtisanProfileInline]


@admin.register(ArtisanProfile)
class ArtisanProfileAdmin(admin.ModelAdmin):
    list_display = ('get_display_name', 'user', 'region', 'specialization', 'experience_years', 'is_verified')
    list_filter = ('is_verified', 'region', 'specialization')
    search_fields = ('display_name', 'user__username', 'user__first_name', 'user__last_name', 'region', 'specialization')
    list_editable = ('is_verified',)
    actions = ['approve_artisans', 'unapprove_artisans']

    @admin.action(description='Подтвердить выбранных мастеров')
    def approve_artisans(self, request, queryset):
        updated = queryset.update(is_verified=True)
        self.message_user(request, f'Подтверждено мастеров: {updated}.')

    @admin.action(description='Снять подтверждение с выбранных мастеров')
    def unapprove_artisans(self, request, queryset):
        updated = queryset.update(is_verified=False)
        self.message_user(request, f'Снято подтверждение с мастеров: {updated}.')
