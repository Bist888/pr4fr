"""
logic.py — слой бизнес-логики поверх хранилищ из core.py.

Здесь нет GUI и работы с файлами напрямую: только операции
создания/поиска/удаления и т.п., которые может вызывать интерфейс.
"""

from typing import Iterable

from core import WikiStore, LibraryStore, WikiArticle, Book
from utils import normalize


# --------- Вики: операции ---------

def list_articles(store: WikiStore) -> list[WikiArticle]:
    """Список всех статей (как есть в хранилище)."""
    return list(store.articles)


def search_articles(store: WikiStore, query: str) -> list[WikiArticle]:
    """Поиск статей по заголовку/тексту/тегам."""
    return store.search(query)


def create_article(store: WikiStore, title: str, text: str, tags_raw: str) -> WikiArticle:
    tags = _split_tags(tags_raw)
    return store.create(title=title, text=text, tags=tags)


def update_article(store: WikiStore, article_id: str, title: str, text: str, tags_raw: str) -> WikiArticle | None:
    tags = _split_tags(tags_raw)
    return store.update(article_id, title=title, text=text, tags=tags)


def delete_article(store: WikiStore, article_id: str) -> bool:
    return store.delete(article_id)


def _split_tags(tags_raw: str) -> list[str]:
    return [t.strip() for t in tags_raw.split(",") if t.strip()]


# --------- Библиотека: операции ---------

def list_books(store: LibraryStore) -> list[Book]:
    return list(store.books)


def search_books(store: LibraryStore, query: str) -> list[Book]:
    return store.search(query)


def create_book(store: LibraryStore, title: str, author: str, year_raw: str) -> Book:
    year = _parse_year(year_raw)
    return store.create(title=title, author=author, year=year)


def update_book(store: LibraryStore, book_id: str, title: str, author: str, year_raw: str) -> Book | None:
    year = _parse_year(year_raw)
    return store.update(book_id, title=title, author=author, year=year)


def delete_book(store: LibraryStore, book_id: str) -> bool:
    return store.delete(book_id)


def lend_book(store: LibraryStore, book_id: str, borrower: str) -> Book | None:
    return store.lend(book_id, borrower=borrower)


def return_book(store: LibraryStore, book_id: str) -> Book | None:
    return store.ret(book_id)


def _parse_year(year_raw: str) -> int | None:
    year_raw = year_raw.strip()
    if not year_raw:
        return None
    try:
        return int(year_raw)
    except ValueError:
        raise ValueError("Год должен быть числом")


def count_books_by_status(store: LibraryStore) -> dict[str, int]:
    """Небольшая статистика: сколько книг выдано/в наличии."""
    stats: dict[str, int] = {}
    for b in store.books:
        key = normalize(b.status or "неизвестно")
        stats[key] = stats.get(key, 0) + 1
    return stats


