"""Тілдер: kk (қазақша) · ru (русский) · en (English).
Кілт — қазақша мәтін. tr("...") ағымдағы тілге аударады."""

LANGUAGES = [("kk", "Қазақша"), ("ru", "Русский"), ("en", "English")]
_lang = "kk"


def set_lang(code):
    global _lang
    _lang = code if code in ("kk", "ru", "en") else "kk"


def get_lang():
    return _lang


def tr(text):
    if _lang == "kk" or not text:
        return text
    row = T.get(text)
    if not row:
        return text
    return row[0] if _lang == "ru" else row[1]


def files(n):
    """«N файл» — дұрыс көпше түрімен."""
    if _lang == "ru":
        n10, n100 = n % 10, n % 100
        if n10 == 1 and n100 != 11:
            w = "файл"
        elif 2 <= n10 <= 4 and not 12 <= n100 <= 14:
            w = "файла"
        else:
            w = "файлов"
        return f"{n} {w}"
    if _lang == "en":
        return f"{n} file" if n == 1 else f"{n} files"
    return f"{n} файл"


# kk: (ru, en)
T = {
    # --- трей / хабарламалар
    "Ашу / Баптаулар": ("Открыть / Настройки", "Open / Settings"),
    "Мәзірді сынау": ("Проверить меню", "Test menu"),
    "Кідірту": ("Приостановить", "Pause"),
    "Шығу": ("Выход", "Quit"),
    "Өңделуде…": ("Обработка…", "Processing…"),
    "Фонда жұмыс істеп тұр": ("Работает в фоне", "Running in background"),
    "Glass Convert трейде қалды. Ашу үшін сағат жанындағы белгіні басыңыз.":
        ("Glass Convert остался в трее. Нажмите значок возле часов, чтобы открыть.",
         "Glass Convert is still in the tray. Click the icon near the clock to open it."),
    "Қате": ("Ошибка", "Error"),
    " — кідіртілді": (" — приостановлен", " — paused"),
    "Кідіртілді": ("Приостановлено", "Paused"),
    "⚠ pynput орнатылмаған — глобалды пернелер жұмыс істемейді":
        ("⚠ pynput не установлен — глобальные клавиши не работают",
         "⚠ pynput is not installed — global shortcuts are disabled"),
    "Ештеңе жасалмады": ("Ничего не создано", "Nothing was created"),
    "\nПапкада көрсету үшін басыңыз": ("\nНажмите, чтобы показать в папке", "\nClick to show in folder"),
    "Glass Convert іске қосылды": ("Glass Convert запущен", "Glass Convert is running"),
    "Ctrl басып тұрып файлды сүйреңіз немесе файл үстінде Ctrl ×2":
        ("Перетащите файл, удерживая Ctrl, или нажмите Ctrl ×2 над файлом",
         "Drag a file while holding Ctrl, or press Ctrl twice over a file"),
    "{fmt} дайын": ("{fmt} готов", "{fmt} ready"),
    "Фон өшірілді": ("Фон удалён", "Background removed"),
    "Сапасы жақсартылды": ("Качество улучшено", "Quality enhanced"),
    "Өлшемі өзгертілді": ("Размер изменён", "Resized"),
    # --- басты бет
    "Файлдарды осында сүйреңіз немесе басып таңдаңыз":
        ("Перетащите файлы сюда или нажмите, чтобы выбрать", "Drop files here or click to choose"),
    "Суреттер · PDF · Word · Excel · PowerPoint · TXT · CSV":
        ("Изображения · PDF · Word · Excel · PowerPoint · TXT · CSV",
         "Images · PDF · Word · Excel · PowerPoint · TXT · CSV"),
    "Басқа файл таңдау үшін басыңыз немесе жаңасын тастаңыз":
        ("Нажмите, чтобы выбрать другой файл, или перетащите новый", "Click to choose another file or drop a new one"),
    "Түрлендіру": ("Конвертация", "Convert"),
    "Файлды осы жерге тастаңыз — немесе кез келген жерде Ctrl басып тұрып файлды сүйреңіз.":
        ("Перетащите файл сюда — или в любом месте перетаскивайте файл, удерживая Ctrl.",
         "Drop a file here — or anywhere, drag a file while holding Ctrl."),
    "Форматқа айналдыру": ("Преобразовать в формат", "Convert to format"),
    "Құралдар": ("Инструменты", "Tools"),
    "Соңғы нәтижелер": ("Последние результаты", "Recent results"),
    "Екі рет басу — папкада көрсету": ("Двойной щелчок — показать в папке", "Double-click to show in folder"),
    "{n} файл таңдалды": ("Выбрано файлов: {n}", "{n} files selected"),
    "Файл таңдау": ("Выбор файла", "Choose file"),
    "✂  Фонды өшіру": ("✂  Удалить фон", "✂  Remove background"),
    "✦  Сапасын жақсарту": ("✦  Улучшить качество", "✦  Enhance quality"),
    "⤢  Өлшемін өзгерту": ("⤢  Изменить размер", "⤢  Resize"),
    "⇄   Түрлендіру": ("⇄   Конвертация", "⇄   Convert"),
    "⚙   Баптаулар": ("⚙   Настройки", "⚙   Settings"),
    "?   Нұсқаулық": ("?   Справка", "?   Help"),
    # --- өлшем диалогы
    "Өлшемін өзгерту": ("Изменить размер", "Resize"),
    "Пропорцияны сақтау": ("Сохранять пропорции", "Keep aspect ratio"),
    "Созу (пропорция бұзылуы мүмкін)": ("Растянуть (пропорции могут измениться)", "Stretch (may distort)"),
    "Кесіп толтыру (ортасынан)": ("Обрезать и заполнить (по центру)", "Crop to fill (centered)"),
    "Сыйғызу (бос өріспен)": ("Вписать (с полями)", "Fit (with padding)"),
    "Бастапқы формат": ("Исходный формат", "Original format"),
    "Болдырмау": ("Отмена", "Cancel"),
    "Сақтау": ("Сохранить", "Save"),
    "Дайын өлшем": ("Готовый размер", "Preset"),
    "Бірлік": ("Единицы", "Units"),
    "Ені × Биіктігі": ("Ширина × Высота", "Width × Height"),
    "Режим": ("Режим", "Mode"),
    "Формат": ("Формат", "Format"),
    "Қазіргі өлшемі: {w} × {h} px · {dpi} DPI": ("Текущий размер: {w} × {h} px · {dpi} DPI",
                                                 "Current size: {w} × {h} px · {dpi} DPI"),
    "Нәтиже: {w} × {h} px  ·  {mw:.1f} × {mh:.1f} мм  ·  {d} DPI":
        ("Результат: {w} × {h} px  ·  {mw:.1f} × {mh:.1f} мм  ·  {d} DPI",
         "Result: {w} × {h} px  ·  {mw:.1f} × {mh:.1f} mm  ·  {d} DPI"),
    "Өз өлшемім": ("Свой размер", "Custom size"),
    "3×4 см — құжатқа фото": ("3×4 см — фото на документы", "3×4 cm — ID photo"),
    "3.5×4.5 см — паспорт/виза": ("3.5×4.5 см — паспорт/виза", "3.5×4.5 cm — passport/visa"),
    "10×15 см — фото басу": ("10×15 см — печать фото", "10×15 cm — photo print"),
    "A4 — 210×297 мм": ("A4 — 210×297 мм", "A4 — 210×297 mm"),
    "A5 — 148×210 мм": ("A5 — 148×210 мм", "A5 — 148×210 mm"),
    "1080×1350 px — Instagram портрет": ("1080×1350 px — Instagram портрет", "1080×1350 px — Instagram portrait"),
    "px — пиксель": ("px — пиксели", "px — pixels"),
    "мм — миллиметр": ("мм — миллиметры", "mm — millimeters"),
    "см — сантиметр": ("см — сантиметры", "cm — centimeters"),
    "дюйм": ("дюймы", "inches"),
    # --- баптаулар
    "Баптаулар": ("Настройки", "Settings"),
    "Көрініс": ("Внешний вид", "Appearance"),
    "Дөңгелек мәзір мен терезелердің стилі": ("Стиль круглого меню и окон", "Style of the radial menu and windows"),
    "◍  Шыны": ("◍  Стеклянный", "◍  Glass"),
    "Мөлдір, артындағы бұлыңғыр (Acrylic)": ("Прозрачный, с размытием фона (Acrylic)",
                                            "Translucent with blurred backdrop (Acrylic)"),
    "▣  Жүйелік": ("▣  Системный", "▣  System"),
    "Windows түстері, Mica, тұтас": ("Цвета Windows, Mica, сплошной", "Windows colors, Mica, solid"),
    "Мәзір өлшемі": ("Размер меню", "Menu size"),
    "Анимация жылдамдығы": ("Скорость анимации", "Animation speed"),
    "Тіл": ("Язык", "Language"),
    "Басқару": ("Управление", "Controls"),
    "Дөңгелек мәзірді қалай ашу керек": ("Как открывать круглое меню", "How to open the radial menu"),
    "Пернені басып тұрып файлды сүйреу": ("Перетаскивание файла с зажатой клавишей", "Drag a file while holding a key"),
    "Пернені ұстап, файлды тышқанмен апарсаңыз — мәзір ашылады, керек форматқа тастайсыз":
        ("Удерживайте клавишу и тащите файл мышью — откроется меню, бросьте файл на нужный формат",
         "Hold the key and drag a file — the menu opens, drop the file on a format"),
    "Перне": ("Клавиша", "Key"),
    "Пернесіз (әр сүйреуде)": ("Без клавиши (при каждом перетаскивании)", "No key (on every drag)"),
    "Тек Explorer / жұмыс үстелінен": ("Только из Проводника / рабочего стола", "Only from Explorer / desktop"),
    "Браузерде мәтін белгілегенде кездейсоқ ашылмайды": ("Не открывается случайно при выделении текста в браузере",
                                                        "Won't open by accident when selecting text in a browser"),
    "Пернені екі рет басу": ("Двойное нажатие клавиши", "Double-tap a key"),
    "Тышқанды файлдың үстіне апарып, перне ×2 — мәзір сол файлға ашылады":
        ("Наведите мышь на файл и нажмите клавишу ×2 — меню откроется для этого файла",
         "Hover over a file and tap the key twice — the menu opens for that file"),
    "Екі рет басылатын перне": ("Клавиша для двойного нажатия", "Double-tap key"),
    "Жылдам перне (таңдалған файлға)": ("Горячая клавиша (для выделенного файла)", "Shortcut (for selected files)"),
    "Explorer-де файлды таңдап, тіркесімді басыңыз": ("Выделите файл в Проводнике и нажмите сочетание",
                                                     "Select a file in Explorer and press the shortcut"),
    "Тіркесім": ("Сочетание", "Shortcut"),
    "Басыңыз да, жаңа тіркесімді енгізіңіз": ("Нажмите и введите новое сочетание", "Click, then press a new shortcut"),
    "Пернені басыңыз…": ("Нажмите клавиши…", "Press keys…"),
    "JPG / HEIC сапасы": ("Качество JPG / HEIC", "JPG / HEIC quality"),
    "WEBP / AVIF сапасы": ("Качество WEBP / AVIF", "WEBP / AVIF quality"),
    "Мәзірдегі сурет форматтары": ("Форматы изображений в меню", "Image formats in the menu"),
    "Файлдың жанына": ("Рядом с файлом", "Next to the file"),
    "Бөлек папкаға": ("В отдельную папку", "To a separate folder"),
    "Папка таңдау…": ("Выбрать папку…", "Choose folder…"),
    "Нәтижені сақтау": ("Сохранять результат", "Save result"),
    "Нәтиже папкасы": ("Папка для результатов", "Output folder"),
    "Дайын болғанда папканы ашу": ("Открывать папку по готовности", "Open folder when done"),
    "AI құралдары": ("AI-инструменты", "AI tools"),
    "Фон өшіру моделі": ("Модель удаления фона", "Background removal model"),
    "Алғашқы рет модель интернеттен жүктеледі (40–200 МБ)": ("При первом запуске модель скачивается (40–200 МБ)",
                                                            "The model is downloaded on first use (40–200 MB)"),
    "Сапа жақсарту — үлкейту": ("Улучшение — увеличение", "Enhance — upscale"),
    "1× (тек тазалау)": ("1× (только очистка)", "1× (cleanup only)"),
    "Real-ESRGAN (нейрожелі)": ("Real-ESRGAN (нейросеть)", "Real-ESRGAN (neural network)"),
    "Табылды: ": ("Найдено: ", "Found: "),
    "Табылмады — классикалық әдіс қолданылады. Real-ESRGAN ncnn-vulkan архивін «tools» папкасына шешсеңіз, AI өзі қосылады.":
        ("Не найдено — используется классический метод. Распакуйте архив Real-ESRGAN ncnn-vulkan в папку «tools», и AI включится сам.",
         "Not found — the classic method is used. Unzip Real-ESRGAN ncnn-vulkan into the “tools” folder and AI turns on automatically."),
    "tools папкасын ашу": ("Открыть папку tools", "Open tools folder"),
    "Жүйе": ("Система", "System"),
    "Windows-пен бірге іске қосу": ("Запускать вместе с Windows", "Start with Windows"),
    "Терезе жабылса да, бағдарлама трейде (сағат жанында) жұмыс істей береді":
        ("Даже после закрытия окна программа работает в трее (возле часов)",
         "Even when the window is closed, the app keeps running in the tray (near the clock)"),
    "Хабарламалар": ("Уведомления", "Notifications"),
    "Баптауларды қалпына келтіру": ("Сбросить настройки", "Reset settings"),
    # --- нұсқаулық
    "Нұсқаулық": ("Справка", "Help"),
    "1 · Сүйреп тастау (негізгі тәсіл)": ("1 · Перетаскивание (основной способ)", "1 · Drag & drop (main way)"),
    "Ctrl басып тұрып, файлды тышқанмен апарыңыз — курсор астында дөңгелек мәзір ашылады. Файлды керек форматқа (PNG, PDF…) немесе ішкі сақинаға (Фон / HD / Өлшем) тастаңыз. Жаңа файл бірден түпнұсқаның жанында пайда болады. Түпнұсқа өзгермейді.":
        ("Удерживая Ctrl, перетащите файл мышью — под курсором откроется круглое меню. Бросьте файл на нужный формат (PNG, PDF…) или на внутреннее кольцо (Фон / HD / Размер). Новый файл сразу появится рядом с оригиналом. Оригинал не меняется.",
         "Hold Ctrl and drag a file — a radial menu opens under the cursor. Drop the file on a format (PNG, PDF…) or on the inner ring (BG / HD / Size). The new file appears next to the original right away. The original is not changed."),
    "2 · Ctrl-ды екі рет басу": ("2 · Двойное нажатие Ctrl", "2 · Double-tap Ctrl"),
    "Тышқанды файлдың үстіне апарып, Ctrl-ды тез екі рет басыңыз — мәзір сол файлға ашылады. Секторды басып таңдаңыз. Esc — жабу.":
        ("Наведите мышь на файл и быстро дважды нажмите Ctrl — меню откроется для этого файла. Щёлкните по сектору. Esc — закрыть.",
         "Hover over a file and quickly tap Ctrl twice — the menu opens for that file. Click a sector. Esc closes it."),
    "3 · Жылдам перне": ("3 · Горячая клавиша", "3 · Shortcut"),
    "Explorer-де бір немесе бірнеше файлды таңдап, {hk} басыңыз.":
        ("Выделите один или несколько файлов в Проводнике и нажмите {hk}.",
         "Select one or more files in Explorer and press {hk}."),
    "Фон өшіру": ("Удаление фона", "Background removal"),
    "AI фонды алып тастап, мөлдір PNG сақтайды: «атауы_nobg.png».":
        ("AI удаляет фон и сохраняет прозрачный PNG: «имя_nobg.png».",
         "AI removes the background and saves a transparent PNG: “name_nobg.png”."),
    "Сапа жақсарту": ("Улучшение качества", "Quality enhancement"),
    "Шуды азайтады, үлкейтеді (2× әдепкі), анықтық пен контрастты жақсартады: «атауы_hd».":
        ("Убирает шум, увеличивает (по умолчанию 2×), повышает резкость и контраст: «имя_hd».",
         "Reduces noise, upscales (2× by default), improves sharpness and contrast: “name_hd”."),
    "Өлшем": ("Размер", "Size"),
    "px / мм / см / дюйм, DPI, дайын өлшемдер (3×4 см, A4, Instagram…), кесу немесе сыйғызу.":
        ("px / мм / см / дюймы, DPI, готовые размеры (3×4 см, A4, Instagram…), обрезка или вписывание.",
         "px / mm / cm / inches, DPI, presets (3×4 cm, A4, Instagram…), crop or fit."),
    "Құжаттар": ("Документы", "Documents"),
    "Word/Excel/PowerPoint түрлендіру үшін компьютерде Microsoft Office немесе тегін LibreOffice болуы керек. PDF → DOCX/PNG/TXT өзі жұмыс істейді.":
        ("Для конвертации Word/Excel/PowerPoint нужен Microsoft Office или бесплатный LibreOffice. PDF → DOCX/PNG/TXT работает сам.",
         "Converting Word/Excel/PowerPoint needs Microsoft Office or the free LibreOffice. PDF → DOCX/PNG/TXT works on its own."),
    "Фонда жұмыс": ("Работа в фоне", "Background mode"),
    "Терезені жапсаңыз, бағдарлама сағат жанындағы трейде қалады. Трей белгісін басып баптауларды ашасыз. «Шығу» — толық жабу.":
        ("Если закрыть окно, программа останется в трее возле часов. Нажмите на значок, чтобы открыть настройки. «Выход» — полностью закрыть.",
         "Closing the window keeps the app in the tray near the clock. Click the icon to open settings. “Quit” closes it completely."),
    # --- дөңгелек мәзір
    "Тастаңыз": ("Бросьте", "Drop"),
    "файлды секторға": ("файл на сектор", "the file on a sector"),
    "Қолдау жоқ формат": ("Формат не поддерживается", "Unsupported format"),
    "Фон": ("Фон", "BG"),
    "Фонды өшіру": ("Удалить фон", "Remove background"),
    "Сапасын жақсарту": ("Улучшить качество", "Enhance quality"),
    # --- қозғалтқыш
    "LibreOffice табылмады": ("LibreOffice не найден", "LibreOffice not found"),
    "LibreOffice файл жасамады": ("LibreOffice не создал файл", "LibreOffice did not produce a file"),
    "Құжатты түрлендіру үшін Microsoft Office немесе LibreOffice керек.\n":
        ("Для конвертации документа нужен Microsoft Office или LibreOffice.\n",
         "Converting documents needs Microsoft Office or LibreOffice.\n"),
    "Фон өшірілуде…": ("Удаление фона…", "Removing background…"),
    "Өлшем тым үлкен": ("Слишком большой размер", "Size is too large"),
    "PDF үшін 'PyMuPDF' керек: pip install PyMuPDF": ("Для PDF нужен 'PyMuPDF': pip install PyMuPDF",
                                                     "PDF needs 'PyMuPDF': pip install PyMuPDF"),
    "PDF → DOCX үшін 'pdf2docx' керек: pip install pdf2docx": ("Для PDF → DOCX нужен 'pdf2docx': pip install pdf2docx",
                                                              "PDF → DOCX needs 'pdf2docx': pip install pdf2docx"),
    "{name}: бұл түрлендіруге қолдау жоқ ({fmt})": ("{name}: это преобразование не поддерживается ({fmt})",
                                                   "{name}: this conversion is not supported ({fmt})"),
    "Фон өшіру үшін AI кітапханасы керек:\npip install rembg onnxruntime":
        ("Для удаления фона нужна AI-библиотека:\npip install rembg onnxruntime",
         "Background removal needs the AI library:\npip install rembg onnxruntime"),
    "Сапа жақсартылуда…": ("Улучшение качества…", "Enhancing quality…"),
    "HEIC ашу үшін 'pillow-heif' керек: pip install pillow-heif": ("Для открытия HEIC нужен 'pillow-heif': pip install pillow-heif",
                                                                  "Opening HEIC needs 'pillow-heif': pip install pillow-heif"),
    "HEIC сақтау үшін 'pillow-heif' керек: pip install pillow-heif": ("Для сохранения HEIC нужен 'pillow-heif': pip install pillow-heif",
                                                                     "Saving HEIC needs 'pillow-heif': pip install pillow-heif"),
    "AI моделі дайындалуда (алғашқы рет жүктеледі)…": ("Подготовка AI-модели (при первом запуске скачивается)…",
                                                      "Preparing the AI model (downloaded on first use)…"),
    "AI арқылы сапа жақсартылуда (Real-ESRGAN)…": ("Улучшение качества через AI (Real-ESRGAN)…",
                                                  "Enhancing with AI (Real-ESRGAN)…"),
    "Суретті ашу мүмкін болмады: {name}": ("Не удалось открыть изображение: {name}", "Could not open image: {name}"),
    "AVIF үшін Pillow 11.3+ немесе 'pillow-avif-plugin' керек": ("Для AVIF нужен Pillow 11.3+ или 'pillow-avif-plugin'",
                                                               "AVIF needs Pillow 11.3+ or 'pillow-avif-plugin'"),
    "Қолдау жоқ формат: {fmt}": ("Формат не поддерживается: {fmt}", "Unsupported format: {fmt}"),
    "U2Net — әмбебап (ұсынылады)": ("U2Net — универсальная (рекомендуется)", "U2Net — general (recommended)"),
    "ISNet — нақтырақ шеттер": ("ISNet — точнее края", "ISNet — sharper edges"),
    "U2Net-P — жылдам, жеңіл": ("U2Net-P — быстрая, лёгкая", "U2Net-P — fast, lightweight"),
    "Адамдарға арналған": ("Для людей", "For people"),
    "BiRefNet — ең сапалы (баяу)": ("BiRefNet — лучшее качество (медленно)", "BiRefNet — best quality (slow)"),
    # --- жаңарту
    "Жаңарту": ("Обновить", "Update"),
    "Қазіргі нұсқа: {v}": ("Текущая версия: {v}", "Current version: {v}"),
    "Жаңарту көзі": ("Источник обновлений", "Update source"),
    "GitHub репозиторийі (мысалы: aidos/glass-convert) немесе манифест URL":
        ("Репозиторий GitHub (например: aidos/glass-convert) или URL манифеста",
         "GitHub repository (e.g. aidos/glass-convert) or manifest URL"),
    "Жаңартуларды өзі тексеру": ("Проверять обновления автоматически", "Check for updates automatically"),
    "Жаңартуларды тексеру": ("Проверить обновления", "Check for updates"),
    "Қалпына келтіру": ("Сброс", "Reset"),
    "Жаңарту көзі көрсетілмеген": ("Источник обновлений не указан", "No update source set"),
    "Баптаулар → Жаңарту: GitHub репозиторийін жазыңыз": ("Настройки → Обновление: укажите репозиторий GitHub",
                                                         "Settings → Update: enter a GitHub repository"),
    "Жаңарту тексерілуде…": ("Проверка обновлений…", "Checking for updates…"),
    "Сізде соңғы нұсқа": ("У вас последняя версия", "You have the latest version"),
    "Жаңа нұсқа бар: {v}": ("Доступна новая версия: {v}", "New version available: {v}"),
    "Орнату үшін басыңыз": ("Нажмите, чтобы установить", "Click to install"),
    "Жаңартуды тексеру мүмкін болмады": ("Не удалось проверить обновления", "Could not check for updates"),
    "Жаңарту файлы табылмады": ("Файл обновления не найден", "Update file not found"),
    "Release ішінде .exe орнатқыш жоқ": ("В релизе нет установщика .exe", "The release has no .exe installer"),
    "Python-нан іске қосылған: орнатқышпен орнатылған нұсқа ғана өзі жаңарады":
        ("Запущено из Python: само обновляется только установленная версия",
         "Running from Python: only the installed version updates itself"),
    "Кейін": ("Позже", "Later"),
    "Жаңарту жүктелуде…": ("Загрузка обновления…", "Downloading update…"),
    "Жаңарту орнатылуда…": ("Установка обновления…", "Installing update…"),
    "Бағдарлама қайта ашылады": ("Программа откроется снова", "The app will reopen"),
    "Жүктеу сәтсіз": ("Ошибка загрузки", "Download failed"),
}
