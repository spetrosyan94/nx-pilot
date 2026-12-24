"""Desktop labels and command results. Keep command-line output unchanged."""
import json
import re
from pairing import BLOCKED, FAILED, MISSING, RELEASES, SYSMODULES

RU = {
    'Connect one Switch and run DBI > Run MTP responder.': 'Подключите одну консоль Switch и выберите в DBI «Запустить MTP соединение».',
    "DBI storage '1: SD Card' unavailable": 'Карта памяти недоступна в DBI.',
    'No switch directory on DBI SD card': 'На карте памяти нет папки switch.',
    'Unknown module metadata': 'Неизвестный формат метаданных модуля',
    'Unknown overlay': 'Неизвестный оверлей',
    'Unknown flag data': 'Неизвестный формат настроек',
    'Unknown audio data': 'Неизвестный формат аудиоданных',
    'Install / Update NX Pilot': 'Установить / обновить NX Pilot',
    'Show Switch screen': 'Показать экран Switch',
    'Hide Switch screen': 'Скрыть экран Switch',
    'Advanced settings': 'Дополнительные настройки',
    'Install on microSD': 'Установить на microSD',
    'Import pair.bin': 'Импортировать pair.bin',
    'Console info': 'Сведения о консоли',
    'Remove NX Pilot from Switch…': 'Удалить NX Pilot со Switch…',
    'Return to Joy-Con': 'Вернуть управление Joy-Con',
    'Restart Switch…': 'Перезагрузить Switch…',
    'Use USB to install or update NX Pilot. If already installed, enable it in Sysmodules → Dynamic and connect both devices to the same Wi-Fi network.':
        'Для установки или обновления используйте USB. Если NX Pilot уже установлен, включите его в Sysmodules → Dynamic и подключите оба устройства к одной сети Wi-Fi.',
    'Connect your Switch via USB. In DBI, select Run MTP responder.\nThen click Install / Update NX Pilot.':
        'Подключите Switch по USB. В DBI выберите «Запустить MTP соединение».\nЗатем нажмите «Установить / обновить NX Pilot».',
    'Install NX Pilot or import your existing pair.bin first.':
        'Сначала установите NX Pilot или импортируйте файл pair.bin.',
    'Connecting to Switch…': 'Подключение к Switch…',
    'Screen preview off': 'Просмотр экрана выключен',
    'Preview unavailable. Check Wi-Fi and Sysmodules → Dynamic → NX Pilot.':
        'Нет изображения. Проверьте Wi-Fi и Sysmodules → Dynamic → NX Pilot.',
    'Connected  ·  Screen updates every 2 seconds': 'Подключено  ·  Кадр обновляется каждые 2 секунды',
    'Working…': 'Выполняется…',
    'Command failed': 'Не удалось выполнить команду',
    'Done': 'Готово',
    'Wait for the current operation to finish.': 'Дождитесь завершения операции.',
    'Remove NX Pilot': 'Удалить NX Pilot',
    'Restart Switch': 'Перезагрузить Switch',
    'Yes': 'Да', 'Cancel': 'Отмена',
    'Choose Switch microSD root': 'Выберите корневую папку microSD консоли Switch',
    'Import existing key': 'Импортировать ключ',
    'Pair (pair.bin)': 'Ключ сопряжения (pair.bin)',
    'Remove the module, overlay, Auto Start and NX Pilot settings from the Switch? The computer keeps its key and a private backup.':
        'Удалить модуль, оверлей, автозапуск и настройки NX Pilot со Switch? Ключ и резервная копия останутся на компьютере.',
    'Install the NX Pilot module and overlay on your Switch?':
        'Установить модуль и оверлей NX Pilot на Switch?',
    'Close the overlay. You can leave NX Pilot running during the USB update. Your pairing and settings will be preserved.':
        'Закройте оверлей. Во время обновления по USB NX Pilot можно оставить включённым. Сопряжение и настройки сохранятся.',
    'Connect your Switch via USB and select Run MTP responder in DBI. Then click Yes.':
        'Подключите Switch по USB и выберите в DBI «Запустить MTP соединение». Затем нажмите «Да».',
    'Stop NX Pilot in Sysmodules, close the overlay and start DBI → Run MTP responder.':
        'Остановите NX Pilot в Sysmodules, закройте оверлей и выберите в DBI «Запустить MTP соединение».',
    'Restart the paired Switch? Close all applications and finish transfers first. You may need to select a boot option or start NX Pilot again.':
        'Перезагрузить сопряжённую консоль? Сначала закройте приложения и завершите передачу файлов. После перезагрузки может потребоваться выбрать вариант загрузки или снова включить NX Pilot.',
    'Pair imported. Choose Show Switch screen.': 'Ключ импортирован. Нажмите «Показать экран Switch».',
    'Verified. Eject the card safely. Enable NX Pilot in Sysmodules → Dynamic.':
        'Проверка пройдена. Безопасно извлеките карту и включите NX Pilot в Sysmodules → Dynamic.',
    'NX Pilot removed. Exit DBI and reboot the Switch.': 'NX Pilot удалён. Закройте DBI и перезагрузите Switch.',
    'Unrecognized files left in the module folder.': 'В папке модуля остались неизвестные файлы.',
    'Restart requested. Check the console.': 'Запрос на перезагрузку отправлен. Проверьте консоль.',
    'Close the application before restarting the Switch': 'Перед перезагрузкой Switch закройте приложение.',
    'Connection closed. Restart unconfirmed. Check the console.': 'Связь прервалась. Проверьте, перезагрузилась ли консоль.',
    'Check the Switch panel and controller. Handoff was not confirmed.': 'Проверьте экран и контроллер. Возврат управления не подтверждён.',
    'Invalid pair.bin': 'Некорректный файл pair.bin',
    'pairing data missing': 'Нет данных сопряжения',
    'Import the original pair.bin first.': 'Сначала импортируйте исходный файл pair.bin.',
    'Module does not match this pairing. No changes made.': 'Ключ не подходит к модулю. Изменений нет.',
    'Choose the microSD root containing atmosphere/contents.': 'Выберите корень microSD с папкой atmosphere/contents.',
    'Existing module directory. Import its pair.bin instead.': 'Модуль уже установлен. Импортируйте его pair.bin.',
    'Different overlay found. Back it up before updating.': 'Обнаружен другой оверлей. Перед обновлением сохраните его копию.',
    'Backup failed': 'Не удалось создать резервную копию',
    'Missing Atmosphère': 'Не найдена Atmosphère',
    'Invalid NX Pilot package. Download NX Pilot again.': 'Пакет NX Pilot повреждён. Скачайте NX Pilot заново.',
    'Check ovlSysmodules.ovl on the card before retrying. The write could not be verified.':
        'Не удалось проверить запись. Перед повторной установкой проверьте ovlSysmodules.ovl на карте.',
    BLOCKED: 'Проверьте путь к ovlSysmodules на карте. Файл не заменён.',
    'Unsafe overlay path': 'Проверьте путь к оверлею на карте.',
    'Install ovlSysmodules': 'Установка ovlSysmodules',
    'Installing ovlSysmodules and NX Pilot…': 'Установка ovlSysmodules и NX Pilot…',
    'ovlSysmodules is missing. Download v1.3.1 from WerWolv on GitHub, verify it and install it on the card? NX Pilot setup will continue automatically.':
        'Нет ovlSysmodules. Скачать версию 1.3.1 из репозитория WerWolv на GitHub, проверить и установить на карту? Установка NX Pilot продолжится автоматически.',
    MISSING: (f'Нет ovlSysmodules. Скачайте ovlSysmodules.ovl со страницы {RELEASES} '
              f'и скопируйте в sd:{SYSMODULES}. Повторите установку.'),
    'Operation interrupted. Check the card and private backup.': 'Операция прервана. Проверьте карту и резервную копию.',
    'timed out': 'Время ожидания истекло',
    'Private backup': 'Резервная копия',
    'Joy-Con control restored': 'Управление возвращено Joy-Con',
    'Firmware': 'Прошивка', 'Battery': 'Заряд', 'Application': 'Приложение',
    'Module': 'Модуль', 'Virtual controller': 'Виртуальный контроллер',
    'connected': 'подключён', 'disconnected': 'отключён',
}


