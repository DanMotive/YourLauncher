import json
import os
import shutil
import subprocess
import uuid
from pathlib import Path

from kivy.config import Config

# Desktop launcher: SDL handles mouse/keyboard; omit legacy Windows pen hooks.
for provider in list(Config.options('input')):
    Config.remove_option('input', provider)
Config.set('input', 'mouse', 'mouse,disable_multitouch')

from kivy.app import App
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput


class YourLauncherApp(App):
    title = 'YourLauncher'

    def build(self):
        Window.size = (1000, 680)
        Window.clearcolor = (.05, .06, .1, 1)
        self.file = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'YourLauncher' / 'library.json'
        self.items = []
        self.load_error = None
        if self.file.exists():
            try:
                self.items = json.loads(self.file.read_text(encoding='utf-8'))
                if not isinstance(self.items, list) or any(not isinstance(x, dict) or not all(isinstance(x.get(k), str) for k in ('id', 'name', 'path', 'args')) or not isinstance(x.get('favorite'), bool) for x in self.items):
                    raise ValueError('Неверный формат библиотеки')
            except (ValueError, OSError) as error:
                self.items = []
                self.load_error = str(error)
        self.favorites = False
        root = BoxLayout(orientation='vertical', padding=dp(24), spacing=dp(14))
        root.add_widget(Label(text='YourLauncher', font_size='32sp', bold=True, size_hint_y=None, height=dp(55)))
        root.add_widget(Label(text='Ваши программы. Всё под рукой.', color=(.65, .68, .8, 1), size_hint_y=None, height=dp(30)))
        bar = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(10))
        self.search = TextInput(hint_text='Поиск программ', multiline=False)
        self.search.bind(text=lambda *_: self.refresh())
        bar.add_widget(self.search)
        bar.add_widget(self.button('Избранное / Все', self.toggle_filter))
        bar.add_widget(self.button('+ Добавить', lambda *_: self.edit()))
        root.add_widget(bar)
        scroll = ScrollView()
        self.rows = BoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None)
        self.rows.bind(minimum_height=self.rows.setter('height'))
        scroll.add_widget(self.rows)
        root.add_widget(scroll)
        self.status = Label(size_hint_y=None, height=dp(30), color=(.65, .68, .8, 1))
        root.add_widget(self.status)
        self.refresh()
        return root

    def button(self, text, callback):
        button = Button(text=text, background_normal='', background_color=(.32, .27, .7, 1))
        button.bind(on_release=callback)
        return button

    def message(self, text):
        box = BoxLayout(orientation='vertical', padding=dp(16), spacing=dp(12))
        box.add_widget(Label(text=str(text), text_size=(dp(420), None)))
        popup = Popup(title='YourLauncher', content=box, size_hint=(None, None), size=(dp(480), dp(250)))
        box.add_widget(self.button('Закрыть', popup.dismiss))
        popup.open()

    def persist(self, items):
        if self.load_error:
            self.message('Библиотека повреждена. Исправьте файл:\n' + str(self.file))
            return False
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            temp = self.file.with_suffix('.tmp')
            temp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding='utf-8')
            temp.replace(self.file)
        except OSError as error:
            self.message(error)
            return False
        self.items = items
        self.refresh()
        return True

    def toggle_filter(self, *_):
        self.favorites = not self.favorites
        self.refresh()

    def refresh(self):
        self.rows.clear_widgets()
        query = self.search.text.strip().casefold()
        items = [x for x in self.items if (not self.favorites or x['favorite']) and query in (x['name'] + ' ' + x['path']).casefold()]
        for item in sorted(items, key=lambda x: (not x['favorite'], x['name'].casefold())):
            row = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(8))
            info = BoxLayout(orientation='vertical', size_hint_x=2)
            for text, size in [(item['name'], '19sp'), (item['path'], '12sp')]:
                label = Label(text=text, font_size=size, halign='left', shorten=True, shorten_from='center')
                label.bind(size=lambda widget, value: setattr(widget, 'text_size', value))
                info.add_widget(label)
            row.add_widget(info)
            row.add_widget(self.button('Запустить', lambda _, x=item: self.launch(x)))
            row.add_widget(self.button('★' if item['favorite'] else '☆', lambda _, x=item: self.persist([dict(v, favorite=not v['favorite']) if v['id'] == x['id'] else v for v in self.items])))
            row.add_widget(self.button('Изменить', lambda _, x=item: self.edit(x)))
            self.rows.add_widget(row)
        if not items:
            self.rows.add_widget(Label(text='Ничего не найдено' if query or self.favorites else 'Добавьте первую программу', size_hint_y=None, height=dp(100)))
        self.status.text = 'Ошибка чтения: ' + self.load_error if self.load_error else f'Показано: {len(items)} / {len(self.items)}' + (' • Избранное' if self.favorites else '')

    def launch(self, item):
        try:
            path = shutil.which(item['path']) or str(Path(item['path']).resolve())
            if not Path(path).is_file():
                raise ValueError('Программа не найдена')
            subprocess.Popen([path, *[a for a in item['args'].splitlines() if a.strip()]], cwd=str(Path(path).parent), shell=False)
            self.status.text = 'Запущено: ' + item['name']
        except (OSError, ValueError) as error:
            self.message(error)

    def edit(self, item=None):
        if self.load_error:
            self.message('Исправьте библиотеку перед редактированием:\n' + str(self.file))
            return
        item = item or {}
        box = BoxLayout(orientation='vertical', spacing=dp(10), padding=dp(12))
        fields = {}
        for key, title in [('name', 'Название'), ('path', 'Путь к исполняемому файлу'), ('args', 'Аргументы: каждый с новой строки')]:
            box.add_widget(Label(text=title, size_hint_y=None, height=dp(25)))
            fields[key] = TextInput(text=item.get(key, ''), multiline=key == 'args', size_hint_y=None, height=dp(90 if key == 'args' else 44))
            box.add_widget(fields[key])
        box.add_widget(self.button('Выбрать файл…', lambda *_: self.browse(fields)))
        popup = Popup(title='Программа', content=box, size_hint=(.85, .9))
        def save(*_):
            name = fields['name'].text.strip()
            path = fields['path'].text.strip().strip('"')
            if not name or not (Path(path).is_file() or shutil.which(path)):
                self.message('Укажите название и существующий исполняемый файл')
                return
            entry = dict(id=item.get('id', uuid.uuid4().hex), name=name, path=path, args=fields['args'].text, favorite=item.get('favorite', False))
            items = [entry if x['id'] == item['id'] else x for x in self.items] if item else self.items + [entry]
            if self.persist(items):
                popup.dismiss()
        box.add_widget(self.button('Сохранить', save))
        if item:
            box.add_widget(self.button('Удалить из списка…', lambda *_: self.remove(item, popup)))
        box.add_widget(self.button('Отмена', popup.dismiss))
        popup.open()

    def browse(self, fields):
        box = BoxLayout(orientation='vertical', spacing=dp(10))
        chooser = FileChooserListView(path=str(Path.home()))
        box.add_widget(chooser)
        popup = Popup(title='Выберите программу', content=box, size_hint=(.95, .95))
        def select(*_):
            if chooser.selection and Path(chooser.selection[0]).is_file():
                fields['path'].text = chooser.selection[0]
                if not fields['name'].text.strip():
                    fields['name'].text = Path(chooser.selection[0]).stem
                popup.dismiss()
        box.add_widget(self.button('Выбрать', select))
        box.add_widget(self.button('Отмена', popup.dismiss))
        popup.open()

    def remove(self, item, editor):
        box = BoxLayout(orientation='vertical', spacing=dp(12), padding=dp(12))
        box.add_widget(Label(text='Удалить запись? Файл останется на диске.'))
        popup = Popup(title='Подтверждение', content=box, size_hint=(.7, .4))
        def confirm(*_):
            if self.persist([x for x in self.items if x['id'] != item['id']]):
                popup.dismiss()
                editor.dismiss()
        box.add_widget(self.button('Удалить запись', confirm))
        box.add_widget(self.button('Отмена', popup.dismiss))
        popup.open()


if __name__ == '__main__':
    YourLauncherApp().run()

