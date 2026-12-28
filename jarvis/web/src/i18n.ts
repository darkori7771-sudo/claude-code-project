export type Ui = "tg" | "ru" | "en";
const D = {
  chat: ["Сӯҳбат", "Беседа", "Talk"], history: ["Таърих", "История", "History"], plan: ["Нақша", "План", "Plan"],
  documents: ["Ҳуҷҷатҳо", "Документы", "Documents"], memory: ["Хотира", "Память", "Memory"], services: ["Хизматҳо", "Сервисы", "Services"], settings: ["Танзимот", "Настройки", "Settings"],
  idle: ["Омода", "Готов", "Ready"], standby: ["«Ҷарвис» гӯед", "Скажите «Джарвис»", "Say “Jarvis”"], listening: ["Гӯш мекунам", "Слушаю", "Listening"],
  thinking: ["Фикр мекунам", "Думаю", "Thinking"], speaking: ["Гап мезанам", "Говорю", "Speaking"], offline: ["Пайваст нест", "Нет связи", "Offline"],
  tapToTalk: ["Барои гап задан пахш кунед", "Нажмите, чтобы говорить", "Tap to talk"], tapToStop: ["Барои қатъ кардан пахш кунед", "Нажмите, чтобы прервать", "Tap to interrupt"],
  micOn: ["Микрофонро фаъол кардан", "Включить микрофон", "Turn microphone on"], micOff: ["Микрофонро хомӯш кардан", "Выключить микрофон", "Turn microphone off"],
  placeholder: ["Ба Ҷарвис нависед…", "Напишите Джарвису…", "Message Jarvis…"], send: ["Фиристодан", "Отправить", "Send"], attach: ["Файл илова кардан", "Прикрепить файл", "Attach a file"],
  newChat: ["Сӯҳбати нав", "Новая беседа", "New chat"], search: ["Ҷустуҷӯ", "Поиск", "Search"], delete: ["Нест кардан", "Удалить", "Delete"], save: ["Захира кардан", "Сохранить", "Save"], saved: ["Захира шуд", "Сохранено", "Saved"],
  cancel: ["Бекор кардан", "Отмена", "Cancel"], close: ["Пӯшидан", "Закрыть", "Close"], confirmDelete: ["Боз пахш кунед", "Нажмите ещё раз", "Tap again to delete"], add: ["Илова кардан", "Добавить", "Add"],
  approve: ["Иҷозат медиҳам", "Разрешить", "Approve"], decline: ["Не, лозим нест", "Отклонить", "Decline"], needsApproval: ["Иҷозати шумо лозим", "Нужно ваше разрешение", "Needs your approval"], details: ["Маълумоти муфассал", "Подробности", "Details"],
  interrupted: ["Ҷавоб қатъ шуд", "Ответ прерван", "Interrupted"], sources: ["Манбаъҳо", "Источники", "Sources"], you: ["Шумо", "Вы", "You"],
  noChats: ["Ҳанӯз сӯҳбате нест.", "Бесед пока нет.", "No conversations yet."], noPlan: ["Нақша холӣ аст. Ба Ҷарвис гӯед, ки рӯзатонро ба нақша гирад.", "План пуст. Попросите Джарвиса спланировать день.", "Nothing planned. Ask Jarvis to plan your day."],
  noDocs: ["Ҳуҷҷат нест. Аз Ҷарвис матн ё сенария хоҳед.", "Документов нет. Попросите у Джарвиса текст или сценарий.", "No documents. Ask Jarvis for a text or a script."],
  noMemory: ["Ҷарвис ҳанӯз чизе дар ёд надорад.", "Джарвис пока ничего не запомнил.", "Jarvis has not remembered anything yet."],
  tasks: ["Корҳо", "Задачи", "Tasks"], reminders: ["Ёдоварӣ", "Напоминания", "Reminders"], undated: ["Бе сана", "Без даты", "No date"], reminder: ["Ёдоварӣ", "Напоминание", "Reminder"], missed: ["Вақташ гузашт", "Пропущено", "Missed"],
  download: ["Боргирӣ", "Скачать", "Download"], copy: ["Нусха гирифтан", "Копировать", "Copy"], copied: ["Нусха шуд", "Скопировано", "Copied"],
  clearMemory: ["Тамоми хотираро тоза кардан", "Очистить всю память", "Clear all memory"], memoryHint: ["Дар ин ҷо ҳама чизе, ки Ҷарвис дар бораи шумо дар ёд дорад. Метавонед ислоҳ ё нест кунед. Дар сӯҳбати нав истифода мешавад.", "Всё, что Джарвис помнит о вас. Можно исправить или удалить. Применяется в новых беседах.", "Everything Jarvis remembers about you. Edit or delete anything. Used in new conversations."],
  profile: ["Шахс", "О вас", "Profile"], preference: ["Маъқул", "Предпочтение", "Preference"], person: ["Одамон", "Люди", "Person"], project: ["Лоиҳа", "Проект", "Project"], fact: ["Далел", "Факт", "Fact"],
  key: ["Калиди API", "Ключ API", "API key"], connected: ["Калид ҳаст", "Ключ есть", "Key saved"], notConnected: ["Пайваст нашудааст", "Не подключено", "Not connected"], check: ["Санҷидан", "Проверить", "Check"], checking: ["Месанҷам…", "Проверяю…", "Checking…"], works: ["Кор мекунад", "Работает", "Working"], failed: ["Кор намекунад", "Не работает", "Not working"], fromEnv: ["аз .env", "из .env", "from .env"],
  claudeDesc: ["Ақл, таҳлил, ҷустуҷӯи интернет", "Интеллект, анализ, поиск в интернете", "Reasoning, analysis, web search"], elevenDesc: ["Овоз ва шинохти нутқи тоҷикӣ", "Голос и распознавание таджикской речи", "Tajik voice and speech recognition"], youtubeDesc: ["Омори каналҳо ва видеоҳо", "Статистика каналов и видео", "Channel and video statistics"], localDesc: ["Нутқи тоҷикӣ дар сервери худатон, бе абр", "Таджикская речь на вашем сервере, без облака", "Tajik speech on your own server, no cloud"], localOff: ["JARVIS_SPEECH_URL танзим нашудааст", "JARVIS_SPEECH_URL не задан", "JARVIS_SPEECH_URL is not set"],
  automations: ["Автоматикунонии n8n", "Автоматизации n8n", "n8n automations"], autoHint: ["Webhook-и n8n-ро илова кунед: паём, тақвим, шабакаҳои иҷтимоӣ ва ғайра. Дар тавсиф нависед, ки чӣ кор мекунад ва кадом маълумот лозим аст.", "Добавьте webhook из n8n: сообщения, календарь, соцсети и другое. В описании укажите, что он делает и какие данные ждёт.", "Add an n8n webhook: messages, calendar, social networks and more. Describe what it does and which data it expects."],
  name: ["Ном", "Название", "Name"], description: ["Тавсиф", "Описание", "Description"], authHeader: ["Сарлавҳаи махфӣ (ихтиёрӣ)", "Секретный заголовок (необязательно)", "Secret header (optional)"], askFirst: ["Аввал аз ман пурсад", "Спрашивать меня перед запуском", "Ask me before running"],
  push: ["Огоҳиномаҳо", "Уведомления", "Notifications"], pushDesc: ["Ёдоварӣ ҳатто вақте ки барнома пӯшида аст", "Напоминания, даже когда приложение закрыто", "Reminders even when the app is closed"], enable: ["Фаъол кардан", "Включить", "Turn on"], test: ["Санҷиш", "Тест", "Test"], pushUnsupported: ["Дар ин браузер дастрас нест. Дар iPhone аввал «Ба экрани асосӣ илова кунед».", "Недоступно в этом браузере. На iPhone сначала добавьте приложение на экран «Домой».", "Not available here. On iPhone, add the app to the Home Screen first."], pushDenied: ["Браузер огоҳиномаҳоро манъ кардааст", "Уведомления запрещены в браузере", "Notifications are blocked in the browser"], devices: ["дастгоҳ", "устройств", "devices"],
  about: ["Дар бораи шумо", "О вас", "About you"], ownerName: ["Номи шумо", "Ваше имя", "Your name"], address: ["Муроҷиат", "Обращение", "Form of address"], city: ["Шаҳр", "Город", "City"], timezone: ["Минтақаи вақт", "Часовой пояс", "Time zone"],
  language: ["Забон", "Язык", "Language"], uiLanguage: ["Забони барнома", "Язык интерфейса", "Interface language"], replyLanguage: ["Забони ҷавоб", "Язык ответов", "Reply language"], auto: ["Худкор", "Автоматически", "Automatic"], sameAsMine: ["Мисли саволи ман", "Как в моём вопросе", "Same as my message"],
  voice: ["Овоз", "Голос", "Voice"], voiceChoice: ["Овози Ҷарвис", "Голос Джарвиса", "Jarvis's voice"], firstMale: ["Худкор (мардона)", "Автоматически (мужской)", "Automatic (male)"], tryVoice: ["Овозро шунидан", "Прослушать", "Hear it"], stability: ["Устуворӣ ↔ эҳсос", "Стабильность ↔ эмоции", "Stability ↔ emotion"], stt: ["Шинохти нутқ", "Распознавание речи", "Speech recognition"], tts: ["Синтези овоз", "Синтез речи", "Speech synthesis"], local: ["Сервери худам", "Мой сервер", "My server"],
  wakeWord: ["Бо калимаи «Ҷарвис» бедор шавад", "Активация словом «Джарвис»", "Wake on “Jarvis”"], wakeHint: ["Барнома бояд кушода бошад ва микрофон фаъол. Порчаҳои нутқ барои санҷиши калима ба хизмати шинохт мераванд; агар «Ҷарвис» набошад, нигоҳ дошта намешаванд.", "Приложение должно быть открыто, микрофон включён. Фрагменты речи уходят в сервис распознавания для проверки слова; без «Джарвис» они не сохраняются.", "The app must be open with the microphone on. Speech clips go to the recognition service to check for the word; without “Jarvis” they are not kept."], bargeIn: ["Сухани Ҷарвисро буридан мумкин", "Можно перебивать Джарвиса", "Let me interrupt Jarvis"],
  mind: ["Ақл ва характер", "Интеллект и характер", "Mind and character"], model: ["Модел", "Модель", "Model"], voiceEffort: ["Умқи фикр дар овоз", "Глубина размышления в голосе", "Thinking depth, voice"], textEffort: ["Умқи фикр дар матн", "Глубина размышления в тексте", "Thinking depth, text"], low: ["Тез", "Быстро", "Fast"], medium: ["Мӯътадил", "Сбалансированно", "Balanced"], high: ["Амиқ", "Глубоко", "Deep"], humor: ["Ҳазлу шӯхӣ", "Юмор", "Humour"], none: ["Не", "Нет", "None"], light: ["Кам", "Немного", "Light"], witty: ["Бисёр", "Много", "Witty"], autoMemory: ["Худаш дар ёд гирад", "Запоминать самостоятельно", "Remember things on its own"], newChatNote: ["Ном, ҳазл ва хотира аз сӯҳбати нав эътибор доранд.", "Имя, юмор и память применяются с новой беседы.", "Name, humour and memory apply from the next conversation."],
  security: ["Амният", "Безопасность", "Security"], logout: ["Баромадан", "Выйти", "Sign out"], password: ["Парол", "Пароль", "Password"], currentPassword: ["Пароли ҳозира", "Текущий пароль", "Current password"], newPassword: ["Пароли нав (камаш 10 аломат)", "Новый пароль (не менее 10 знаков)", "New password (10+ characters)"], changePassword: ["Паролро иваз кардан", "Сменить пароль", "Change password"], actions: ["Дафтари амалҳо", "Журнал действий", "Action log"],
  login: ["Даромадан", "Войти", "Sign in"], setupTitle: ["Шумо соҳибед", "Вы — владелец", "You are the owner"], setupHint: ["Рамзи оғозро аз консоли сервер гиред ва парол созед.", "Возьмите код запуска из консоли сервера и придумайте пароль.", "Take the setup code from the server console and choose a password."], setupCode: ["Рамзи оғоз", "Код запуска", "Setup code"], start: ["Оғоз кардан", "Начать", "Start"], loginHint: ["Танҳо соҳиб метавонад дарояд.", "Войти может только владелец.", "Only the owner can sign in."],
  hello: ["Салом", "Здравствуйте", "Hello"], needKey: ["Барои оғоз калиди Claude-ро дар «Хизматҳо» илова кунед.", "Чтобы начать, добавьте ключ Claude в «Сервисах».", "To begin, add your Claude key in Services."], openServices: ["Кушодани хизматҳо", "Открыть сервисы", "Open services"],
  uploading: ["Бор мешавад…", "Загрузка…", "Uploading…"], readAloud: ["Ҷавобро хонед", "Читать ответы вслух", "Read replies aloud"], today: ["Имрӯз", "Сегодня", "Today"],
} satisfies Record<string, [string, string, string]>;
export type Key = keyof typeof D;

