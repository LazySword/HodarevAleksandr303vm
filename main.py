import flet as ft
import pyperclip
import json
import os
import time
import threading
from pathlib import Path

MAX_HISTORY = 50

APP_DATA_DIR = Path(os.environ.get("APPDATA", Path.home())) / "SmartClipboard"
HISTORY_FILE = APP_DATA_DIR / "history.json"

APP_DATA_DIR.mkdir(parents=True, exist_ok=True)


class ClipboardManager:
    def __init__(self, page: ft.Page):
        self.page = page
        self.history = []
        self.last_clipboard_text = ""
        self.is_running = True

        # Загружаем историю из файла
        self.load_history()

        # Поле поиска
        self.search_field = ft.TextField(
            label="Поиск в истории...",
            border_radius=10,
            on_change=self.filter_history
        )

        # Список истории
        self.list_view = ft.ListView(
            expand=True,
            spacing=0,
            padding=10,
            auto_scroll=False
        )

        # Создаем интерфейс
        self.build_ui()

        # Запускаем отслеживание буфера обмена
        self.monitor_thread = threading.Thread(
            target=self.monitor_clipboard,
            daemon=True
        )
        self.monitor_thread.start()

    def load_history(self):
        if HISTORY_FILE.exists():
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as file:
                    self.history = json.load(file)
            except Exception:
                self.history = []

    def save_history(self):
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as file:
                json.dump(
                    self.history,
                    file,
                    ensure_ascii=False,
                    indent=2
                )
        except Exception as e:
            print("Ошибка сохранения:", e)

    def add_to_history(self, text):
        if text == "":
            return

        if text.strip() == "":
            return

        # Если запись уже есть, удаляем её
        if text in self.history:
            self.history.remove(text)

        # Добавляем в начало списка
        self.history.insert(0, text)

        # Ограничиваем размер истории
        if len(self.history) > MAX_HISTORY:
            self.history = self.history[:MAX_HISTORY]

        self.save_history()
        self.update_ui_list()

    def monitor_clipboard(self):
        while self.is_running:
            try:
                current_text = pyperclip.paste()

                if (
                    isinstance(current_text, str)
                    and current_text != self.last_clipboard_text
                ):
                    self.last_clipboard_text = current_text

                    try:
                        self.add_to_history(current_text)
                    except Exception as e:
                        print("Ошибка:", e)

            except pyperclip.PyperclipException:
                pass

            time.sleep(1)

    def copy_to_clipboard(self, text):
        pyperclip.copy(text)

        # Чтобы не добавлять дубликат сразу после копирования
        self.last_clipboard_text = text

        self.add_to_history(text)

        self.page.snack_bar = ft.SnackBar(
            content=ft.Text(f"Скопировано: {text[:40]}..."),
            duration=2000
        )

        self.page.snack_bar.open = True
        self.page.update()

    def clear_history(self, e=None):
        self.history = []

        self.save_history()
        self.update_ui_list()

        self.page.snack_bar = ft.SnackBar(
            content=ft.Text("История очищена"),
            duration=2000
        )

        self.page.snack_bar.open = True
        self.page.update()

    def filter_history(self, e):
        self.update_ui_list()

    def update_ui_list(self):
        self.list_view.controls.clear()

        query = ""

        if self.search_field.value:
            query = self.search_field.value.lower()

        for item in self.history:
            if query in item.lower():

                tile = ft.Container(
                    content=ft.ListTile(
                        title=ft.Text(
                            item,
                            size=14,
                            max_lines=3
                        ),
                        trailing=ft.TextButton(
                            content=ft.Text("Копировать"),
                            on_click=lambda e, t=item:
                            self.copy_to_clipboard(t)
                        ),
                        on_click=lambda e, t=item:
                        self.copy_to_clipboard(t),
                        dense=True
                    ),
                    bgcolor="surface_variant",
                    border_radius=8,
                    margin=6,
                    ink=True
                )

                self.list_view.controls.append(tile)

        self.page.update()

    def handle_keyboard(self, e: ft.KeyboardEvent):
        # Ctrl + Delete очищает историю
        if e.ctrl and e.key == "Delete":
            self.clear_history()

        # Ctrl + F ставит курсор в поиск
        elif e.ctrl and e.key.lower() == "f":
            self.search_field.focus()
            self.page.update()

    def build_ui(self):
        self.page.title = "Умный Буфер Обмена"
        self.page.theme_mode = "system"

        self.page.window.width = 450
        self.page.window.height = 600

        self.page.on_keyboard_event = self.handle_keyboard

        self.page.add(
            ft.Row(
                [
                    ft.Text(
                        "История буфера",
                        size=20,
                        weight="bold"
                    ),
                    ft.Text(
                        "Ctrl + Delete для очистки",
                        size=12,
                        color="grey",
                        italic=True
                    )
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN
            ),
            self.search_field,
            self.list_view
        )

        self.update_ui_list()


def main(page: ft.Page):
    ClipboardManager(page)


if __name__ == "__main__":
    ft.app(target=main)