"""صفحه‌بندی استاندارد پاسخ‌ها با استفاده از Paginator جنگو."""

from django.core.paginator import Paginator


def paginate(queryset, *, page, page_size):
    """داده‌های یک صفحه را به شکل دیکشنری آماده‌ی پاسخ برمی‌گرداند."""
    paginator = Paginator(queryset, page_size)
    page_obj = paginator.get_page(page)
    return {
        'items': list(page_obj.object_list),
        'total': paginator.count,
        'page': page_obj.number,
        'page_size': page_size,
        'pages': paginator.num_pages,
    }
