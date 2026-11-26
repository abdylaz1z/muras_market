"""Stage 1 & Stage 2 tests for accounts models, auth, roles, and dashboards."""

from django.http import HttpResponse
from django.test import RequestFactory, TestCase
from django.urls import reverse

from .decorators import artisan_required, verified_artisan_required
from .models import ArtisanProfile, User


class UserAndArtisanModelTests(TestCase):
    def test_roles_and_artisan_verification(self):
        buyer = User.objects.create_user(username='buyer1', password='StrongPass123!', role=User.Role.BUYER)
        artisan = User.objects.create_user(username='artisan1', password='StrongPass123!', role=User.Role.ARTISAN)
        admin_user = User.objects.create_superuser(username='admin1', password='StrongPass123!', email='a@example.com')

        self.assertTrue(buyer.is_buyer)
        self.assertFalse(buyer.is_artisan)
        self.assertTrue(artisan.is_artisan)
        self.assertFalse(artisan.is_verified_artisan)
        self.assertEqual(admin_user.role, User.Role.ADMIN)
        self.assertTrue(admin_user.is_admin_role)

        profile = ArtisanProfile.objects.create(
            user=artisan,
            display_name='Мастерская Ала-Тоо',
            region='Нарын',
            specialization='Шырдаки',
        )
        self.assertFalse(artisan.is_verified_artisan)
        profile.is_verified = True
        profile.save()
        artisan.refresh_from_db()
        self.assertTrue(artisan.is_verified_artisan)


