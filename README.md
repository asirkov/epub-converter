# CBZ → EPUB Конвертер

Конвертер CBZ архівів у EPUB книги для манґи з графічним інтерфейсом.

## Можливості

- Конвертує `.cbz` архіви в `.epub` книги
- Автоматичне групування розділів по томах (або вручну)
- Вибір обкладинки для кожного тому
- Зміст з посиланнями на розділи
- Кросплатформний GUI (Windows, macOS, Linux)
- Підтримка українських та англійських назв файлів

## Скріншот

![CBZ to EPUB Converter](assets/screenshot.png)

## Формат назв файлів

Конвертер очікує файли у такому форматі:

```
(Автор)_Том (Номер). Розділ (Номер) - (Назва).cbz
```

Приклади:

- `Автор_Том 1. Розділ 1 - Вступ.cbz`
- `Author Name_Volume 2. Chapter 15.cbz`
- `Розділ 5 - Назва.cbz` (без тому = все в одному)

Обкладинки повинні називатись:

- `cover1.jpg`, `cover2.png` тощо (для кожного тому)
- `cover.jpg` (запасний варіант для тому 1)

## Встановлення

### Готовий додаток (macOS)

1. Завантажте `CBZ to EPUB Converter.app` з [Releases](https://github.com/asirkov/epub-converter/releases)
2. Перемістіть у папку Applications
3. Запустіть!

### З вихідного коду

#### З uv (рекомендовано)

```sh
uv pip install -e .
epub-converter
```

#### З pip

```sh
pip install -e .
epub-converter
```

## Збірка macOS додатку

```sh
uv pip install pyinstaller
pyinstaller build_app.spec --noconfirm
```

Готовий `.app` буде у папці `dist/`.

## Розробка

Встановити залежності для розробки:

```sh
uv pip install -e ".[dev]"
```

Запустити тести:

```sh
pytest
```

## Вимоги

- Python 3.10+
- PySide6 (Qt для GUI)
- ebooklib (генерація EPUB)
- Pillow (обробка зображень)

## Ліцензія

MIT
