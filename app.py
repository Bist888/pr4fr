"""
app.py — главное приложение с меню/GUI, по аналогии с примером учителя.

Здесь создаётся окно tkinter, вкладки "Вики" и "Библиотека" и
используются функции из core.py и logic.py.
"""

import tkinter as tk
from tkinter import messagebox, ttk

from core import WikiStore, LibraryStore, Book, WikiArticle
from logic import (
    search_articles,
    create_article,
    update_article,
    delete_article,
    search_books,
    create_book,
    update_book,
    delete_book,
    lend_book,
    return_book,
)
from utils import APP_TITLE, ensure_data_dir, WIKI_PATH, LIB_PATH


class PromptDialog(tk.Toplevel):
    """Простое модальное окно для ввода нескольких строк."""

    def __init__(
        self,
        master: tk.Misc,
        title: str,
        fields: list[tuple[str, str]],
        initial: dict[str, str] | None = None,
    ) -> None:
        super().__init__(master)
        self.title(title)
        self.resizable(False, False)
        self.result: dict[str, str] | None = None

        self._vars: dict[str, tk.StringVar] = {}
        initial = initial or {}

        frm = ttk.Frame(self, padding=12)
        frm.grid(row=0, column=0, sticky="nsew")

        for r, (key, label) in enumerate(fields):
            ttk.Label(frm, text=label).grid(row=r, column=0, sticky="w", pady=(0, 6))
            v = tk.StringVar()
            if key in initial:
                v.set(initial.get(key, ""))
            self._vars[key] = v
            ent = ttk.Entry(frm, textvariable=v, width=42)
            ent.grid(row=r, column=1, sticky="ew", padx=(8, 0), pady=(0, 6))
            if r == 0:
                ent.focus_set()

        btns = ttk.Frame(frm)
        btns.grid(row=len(fields), column=0, columnspan=2, sticky="e", pady=(8, 0))
        ttk.Button(btns, text="Отмена", command=self._cancel).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(btns, text="OK", command=self._ok).grid(row=0, column=1)

        self.bind("<Escape>", lambda _e: self._cancel())
        self.bind("<Return>", lambda _e: self._ok())

        self.transient(master)
        self.grab_set()
        self.update_idletasks()
        self._center(master)
        self.wait_window(self)

    def _center(self, master: tk.Misc) -> None:
        try:
            self.geometry("+%d+%d" % (master.winfo_rootx() + 40, master.winfo_rooty() + 40))
        except tk.TclError:
            pass

    def _cancel(self) -> None:
        self.result = None
        self.destroy()

    def _ok(self) -> None:
        self.result = {k: v.get() for k, v in self._vars.items()}
        self.destroy()


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1000x650")

        ensure_data_dir()
        self.wiki_store = WikiStore(WIKI_PATH)
        self.lib_store = LibraryStore(LIB_PATH)
        self.wiki_store.load()
        self.lib_store.load()

        self._build_ui()

    def _build_ui(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)

        wiki_tab = ttk.Frame(nb, padding=10)
        lib_tab = ttk.Frame(nb, padding=10)
        nb.add(wiki_tab, text="Вики")
        nb.add(lib_tab, text="Библиотека")

        self._build_wiki(wiki_tab)
        self._build_library(lib_tab)

    # ---------------- WIKI ----------------
    def _build_wiki(self, root: ttk.Frame) -> None:
        root.columnconfigure(0, weight=1)
        root.columnconfigure(1, weight=3)
        root.rowconfigure(1, weight=1)

        top = ttk.Frame(root)
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        top.columnconfigure(1, weight=1)

        ttk.Label(top, text="Поиск:").grid(row=0, column=0, sticky="w")
        self.wiki_search_var = tk.StringVar()
        ent = ttk.Entry(top, textvariable=self.wiki_search_var)
        ent.grid(row=0, column=1, sticky="ew", padx=(8, 8))
        ent.bind("<KeyRelease>", lambda _e: self._wiki_refresh_list())
        ttk.Button(top, text="Новая статья", command=self._wiki_new).grid(row=0, column=2, padx=(0, 8))
        ttk.Button(top, text="Удалить", command=self._wiki_delete).grid(row=0, column=3)

        left = ttk.Frame(root)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        left.rowconfigure(0, weight=1)
        left.columnconfigure(0, weight=1)

        self.wiki_list = tk.Listbox(left, activestyle="dotbox")
        self.wiki_list.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(left, orient="vertical", command=self.wiki_list.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.wiki_list.configure(yscrollcommand=sb.set)
        self.wiki_list.bind("<<ListboxSelect>>", lambda _e: self._wiki_open_selected())

        right = ttk.Frame(root)
        right.grid(row=1, column=1, sticky="nsew")
        right.columnconfigure(1, weight=1)
        right.rowconfigure(2, weight=1)

        ttk.Label(right, text="Заголовок:").grid(row=0, column=0, sticky="w")
        self.wiki_title_var = tk.StringVar()
        ttk.Entry(right, textvariable=self.wiki_title_var).grid(row=0, column=1, sticky="ew", padx=(8, 0))

        ttk.Label(right, text="Теги (через запятую):").grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.wiki_tags_var = tk.StringVar()
        ttk.Entry(right, textvariable=self.wiki_tags_var).grid(
            row=1, column=1, sticky="ew", padx=(8, 0), pady=(6, 0)
        )

        self.wiki_text = tk.Text(right, wrap="word", height=20)
        self.wiki_text.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=(10, 0))
        sb2 = ttk.Scrollbar(right, orient="vertical", command=self.wiki_text.yview)
        sb2.grid(row=2, column=2, sticky="ns", pady=(10, 0))
        self.wiki_text.configure(yscrollcommand=sb2.set)

        bot = ttk.Frame(right)
        bot.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        bot.columnconfigure(0, weight=1)
        self.wiki_status = tk.StringVar(value="Готово")
        ttk.Label(bot, textvariable=self.wiki_status).grid(row=0, column=0, sticky="w")
        ttk.Button(bot, text="Сохранить", command=self._wiki_save).grid(row=0, column=1, sticky="e")

        self._wiki_current_id: str | None = None
        self._wiki_view: list[WikiArticle] = []
        self._wiki_refresh_list()

    def _wiki_refresh_list(self) -> None:
        q = self.wiki_search_var.get()
        self._wiki_view = search_articles(self.wiki_store, q)
        self.wiki_list.delete(0, tk.END)
        for a in self._wiki_view:
            tag_str = f" [{', '.join(a.tags)}]" if a.tags else ""
            self.wiki_list.insert(tk.END, a.title + tag_str)

    def _wiki_open_selected(self) -> None:
        sel = self.wiki_list.curselection()
        if not sel:
            return
        idx = int(sel[0])
        a = self._wiki_view[idx]
        self._wiki_current_id = a.id
        self.wiki_title_var.set(a.title)
        self.wiki_tags_var.set(", ".join(a.tags))
        self.wiki_text.delete("1.0", tk.END)
        self.wiki_text.insert("1.0", a.text)
        self.wiki_status.set(f"Открыто: {a.updated_at}")

    def _wiki_new(self) -> None:
        self._wiki_current_id = None
        self.wiki_title_var.set("")
        self.wiki_tags_var.set("")
        self.wiki_text.delete("1.0", tk.END)
        self.wiki_status.set("Новая статья (не сохранена)")
        self.wiki_list.selection_clear(0, tk.END)

    def _wiki_save(self) -> None:
        title = self.wiki_title_var.get().strip()
        if not title:
            messagebox.showwarning("Вики", "Введите заголовок статьи.")
            return

        tags_raw = self.wiki_tags_var.get()
        text = self.wiki_text.get("1.0", tk.END).rstrip()

        try:
            if self._wiki_current_id is None:
                a = create_article(self.wiki_store, title=title, text=text, tags_raw=tags_raw)
                self._wiki_current_id = a.id
                self.wiki_status.set(f"Создано: {a.updated_at}")
            else:
                a = update_article(
                    self.wiki_store,
                    article_id=self._wiki_current_id,
                    title=title,
                    text=text,
                    tags_raw=tags_raw,
                )
                if not a:
                    messagebox.showerror("Вики", "Не удалось сохранить: статья не найдена.")
                    return
                self.wiki_status.set(f"Сохранено: {a.updated_at}")
        finally:
            self._wiki_refresh_list()
            if self._wiki_current_id:
                for i, item in enumerate(self._wiki_view):
                    if item.id == self._wiki_current_id:
                        self.wiki_list.selection_set(i)
                        self.wiki_list.see(i)
                        break

    def _wiki_delete(self) -> None:
        sel = self.wiki_list.curselection()
        if not sel:
            messagebox.showinfo("Вики", "Выберите статью слева.")
            return
        idx = int(sel[0])
        a = self._wiki_view[idx]
        if not messagebox.askyesno("Удаление", f"Удалить статью «{a.title}»?"):
            return
        if delete_article(self.wiki_store, a.id):
            self._wiki_new()
            self._wiki_refresh_list()

    # ---------------- LIBRARY ----------------
    def _build_library(self, root: ttk.Frame) -> None:
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        top = ttk.Frame(root)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        top.columnconfigure(1, weight=1)

        ttk.Label(top, text="Поиск:").grid(row=0, column=0, sticky="w")
        self.lib_search_var = tk.StringVar()
        ent = ttk.Entry(top, textvariable=self.lib_search_var)
        ent.grid(row=0, column=1, sticky="ew", padx=(8, 8))
        ent.bind("<KeyRelease>", lambda _e: self._lib_refresh())

        ttk.Button(top, text="Добавить", command=self._lib_add).grid(row=0, column=2, padx=(0, 6))
        ttk.Button(top, text="Изменить", command=self._lib_edit).grid(row=0, column=3, padx=(0, 6))
        ttk.Button(top, text="Удалить", command=self._lib_delete).grid(row=0, column=4, padx=(0, 6))
        ttk.Button(top, text="Выдать", command=self._lib_lend).grid(row=0, column=5, padx=(0, 6))
        ttk.Button(top, text="Вернуть", command=self._lib_return).grid(row=0, column=6)

        cols = ("title", "author", "year", "status", "borrower", "updated_at")
        self.lib_tree = ttk.Treeview(root, columns=cols, show="headings", selectmode="browse")
        self.lib_tree.grid(row=1, column=0, sticky="nsew")
        sb = ttk.Scrollbar(root, orient="vertical", command=self.lib_tree.yview)
        sb.grid(row=1, column=1, sticky="ns")
        self.lib_tree.configure(yscrollcommand=sb.set)

        self.lib_tree.heading("title", text="Название")
        self.lib_tree.heading("author", text="Автор")
        self.lib_tree.heading("year", text="Год")
        self.lib_tree.heading("status", text="Статус")
        self.lib_tree.heading("borrower", text="Кому выдана")
        self.lib_tree.heading("updated_at", text="Обновлено")

        self.lib_tree.column("title", width=260, anchor="w")
        self.lib_tree.column("author", width=200, anchor="w")
        self.lib_tree.column("year", width=70, anchor="center")
        self.lib_tree.column("status", width=90, anchor="center")
        self.lib_tree.column("borrower", width=150, anchor="w")
        self.lib_tree.column("updated_at", width=150, anchor="w")

        bottom = ttk.Frame(root)
        bottom.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        bottom.columnconfigure(0, weight=1)
        self.lib_status = tk.StringVar(value="Готово")
        ttk.Label(bottom, textvariable=self.lib_status).grid(row=0, column=0, sticky="w")

        self._lib_view: list[Book] = []
        self._lib_refresh()

    def _lib_refresh(self) -> None:
        q = self.lib_search_var.get()
        self._lib_view = search_books(self.lib_store, q)

        for item in self.lib_tree.get_children():
            self.lib_tree.delete(item)

        for b in self._lib_view:
            year_s = "" if b.year is None else str(b.year)
            self.lib_tree.insert(
                "",
                tk.END,
                iid=b.id,
                values=(b.title, b.author, year_s, b.status, b.borrower, b.updated_at),
            )

        self.lib_status.set(f"Книг: {len(self._lib_view)} (всего {len(self.lib_store.books)})")

    def _lib_selected_id(self) -> str | None:
        sel = self.lib_tree.selection()
        if not sel:
            return None
        return str(sel[0])

    def _lib_add(self) -> None:
        dlg = PromptDialog(
            self,
            title="Добавить книгу",
            fields=[
                ("title", "Название"),
                ("author", "Автор"),
                ("year", "Год (можно пусто)"),
            ],
        )
        if dlg.result is None:
            return
        title = dlg.result["title"].strip()
        author = dlg.result["author"].strip()
        year_raw = dlg.result["year"].strip()
        if not title or not author:
            messagebox.showwarning("Библиотека", "Название и автор обязательны.")
            return

        try:
            create_book(self.lib_store, title=title, author=author, year_raw=year_raw)
        except ValueError as ex:
            messagebox.showwarning("Библиотека", str(ex))
            return

        self._lib_refresh()

    def _lib_edit(self) -> None:
        book_id = self._lib_selected_id()
        if not book_id:
            messagebox.showinfo("Библиотека", "Выберите книгу в таблице.")
            return
        b = self.lib_store.get(book_id)
        if not b:
            messagebox.showerror("Библиотека", "Книга не найдена.")
            return

        dlg = PromptDialog(
            self,
            title="Изменить книгу",
            fields=[
                ("title", "Название"),
                ("author", "Автор"),
                ("year", "Год (можно пусто)"),
            ],
            initial={
                "title": b.title,
                "author": b.author,
                "year": "" if b.year is None else str(b.year),
            },
        )
        if dlg.result is None:
            return

        title = dlg.result["title"].strip() or b.title
        author = dlg.result["author"].strip() or b.author
        year_raw = dlg.result["year"].strip()

        try:
            update_book(self.lib_store, book_id, title=title, author=author, year_raw=year_raw)
        except ValueError as ex:
            messagebox.showwarning("Библиотека", str(ex))
            return

        self._lib_refresh()
        self.lib_tree.selection_set(book_id)

    def _lib_delete(self) -> None:
        book_id = self._lib_selected_id()
        if not book_id:
            messagebox.showinfo("Библиотека", "Выберите книгу в таблице.")
            return
        b = self.lib_store.get(book_id)
        if not b:
            messagebox.showerror("Библиотека", "Книга не найдена.")
            return
        if not messagebox.askyesno("Удаление", f"Удалить книгу «{b.title}»?"):
            return
        delete_book(self.lib_store, book_id)
        self._lib_refresh()

    def _lib_lend(self) -> None:
        book_id = self._lib_selected_id()
        if not book_id:
            messagebox.showinfo("Библиотека", "Выберите книгу в таблице.")
            return
        b = self.lib_store.get(book_id)
        if not b:
            messagebox.showerror("Библиотека", "Книга не найдена.")
            return
        if b.status == "выдана":
            messagebox.showinfo("Библиотека", f"Книга уже выдана: {b.borrower or 'не указано'}.")
            return

        dlg = PromptDialog(
            self,
            title="Выдать книгу",
            fields=[("borrower", "Кому выдать (ФИО/класс)")],
            initial={"borrower": b.borrower},
        )
        if dlg.result is None:
            return
        borrower = dlg.result["borrower"].strip()
        if not borrower:
            messagebox.showwarning("Библиотека", "Нужно указать, кому выдана книга.")
            return

        lend_book(self.lib_store, book_id, borrower=borrower)
        self._lib_refresh()
        self.lib_tree.selection_set(book_id)

    def _lib_return(self) -> None:
        book_id = self._lib_selected_id()
        if not book_id:
            messagebox.showinfo("Библиотека", "Выберите книгу в таблице.")
            return
        b = self.lib_store.get(book_id)
        if not b:
            messagebox.showerror("Библиотека", "Книга не найдена.")
            return
        if b.status != "выдана":
            messagebox.showinfo("Библиотека", "Книга и так в наличии.")
            return
        if not messagebox.askyesno("Возврат", f"Вернуть книгу «{b.title}» в наличие?"):
            return

        return_book(self.lib_store, book_id)
        self._lib_refresh()
        self.lib_tree.selection_set(book_id)


def main() -> None:
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()


