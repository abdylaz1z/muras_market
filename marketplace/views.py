"""Views for the Muras Market home page and product catalog."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import artisan_required, verified_artisan_required
from accounts.models import ArtisanProfile
from heritage.models import Article, Workshop

from .forms import OrderForm, OrderStatusForm, ProductForm
from .models import Category, Order, Product, ProductImage


def home_view(request):
    """Landing page showcasing featured crafts, verified artisans, traditions, and workshops."""
    verified_products = Product.objects.filter(
        is_active=True,
        artisan__artisan_profile__is_verified=True,
    ).select_related('category', 'artisan', 'artisan__artisan_profile')

    featured_products = verified_products.order_by('-is_featured', '-created_at')[:4]
    artisans = ArtisanProfile.objects.filter(is_verified=True).select_related('user')[:4]
    articles = Article.objects.filter(is_published=True)[:3]
    workshops = Workshop.objects.filter(is_active=True).order_by('date')[:3]

    stats = {
        'products_count': verified_products.count(),
        'artisans_count': ArtisanProfile.objects.filter(is_verified=True).count(),
        'articles_count': Article.objects.filter(is_published=True).count(),
        'workshops_count': Workshop.objects.filter(is_active=True).count(),
    }

    return render(
        request,
        'marketplace/home.html',
        {
            'featured_products': featured_products,
            'artisans': artisans,
            'articles': articles,
            'workshops': workshops,
            'stats': stats,
        },
    )


def product_list_view(request):
    """Catalog with search, category filter, price sorting, and pagination."""
    products_qs = Product.objects.filter(
        is_active=True,
        artisan__artisan_profile__is_verified=True,
    ).select_related('category', 'artisan', 'artisan__artisan_profile')

    query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    sort = request.GET.get('sort', 'newest').strip()

    if query:
        products_qs = products_qs.filter(
            Q(title__icontains=query) | Q(description__icontains=query) | Q(region__icontains=query)
        )

    active_category = None
    if category_slug:
        active_category = Category.objects.filter(slug=category_slug).first()
        if active_category:
            products_qs = products_qs.filter(category=active_category)

    sort_map = {
        'price_asc': 'price',
        'price_desc': '-price',
        'newest': '-created_at',
    }
    products_qs = products_qs.order_by(sort_map.get(sort, '-created_at'))

    paginator = Paginator(products_qs, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.all()

    return render(
        request,
        'marketplace/product_list.html',
        {
            'page_obj': page_obj,
            'products': page_obj.object_list,
            'categories': categories,
            'active_category': active_category,
            'selected_category': category_slug,
            'query': query,
            'sort': sort,
            'total_count': paginator.count,
        },
    )


def product_detail_view(request, pk):
    """Product detail page with gallery, cultural history, artisan link, and order CTA."""
    product = get_object_or_404(
        Product.objects.select_related('category', 'artisan', 'artisan__artisan_profile')
        .prefetch_related('gallery'),
        pk=pk,
    )

    is_publicly_visible = product.is_active and product.artisan.is_verified_artisan
    is_owner_or_admin = request.user.is_authenticated and (
        request.user == product.artisan or request.user.is_admin_role
    )
    if not is_publicly_visible and not is_owner_or_admin:
        raise Http404('Товар не найден.')

    related_products = (
        Product.objects.filter(
            category=product.category,
            is_active=True,
            artisan__artisan_profile__is_verified=True,
        )
        .exclude(pk=product.pk)
        .select_related('category', 'artisan', 'artisan__artisan_profile')[:3]
    )

    return render(
        request,
        'marketplace/product_detail.html',
        {
            'product': product,
            'artisan_profile': getattr(product.artisan, 'artisan_profile', None),
            'gallery': product.gallery.all(),
            'related_products': related_products,
        },
    )


@verified_artisan_required
def product_create_view(request):
    """Create a new product (verified artisans only)."""
    artisan_profile = getattr(request.user, 'artisan_profile', None)
    initial_data = {'region': artisan_profile.region} if artisan_profile else {}

    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.artisan = request.user
            product.save()
            for extra_img in request.FILES.getlist('extra_images'):
                ProductImage.objects.create(product=product, image=extra_img, alt_text=product.title)
            messages.success(request, f'Товар «{product.title}» успешно добавлен!')
            return redirect('marketplace:product_detail', pk=product.pk)
    else:
        form = ProductForm(initial=initial_data)

    return render(
        request,
        'marketplace/product_form.html',
        {
            'form': form,
            'is_edit': False,
        },
    )


@verified_artisan_required
def product_edit_view(request, pk):
    """Edit an existing product owned by the current artisan."""
    product = get_object_or_404(Product, pk=pk)
    if product.artisan != request.user:
        raise PermissionDenied('Вы можете редактировать только собственные товары.')

    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            updated_product = form.save()
            for extra_img in request.FILES.getlist('extra_images'):
                ProductImage.objects.create(
                    product=updated_product,
                    image=extra_img,
                    alt_text=updated_product.title,
                )
            messages.success(request, f'Изделие «{updated_product.title}» обновлено.')
            return redirect('marketplace:product_detail', pk=updated_product.pk)
    else:
        form = ProductForm(instance=product)

    return render(
        request,
        'marketplace/product_form.html',
        {
            'form': form,
            'product': product,
            'is_edit': True,
        },
    )


@artisan_required
def product_delete_view(request, pk):
    """Delete an existing product owned by the current artisan."""
    product = get_object_or_404(Product, pk=pk)
    if product.artisan != request.user:
        raise PermissionDenied('Вы можете удалять только собственные товары.')

    if request.method == 'POST':
        title = product.title
        product.delete()
        messages.success(request, f'Товар «{title}» удалён.')
        return redirect('accounts:dashboard')

    return render(
        request,
        'marketplace/product_confirm_delete.html',
        {'product': product},
    )


def orders_view(request):
    """Place a new order and display orders belonging to the authenticated user."""
    selected_product = None
    product_id = request.GET.get('product') or request.POST.get('product')
    if product_id and str(product_id).isdigit():
        selected_product = Product.objects.filter(
            pk=int(product_id),
            is_active=True,
            artisan__artisan_profile__is_verified=True,
        ).select_related('category', 'artisan', 'artisan__artisan_profile').first()

    if request.method == 'POST':
        form = OrderForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            if request.user.is_authenticated:
                order.buyer = request.user
            order.save()
            messages.success(
                request,
                f'Заказ #{order.id} на «{order.product.title}» оформлен! Мастер свяжется с вами по телефону {order.phone}.',
            )
            return redirect('marketplace:orders')
    else:
        initial = {}
        if selected_product:
            initial['product'] = selected_product.pk
        if request.user.is_authenticated:
            initial['customer_name'] = request.user.get_full_name() or request.user.username
            initial['phone'] = request.user.phone
        form = OrderForm(initial=initial)

    buyer_orders = Order.objects.none()
    artisan_orders = Order.objects.none()
    if request.user.is_authenticated:
        buyer_orders = (
            Order.objects.filter(buyer=request.user)
            .select_related('product', 'product__artisan')
            .order_by('-created_at')
        )
        if request.user.is_artisan:
            artisan_orders = (
                Order.objects.filter(product__artisan=request.user)
                .select_related('product', 'buyer')
                .order_by('-created_at')
            )
        elif request.user.is_admin_role:
            artisan_orders = (
                Order.objects.all()
                .select_related('product', 'buyer')
                .order_by('-created_at')
            )

    return render(
        request,
        'marketplace/orders.html',
        {
            'form': form,
            'selected_product': selected_product,
            'buyer_orders': buyer_orders,
            'artisan_orders': artisan_orders,
            'status_choices': Order.Status.choices,
        },
    )


@login_required
@require_POST
def order_status_update_view(request, pk):
    """Allow the owning artisan (or admin) to update an order status."""
    order = get_object_or_404(Order.objects.select_related('product'), pk=pk)
    if order.product.artisan != request.user and not request.user.is_admin_role:
        raise PermissionDenied('Вы не можете изменять статус чужого заказа.')

    form = OrderStatusForm(request.POST, instance=order)
    if form.is_valid():
        form.save()
        messages.success(
            request,
            f'Статус заказа #{order.id} изменён на «{order.get_status_display()}».',
        )
    else:
        messages.error(request, 'Некорректный статус заказа.')

    next_url = request.POST.get('next') or 'marketplace:orders'
    if next_url.startswith('/'):
        return redirect(next_url)
    return redirect('marketplace:orders')
