"""Authentication and profile forms for Muras Market."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db import transaction

from .models import ArtisanProfile, User


class RegisterForm(UserCreationForm):
    """Registration form allowing users to choose Buyer or Artisan role."""

    ROLE_CHOICES = (
        (User.Role.BUYER, 'Покупатель — хочу приобретать изделия и учиться ремёслам'),
        (User.Role.ARTISAN, 'Мастер — хочу продавать изделия (требуется подтверждение)'),
    )

    role = forms.ChoiceField(
        label='Тип аккаунта',
        choices=ROLE_CHOICES,
        initial=User.Role.BUYER,
        widget=forms.RadioSelect,
    )
    first_name = forms.CharField(label='Имя', max_length=150, required=True)
    last_name = forms.CharField(label='Фамилия', max_length=150, required=False)
    email = forms.EmailField(label='Email', required=True)
    phone = forms.CharField(label='Телефон', max_length=30, required=False)

    # Optional fields used when role == 'artisan'
    region = forms.CharField(
        label='Регион',
        max_length=120,
        required=False,
        initial='Бишкек',
    )
    specialization = forms.CharField(
        label='Специализация мастера',
        max_length=150,
        required=False,
        initial='Национальные ремёсла',
    )
    bio = forms.CharField(
        label='О себе и своём ремесле',
        required=False,
        widget=forms.Textarea(attrs={'rows': 3}),
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'phone', 'role')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name != 'role':
                field.widget.attrs.setdefault('class', 'form-control')

    def clean_role(self):
        role = self.cleaned_data.get('role')
        if role not in (User.Role.BUYER, User.Role.ARTISAN):
            raise forms.ValidationError('Недопустимая роль пользователя.')
        return role

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = self.cleaned_data['role']
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data.get('last_name', '')
        user.phone = self.cleaned_data.get('phone', '')
        if commit:
            user.save()
            if user.is_artisan:
                ArtisanProfile.objects.create(
                    user=user,
                    display_name=user.get_full_name() or user.username,
                    region=self.cleaned_data.get('region') or 'Бишкек',
                    specialization=self.cleaned_data.get('specialization') or 'Национальные ремёсла',
                    bio=self.cleaned_data.get('bio') or '',
                    phone=user.phone,
                    is_verified=False,
                )
        return user


class LoginForm(AuthenticationForm):
    """Styled authentication form."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-control')


class UserBasicForm(forms.ModelForm):
    """Editable basic user details."""

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-control')


class ArtisanProfileForm(forms.ModelForm):
    """Editable profile details for artisans."""

    class Meta:
        model = ArtisanProfile
        fields = ('display_name', 'region', 'specialization', 'experience_years', 'phone', 'bio', 'photo')
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-control')
