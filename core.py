from dataclasses import dataclass, asdict
import uuid
from typing import Any

from utils import load_json, save_json, normalize, now_iso, WIKI_PATH, LIB_PATH


@dataclass
class WikiArticle:
    id: str
    title: str
    text: str
    tags: list[str]
    updated_at: str


@dataclass
class Book:
    id: str
    title: str
    author: str
    year: int | None
    status: str  # "в наличии" | "выдана"
    borrower: str
    updated_at: str


class WikiStore:
    """Хранилище статей вики, работает поверх JSON-файла."""

    def __init__(self, path: str | None = None) -> None:
        self.path = path or WIKI_PATH
        self.articles: list[WikiArticle] = []

    # --- низкоуровневые операции сохранения/загрузки ---
    def load(self) -> None:
        raw: dict[str, Any] = load_json(self.path, default={"articles": []})
        self.articles = []
        for a in raw.get("articles", []):
            self.articles.append(
                WikiArticle(
                    id=str(a.get("id", "")),
                    title=str(a.get("title", "")),
                    text=str(a.get("text", "")),
                    tags=list(a.get("tags", [])) if isinstance(a.get("tags", []), list) else [],
                    updated_at=str(a.get("updated_at", "")),
                )
            )
        self._sort()

    def save(self) -> None:
        save_json(self.path, {"articles": [asdict(a) for a in self.articles]})

    def _sort(self) -> None:
        self.articles.sort(key=lambda a: normalize(a.title))

    # --- CRUD-операции ---
    def create(self, title: str, text: str, tags: list[str]) -> WikiArticle:
        a = WikiArticle(id=str(uuid.uuid4()), title=title, text=text, tags=tags, updated_at=now_iso())
        self.articles.append(a)
        self._sort()
        self.save()
        return a

    def update(self, article_id: str, title: str, text: str, tags: list[str]) -> WikiArticle | None:
        a = self.get(article_id)
        if not a:
            return None
        a.title = title
        a.text = text
        a.tags = tags
        a.updated_at = now_iso()
        self._sort()
        self.save()
        return a

    def delete(self, article_id: str) -> bool:
        before = len(self.articles)
        self.articles = [a for a in self.articles if a.id != article_id]
        deleted = len(self.articles) != before
        if deleted:
            self.save()
        return deleted

    def get(self, article_id: str) -> WikiArticle | None:
        for a in self.articles:
            if a.id == article_id:
                return a
        return None

    def search(self, query: str) -> list[WikiArticle]:
        q = normalize(query)
        if not q:
            return list(self.articles)
        res: list[WikiArticle] = []
        for a in self.articles:
            hay = " ".join([a.title, a.text, " ".join(a.tags)])
            if q in normalize(hay):
                res.append(a)
        return res


class LibraryStore:
    """Хранилище книг библиотеки (каталог + статусы выдачи)."""

    def __init__(self, path: str | None = None) -> None:
        self.path = path or LIB_PATH
        self.books: list[Book] = []

    # --- низкоуровневые операции сохранения/загрузки ---
    def load(self) -> None:
        raw: dict[str, Any] = load_json(self.path, default={"books": []})
        self.books = []
        for b in raw.get("books", []):
            year_raw = b.get("year", None)
            year: int | None
            if year_raw in (None, ""):
                year = None
            else:
                try:
                    year = int(year_raw)
                except (TypeError, ValueError):
                    year = None

            self.books.append(
                Book(
                    id=str(b.get("id", "")),
                    title=str(b.get("title", "")),
                    author=str(b.get("author", "")),
                    year=year,
                    status=str(b.get("status", "в наличии")),
                    borrower=str(b.get("borrower", "")),
                    updated_at=str(b.get("updated_at", "")),
                )
            )
        self._sort()

    def save(self) -> None:
        save_json(self.path, {"books": [asdict(b) for b in self.books]})

    def _sort(self) -> None:
        self.books.sort(key=lambda b: (normalize(b.title), normalize(b.author)))

    # --- CRUD и операции с выдачей ---
    def get(self, book_id: str) -> Book | None:
        for b in self.books:
            if b.id == book_id:
                return b
        return None

    def create(self, title: str, author: str, year: int | None) -> Book:
        b = Book(
            id=str(uuid.uuid4()),
            title=title,
            author=author,
            year=year,
            status="в наличии",
            borrower="",
            updated_at=now_iso(),
        )
        self.books.append(b)
        self._sort()
        self.save()
        return b

    def update(self, book_id: str, title: str, author: str, year: int | None) -> Book | None:
        b = self.get(book_id)
        if not b:
            return None
        b.title = title
        b.author = author
        b.year = year
        b.updated_at = now_iso()
        self._sort()
        self.save()
        return b

    def delete(self, book_id: str) -> bool:
        before = len(self.books)
        self.books = [b for b in self.books if b.id != book_id]
        deleted = len(self.books) != before
        if deleted:
            self.save()
        return deleted

    def search(self, query: str) -> list[Book]:
        q = normalize(query)
        if not q:
            return list(self.books)
        res: list[Book] = []
        for b in self.books:
            hay = " ".join(
                [
                    b.title,
                    b.author,
                    str(b.year or ""),
                    b.status,
                    b.borrower,
                ]
            )
            if q in normalize(hay):
                res.append(b)
        return res

    def lend(self, book_id: str, borrower: str) -> Book | None:
        b = self.get(book_id)
        if not b:
            return None
        b.status = "выдана"
        b.borrower = borrower.strip()
        b.updated_at = now_iso()
        self.save()
        return b

    def ret(self, book_id: str) -> Book | None:
        b = self.get(book_id)
        if not b:
            return None
        b.status = "в наличии"
        b.borrower = ""
        b.updated_at = now_iso()
        self.save()
        return b


