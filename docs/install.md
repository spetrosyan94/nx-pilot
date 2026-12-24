# NX Pilot Desktop 0.9.4

[English](#english) · [Русский](#русский)

## English

**You need** Atmosphère and ovlSysmodules on your Switch. USB installation also requires DBI. The desktop app includes everything it needs from Python. No Docker required.

**Missing ovlSysmodules?** Check for `sd:/switch/.overlays/ovlSysmodules.ovl` first. Some setups already include it. If missing, download `ovlSysmodules.ovl` from [WerWolv’s latest release](https://github.com/WerWolv/ovl-sysmodules/releases/latest), copy it to that path using DBI MTP or a card reader, and retry. Create the `.overlays` folder if needed.

1. **Computer.** Download the package for your OS from [Releases](https://github.com/spetrosyan94/nx-pilot/releases/latest). Extract the ZIP on Mac or Windows. Open `NX Pilot.app` on Mac or `nx-pilot.exe` on Windows. On Linux, allow `NX-Pilot.AppImage` to run as a program and open it.
2. **Switch.** If NX Pilot is installed on the Switch and paired with this computer, skip to step 3. A saved key alone does not confirm installation. Moving from the source client? Click **Advanced settings → Import pair.bin**, select your old `build/autotest/pair.bin` and continue to step 3 if the module is installed. For a new installation, connect via USB, open **DBI → Run MTP responder** on the Switch and click **Install / Update NX Pilot** on the computer. The module and overlay install together. Wait for **Verified**, then exit DBI.
3. **Connect.** Enable **Sysmodules → Dynamic → NX Pilot** on the Switch. Join the same Wi-Fi network on both devices. Click **Show Switch screen**. Use **Hide Switch screen** to stop the two-second refresh.

**USB unavailable?** Power off the Switch, insert its microSD into the computer and click **Advanced settings → Install on microSD**. Select the card root. After verification, safely eject the card, put it back and continue at step 3.

**Update over USB.** Close the overlay. You can leave NX Pilot running. Start DBI → Run MTP responder and choose **Install / Update NX Pilot** on the computer. Wait for verification, exit DBI and restart NX Pilot in Sysmodules → Dynamic to load the new version. Check it with `info`. Updates keep pairing and settings.

**Remove over USB.** Stop NX Pilot in Sysmodules, close the overlay and start DBI → Run MTP responder. Choose **Advanced settings → Remove NX Pilot from Switch**. After removal, exit DBI and restart the Switch. Removal clears Auto Start and NX Pilot settings. Private backups and the pairing key stay in `~/.nx-pilot` on the computer.

**No picture?** Check that NX Pilot is enabled, both devices are on the same private network and the app has local network access. The USB connection alone cannot show the screen.

## Русский

**На Switch нужны** Atmosphère и ovlSysmodules. Для установки через USB также нужен DBI. На компьютере отдельно устанавливать Python и Docker не нужно.

**Нет ovlSysmodules?** Проверь файл `sd:/switch/.overlays/ovlSysmodules.ovl`. Он уже может быть в сборке. Если файла нет, скачай `ovlSysmodules.ovl` из [последнего релиза WerWolv](https://github.com/WerWolv/ovl-sysmodules/releases/latest), скопируй по этому пути через DBI MTP или картридер и повтори установку. При необходимости создай папку `.overlays`.

1. **На компьютере.** Скачай файл для своей системы из [Releases](https://github.com/spetrosyan94/nx-pilot/releases/latest). На Mac и Windows распакуй ZIP. На Mac открой `NX Pilot.app`, на Windows — `nx-pilot.exe`. На Linux разреши запуск `NX-Pilot.AppImage` в свойствах файла и открой его.
2. **На Switch.** Если NX Pilot уже установлен на Switch и сопряжён с этим компьютером, переходи к шагу 3. Наличие ключа на компьютере само по себе не подтверждает установку. При переходе с исходного клиента нажми **Дополнительные настройки → Импортировать pair.bin**, выбери старый файл `build/autotest/pair.bin` и переходи к шагу 3, если модуль уже установлен. При первой установке подключи Switch по USB, открой **DBI → Run MTP responder** и нажми **Установить / обновить NX Pilot** на компьютере. Модуль и оверлей установятся вместе. Дождись сообщения об успешной проверке и выйди из DBI.
3. **Подключение.** Включи **Sysmodules → Dynamic → NX Pilot** на Switch. Подключи оба устройства к одной сети Wi-Fi. Нажми **Показать экран Switch**. Картинка обновляется раз в две секунды. Чтобы остановить показ, нажми **Скрыть экран Switch**.

**USB недоступен?** Выключи Switch, вставь microSD в компьютер и нажми **Дополнительные настройки → Установить на microSD**. Выбери корень карты. После проверки безопасно извлеки карту, верни её в Switch и переходи к шагу 3.


**Обновление по USB.** Закрой оверлей. NX Pilot можно оставить включённым. В DBI выбери «Запустить MTP соединение». На компьютере нажми **Установить / обновить NX Pilot**. Дождись проверки файлов, выйди из DBI и перезапусти NX Pilot в Sysmodules → Dynamic, чтобы загрузить новую версию. Проверь её через `info`. Сопряжение и настройки сохранятся.

**Удаление по USB.** Останови NX Pilot в Sysmodules, закрой оверлей и запусти MTP в DBI. Выбери **Дополнительные настройки → Удалить NX Pilot со Switch**. После удаления выйди из DBI и перезагрузи Switch. Удаление убирает автозапуск и настройки NX Pilot. Ключ и резервные копии остаются на компьютере в `~/.nx-pilot`.


**Нет изображения?** Проверь, включён ли NX Pilot в Sysmodules, находятся ли устройства в одной локальной сети и разрешён ли приложению доступ к ней. Изображение передаётся по сети даже при подключённом USB.
