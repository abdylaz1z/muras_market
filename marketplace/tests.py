"""Stage 1 & Stage 3 tests for marketplace models, home page, and catalog."""

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import ArtisanProfile, User
from heritage.models import Article, Workshop

from .models import Category, Order, Product


class MarketplaceModelTests(TestCase):
    def test_slug_generation_and_order_total(self):
        artisan = User.objects.create_user(username='master_naryn', password='StrongPass123!', role=User.Role.ARTISAN)
        buyer = User.objects.create_user(username='buyer_bishkek', password='StrongPass123!', role=User.Role.BUYER)
        category = Category.objects.create(name='Шырдаки и войлок')
        self.assertEqual(category.slug, 'shyrdaki-i-voylok')

        product = Product.objects.create(
            artisan=artisan,
            category=category,
            title='Нарынский шырдак Оймо',
            price=15000,
            description='Традиционный войлочный ковёр ручной работы.',
            cultural_history='Создаётся вручную мастерами Нарына из овечьей шерсти.',
            region='Нарын',
        )
        self.assertTrue(product.slug.startswith('narynskiy-shyrdak-oymo'))

        order = Order.objects.create(
            product=product,
            buyer=buyer,
            customer_name='Айбек Токтогулов',
            phone='+996700112233',
            address='г. Бишкек, ул. Чуй 120',
            quantity=2,
        )
        self.assertEqual(order.total_price, 30000)
        self.assertEqual(order.status, Order.Status.NEW)