class AuthAndDashboardTests(TestCase):
    def test_dashboard_requires_login(self):
        response = self.client.get(reverse('accounts:dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

    def test_register_buyer_and_edit_profile(self):
        response = self.client.post(
            reverse('accounts:register'),
            {
                'role': User.Role.BUYER,
                'first_name': 'Айжан',
                'last_name': 'Садыкова',
                'username': 'aizhan_b',
                'phone': '+996700111222',
                'email': 'aizhan@example.com',
                'password1': 'StrongPass123!',
                'password2': 'StrongPass123!',
            },
        )
        self.assertRedirects(response, reverse('accounts:dashboard'))
        user = User.objects.get(username='aizhan_b')
        self.assertTrue(user.is_buyer)
        self.assertFalse(ArtisanProfile.objects.filter(user=user).exists())

        dash = self.client.get(reverse('accounts:dashboard'))
        self.assertEqual(dash.status_code, 200)
        self.assertContains(dash, 'Мои заказы')

        update = self.client.post(
            reverse('accounts:dashboard'),
            {
                'first_name': 'Айжан-Ханым',
                'last_name': 'Садыкова',
                'email': 'aizhan@example.com',
                'phone': '+996700999888',
            },
        )
        self.assertRedirects(update, reverse('accounts:dashboard'))
        user.refresh_from_db()
        self.assertEqual(user.first_name, 'Айжан-Ханым')
        self.assertEqual(user.phone, '+996700999888')

    def test_register_artisan_creates_unverified_profile_and_allows_edit(self):
        response = self.client.post(
            reverse('accounts:register'),
            {
                'role': User.Role.ARTISAN,
                'first_name': 'Бактыгуль',
                'last_name': 'Осмонова',
                'username': 'baktygul_m',
                'phone': '+996555333444',
                'email': 'baktygul@example.com',
                'region': 'Нарын',
                'specialization': 'Шырдаки и ала-кийиз',
                'bio': 'Традиционное валяние из овечьей шерсти.',
                'password1': 'StrongPass123!',
                'password2': 'StrongPass123!',
            },
        )
        self.assertRedirects(response, reverse('accounts:dashboard'))
        user = User.objects.get(username='baktygul_m')
        self.assertTrue(user.is_artisan)
        self.assertFalse(user.is_verified_artisan)
        self.assertEqual(user.artisan_profile.region, 'Нарын')

        dash = self.client.get(reverse('accounts:dashboard'))
        self.assertEqual(dash.status_code, 200)
        self.assertContains(dash, 'Ожидает подтверждения администратором')

        update = self.client.post(
            reverse('accounts:dashboard'),
            {
                'first_name': 'Бактыгуль',
                'last_name': 'Осмонова',
                'email': 'baktygul@example.com',
                'phone': '+996555333444',
                'display_name': 'Мастерская Тоо-Мурас',
                'region': 'Кочкор',
                'specialization': 'Войлочные ковры',
                'experience_years': 12,
                'bio': 'Наследственное ремесло.',
            },
        )
        self.assertRedirects(update, reverse('accounts:dashboard'))
        user.artisan_profile.refresh_from_db()
        self.assertEqual(user.artisan_profile.display_name, 'Мастерская Тоо-Мурас')
        self.assertEqual(user.artisan_profile.region, 'Кочкор')

    def test_register_rejects_admin_role(self):
        response = self.client.post(
            reverse('accounts:register'),
            {
                'role': User.Role.ADMIN,
                'first_name': 'Evil',
                'username': 'evil_admin',
                'email': 'evil@example.com',
                'password1': 'StrongPass123!',
                'password2': 'StrongPass123!',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='evil_admin').exists())

    def test_login_and_logout_flow(self):
        User.objects.create_user(username='u_login', password='StrongPass123!', role=User.Role.BUYER)
        login_resp = self.client.post(
            reverse('accounts:login'),
            {'username': 'u_login', 'password': 'StrongPass123!'},
        )
        self.assertRedirects(login_resp, reverse('accounts:dashboard'))

        logout_resp = self.client.post(reverse('accounts:logout'))
        self.assertEqual(logout_resp.status_code, 302)
        self.assertEqual(logout_resp.url, '/')

        dash_after_logout = self.client.get(reverse('accounts:dashboard'))
        self.assertEqual(dash_after_logout.status_code, 302)

    def test_role_decorators(self):
        buyer = User.objects.create_user(username='dec_buyer', password='StrongPass123!', role=User.Role.BUYER)
        artisan = User.objects.create_user(username='dec_artisan', password='StrongPass123!', role=User.Role.ARTISAN)
        profile = ArtisanProfile.objects.create(user=artisan, region='Ош')

        @artisan_required
        def artisan_view(request):
            return HttpResponse('ok')

        @verified_artisan_required
        def verified_view(request):
            return HttpResponse('verified')

        factory = RequestFactory()
        from django.contrib.messages.storage.fallback import FallbackStorage
        from django.contrib.sessions.middleware import SessionMiddleware

        def attach_session_messages(req, user):
            SessionMiddleware(lambda r: None).process_request(req)
            req.session.save()
            req._messages = FallbackStorage(req)
            req.user = user

        # Buyer blocked from artisan_required
        req_buyer = factory.get('/products/create/')
        attach_session_messages(req_buyer, buyer)
        with self.assertRaises(Exception):
            artisan_view(req_buyer)

        # Unverified artisan redirected from verified_artisan_required
        req_unverified = factory.get('/products/create/')
        attach_session_messages(req_unverified, artisan)
        resp_unverified = verified_view(req_unverified)
        self.assertEqual(resp_unverified.status_code, 302)

        # Verified artisan allowed
        profile.is_verified = True
        profile.save()
        artisan.refresh_from_db()
        req_verified = factory.get('/products/create/')
        attach_session_messages(req_verified, artisan)
        resp_verified = verified_view(req_verified)
        self.assertEqual(resp_verified.status_code, 200)


class ArtisanPagesTests(TestCase):
    def setUp(self):
        self.artisan_user = User.objects.create_user(
            username='art_public', password='StrongPass123!', role=User.Role.ARTISAN
        )
        self.verified_profile = ArtisanProfile.objects.create(
            user=self.artisan_user,
            display_name='Мастер Таалай',
            region='Иссык-Куль',
            specialization='Резьба по дереву',
            bio='Резные сундуки и комузы.',
            is_verified=True,
        )

        self.unverified_user = User.objects.create_user(
            username='art_pending', password='StrongPass123!', role=User.Role.ARTISAN
        )
        self.unverified_profile = ArtisanProfile.objects.create(
            user=self.unverified_user,
            display_name='Неподтверждённый мастер',
            region='Талас',
            is_verified=False,
        )

    def test_artisan_list_and_detail(self):
        from marketplace.models import Category, Product

        cat = Category.objects.create(name='Дерево')
        Product.objects.create(
            artisan=self.artisan_user,
            category=cat,
            title='Комуз из урюка',
            price=14000,
            description='Ручная работа.',
            cultural_history='Древний инструмент.',
            region='Иссык-Куль',
        )

        resp_list = self.client.get(reverse('accounts:artisan_list'))
        self.assertEqual(resp_list.status_code, 200)
        self.assertContains(resp_list, 'Мастер Таалай')
        self.assertNotContains(resp_list, 'Неподтверждённый мастер')

        resp_filter = self.client.get(reverse('accounts:artisan_list'), {'region': 'Иссык-Куль'})
        self.assertContains(resp_filter, 'Мастер Таалай')

        resp_detail = self.client.get(reverse('accounts:artisan_detail', args=[self.verified_profile.id]))
        self.assertEqual(resp_detail.status_code, 200)
        self.assertContains(resp_detail, 'Комуз из урюка')
        self.assertContains(resp_detail, 'Резные сундуки и комузы.')

        resp_hidden = self.client.get(reverse('accounts:artisan_detail', args=[self.unverified_profile.id]))
        self.assertEqual(resp_hidden.status_code, 404)
