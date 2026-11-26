"""Views for authentication, role selection, and user dashboards."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from heritage.models import WorkshopRegistration
from marketplace.models import Order, Product

from .forms import ArtisanProfileForm, LoginForm, RegisterForm, UserBasicForm
from .models import ArtisanProfile


def register_view(request):
    """Handle user registration with Buyer/Artisan role choice."""
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            if user.is_artisan:
                messages.info(
                    request,
                    'Вы зарегистрированы как мастер. Аккаунт отправлен на подтверждение администратору.',
                )
            else:
                messages.success(request, 'Добро пожаловать в Мурас Market!')
            return redirect('accounts:dashboard')
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


class CustomLoginView(LoginView):
    """Login view redirecting already authenticated users."""

    template_name = 'accounts/login.html'
    authentication_form = LoginForm
    redirect_authenticated_user = True


class CustomLogoutView(LogoutView):
    """Logout view using POST."""

    next_page = '/'


@login_required
def dashboard_view(request):
    """Role-aware dashboard for Buyer, Artisan, and Admin users."""
    user = request.user

    if user.is_artisan:
        profile, _ = ArtisanProfile.objects.get_or_create(
            user=user,
            defaults={'display_name': user.get_full_name() or user.username},
        )
        if request.method == 'POST':
            user_form = UserBasicForm(request.POST, instance=user)
            profile_form = ArtisanProfileForm(request.POST, request.FILES, instance=profile)
            if user_form.is_valid() and profile_form.is_valid():
                user_form.save()
                profile_form.save()
                messages.success(request, 'Профиль мастера успешно обновлён.')
                return redirect('accounts:dashboard')
        else:
            user_form = UserBasicForm(instance=user)
            profile_form = ArtisanProfileForm(instance=profile)

        artisan_products = Product.objects.filter(artisan=user).select_related('category')
        incoming_orders = (
            Order.objects.filter(product__artisan=user)
            .select_related('product', 'buyer')
            .order_by('-created_at')
        )
        return render(
            request,
            'accounts/dashboard_artisan.html',
            {
                'profile': profile,
                'user_form': user_form,
                'profile_form': profile_form,
                'products': artisan_products,
                'incoming_orders': incoming_orders,
            },
        )

    # Buyer or Admin dashboard
    if request.method == 'POST':
        user_form = UserBasicForm(request.POST, instance=user)
        if user_form.is_valid():
            user_form.save()
            messages.success(request, 'Данные профиля сохранены.')
            return redirect('accounts:dashboard')
    else:
        user_form = UserBasicForm(instance=user)

    buyer_orders = (
        Order.objects.filter(buyer=user)
        .select_related('product', 'product__artisan')
        .order_by('-created_at')
    )
    workshop_regs = (
        WorkshopRegistration.objects.filter(user=user)
        .select_related('workshop')
        .order_by('-created_at')
    )
    pending_artisans_count = (
        ArtisanProfile.objects.filter(is_verified=False).count()
        if user.is_admin_role
        else 0
    )

    return render(
        request,
        'accounts/dashboard_buyer.html',
        {
            'user_form': user_form,
            'orders': buyer_orders,
            'workshop_registrations': workshop_regs,
            'pending_artisans_count': pending_artisans_count,
        },
    )


def artisan_list_view(request):
    """Catalog of verified Kyrgyz artisans with optional region and text search."""
    artisans_qs = (
        ArtisanProfile.objects.filter(is_verified=True)
        .select_related('user')
        .annotate(
            products_count=Count('user__products', filter=Q(user__products__is_active=True)),
        )
    )

    query = request.GET.get('q', '').strip()
    region = request.GET.get('region', '').strip()

    if query:
        artisans_qs = artisans_qs.filter(
            Q(display_name__icontains=query)
            | Q(specialization__icontains=query)
            | Q(region__icontains=query)
            | Q(user__first_name__icontains=query)
            | Q(user__last_name__icontains=query)
        )

    if region:
        artisans_qs = artisans_qs.filter(region__iexact=region)

    regions = (
        ArtisanProfile.objects.filter(is_verified=True)
        .values_list('region', flat=True)
        .distinct()
        .order_by('region')
    )

    return render(
        request,
        'accounts/artisan_list.html',
        {
            'artisans': artisans_qs,
            'regions': regions,
            'query': query,
            'selected_region': region,
        },
    )


def artisan_detail_view(request, pk):
    """Public profile of an artisan with biography and handcrafted products."""
    profile = get_object_or_404(ArtisanProfile.objects.select_related('user'), pk=pk)
    is_owner_or_admin = request.user.is_authenticated and (
        request.user == profile.user or request.user.is_admin_role
    )
    if not profile.is_verified and not is_owner_or_admin:
        raise Http404('Мастер не найден.')

    products = (
        Product.objects.filter(artisan=profile.user, is_active=True)
        .select_related('category', 'artisan', 'artisan__artisan_profile')
        .order_by('-created_at')
    )

    return render(
        request,
        'accounts/artisan_detail.html',
        {
            'profile': profile,
            'products': products,
        },
    )
