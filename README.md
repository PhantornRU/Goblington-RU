# Русификатор Goblington

Любительский русский перевод Goblington для Windows (Steam). Переведены интерфейс, подсказки, поручения и диалоги. Гоблины сохраняют свои игровые голоса с русским текстом.

## Скачать

| Версия игры | Сборка Steam | Редакция | Установочный архив | Исходники |
| --- | --- | --- | --- | --- |
| 1.5.12 (Reborn) | `27367707` | 10 | [Скачать ZIP](https://github.com/PhantornRU/Goblington-RU/releases/download/v1.5.12-r10/Goblington-RU-27367707-r10.zip) | [Исходники ZIP](https://github.com/PhantornRU/Goblington-RU/archive/refs/tags/v1.5.12-r10.zip) |
| 1.5.11 (Reborn) | `27362740` | 10 | [Скачать ZIP](https://github.com/PhantornRU/Goblington-RU/releases/download/v1.5.12-r10/Goblington-RU-27367707-r10.zip) | [Исходники ZIP](https://github.com/PhantornRU/Goblington-RU/archive/refs/tags/v1.5.12-r10.zip) |
| 1.2.0 | `27053795` | 9 | [Скачать ZIP](https://github.com/PhantornRU/Goblington-RU/releases/download/v1.2.0-r9/Goblington-RU-27053795-r9.zip) | [Исходники ZIP](https://github.com/PhantornRU/Goblington-RU/archive/refs/tags/v1.2.0-r9.zip) |
| 1.1.09 | `26929507` | 8 | [Скачать ZIP](https://github.com/PhantornRU/Goblington-RU/releases/download/v1.1.09-r8/Goblington-RU-26929507-r8.zip) | [Исходники ZIP](https://github.com/PhantornRU/Goblington-RU/archive/refs/tags/v1.1.09-r8.zip) |

Один архив редакции 10 подходит для обеих указанных сборок Reborn. Если Steam установит более новую сборку, снимите старую редакцию русификатора перед запуском игры и дождитесь совместимого выпуска.

## Установка и обновление

1. Установите [Python 3.15 для Windows](https://www.python.org/downloads/windows/) с командой `py`. Проверьте её через `py -3.15 --version`.
2. Закройте игру. Скачайте установочный ZIP для своей сборки и полностью распакуйте его.
3. В библиотеке Steam нажмите правой кнопкой на Goblington и откройте «Управление → Просмотреть локальные файлы». Если Steam открыл внешнюю папку, зайдите во вложенную `Goblington` и найдите `Goblington.exe`.
4. Откройте PowerShell в распакованной папке русификатора и выполните команду, подставив путь к папке с `Goblington.exe`.

```powershell
.\Install.cmd --game-dir "D:\SteamLibrary\steamapps\common\Goblington\Goblington"
```

Эта же команда обновляет установленный перевод. После установки запустите игру и выберите «Настройки → Игра → Язык → Русский» (`Settings → Gameplay → Language`).

## Удаление

Закройте игру и из распакованной папки выполните команду со своим путём к игре. Установщик восстановит прежний `override.cfg`.

```powershell
.\Uninstall.cmd --game-dir "D:\SteamLibrary\steamapps\common\Goblington\Goblington"
```

## Сборка установочного архива

Распакуйте исходники выбранного тега или переключите локальный репозиторий на этот тег. Для сборки редакции 10 выполните из корня проекта:

```powershell
py -3.15 -B tools/build_release.py .\Goblington-RU-27367707-r10.zip
```

В `translations/ru.json` находится исходный русский словарь. Идентификаторы строк соответствуют хешам исходных ключей игры. При правке переводов сохраняйте идентификаторы и их порядок. `tools/build_release.py` проверяет каталог и формирует готовый ZIP со словарём, командными файлами и шрифтами.

Код установщика находится в `tools/install_mod.py`. При установке он берёт игровые скрипты и звуковые ресурсы из вашей Steam-версии Goblington.

[История редакций](https://github.com/PhantornRU/Goblington-RU/blob/main/CHANGELOG.md) · [Goblington в Steam](https://store.steampowered.com/app/2772330/Goblington/)
