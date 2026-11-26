"""Role-based access decorators for Muras Market."""

from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


def artisan_required(view_func):
    """Allow access only to authenticated users with the artisan role."""

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_artisan:
            raise PermissionDenied('Доступ разрешён только для аккаунтов мастеров.')
        return view_func(request, *args, **kwargs)

    return _wrapped


def verified_artisan_required(view_func):
    """Allow access only to admin-verified artisans."""

    @artisan_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_verified_artisan:
            messages.warning(
                request,
                'Ваш аккаунт мастера ещё ожидает подтверждения администратором. После проверки вы сможете публиковать изделия.',
            )
            return redirect('accounts:dashboard')
        return view_func(request, *args, **kwargs)

    return _wrapped
