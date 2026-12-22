# NX Pilot Desktop 0.6.10

[English](#english) · [Русский](#русский)

## English

**You need** Atmosphère, DBI and ovlSysmodules on your Switch. The desktop app includes everything it needs from Python. No Docker required.

1. **Computer.** Download the package for your OS from [Releases](https://github.com/spetrosyan94/nx-pilot/releases/latest). Extract the ZIP on Mac or Windows. Open `NX Pilot.app` on Mac or `nx-pilot.exe` on Windows. On Linux, allow `NX-Pilot.AppImage` to run as a program and open it.
2. **Switch.** Already using Desktop? Keep your key and skip to step 3. Moving from the source client? Click **Advanced settings → Import pair.bin**, select your old `build/autotest/pair.bin` and skip to step 3. Otherwise connect via USB, open **DBI → Run MTP responder** on the Switch and click **Install / Update NX Pilot** on the computer. The module and overlay install together. Wait for **Verified**, then exit DBI.
3. **Connect.** Enable **Sysmodules → Dynamic → NX Pilot** on the Switch. Join the same Wi-Fi network on both devices. Click **Show Switch screen**. Use **Hide Switch screen** to stop the two-second refresh.

**USB unavailable?** Power off the Switch, insert its microSD into the computer and click **Advanced settings → Install on microSD**. Select the card root. After verification, safely eject the card, put it back and continue at step 3.

**Update or remove via USB.** Stop NX Pilot in Sysmodules and close the overlay. Start DBI → Run MTP responder. In the new Desktop app choose **Install / Update NX Pilot** or **Advanced settings → Remove NX Pilot from Switch**. Confirm, exit DBI and reboot. Updates keep settings. Removal clears Auto Start and NX Pilot settings. Private backups and the pairing key stay in `~/.nx-pilot` on the computer.

**No picture?** Check that NX Pilot is enabled, both devices are on the same private network and the app has local network access. The USB connection alone cannot show the screen.

## Русский

**На Switch нужны** Atmosphère, DBI и ovlSysmodules. На компьютере отдельно устанавливать Python и Docker не нужно.

1. **На компьютере.** Скачай файл для своей системы из [Releases](https://github.com/spetrosyan94/nx-pilot/releases/latest). На Mac и Windows распакуй ZIP. На Mac открой `NX Pilot.app`, на Windows — `nx-pilot.exe`. На Linux разреши запуск `NX-Pilot.AppImage` в свойствах файла и открой его.
2. **На Switch.** Desktop уже настроен? Переходи к шагу 3. При переходе с исходного клиента нажми **Advanced settings → Import pair.bin**, выбери старый файл `build/autotest/pair.bin` и переходи к шагу 3. При первой установке подключи Switch по USB, открой **DBI → Run MTP responder** и нажми **Install / Update NX Pilot** на компьютере. Модуль и оверлей установятся вместе. Дождись **Verified** и выйди из DBI.
3. **Подключение.** Включи **Sysmodules → Dynamic → NX Pilot** на Switch. Подключи оба устройства к одной сети Wi-Fi. Нажми **Show Switch screen**. Картинка обновляется раз в две секунды. Чтобы остановить показ, нажми **Hide Switch screen**.

**USB недоступен?** Выключи Switch, вставь microSD в компьютер и нажми **Advanced settings → Install on microSD**. Выбери корень карты. После проверки безопасно извлеки карту, верни её в Switch и переходи к шагу 3.


**Обновление или удаление по USB.** Выключи NX Pilot в Sysmodules, закрой оверлей и открой DBI → Run MTP responder. В новой версии приложения нажми **Install / Update NX Pilot** для обновления или **Advanced settings → Remove NX Pilot from Switch** для удаления. Подтверди, выйди из DBI и перезагрузи Switch. Обновление сохраняет настройки. Удаление убирает автозапуск и настройки NX Pilot. Ключ и резервные копии остаются на компьютере в `~/.nx-pilot`.


**Нет изображения?** Проверь, включён ли NX Pilot в Sysmodules, находятся ли устройства в одной локальной сети и разрешён ли приложению доступ к ней. Изображение передаётся по сети даже при подключённом USB.