class HomeAndCatalogViewTests(TestCase):
    def setUp(self):
        self.verified_artisan = User.objects.create_user(
            username='verified_m', password='StrongPass123!', role=User.Role.ARTISAN
        )
        ArtisanProfile.objects.create(
            user=self.verified_artisan,
            display_name='Мастер Гульнара',
            region='Нарын',
            specialization='Шырдаки',
            is_verified=True,
        )

        self.unverified_artisan = User.objects.create_user(
            username='unverified_m', password='StrongPass123!', role=User.Role.ARTISAN
        )
        ArtisanProfile.objects.create(
            user=self.unverified_artisan,
            display_name='Скрытый мастер',
            region='Ош',
            is_verified=False,
        )

        self.cat_felt = Category.objects.create(name='Шырдаки')
        self.cat_hat = Category.objects.create(name='Калпаки')

        self.p1 = Product.objects.create(
            artisan=self.verified_artisan,
            category=self.cat_felt,
            title='Шырдак Тундук',
            price=18000,
            description='Ковёр из шерсти.',
            cultural_history='Традиция кочевников.',
            region='Нарын',
            is_featured=True,
        )
        self.p2 = Product.objects.create(
            artisan=self.verified_artisan,
            category=self.cat_hat,
            title='Ак калпак Хан-Тенгри',
            price=2500,
            description='Традиционный головной убор.',
            cultural_history='Символ гор.',
            region='Бишкек',
        )
        self.hidden_product = Product.objects.create(
            artisan=self.unverified_artisan,
            category=self.cat_hat,
            title='Непроверенный калпак',
            price=1000,
            description='Не должен быть в каталоге.',
            cultural_history='История.',
            region='Ош',
        )

        Article.objects.create(
            title='Орнаменты шырдака',
            topic='Орнаменты',
            content='Значение традиционных кыргызских узоров.',
        )
        self.workshop = Workshop.objects.create(
            title='Урок по валянию войлока',
            instructor_name='Мастер Гульнара',
            description='Практика для начинающих.',
            location='Бишкек',
            date=timezone.now(),
        )

    def test_home_page_renders_real_data(self):
        response = self.client.get(reverse('marketplace:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Мурасты сактайбыз, келечекке өткөрөбүз')
        self.assertContains(response, 'Шырдак Тундук')
        self.assertContains(response, 'Мастер Гульнара')
        self.assertContains(response, 'Орнаменты шырдака')
        self.assertContains(response, 'Урок по валянию войлока')
        self.assertContains(response, reverse('heritage:workshop_detail', args=[self.workshop.pk]))
        self.assertNotContains(response, 'Непроверенный калпак')

    def test_catalog_search_filter_sort_and_pagination(self):
        # Search
        resp_search = self.client.get(reverse('marketplace:product_list'), {'q': 'калпак'})
        self.assertEqual(resp_search.status_code, 200)
        self.assertContains(resp_search, 'Ак калпак Хан-Тенгри')
        self.assertNotContains(resp_search, 'Шырдак Тундук')
        self.assertNotContains(resp_search, 'Непроверенный калпак')

        # Category filter
        resp_cat = self.client.get(reverse('marketplace:product_list'), {'category': self.cat_felt.slug})
        self.assertContains(resp_cat, 'Шырдак Тундук')
        self.assertNotContains(resp_cat, 'Ак калпак Хан-Тенгри')

        # Price sort ascending
        resp_sort = self.client.get(reverse('marketplace:product_list'), {'sort': 'price_asc'})
        products_list = list(resp_sort.context['products'])
        self.assertEqual(products_list[0].id, self.p2.id)
        self.assertEqual(products_list[1].id, self.p1.id)

        # Pagination (> 9 items)
        for i in range(10):
            Product.objects.create(
                artisan=self.verified_artisan,
                category=self.cat_felt,
                title=f'Изделие {i}',
                price=3000 + i * 100,
                description='Описание.',
                cultural_history='История.',
                region='Нарын',
            )
        page1 = self.client.get(reverse('marketplace:product_list'))
        page2 = self.client.get(reverse('marketplace:product_list'), {'page': 2})
        self.assertEqual(len(page1.context['products']), 9)
        self.assertEqual(len(page2.context['products']), 3)

    def test_product_detail_page_and_visibility(self):
        resp = self.client.get(reverse('marketplace:product_detail', args=[self.p1.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Шырдак Тундук')
        self.assertContains(resp, '18000 KGS')
        self.assertContains(resp, 'Традиция кочевников.')
        self.assertContains(resp, 'Мастер Гульнара')
        self.assertContains(resp, f'/orders/?product={self.p1.id}')

        # Unverified artisan's product returns 404 to public
        resp_hidden = self.client.get(
            reverse('marketplace:product_detail', args=[self.hidden_product.id])
        )
        self.assertEqual(resp_hidden.status_code, 404)

        # Owner can still preview their own product
        self.client.force_login(self.unverified_artisan)
        resp_owner = self.client.get(
            reverse('marketplace:product_detail', args=[self.hidden_product.id])
        )
        self.assertEqual(resp_owner.status_code, 200)


class MarketplaceWorkflowTests(TestCase):
    def setUp(self):
        self.artisan = User.objects.create_user(
            username='workflow_artisan', password='StrongPass123!', role=User.Role.ARTISAN
        )
        ArtisanProfile.objects.create(user=self.artisan, display_name='Мастер', is_verified=True)
        self.other_artisan = User.objects.create_user(
            username='other_artisan', password='StrongPass123!', role=User.Role.ARTISAN
        )
        ArtisanProfile.objects.create(user=self.other_artisan, display_name='Другой мастер', is_verified=True)
        self.buyer = User.objects.create_user(
            username='workflow_buyer', password='StrongPass123!', role=User.Role.BUYER
        )
        self.other_buyer = User.objects.create_user(
            username='other_buyer', password='StrongPass123!', role=User.Role.BUYER
        )
        self.category = Category.objects.create(name='Ремесленные изделия')
        self.product = Product.objects.create(
            artisan=self.artisan,
            category=self.category,
            title='Шырдак для заказа',
            price=5000,
            description='Войлочное изделие ручной работы.',
            cultural_history='Традиционный узор.',
            region='Нарын',
        )

    def test_order_creation_total_and_private_order_visibility(self):
        self.client.force_login(self.buyer)
        response = self.client.post(
            reverse('marketplace:orders'),
            {
                'product': self.product.pk,
                'customer_name': 'Айжан',
                'phone': '+996700112233',
                'address': 'Бишкек, улица Манаса, 1',
                'quantity': 3,
            },
        )

        self.assertRedirects(response, reverse('marketplace:orders'))
        order = Order.objects.get()
        self.assertEqual(order.buyer, self.buyer)
        self.assertEqual(order.total_price, 15000)
        self.assertEqual(order.status, Order.Status.NEW)

        self.client.force_login(self.other_buyer)
        response = self.client.get(reverse('marketplace:orders'))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['buyer_orders'].exists())
        self.assertNotContains(response, 'Бишкек, улица Манаса, 1')

    def test_only_product_owner_can_edit_and_artisan_can_update_order_status(self):
        order = Order.objects.create(
            product=self.product,
            buyer=self.buyer,
            customer_name='Айжан',
            phone='+996700112233',
            address='Бишкек',
            quantity=1,
        )
        self.client.force_login(self.other_artisan)
        response = self.client.get(reverse('marketplace:product_edit', args=[self.product.pk]))
        self.assertEqual(response.status_code, 403)
        response = self.client.post(
            reverse('marketplace:order_status_update', args=[order.pk]),
            {'status': Order.Status.COMPLETED},
        )
        self.assertEqual(response.status_code, 403)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.NEW)

        self.client.force_login(self.artisan)
        response = self.client.post(
            reverse('marketplace:order_status_update', args=[order.pk]),
            {'status': Order.Status.CONFIRMED},
        )
        self.assertRedirects(response, reverse('marketplace:orders'))
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.CONFIRMED)
