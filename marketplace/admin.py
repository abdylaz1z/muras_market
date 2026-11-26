"""Admin configuration for marketplace app."""

from django.contrib import admin

from .models import Category, Order, Product, ProductImage


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'artisan', 'price', 'region', 'is_active', 'is_featured', 'created_at')
    list_filter = ('category', 'region', 'is_active', 'is_featured')
    search_fields = ('title', 'description', 'artisan__username', 'region')
    list_editable = ('is_active', 'is_featured')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [ProductImageInline]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'product', 'customer_name', 'phone', 'quantity', 'total_price', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('customer_name', 'phone', 'address', 'product__title')
    list_editable = ('status',)
    readonly_fields = ('total_price', 'created_at', 'updated_at')
