from django.utils.text import slugify


def unique_slug(model, text: str) -> str:
    base = slugify(text)[:60].strip("-") or "item"
    slug, n = base, 2
    while model.objects.filter(slug=slug).exists():
        slug, n = f"{base}-{n}", n + 1
    return slug
