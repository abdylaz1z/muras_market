"""User and ArtisanProfile models for Muras Market."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model with Buyer, Artisan, and Admin roles."""

    class Role(models.TextChoices):
        BUYER = 'buyer', 'Покупатель'
        ARTISAN = 'artisan', 'Мастер'
        ADMIN = 'admin', 'Администратор'

    role = models.CharField(
        'Роль',
        max_length=20,
        choices=Role.choices,
        default=Role.BUYER,
    )
    phone = models.CharField('Телефон', max_length=30, blank=True)

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    @property
    def is_buyer(self) -> bool:
        return self.role == self.Role.BUYER

    @property
    def is_artisan(self) -> bool:
        return self.role == self.Role.ARTISAN

    @property
    def is_admin_role(self) -> bool:
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_verified_artisan(self) -> bool:
        if not self.is_artisan:
            return False
        profile = getattr(self, 'artisan_profile', None)
        return bool(profile and profile.is_verified)

    def __str__(self) -> str:
        full_name = self.get_full_name()
        return f'{full_name} ({self.username})' if full_name else self.username


class ArtisanProfile(models.Model):
    """Extended profile for artisans requiring admin verification."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='artisan_profile',
        verbose_name='Пользователь',
    )
    display_name = models.CharField('Имя мастера или мастерской', max_length=150, blank=True)
    region = models.CharField('Регион', max_length=120, default='Бишкек')
    specialization = models.CharField(
        'Специализация',
        max_length=150,
        default='Национальные ремёсла',
    )
    bio = models.TextField('О мастере и традициях', blank=True)
    experience_years = models.PositiveIntegerField('Опыт работы (лет)', default=1)
    photo = models.ImageField('Фотография', upload_to='artisans/', blank=True, null=True)
    phone = models.CharField('Контактный телефон', max_length=30, blank=True)
    is_verified = models.BooleanField('Подтверждён администратором', default=False)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    class Meta:
        verbose_name = 'Профиль мастера'
        verbose_name_plural = 'Профили мастеров'
        ordering = ['-is_verified', '-created_at']

    def get_display_name(self) -> str:
        return self.display_name or self.user.get_full_name() or self.user.username

    def __str__(self) -> str:
        status = 'Подтверждён' if self.is_verified else 'На проверке'
        return f'{self.get_display_name()} — {self.region} ({status})'