RU[FAILED] = 'Ошибка загрузки или проверки файла. ' + RU[MISSING]


def translate(text, language):
    match = re.fullmatch(r'Verified NX Pilot ([\d.]+)\. Exit DBI and (enable|restart) NX Pilot in Sysmodules > Dynamic\.', text)
    if match:
        if language == 'ru':
            action = 'включите' if match[2] == 'enable' else 'перезапустите'
            return f'NX Pilot {match[1]} установлен и проверен. Выйдите из DBI и {action} NX Pilot в Sysmodules → Dynamic.'
        return f'Verified NX Pilot {match[1]}. Exit DBI and {match[2]} NX Pilot in Sysmodules → Dynamic.'
    if language != 'ru':
        return text
    if text.startswith('No paired Switch replied.'):
        return 'Switch не отвечает. Проверьте модуль и подключение по локальной сети.'
    if text.startswith('Private backup: '):
        return RU['Private backup'] + text[len('Private backup'):]
    return RU.get(text, text)


def result_message(command, output, failed, language):
    def tr(text):
        return translate(text, language)
    if not output:
        return tr('Command failed' if failed else 'Done')
    if not failed and command in ('info', 'handoff'):
        try:
            data = json.loads(output)
        except ValueError:
            data = None
        if isinstance(data, dict):
            if command == 'handoff' and data.get('panel') == 'on':
                return tr('Joy-Con control restored')
            if command == 'info' and 'title' in data:
                controller = tr('connected' if data.get('attached') else 'disconnected')
                fields = [('Firmware', data.get('firmware','?')), ('Battery', str(data.get('battery','?'))+'%'),
                          ('Module', data.get('module_version','?')), ('Application', data['title']),
                          ('Virtual controller', controller)]
                return '  ·  '.join(tr(k)+' '+str(v) for k,v in fields)
    lines = [tr(line) for line in output.splitlines()]
    if failed and language == 'ru' and lines[-1] == output.splitlines()[-1]:
        lines.insert(0, tr('Command failed'))
    return '\n'.join(lines)
