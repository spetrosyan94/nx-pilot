# NX Pilot Desktop 0.6.1

[English](#english) · [Русский](#русский)

## English

**You need** Atmosphère and ovlSysmodules on your Switch. The desktop app includes everything it needs from Python. No Docker required.

1. **Computer.** Sign in to GitHub, open [Desktop packages](https://github.com/spetrosyan94/nx-pilot/actions/workflows/desktop.yml), choose a completed build and download the **NX-Pilot** artifact for your OS. Extract all ZIPs. Open `NX Pilot.app` on Mac or `nx-pilot.exe` on Windows. On Linux, allow `NX-Pilot.AppImage` to run as a program and open it.
2. **Switch.** Already paired? Click **Advanced settings → Import pair.bin**, select your old `build/autotest/pair.bin` and skip to step 3. Otherwise connect via USB, open **DBI → Run MTP responder** on the Switch and click **Install NX Pilot** on the computer. The module and overlay install together. Wait for **Verified**, then exit DBI.
3. **Connect.** Enable **Sysmodules → Dynamic → NX Pilot** on the Switch. Join the same Wi-Fi network on both devices. Click **Connect to Switch**. A screenshot confirms the connection.

**USB unavailable?** Power off the Switch, insert its microSD into the computer and click **Advanced settings → Install on microSD**. Select the card root. After verification, safely eject the card, put it back and continue at step 3.

## Русский

**На Switch нужны** Atmosphère и ovlSysmodules. На компьютере отдельно устанавливать Python и Docker не нужно.

1. **На компьютере.** Войди в GitHub, открой [Desktop packages](https://github.com/spetrosyan94/nx-pilot/actions/workflows/desktop.yml), выбери завершённую сборку и скачай **NX-Pilot** для своей системы из раздела **Artifacts**. Распакуй все ZIP-архивы. На Mac открой `NX Pilot.app`, на Windows — `nx-pilot.exe`. На Linux разреши запуск `NX-Pilot.AppImage` в свойствах файла и открой его.
2. **На Switch.** Уже пользовался NX Pilot? Нажми **Advanced settings → Import pair.bin**, выбери старый файл `build/autotest/pair.bin` и переходи к шагу 3. При первой установке подключи Switch по USB, открой **DBI → Run MTP responder** и нажми **Install NX Pilot** на компьютере. Модуль и оверлей установятся вместе. Дождись **Verified** и выйди из DBI.
3. **Подключение.** Включи **Sysmodules → Dynamic → NX Pilot** на Switch. Подключи оба устройства к одной сети Wi-Fi. Нажми **Connect to Switch**. Если появился снимок экрана, всё работает.

**USB недоступен?** Выключи Switch, вставь microSD в компьютер и нажми **Advanced settings → Install on microSD**. Выбери корень карты. После проверки безопасно извлеки карту, верни её в Switch и переходи к шагу 3.
