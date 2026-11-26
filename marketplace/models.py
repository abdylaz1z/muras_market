"""Marketplace models: Category, Product, ProductImage, and Order."""

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from config.utils import unique_slugify


class Category(models.Model):
    """Product category representing a Kyrgyz craft domain."""

    name = models.CharField('Название', max_length=120, unique=True)
    slug = models.SlugField('URL-метка', max_length=140, unique=True, blank=True)
    description = models.TextField('Описание', blank=True)
    image = models.ImageField('Изображение', upload_to='categories/', blank=True, null=True)

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    """Handcrafted national product owned by a specific artisan."""

    artisan = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='products',
        limit_choices_to={'role': 'artisan'},
        verbose_name='Мастер',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='products',
        verbose_name='Категория',
    )
    title = models.CharField('Название', max_length=200)
    slug = models.SlugField('URL-метка', max_length=220, unique=True, blank=True)
    price = models.DecimalField(
        'Цена (KGS)',
        max_digits=12,
        decimal_places=0,
        validators=[MinValueValidator(1)],
    )
    description = models.TextField('Описание')
    cultural_history = models.TextField('Культурная история изделия')
    region = models.CharField('Регион изготовления', max_length=120)
    materials = models.CharField('Материалы', max_length=255, blank=True)
    image = models.ImageField('Основное фото', upload_to='products/', blank=True, null=True)
    is_active = models.BooleanField('Активен в каталоге', default=True)
    is_featured = models.BooleanField('Популярный товар', default=False)
    created_at = models.DateTimeField('Дата добавления', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.title)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f'{self.title} ({self.price} KGS)'


class ProductImage(models.Model):
    """Additional gallery images for a product."""

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='gallery',
        verbose_name='Товар',
    )
    image = models.ImageField('Фотография', upload_to='products/gallery/')
    alt_text = models.CharField('Описание фото', max_length=150, blank=True)

    class Meta:
        verbose_name = 'Фотография товара'
        verbose_name_plural = 'Фотографии товаров'

    def __str__(self) -> str:
        return f'Фото для {self.product.title}'


class Order(models.Model):
    """Customer order for an artisan product (without online payment)."""

    class Status(models.TextChoices):
        NEW = 'new', 'Новый'
        CONFIRMED = 'confirmed', 'Подтверждён'
        COMPLETED = 'completed', 'Выполнен'
        CANCELLED = 'cancelled', 'Отменён'

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='orders',
        verbose_name='Товар',
    )
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders',
        verbose_name='Покупатель (аккаунт)',
    )
    customer_name = models.CharField('Имя покупателя', max_length=150)
    phone = models.CharField('Номер телефона', max_length=30)
    address = models.TextField('Адрес доставки')
    quantity = models.PositiveIntegerField(
        'Количество товара',
        default=1,
        validators=[MinValueValidator(1)],
    )
    total_price = models.DecimalField(
        'Итоговая сумма (KGS)',
        max_digits=12,
        decimal_places=0,
        editable=False,
        default=0,
    )
    status = models.CharField(
        'Статус',
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
    )
    created_at = models.DateTimeField('Дата заказа', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if self.product_id and self.quantity:
            self.total_price = self.product.price * self.quantity
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f'Заказ #{self.pk or "новый"} — {self.product.title} ({self.get_status_display()})'
