# Установка NX Pilot

## На Mac

Нужны Git, Python 3.11 или новее с venv и Docker. Проверено с Python 3.14 на macOS. Из корня репозитория выполни команды.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
bash scripts/autotest/build.sh
.venv/bin/python -m unittest discover -s tests
```

Сборка создаёт пару ключей в build/autotest/pair.bin при первом запуске. Ключи встроены в build/autotest/bridge/nx-pilot.nsp. Держи оба файла в закрытом каталоге. Потеря ключа потребует повторного сопряжения через сборку и установку. Не загружай артефакты в Git.

## На Switch

1. Проверь наличие Atmosphère и менеджера Sysmodules в Tesla или Ultrahand. Закрой конкурирующие MTP-клиенты на Mac.
2. Подключи USB и запусти DBI → Run MTP responder.
3. На Mac выполни `./nx-pilot status`, затем `./nx-pilot install-module`. Установщик проверяет содержимое чтением с карты. Он не заменяет неизвестный бинарник. Для локальной версии Switch Test с совпадающим бинарником обновляется только подпись в toolbox.json.
4. Закрой DBI. В Sysmodules → Dynamic включи NX Pilot кнопкой A. Если не нужен автоматический запуск при включении консоли, проверь Auto Start и при необходимости отключи его кнопкой Y. В [реализации ovlSysmodules](https://github.com/WerWolv/ovl-sysmodules/blob/master/source/gui_main.cpp) запуск может сам создать флаг.
5. Подключи консоль и Mac к одной доверенной сети. Проверь `./nx-pilot find`, `./nx-pilot info`, `./nx-pilot screen`.

Модуль лежит в /atmosphere/contents/4300000053544553. Файл exefs.nsp загружает Atmosphère. Устанавливать его через меню установки игр DBI не нужно. Отключи старый Orbitals Test, чтобы два виртуальных контроллера не мешали друг другу.

## Диагностика

- При отказе подключения проверь состояние модуля, локальный IP и изоляцию клиентов Wi-Fi. Автопоиск пробует последний адрес и локальный кэш ARP. Он принимает только аутентифицированный ответ.
- TCP 6215 используется для связи в локальной сети. Не перенаправляй порт из интернета. Команды и ответы используют AES-GCM и разные ключи по направлениям.
- При ошибке USB ACCESS закрой Android File Transfer и другие программы, занявшие DBI.
- Для отключения выполни `./nx-pilot detach`, затем выключи NX Pilot и его Auto Start в Sysmodules. Для удаления после остановки убери только каталог этого модуля. Другие модули и сохранения трогать не нужно.
