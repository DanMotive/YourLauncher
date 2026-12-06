# YourLauncher

Лаунчер приложений на Python + Kivy для Windows.

- Добавление, редактирование и удаление записей (файлы программ не удаляются).
- Поиск по названию и пути, избранное, выбор исполняемого файла.
- Аргументы запуска: каждый аргумент с новой строки, без дополнительных кавычек.
- Библиотека сохраняется в `%LOCALAPPDATA%\YourLauncher\library.json`.
- Команды запускаются без shell. Добавляйте только доверенные исполняемые файлы.

## Запуск из исходников

Python 3.12:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

## Сборка и релиз

Actions собирает Windows EXE при push в main, pull request и ручном запуске.
Готовый файл доступен в артефакте `YourLauncher-Windows`.
Push тега `v*` дополнительно публикует EXE в GitHub Releases:

```powershell
git tag v0.1.0
git push origin v0.1.0
```

Перед сборкой workflow проверяет синтаксис. Локально `python smoke_test.py` открывает интерфейс
со временной пустой библиотекой. Он не запускает добавленные программы.

