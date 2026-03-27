from rest_framework.pagination import CursorPagination as BaseCursorPagination
from rest_framework.pagination import PageNumberPagination


class CursorPagination(BaseCursorPagination):
    """
    Cursor-based pagination — ideal for infinite scroll feeds.
    Stable under high write load (new posts don't shift pages).
    """
    page_size            = 20
    page_size_query_param = 'page_size'
    max_page_size        = 50
    ordering             = '-created_at'


class SmallPagePagination(PageNumberPagination):
    page_size            = 10
    page_size_query_param = 'page_size'
    max_page_size        = 50
