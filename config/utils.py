"""Shared utility helpers for the Muras Market project."""

from django.utils.text import slugify

CYRILLIC_MAP = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo',
    'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
    'н': 'n', 'ң': 'ng', 'о': 'o', 'ө': 'o', 'п': 'p', 'р': 'r', 'с': 's',
    'т': 't', 'у': 'u', 'ү': 'u', 'ф': 'f', 'х': 'kh', 'ц': 'ts', 'ч': 'ch',
    'ш': 'sh', 'щ': 'shch', 'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu',
    'я': 'ya',
}


def transliterate(text: str) -> str:
    """Convert Cyrillic (Russian and Kyrgyz) text into Latin characters for slugs."""
    result = []
    for char in text.lower():
        result.append(CYRILLIC_MAP.get(char, char))
    return ''.join(result)


def unique_slugify(instance, value: str, slug_field_name: str = 'slug') -> str:
    """Generate a unique slug for a model instance from the given text."""
    base_slug = slugify(transliterate(value)) or 'item'
    model_class = instance.__class__
    slug = base_slug
    counter = 1
    queryset = model_class.objects.all()
    if instance.pk:
        queryset = queryset.exclude(pk=instance.pk)
    while queryset.filter(**{slug_field_name: slug}).exists():
        counter += 1
        slug = f'{base_slug}-{counter}'
    return slug
