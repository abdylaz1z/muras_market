"""Cultural heritage library and workshops models."""

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from config.utils import unique_slugify


class Article(models.Model):
    """Educational cultural heritage article."""

    title = models.CharField('Заголовок', max_length=250)
    slug = models.SlugField('URL-метка', max_length=270, unique=True, blank=True)
    topic = models.CharField('Тема', max_length=100)
    summary = models.TextField('Краткое описание', blank=True)
    content = models.TextField('Содержимое')
    image = models.ImageField('Изображение', upload_to='articles/', blank=True, null=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='articles',
        verbose_name='Автор',
    )
    is_published = models.BooleanField('Опубликована', default=True)
    created_at = models.DateTimeField('Дата публикации', auto_now_add=True)

    class Meta:
        verbose_name = 'Статья'
        verbose_name_plural = 'Статьи культурной библиотеки'
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.title)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f'{self.title} ({self.topic})'


class Workshop(models.Model):
    """Traditional craft workshop event."""

    title = models.CharField('Название мастер-класса', max_length=250)
    slug = models.SlugField('URL-метка', max_length=270, unique=True, blank=True)
    artisan = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='workshops',
        verbose_name='Мастер (аккаунт)',
    )
    instructor_name = models.CharField('Ведущий мастер', max_length=150)
    description = models.TextField('Описание')
    location = models.CharField('Место проведения', max_length=200)
    date = models.DateTimeField('Дата и время проведения')
    duration_hours = models.PositiveIntegerField('Длительность (часов)', default=2)
    price = models.DecimalField(
        'Стоимость участия (KGS)',
        max_digits=10,
        decimal_places=0,
        default=0,
    )
    max_participants = models.PositiveIntegerField(
        'Максимум участников',
        default=15,
        validators=[MinValueValidator(1)],
    )
    image = models.ImageField('Изображение', upload_to='workshops/', blank=True, null=True)
    is_active = models.BooleanField('Активен', default=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    class Meta:
        verbose_name = 'Мастер-класс'
        verbose_name_plural = 'Мастер-классы'
        ordering = ['date']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.title)
        super().save(*args, **kwargs)

    @property
    def registered_count(self) -> int:
        return self.registrations.count()

    @property
    def seats_left(self) -> int:
        return max(0, self.max_participants - self.registered_count)

    def __str__(self) -> str:
        return f'{self.title} — {self.instructor_name}'


class WorkshopRegistration(models.Model):
    """Participant application for a craft workshop."""

    workshop = models.ForeignKey(
        Workshop,
        on_delete=models.CASCADE,
        related_name='registrations',
        verbose_name='Мастер-класс',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='workshop_registrations',
        verbose_name='Пользователь',
    )
    applicant_name = models.CharField('Имя участника', max_length=150)
    phone = models.CharField('Номер телефона', max_length=30)
    email = models.EmailField('Email', blank=True)
    comment = models.TextField('Комментарий', blank=True)
    created_at = models.DateTimeField('Дата заявки', auto_now_add=True)

    class Meta:
        verbose_name = 'Заявка на мастер-класс'
        verbose_name_plural = 'Заявки на мастер-классы'
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f'{self.applicant_name} → {self.workshop.title}'