const E: Record<string, [string, string, string]> = {
  no_anthropic_key: ["Калиди Claude нест. Онро дар «Хизматҳо» илова кунед.", "Нет ключа Claude. Добавьте его в «Сервисах».", "No Claude key. Add it in Services."],
  bad_anthropic_key: ["Claude калидро қабул накард. Калидро санҷед.", "Claude не принял ключ. Проверьте его.", "Claude rejected the key. Check it."],
  no_eleven_key: ["Барои овоз калиди ElevenLabs ё сервери нутқ лозим аст. «Хизматҳо»-ро кушоед.", "Для голоса нужен ключ ElevenLabs или свой сервер речи. Откройте «Сервисы».", "Voice needs an ElevenLabs key or a local speech server. Open Services."],
  bad_eleven_key: ["ElevenLabs калидро қабул накард.", "ElevenLabs не принял ключ.", "ElevenLabs rejected the key."],
  eleven_permission: ["Калиди ElevenLabs иҷозати лозимиро надорад. Калиди нав созед ва Text to Speech, Speech to Text ва Voices-ро фаъол кунед.", "У ключа ElevenLabs нет нужного права. Создайте ключ с Text to Speech, Speech to Text и Voices.", "The ElevenLabs key lacks a permission. Create one with Text to Speech, Speech to Text and Voices."],
  eleven_quota: ["Кредитҳои ElevenLabs тамом шуданд.", "Закончились кредиты ElevenLabs.", "ElevenLabs credits have run out."],
  no_audio: ["ElevenLabs овоз нафиристод. Дар «Танзимот» овози дигарро интихоб кунед.", "ElevenLabs не прислал звук. Выберите другой голос в «Настройках».", "ElevenLabs returned no audio. Choose another voice in Settings."],
  sound_blocked: ["Браузер садоро манъ кард. Ба ягон ҷои саҳифа пахш кунед ва аз нав кӯшиш кунед.", "Браузер заблокировал звук. Нажмите на страницу и повторите.", "The browser blocked sound. Click the page and try again."],
  no_local_speech: ["Сервери нутқ танзим нашудааст.", "Свой сервер речи не настроен.", "No local speech server is configured."],
  local_speech_offline: ["Сервери нутқ ҷавоб намедиҳад.", "Сервер речи не отвечает.", "The local speech server does not answer."],
  eleven_offline: ["Бо ElevenLabs пайваст шуда натавонистам.", "Нет связи с ElevenLabs.", "Cannot reach ElevenLabs."],
  offline: ["Бо Claude пайваст шуда натавонистам. Интернетро санҷед.", "Нет связи с Claude. Проверьте интернет.", "Cannot reach Claude. Check the connection."],
  rate_limited: ["Лимити Claude пур шуд. Баъди як дақиқа такрор кунед.", "Достигнут лимит Claude. Повторите через минуту.", "Claude's limit was reached. Try again in a minute."],
  claude_down: ["Claude муваққатан дастрас нест.", "Claude временно недоступен.", "Claude is temporarily unavailable."],
  refused: ["Claude ин дархостро аз рӯи қоидаҳои бехатарӣ иҷро намекунад.", "Claude отклонил запрос по правилам безопасности.", "Claude declined this for safety reasons."],
  truncated: ["Ҷавоб аз ҳад дароз шуд ва амал иҷро нашуд. Хурдтар пурсед.", "Ответ слишком длинный, действие не выполнено. Разбейте запрос.", "The reply was too long and the action was not performed. Ask for less at once."],
  bad_password: ["Парол нодуруст аст.", "Неверный пароль.", "Wrong password."], bad_setup_token: ["Рамзи оғоз нодуруст аст.", "Неверный код запуска.", "Wrong setup code."], too_many_attempts: ["Кӯшишҳо зиёд шуданд. Баъди панҷ дақиқа такрор кунед.", "Слишком много попыток. Повторите через пять минут.", "Too many attempts. Try again in five minutes."],
  file_too_large: ["Файл аз ҳад калон аст.", "Файл слишком большой.", "The file is too large."], unsupported_file: ["Ин навъи файл дастгирӣ намешавад. Расм, PDF, DOCX, матн, аудио ё видео фиристед.", "Этот тип файла не поддерживается. Подойдут изображения, PDF, DOCX, текст, аудио и видео.", "Unsupported file type. Use images, PDF, DOCX, text, audio or video."], no_ffmpeg: ["Дар сервер ffmpeg нест, видео таҳлил намешавад.", "На сервере нет ffmpeg, видео не обработать.", "ffmpeg is missing on the server, so video cannot be analysed."],
  mic_denied: ["Ба микрофон иҷозат нест. Дар танзимоти браузер иҷозат диҳед.", "Нет доступа к микрофону. Разрешите его в настройках браузера.", "Microphone access is blocked. Allow it in the browser settings."], mic_insecure: ["Микрофон танҳо бо HTTPS ё localhost кор мекунад.", "Микрофон работает только по HTTPS или на localhost.", "The microphone works only over HTTPS or on localhost."],
  duplicate: ["Чунин ном аллакай ҳаст.", "Такое название уже есть.", "That name is already used."],
};
const TOOL: Record<string, [string, string, string]> = {
  web_search: ["Дар интернет меҷӯям", "Ищу в интернете", "Searching the web"], web_fetch: ["Саҳифаро мехонам", "Читаю страницу", "Reading a page"], remember: ["Дар ёд мегирам", "Запоминаю", "Remembering"], recall: ["Ба хотира меоварам", "Вспоминаю", "Recalling"], forget: ["Аз хотира нест мекунам", "Забываю", "Forgetting"],
  create_reminder: ["Ёдоварӣ месозам", "Ставлю напоминание", "Setting a reminder"], list_reminders: ["Ёдовариҳоро мебинам", "Смотрю напоминания", "Checking reminders"], cancel_reminder: ["Ёдовариро бекор мекунам", "Отменяю напоминание", "Cancelling a reminder"], add_tasks: ["Ба нақша илова мекунам", "Добавляю в план", "Adding to the plan"], list_tasks: ["Нақшаро мебинам", "Смотрю план", "Checking the plan"], update_task: ["Нақшаро тағйир медиҳам", "Обновляю план", "Updating the plan"],
  create_document: ["Ҳуҷҷат менависам", "Пишу документ", "Writing a document"], list_documents: ["Ҳуҷҷатҳоро мебинам", "Смотрю документы", "Checking documents"], read_document: ["Ҳуҷҷатро мехонам", "Читаю документ", "Reading a document"], list_automations: ["Хизматҳоро мебинам", "Смотрю автоматизации", "Checking automations"], run_automation: ["Автоматикунонӣ", "Запускаю автоматизацию", "Running an automation"], youtube_channel: ["Омори YouTube-ро мегирам", "Беру статистику YouTube", "Getting YouTube statistics"],
};

