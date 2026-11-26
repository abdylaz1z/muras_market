from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import WorkshopRegistrationForm
from .models import Article, Workshop, WorkshopRegistration


def article_list_view(request):
	articles = Article.objects.filter(is_published=True)
	query = request.GET.get('q', '').strip()
	topic = request.GET.get('topic', '').strip()

	if query:
		articles = articles.filter(
			Q(title__icontains=query) | Q(topic__icontains=query) | Q(content__icontains=query)
		)
	if topic:
		articles = articles.filter(topic=topic)

	page_obj = Paginator(articles, 9).get_page(request.GET.get('page'))
	topics = Article.objects.filter(is_published=True).values_list('topic', flat=True).distinct()
	return render(
		request,
		'heritage/article_list.html',
		{'page_obj': page_obj, 'articles': page_obj.object_list, 'query': query, 'topic': topic, 'topics': topics},
	)


def article_detail_view(request, pk):
	article = get_object_or_404(Article, pk=pk, is_published=True)
	return render(request, 'heritage/article_detail.html', {'article': article})


def workshop_list_view(request):
	workshops = Workshop.objects.filter(is_active=True).prefetch_related('registrations')
	return render(request, 'heritage/workshop_list.html', {'workshops': workshops})


def workshop_detail_view(request, pk):
	workshop = get_object_or_404(Workshop, pk=pk, is_active=True)
	if request.method == 'POST':
		form = WorkshopRegistrationForm(request.POST)
		if workshop.seats_left == 0:
			form.add_error(None, 'Свободных мест на этом мастер-классе больше нет.')
		elif request.user.is_authenticated and WorkshopRegistration.objects.filter(
			workshop=workshop, user=request.user
		).exists():
			form.add_error(None, 'Вы уже отправили заявку на этот мастер-класс.')
		elif form.is_valid():
			registration = form.save(commit=False)
			registration.workshop = workshop
			if request.user.is_authenticated:
				registration.user = request.user
			registration.save()
			messages.success(request, 'Заявка отправлена. Организатор свяжется с вами для подтверждения участия.')
			return redirect('heritage:workshop_detail', pk=workshop.pk)
	else:
		initial = {}
		if request.user.is_authenticated:
			initial['applicant_name'] = request.user.get_full_name() or request.user.username
			initial['phone'] = request.user.phone
			initial['email'] = request.user.email
		form = WorkshopRegistrationForm(initial=initial)

	return render(
		request,
		'heritage/workshop_detail.html',
		{'workshop': workshop, 'form': form},
	)
