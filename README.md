# Русификатор Goblington

Любительский русский перевод Goblington для Windows (Steam). Переведены интерфейс, подсказки, поручения и диалоги. Гоблины сохраняют свои игровые голоса с русским текстом.

## Скачать

| Версия игры | Сборка Steam | Редакция | ZIP |
| --- | --- | --- | --- |
| 1.2.0 | `27053795` | 9 | [Скачать](https://github.com/PhantornRU/Goblington-RU/releases/download/v1.2.0-r9/Goblington-RU-27053795-r9.zip) |
| 1.1.09 | `26929507` | 8 | [Скачать](https://github.com/PhantornRU/Goblington-RU/releases/download/v1.1.09-r8/Goblington-RU-26929507-r8.zip) |

**Goblington Reborn 1.5.x пока не поддерживается.** Если Steam уже обновил игру до 1.5, снимите установленный русификатор перед следующим запуском. Инструкция приведена ниже.

## Установка и обновление

1. Установите [Python 3.15 для Windows](https://www.python.org/downloads/windows/) с командой `py`. Проверьте её через `py -3.15 --version`.
2. Закройте игру. Скачайте ZIP для своей сборки и полностью распакуйте его.
3. В библиотеке Steam нажмите правой кнопкой на Goblington и откройте «Управление → Просмотреть локальные файлы». Если Steam открыл внешнюю папку, зайдите во вложенную `Goblington` и найдите `Goblington.exe`.
4. Откройте PowerShell в распакованной папке русификатора и выполните команду, подставив путь к папке с `Goblington.exe`.

```powershell
.\Install.cmd --game-dir "D:\SteamLibrary\steamapps\common\Goblington\Goblington"
```

Эта же команда обновляет ранее установленный перевод. После установки запустите игру и выберите «Настройки → Игра → Язык → Русский» (`Settings → Gameplay → Language`).

## Удаление

Закройте игру и из распакованной папки выполните команду со своим путём к игре. Установщик восстановит прежний `override.cfg`.

```powershell
.\Uninstall.cmd --game-dir "D:\SteamLibrary\steamapps\common\Goblington\Goblington"
```

## Исходники

В `ru-values.json` хранится перевод для сборки из `tools/game_pack.py`. Установщик формирует словарь и подключает игровые скрипты из вашей копии Steam. Кириллические шрифты лежат в `tools/`, звуки загружаются из самой игры.

Собрать установочный ZIP из исходников выбранного тега можно командой `py -3.15 -B tools/build_release.py ПУТЬ_К_АРХИВУ.zip`.

[История редакций](https://github.com/PhantornRU/Goblington-RU/blob/main/CHANGELOG.md) · [Goblington в Steam](https://store.steampowered.com/app/2772330/Goblington/)
