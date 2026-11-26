"""Stage 1 mini-tests for heritage models."""

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.core.management import call_command

from accounts.models import ArtisanProfile, User
from marketplace.models import Category, Product
from .models import Article, Workshop, WorkshopRegistration


class HeritageModelTests(TestCase):
    def test_article_and_workshop_seats(self):
        article = Article.objects.create(
            title='История кыргызского калпака',
            topic='Калпаки',
            content='Ак калпак — символ гор и традиционной культуры кыргызов.',
        )
        self.assertTrue(article.slug.startswith('istoriya-kyrgyzskogo-kalpaka'))

        workshop = Workshop.objects.create(
            title='Валяние войлока',
            instructor_name='Гульнара Асанова',
            description='Практический урок по созданию традиционного орнамента.',
            location='г. Бишкек, арт-центр Мурас',
            date=timezone.now(),
            max_participants=5,
        )
        WorkshopRegistration.objects.create(
            workshop=workshop,
            applicant_name='Алина',
            phone='+996555001122',
        )
        self.assertEqual(workshop.registered_count, 1)
        self.assertEqual(workshop.seats_left, 4)


class HeritageViewTests(TestCase):
    def setUp(self):
        self.article = Article.objects.create(
            title='История шырдака',
            topic='Войлок',
            summary='Традиции войлочного ремесла.',
            content='Шырдак создают из войлока и украшают орнаментами.',
        )
        Article.objects.create(
            title='Черновик статьи', topic='Черновики', content='Не должна быть опубликована.', is_published=False
        )
        self.workshop = Workshop.objects.create(
            title='Орнамент из войлока',
            instructor_name='Айгуль',
            description='Практическое занятие по валянию.',
            location='Бишкек',
            date=timezone.now(),
            max_participants=1,
        )

    def test_library_search_and_unpublished_article_visibility(self):
        response = self.client.get(reverse('heritage:article_list'), {'q': 'шырдак'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'История шырдака')
        self.assertNotContains(response, 'Черновик статьи')
        self.assertEqual(
            self.client.get(reverse('heritage:article_detail', args=[self.article.pk])).status_code,
            200,
        )

    def test_workshop_registration_persists_and_respects_capacity(self):
        url = reverse('heritage:workshop_detail', args=[self.workshop.pk])
        payload = {
            'applicant_name': 'Нурия',
            'phone': '+996700112233',
            'email': 'nuria@example.com',
            'comment': 'Хочу научиться.',
        }
        response = self.client.post(url, payload)
        self.assertRedirects(response, url)
        self.assertEqual(WorkshopRegistration.objects.count(), 1)
        self.assertEqual(self.workshop.registrations.get().applicant_name, 'Нурия')

        response = self.client.post(url, {**payload, 'applicant_name': 'Второй участник'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(WorkshopRegistration.objects.count(), 1)
        self.assertContains(response, 'Свободных мест на этом мастер-классе больше нет')


class DemoDataCommandTests(TestCase):
    def test_command_is_repeatable_and_keeps_demo_artisans_unverified(self):
        call_command('load_demo_data', verbosity=0)
        call_command('load_demo_data', verbosity=0)

        self.assertEqual(Category.objects.count(), 5)
        self.assertEqual(Product.objects.count(), 12)
        self.assertEqual(Article.objects.count(), 6)
        self.assertEqual(Workshop.objects.count(), 4)
        self.assertEqual(ArtisanProfile.objects.count(), 5)
        self.assertFalse(ArtisanProfile.objects.filter(is_verified=True).exists())
        self.assertTrue(User.objects.get(username='demo_buyer').check_password('MurasBuyer2026!'))
        self.assertTrue(User.objects.get(username='demo_artisan').check_password('MurasArtisan2026!'))
