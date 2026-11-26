"""Admin configuration for heritage app."""

from django.contrib import admin

from .models import Article, Workshop, WorkshopRegistration


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ('title', 'topic', 'is_published', 'created_at')
    list_filter = ('topic', 'is_published')
    search_fields = ('title', 'topic', 'content')
    list_editable = ('is_published',)
    prepopulated_fields = {'slug': ('title',)}


class WorkshopRegistrationInline(admin.TabularInline):
    model = WorkshopRegistration
    extra = 0
    readonly_fields = ('created_at',)


@admin.register(Workshop)
class WorkshopAdmin(admin.ModelAdmin):
    list_display = ('title', 'instructor_name', 'location', 'date', 'price', 'max_participants', 'is_active')
    list_filter = ('is_active', 'date', 'location')
    search_fields = ('title', 'instructor_name', 'location', 'description')
    list_editable = ('is_active',)
    prepopulated_fields = {'slug': ('title',)}
    inlines = [WorkshopRegistrationInline]


@admin.register(WorkshopRegistration)
class WorkshopRegistrationAdmin(admin.ModelAdmin):
    list_display = ('applicant_name', 'workshop', 'phone', 'email', 'created_at')
    list_filter = ('workshop', 'created_at')
    search_fields = ('applicant_name', 'phone', 'email', 'workshop__title')
    readonly_fields = ('created_at',)