const IDX = { tg: 0, ru: 1, en: 2 } as const;
let ui: Ui = "tg";
export const setUi = (l: Ui) => { ui = l; document.documentElement.lang = l; };
export const getUi = () => ui;
export const t = (k: Key): string => D[k][IDX[ui]]!;
export const errText = (code: string, fallback: string): string => E[code]?.[IDX[ui]] ?? fallback;
export const toolText = (name: string): string => TOOL[name]?.[IDX[ui]] ?? name;

const MONTHS_TG = ["январ", "феврал", "март", "апрел", "май", "июн", "июл", "август", "сентябр", "октябр", "ноябр", "декабр"];
let zone: string | undefined;
export const setZone = (z: string) => { zone = z; };
/** Calendar day in the owner's time zone, YYYY-MM-DD. */
export const localDay = (d = new Date()): string => d.toLocaleDateString("en-CA", { timeZone: zone });
/** Browsers often lack Tajik month names, so Tajik dates are built here. */
export function formatDate(iso: string, withTime = false): string {
  const d = iso.length === 10 ? new Date(`${iso}T12:00`) : new Date(iso);
  const timeZone = iso.length === 10 ? undefined : zone;
  const time = d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone });
  const [, mo, day] = d.toLocaleDateString("en-CA", { timeZone }).split("-").map(Number) as [number, number, number];
  const date = ui === "tg" ? `${day} ${MONTHS_TG[mo - 1]}` : new Intl.DateTimeFormat(ui, { day: "numeric", month: "long", timeZone }).format(d);
  return withTime ? `${date}, ${time}` : date;
}
