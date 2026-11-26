#!/usr/bin/env python3
"""Builds the Lean Playground site into this folder (spec: docs/design/v2/site.md in the app repository).

    python3 build.py                  every page, sitemap.xml, robots.txt, .nojekyll (and CNAME off github.io)
    python3 build.py --placeholders   the same, plus grey stand-ins for images that don't exist yet (local preview)

LP_SITE_BASE overrides BASE_URL, LP_APP_REPO the app repository. Python 3 standard library only.
Images come from the app repository's `scripts/store/frame.py --site OUT` (site.md §8.3).
"""
import collections, datetime, hashlib, html, json, math, os, pathlib, re, struct, sys, urllib.parse, zlib

ROOT = pathlib.Path(__file__).resolve().parent

# Settings (site.md §1.1)
BASE_URL = os.environ.get("LP_SITE_BASE", "https://sergii-ziborov.github.io/lean-playground-site/")
assert BASE_URL.endswith("/"), f"BASE_URL must end with /: {BASE_URL}"
APP_REPO = ROOT / pathlib.Path(os.environ.get("LP_APP_REPO", "../lean-playground"))
APP_ID = "6838886059"
STORE_URL = f"https://apps.apple.com/app/id{APP_ID}"
RELEASED = False
PRICE = "4.99"
CURRENCY = "USD"
UPDATED = datetime.date.today().isoformat()
YEAR = "2026"
BASE_PATH = urllib.parse.urlparse(BASE_URL).path  # root-relative prefix, used only by 404.html

# Numbers printed in the copy. The build fails if the data counts something else (site.md §1.1).
EXPECTED = dict(lessons=80, modules=13, cards=254, decks=14, labs=12)
SIZES = {
    "en": dict(download="418.5 MB", ondevice="about 2.4 GB", needed="about 2.8 GB"),
    "ru": dict(download="418,5 МБ", ondevice="около 2,4 ГБ", needed="около 2,8 ГБ"),
}

LANGS = ("en", "ru")
ANCHORS = ("features", "course", "labs", "mathlib", "faq")
GROUPS = (  # course groups by module number (site.md §3.4); a module outside them fails the build
    (("Foundations", "Основы"), (1, 2, 3, 4, 5)),
    (("Logic and mathematics", "Логика и математика"), (6, 7, 8)),
    (("Programs", "Программы"), (9, 10)),
    (("Lean at work", "Lean в работе"), (11, 12, 13)),
)
MODULE_TINTS = ("blue", "indigo", "teal", "purple", "green", "orange", "pink", "red")  # 9 blue, 10 indigo … 13 green
LEGAL_PAGES = ("privacy", "terms", "support")


def fail(message):
    sys.exit(f"build.py: {message}")


# ---------------------------------------------------------------- copy (site.md §2–§5)

T = {
"en": dict(
    skip="Skip to content", nav_label="Sections", nav=("Features", "Course", "Labs", "Mathlib", "FAQ"),
    other_name="Русский", og_locale="en_US",
    footer_links=("Privacy Policy", "Terms of Use", "Support"),
    independent="Lean Playground is an independent app. It is not made or endorsed by the Lean FRO or the Mathlib community.",
    open_source="Lean 4 and Mathlib are open source under the Apache License 2.0.",
    trademarks="Apple, the Apple logo, iPhone and iPad are trademarks of Apple Inc., registered in the U.S. and other "
               "countries and regions. App Store is a service mark of Apple Inc.",
    og_alt="Lean Playground: Learn Lean 4 on iPhone and iPad, with the Steps editor on an iPhone",
    title="Lean Playground — Learn Lean 4 on iPhone and iPad",
    description="Learn Lean 4 with 80 lessons, 254 flashcards and 12 labs. Prove by tapping or in code; Lean runs on "
                "your iPhone or iPad, offline. Optional Mathlib basics.",
    eyebrow="Lean 4 on iPhone and iPad",
    h1="Learn Lean 4 by proving.",
    lead="80 lessons, 254 flashcards and 12 labs, with Lean itself running on your iPhone or iPad. Tap the goal to take "
         "the next step, or write the code yourself: Lean checks every step on the device, even offline.",
    badge_alt="Download on the App Store",
    soon="Coming soon to the App Store.",
    price=f"One purchase for iPhone and iPad: US ${PRICE} or the local price. iOS 18 or later.",
    see_course="See the course",
    chips=("80 lessons · 13 modules", "254 flashcards", "12 labs", "Runs offline", "No account, no ads"),
    device_alt="The Steps editor on iPhone, proving that P ∧ Q implies Q ∧ P.",
    screens_h="Inside the app", strip_label="Screenshots",
    shots=(
        "Learn Lean 4 by proving: the Steps editor splits the goal Q ∧ P into two goals after one tap.",
        "80 lessons, 13 modules: a lesson on induction with a diagram of the base case and the step.",
        "Why a proof beats a test: the Labs tab with the first lab cards, Tests vs proof, The midpoint that overflows "
        "and Money from nowhere.",
        "Mathlib basics, offline: a file using ring and linarith on real numbers, marked Proved.",
        "254 flashcards: the back of a card with its meaning, an example and the Know and Don't know buttons.",
        "Your own Lean projects: Playground with projects, files and Mathlib basics installed.",
    ),
    features_h="What you can do",
    features=(
        ("constructor", "Prove by tapping", "Tap the goal or a hypothesis, and the app offers the next moves, each with "
         "the exact line of Lean it will insert. Lean judges the step after you take it."),
        ("#check Nat.add_comm", "Or write the code", "A Lean editor with symbols above the keyboard and `\\and`-style "
         "input. Errors come with a plain explanation, and Run shows every `#eval` and `#check`."),
        ("⊢ Q ∧ P", "Lessons that explain", "Every lesson has examples you can run, pictures of the proof state, a "
         "typical mistake with its fix, a short quiz and a summary."),
        ("rfl", "Flashcards that come back", "254 cards in 14 decks, one of them on Lean's error messages. Flip, swipe "
         "right if you know it, left if you don't; spaced review brings back what you forget."),
        ("Logic.zip", "Your projects", "Keep .lean files in projects. Import a public repository, folder, file or gist "
         "from GitHub, and share a project as .zip."),
        ("⌘R", "Side by side on iPad", "On iPad the code and the proof state sit next to each other, and lessons keep "
         "the exercise beside the text. With a keyboard, ⌘R runs the file."),
    ),
    course_h="80 lessons in 13 modules",
    course_intro="From your first `#eval` to proofs about programs. Modules 1 and 2 come with the app; the others "
                 "download once when you open them, and all of them are included.",
    labs_h="Why a proof beats a test",
    labs_intro="Twelve interactive labs. Each tells a short story, lets you play a buggy version and a fixed one, and "
               "ends with Lean checks you can run.",
    lab_label="Lab {n} · {m} min",
    mathlib_h="Mathlib basics, on your device",
    mathlib_lead="An optional download that lets your iPhone or iPad check files that import Mathlib. Get it in "
                 "Playground → Libraries when you need it; the course itself doesn't use it.",
    mathlib_facts=(
        ("Size.", "418.5 MB to download, about 2.4 GB on the device. Wi-Fi is recommended."),
        ("Tactics.", "`ring`, `linarith`, `norm_num`, `positivity`, `field_simp`, `gcongr` and more."),
        ("Numbers.", "ℕ, ℤ, ℚ, ℝ, ℂ and `ZMod n`."),
        ("Also.", "Primes, divisors, factorials and binomials, finite sums, sets, orders, groups and permutations, "
                  "simple graphs."),
        ("Not included.", "Topology and analysis. The app says when a file needs a module that isn't there."),
    ),
    mathlib_credit="Mathlib is a library of mathematics for Lean, written by the Mathlib community and released under "
                   "the Apache License 2.0. Lean Playground builds Mathlib basics from its public source; it is not made "
                   "or endorsed by the Mathlib community.",
    comments=("ring expands the square", "linarith chains inequalities"),
    proved="Proved",
    code_caption="Checked on the device with Mathlib basics.",
    privacy_h="Pay once. No account.",
    privacy=(
        ("No account", "There's nothing to sign up for: open the app and start."),
        ("No ads, no tracking", "No analytics either. We don't receive your files, proofs or progress."),
        ("Online only when you ask", "For course packs, Mathlib basics and imports from GitHub. Everything else works "
         "offline."),
        ("Everything included", "One purchase for iPhone and iPad: every lesson, deck, lab and course pack. No "
         "subscription, no in-app purchases."),
    ),
    privacy_link="Read the privacy policy",
    faq_h="Questions",
    faq=(
        ("Can I learn Lean 4 on iPhone or iPad?",
         "Yes. Lean Playground has 80 lessons in 13 modules, 254 flashcards and 12 labs, and Lean 4 itself runs inside "
         "the app. Every example, exercise and file you write is checked on the device by Lean, not by a simulation."),
        ("Does it work offline?",
         "Yes. Lean runs on your device, and there is no account. Modules 1 and 2 come with the app; the other modules, "
         "and Mathlib basics if you want it, download once from public files on GitHub and then work without a "
         "network."),
        ("Does it include Mathlib?",
         "It includes Mathlib basics, an optional download of 418.5 MB (about 2.4 GB on the device) with the everyday "
         "part of Mathlib: tactics such as ring, linarith, norm_num, positivity, field_simp and gcongr; ℕ, ℤ, ℚ, ℝ, ℂ "
         "and ZMod n; primes, divisors, finite sums, sets, orders, groups and simple graphs. It is not all of Mathlib: "
         "there is no topology or analysis, and the app says when a file needs a module that isn't included. The "
         "course itself doesn't need Mathlib."),
        ("Do I need to know programming or higher mathematics first?",
         "No. The first module starts with #eval and types; the second teaches you to read a goal and prove with taps. "
         "When you first open the app you pick a route, \"I program\" or \"I study mathematics\", and Learn suggests "
         "where to start."),
        ("Can I use my own Lean files and GitHub projects?",
         "Yes. Create .lean files and projects in Playground, import a public repository, folder, file or gist from "
         "GitHub (up to 1,000 .lean files and 40 MB), and share a file as .lean or a project as .zip. Each file is "
         "checked on its own: imports between your own files aren't supported yet, and files that need packages other "
         "than Mathlib basics are marked."),
        ("How much does it cost? Is there a subscription?",
         f"One purchase, US ${PRICE} or the local price shown by the App Store, for both iPhone and iPad. Every lesson, "
         "deck, lab and course pack is included. No subscription, no in-app purchases, no ads."),
        ("Which devices does it run on?",
         "iPhone and iPad with iOS 18 or later. Mathlib basics needs about 2.8 GB of free space while it installs."),
        ("Is Lean Playground an official Lean app?",
         "No. It is an independent app by Serhii Ziborov, not made or endorsed by the Lean FRO or the Mathlib "
         "community. Lean 4 and Mathlib are open source under the Apache License 2.0; their licences are listed in the "
         "app under About and licenses → Licenses."),
    ),
    closing_h="Start with your first theorem",
    lessons_word=lambda n: f"{n} lesson" if n == 1 else f"{n} lessons",
    legal=dict(
        privacy=("Privacy Policy — Lean Playground",
                 "Lean Playground has no account, ads, analytics or tracking. Lean runs on your device. What stays on it, "
                 "and when the app goes online."),
        terms=("Terms of Use — Lean Playground",
               "Terms of use for Lean Playground: what a proof check means, your files, purchases, course content and "
               "third-party software such as Lean 4 and Mathlib."),
        support=("Support — Lean Playground",
                 "Help with Lean Playground: how to contact us, offline use, Mathlib basics, where your files are and "
                 "why the first check takes a few seconds."),
    ),
),
"ru": dict(
    skip="К содержанию", nav_label="Разделы", nav=("Возможности", "Курс", "Лаборатории", "Mathlib", "Вопросы"),
    other_name="English", og_locale="ru_RU",
    footer_links=("Политика конфиденциальности", "Условия использования", "Поддержка"),
    independent="Lean Playground — независимое приложение. Его не создавали и не одобряли Lean FRO и сообщество Mathlib.",
    open_source="Lean 4 и Mathlib — открытые проекты с лицензией Apache 2.0.",
    trademarks="Apple, логотип Apple, iPhone и iPad — товарные знаки Apple Inc., зарегистрированные в США и других "
               "странах и регионах. App Store — знак обслуживания Apple Inc.",
    og_alt="Lean Playground: Lean 4 на iPhone и iPad, редактор «Шаги» на iPhone",
    title="Lean Playground — изучайте Lean 4 на iPhone и iPad",
    description="Lean 4 на iPhone и iPad: 80 уроков, 254 карточки и 12 лабораторий. Доказывайте касаниями или кодом — "
                "Lean работает на устройстве без сети. Основы Mathlib.",
    eyebrow="Lean 4 на iPhone и iPad",
    h1="Учите Lean 4 на доказательствах.",
    lead="80 уроков, 254 карточки и 12 лабораторий — и сам Lean, который работает на вашем iPhone или iPad. Коснитесь "
         "цели, чтобы сделать следующий шаг, или напишите код сами: Lean проверит каждый шаг прямо на устройстве, даже "
         "без сети.",
    badge_alt="Загрузите в App Store",
    soon="Скоро в App Store.",
    price="Одна покупка для iPhone и iPad — цену в вашей валюте покажет App Store. iOS 18 и новее.",
    see_course="Посмотреть курс",
    chips=("80 уроков · 13 модулей", "254 карточки", "12 лабораторий", "Работает без сети", "Без аккаунта и рекламы"),
    device_alt="Редактор «Шаги» на iPhone: доказательство того, что из P ∧ Q следует Q ∧ P.",
    screens_h="Внутри приложения", strip_label="Снимки экрана",
    shots=(
        "Доказывайте касаниями: редактор «Шаги» после одного касания делит цель Q ∧ P на две.",
        "80 уроков, 13 модулей: урок об индукции со схемой базы и шага.",
        "Почему тестов недостаточно: вкладка «Лаборатории» с первыми карточками — «Тесты и доказательство», "
        "«Середина, которая переполняется», «Деньги из воздуха».",
        "Основы Mathlib без сети: файл с ring и linarith на вещественных числах, отмеченный «Доказано».",
        "254 карточки: обратная сторона карточки со значением, примером и кнопками «Знаю» и «Не знаю».",
        "Ваши проекты на Lean: Playground с проектами, файлами и установленными основами Mathlib.",
    ),
    features_h="Что можно делать",
    features=(
        ("constructor", "Доказывайте касаниями", "Коснитесь цели или гипотезы — приложение предложит следующие шаги и "
         "покажет строку Lean, которую вставит каждый из них. Верен ли шаг, решает Lean после того, как вы его "
         "сделали."),
        ("#check Nat.add_comm", "Или пишите код", "Редактор Lean с символами над клавиатурой и вводом вида `\\and`. У "
         "каждой ошибки — понятное объяснение, а «Запуск» показывает результаты `#eval` и `#check`."),
        ("⊢ Q ∧ P", "Уроки, которые объясняют", "В каждом уроке — примеры, которые можно запустить, картинки состояния "
         "доказательства, типичная ошибка с исправлением, мини-тест и итог."),
        ("rfl", "Карточки, которые возвращаются", "254 карточки в 14 колодах, одна из них — о сообщениях об ошибках "
         "Lean. Переверните, свайп вправо — знаю, влево — не знаю; интервальное повторение вернёт то, что "
         "забывается."),
        ("Logic.zip", "Ваши проекты", "Храните файлы .lean в проектах. Импортируйте из GitHub открытый репозиторий, "
         "папку, файл или gist и делитесь проектом в архиве .zip."),
        ("⌘R", "На iPad — рядом", "На iPad код и состояние доказательства видны рядом, а в уроках упражнение стоит рядом "
         "с текстом. С клавиатурой файл запускается по ⌘R."),
    ),
    course_h="80 уроков в 13 модулях",
    course_intro="От первого `#eval` до доказательств о программах. Модули 1 и 2 уже в приложении, остальные "
                 "скачиваются один раз, когда вы их откроете, и все они входят в покупку.",
    labs_h="Почему тестов недостаточно",
    labs_intro="Двенадцать интерактивных лабораторий. В каждой — короткая история, симуляция ошибочной и исправленной "
               "версии и проверки Lean, которые можно запустить.",
    lab_label="Лаборатория {n} · {m} мин",
    mathlib_h="Основы Mathlib на вашем устройстве",
    mathlib_lead="Загрузка по желанию: с ней iPhone или iPad проверяет файлы с импортом Mathlib. Её можно взять в "
                 "Playground → «Библиотеки», когда понадобится; самому курсу она не нужна.",
    mathlib_facts=(
        ("Объём.", "418,5 МБ загрузки, около 2,4 ГБ на устройстве. Лучше загружать через Wi-Fi."),
        ("Тактики.", "`ring`, `linarith`, `norm_num`, `positivity`, `field_simp`, `gcongr` и другие."),
        ("Числа.", "ℕ, ℤ, ℚ, ℝ, ℂ и `ZMod n`."),
        ("А ещё.", "Простые числа, делители, факториалы и биномиальные коэффициенты, конечные суммы, множества, порядки, "
                   "группы и перестановки, простые графы."),
        ("Чего нет.", "Топологии и анализа. Приложение скажет, если файлу нужен модуль, которого в основах нет."),
    ),
    mathlib_credit="Mathlib — библиотека математики для Lean. Её пишет сообщество Mathlib, а распространяется она по "
                   "лицензии Apache 2.0. Lean Playground собирает основы Mathlib из открытого исходного кода; сообщество "
                   "Mathlib их не создавало и не одобряло.",
    comments=("ring раскрывает скобки", "linarith сводит неравенства"),
    proved="Доказано",
    code_caption="Проверено на устройстве с основами Mathlib.",
    privacy_h="Одна покупка. Без аккаунта.",
    privacy=(
        ("Без аккаунта", "Регистрироваться не нужно: откройте приложение и начинайте."),
        ("Без рекламы и отслеживания", "И без аналитики. Мы не получаем ваши файлы, доказательства и прогресс."),
        ("В сети — только по вашей просьбе", "За пакетами курса, основами Mathlib и импортом из GitHub. Всё остальное "
         "работает без сети."),
        ("Всё включено", "Одна покупка для iPhone и iPad: все уроки, колоды, лаборатории и пакеты курса. Без подписки "
         "и встроенных покупок."),
    ),
    privacy_link="Политика конфиденциальности",
    faq_h="Вопросы",
    faq=(
        ("Можно ли изучать Lean 4 на iPhone или iPad?",
         "Да. В Lean Playground 80 уроков в 13 модулях, 254 карточки и 12 лабораторий, а сам Lean 4 работает внутри "
         "приложения. Каждый пример, упражнение и ваш файл проверяет на устройстве настоящий Lean, а не имитация."),
        ("Работает ли приложение без интернета?",
         "Да. Lean работает на устройстве, аккаунта нет. Модули 1 и 2 встроены в приложение; остальные модули и, если "
         "нужно, основы Mathlib скачиваются один раз из открытых файлов на GitHub и дальше работают без сети."),
        ("Есть ли в приложении Mathlib?",
         "Есть основы Mathlib — загрузка по желанию: 418,5 МБ, около 2,4 ГБ на устройстве. В них повседневная часть "
         "Mathlib: тактики ring, linarith, norm_num, positivity, field_simp и gcongr; ℕ, ℤ, ℚ, ℝ, ℂ и ZMod n; простые "
         "числа, делители, конечные суммы, множества, порядки, группы и простые графы. Это не весь Mathlib: топологии и "
         "анализа нет, и приложение скажет, если файлу нужен модуль, которого в основах нет. Самому курсу Mathlib не "
         "нужен."),
        ("Нужно ли сначала знать программирование или высшую математику?",
         "Нет. Первый модуль начинается с #eval и типов, второй учит читать цель и доказывать касаниями. При первом "
         "запуске вы выбираете путь — «Я программирую» или «Я изучаю математику», — и «Учёба» подскажет, с чего "
         "начать."),
        ("Можно ли работать со своими файлами и проектами с GitHub?",
         "Да. Создавайте файлы .lean и проекты в Playground, импортируйте из GitHub открытый репозиторий, папку, файл "
         "или gist (до 1000 файлов .lean и 40 МБ) и делитесь файлом .lean или проектом в архиве .zip. Каждый файл "
         "проверяется отдельно: импорт ваших файлов друг из друга пока не поддерживается, а файлы, которым нужны "
         "другие пакеты, кроме основ Mathlib, помечены."),
        ("Сколько стоит? Есть ли подписка?",
         "Одна покупка для iPhone и iPad; цену в вашей валюте показывает App Store (в США — "
         f"{PRICE.replace('.', ',')} $). Все уроки, колоды, лаборатории и пакеты курса включены. Без подписки, "
         "встроенных покупок и рекламы."),
        ("На каких устройствах оно работает?",
         "На iPhone и iPad с iOS 18 и новее. Для установки основ Mathlib нужно около 2,8 ГБ свободного места."),
        ("Это официальное приложение Lean?",
         "Нет. Это независимое приложение Serhii Ziborov; его не создавали и не одобряли Lean FRO и сообщество Mathlib. "
         "Lean 4 и Mathlib — открытые проекты с лицензией Apache 2.0, их лицензии перечислены в приложении: «О "
         "приложении и лицензии» → «Лицензии»."),
    ),
    closing_h="Начните с первой теоремы",
    lessons_word=lambda n: f"{n} " + ("урок" if n % 10 == 1 and n % 100 != 11 else
                                       "урока" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "уроков"),
    legal=dict(
        privacy=("Политика конфиденциальности — Lean Playground",
                 "В Lean Playground нет аккаунта, рекламы, аналитики и отслеживания. Lean работает на устройстве. Что "
                 "хранится на нём и когда приложение выходит в сеть."),
        terms=("Условия использования — Lean Playground",
               "Условия использования Lean Playground: что значит проверка доказательства, ваши файлы, покупки, "
               "материалы курса и сторонние программы — Lean 4 и Mathlib."),
        support=("Поддержка — Lean Playground",
                 "Помощь по Lean Playground: как связаться, работа без сети, основы Mathlib, где ваши файлы и почему "
                 "первая проверка занимает несколько секунд."),
    ),
),
}

MATHLIB_CODE = """import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith
import Mathlib.Data.Real.Basic

-- {0}
example (a b : ℝ) :
    (a + b) ^ 2 = a ^ 2 + 2 * a * b + b ^ 2 := by
  ring

-- {1}
example (x y : ℝ) (h₁ : x < y) (h₂ : 0 < x) :
    0 < y := by
  linarith
"""

NOT_FOUND = dict(
    title="Page not found — Lean Playground",
    en=("Page not found", "This page doesn't exist or has moved.", "Lean Playground in English"),
    ru=("Страница не найдена", "Такой страницы нет или она переехала.", "Lean Playground на русском"),
)


# ---------------------------------------------------------------- data from the app repository

def load_data():
    content = APP_REPO / "Content"
    if not content.is_dir():
        fail(f"app repository not found at {APP_REPO} (set LP_APP_REPO)")
    course = json.loads((content / "course.json").read_text("utf-8"))
    cards = json.loads((content / "cards.json").read_text("utf-8"))
    labs = sorted(json.loads((content / "labs.json").read_text("utf-8"))["labs"], key=lambda lab: lab["order"])
    libraries = json.loads((content / "libraries.json").read_text("utf-8"))

    lessons = list(course["lessons"]) + [lesson for pack in course["packs"] for lesson in pack["lessons"]]
    modules = sorted(course["modules"], key=lambda m: m["number"])
    counted = dict(lessons=len(lessons), modules=len(modules), cards=len(cards["cards"]),
                   decks=len(cards["decks"]), labs=len(labs))
    wrong = {k: (EXPECTED[k], counted[k]) for k in EXPECTED if EXPECTED[k] != counted[k]}
    if wrong:
        fail("the copy's numbers no longer match Content/*.json (printed, counted): "
             + ", ".join(f"{k} {a} vs {b}" for k, (a, b) in wrong.items()) + ". Update the copy in build.py.")
    if len({lesson["id"] for lesson in lessons}) != len(lessons):
        fail("course.json has duplicate lesson ids")
    if {lesson["module"] for lesson in course["lessons"]} != {1, 2}:
        fail("the copy says modules 1 and 2 come with the app; course.json bundles something else")
    per_module = collections.Counter(lesson["module"] for lesson in lessons)
    numbers = [m["number"] for m in modules]
    grouped = [n for _, group in GROUPS for n in group]
    if sorted(grouped) != numbers:
        fail(f"modules {sorted(set(numbers) ^ set(grouped))} have no course group in build.py (GROUPS)")
    if set(per_module) != set(numbers):
        fail("a module has no lessons, or a lesson has no module")
    if [lab["order"] for lab in labs] != list(range(1, len(labs) + 1)):
        fail("labs.json orders are not 1…n")

    basics = [lib for lib in libraries if lib["id"].startswith("mathlib-basics")]
    if len(basics) != 1:
        fail("libraries.json should list exactly one Mathlib basics")
    lib = basics[0]
    download = lib["bytes"] / 1e6
    ondevice = lib["unpackedBytes"] / 1e9
    needed = math.ceil((lib["bytes"] + lib["unpackedBytes"]) / 1e8) / 10
    sizes = {
        "en": dict(download=f"{download:.1f} MB", ondevice=f"about {ondevice:.1f} GB", needed=f"about {needed:.1f} GB"),
        "ru": dict(download=f"{download:.1f} МБ".replace(".", ","), ondevice=f"около {ondevice:.1f} ГБ".replace(".", ","),
                   needed=f"около {needed:.1f} ГБ".replace(".", ",")),
    }
    if sizes != SIZES:
        fail(f"Mathlib basics sizes changed: libraries.json gives {sizes}; update SIZES, the copy and Content/Legal")
    for lang in LANGS:
        support = (content / "Legal" / lang / "support.md").read_text("utf-8")
        if SIZES[lang]["download"] not in support:
            fail(f"Content/Legal/{lang}/support.md doesn't give the Mathlib basics size {SIZES[lang]['download']}")
    return dict(modules=modules, per_module=per_module, labs=labs)


# ---------------------------------------------------------------- images (site.md §8.3)

def png_bytes(width, height, rgba=False, grey=0xB8):
    """A plain grey PNG (RGB, or RGBA for icons inside favicon.ico)."""
    pixel = bytes((grey, grey, grey, 255) if rgba else (grey, grey, grey))
    raw = (b"\x00" + pixel * width) * height

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6 if rgba else 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def jpeg_bytes(width, height, grey=0xB8):
    """A plain grey baseline JPEG: every 8 × 8 block has the same DC value and no AC terms."""
    def segment(marker, payload):
        return b"\xFF" + bytes([marker]) + struct.pack(">H", len(payload) + 2) + payload
    dc = 8 * (grey - 128)
    category = abs(dc).bit_length()
    out = b"\xFF\xD8" + segment(0xE0, b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00")
    out += segment(0xDB, b"\x00" + b"\x01" * 64)
    out += segment(0xC0, struct.pack(">BHHB", 8, height, width, 1) + b"\x01\x11\x00")
    out += segment(0xC4, b"\x00" + bytes([1, 1] + [0] * 14) + bytes([0, category]))  # DC: '0' → 0, '10' → category
    out += segment(0xC4, b"\x10" + bytes([1] + [0] * 15) + b"\x00")                  # AC: '0' → end of block
    out += segment(0xDA, b"\x01\x01\x00\x00\x3F\x00")
    value = dc if dc >= 0 else dc + (1 << category) - 1
    bits = "10" + format(value, f"0{category}b") + "0" if category else "00"
    bits += "00" * ((-(-width // 8)) * (-(-height // 8)) - 1)
    bits += "1" * (-len(bits) % 8)
    data = int(bits, 2).to_bytes(len(bits) // 8, "big")
    return out + data.replace(b"\xFF", b"\xFF\x00") + b"\xFF\xD9"


def webp_bytes(width, height, grey=0xB8):
    """A plain grey lossless WebP. Green has a two-symbol code, so every pixel costs one zero bit: ImageIO (Safari)
    refuses a file that codes a large image in no bits at all."""
    fields = [(width - 1, 14), (height - 1, 14), (0, 1), (0, 3), (0, 1), (0, 1), (0, 1)]
    fields += [(1, 1), (1, 1), (1, 1), (grey, 8), (grey + 1, 8)]  # green: grey is code '0'
    for symbol in (grey, grey, 255):                                # red, blue, alpha: one symbol, no bits
        fields += [(1, 1), (0, 1), (1, 1), (symbol, 8)]
    fields += [(1, 1), (0, 1), (0, 1), (0, 1)]                      # distance
    acc = nbits = 0
    for value, size in fields:
        acc |= value << nbits
        nbits += size
    nbits += width * height
    data = b"\x2F" + acc.to_bytes((nbits + 7) // 8, "little")
    if len(data) % 2:
        data += b"\x00"
    chunk = b"VP8L" + struct.pack("<I", len(data)) + data
    return b"RIFF" + struct.pack("<I", 4 + len(chunk)) + b"WEBP" + chunk


def ico_bytes(sizes=(16, 32, 48)):
    images = [png_bytes(s, s, rgba=True) for s in sizes]
    out = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    for s, data in zip(sizes, images):
        out += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    return out + b"".join(images)


def image_size(path):
    """Width and height of a PNG, JPEG or WebP file, read from its header."""
    data = path.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        kind = data[12:16]
        if kind == b"VP8L":
            bits = int.from_bytes(data[21:25], "little")
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        if kind == b"VP8X":
            return int.from_bytes(data[24:27], "little") + 1, int.from_bytes(data[27:30], "little") + 1
        if kind == b"VP8 ":
            w, h = struct.unpack("<HH", data[26:30])
            return w & 0x3FFF, h & 0x3FFF
    if data[:2] == b"\xFF\xD8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker, length = data[i + 1], struct.unpack(">H", data[i + 2:i + 4])[0]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            i += 2 + length
    return None


HERO_PLACEHOLDER = (680, 1304)  # frame.py: bezel 1026 × 2188 + 120 px shadow pad, at 680 wide; the real file wins


def site_images():
    """Every image the pages reference: (path, kind, width, height). Sizes from site.md §8."""
    images = []
    for lang in LANGS:
        for n in range(1, 7):
            images += [(f"assets/shots/iphone-{n}-{lang}.webp", "webp", 560, 1217),
                       (f"assets/shots/iphone-{n}-{lang}.jpg", "jpeg", 560, 1217)]
        images += [(f"assets/hero-steps-{lang}.webp", "webp", *HERO_PLACEHOLDER),
                   (f"assets/hero-steps-{lang}.png", "png", *HERO_PLACEHOLDER),
                   (f"assets/og-{lang}.png", "png", 1200, 630)]
    images += [("favicon.ico", "ico", 48, 48), ("assets/icon-32.png", "png", 32, 32),
               ("assets/icon-dark-32.png", "png", 32, 32), ("assets/apple-touch-icon.png", "png", 180, 180),
               ("assets/icon-512.png", "png", 512, 512), ("assets/icon-64.png", "png", 64, 64)]
    return images


def placeholder(kind, width, height):
    return dict(png=png_bytes, jpeg=jpeg_bytes, webp=webp_bytes)[kind](width, height) if kind != "ico" else ico_bytes()


def check_images(write_placeholders):
    """Writes grey stand-ins for missing images when asked (never over a real file) and reports what isn't real yet."""
    missing, standins, written = [], [], 0
    for rel, kind, width, height in site_images():
        path = ROOT / rel
        if not path.exists() and write_placeholders:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(placeholder(kind, width, height))
            written += 1
        if not path.exists():
            missing.append(rel)
        elif path.read_bytes() == placeholder(kind, width, height):
            standins.append(rel)
        elif kind != "ico" and "hero-steps" not in rel:
            size = image_size(path)
            if size != (width, height):
                fail(f"{rel} is {size}, site.md §8 asks for {width} × {height}")
    if written:
        print(f"wrote {written} grey placeholder images")
    if missing:
        print(f"WARNING: {len(missing)} images are missing (run scripts/store/frame.py --site, or build.py "
              f"--placeholders for a preview): {', '.join(missing[:4])}…")
    if standins:
        print(f"WARNING: {len(standins)} images are grey placeholders; replace them with frame.py output before "
              "publishing.")


def hero_size(lang):
    """The hero device's real pixel size (frame.py decides its height), for the img width/height attributes."""
    sizes = {image_size(ROOT / f"assets/hero-steps-{lang}.{ext}") if (ROOT / f"assets/hero-steps-{lang}.{ext}").exists()
             else None for ext in ("png", "webp")} - {None}
    if len(sizes) > 1:
        fail(f"assets/hero-steps-{lang}.png and .webp differ in size: {sizes}")
    size = sizes.pop() if sizes else HERO_PLACEHOLDER
    if size[0] != 680:
        fail(f"assets/hero-steps-{lang} is {size[0]} px wide; site.md §8.3 asks for 680")
    return size


def badge_width(name, height=54):
    svg = (ROOT / "assets/badges" / name).read_text("utf-8")
    w, h = (float(re.search(rf'<svg[^>]*\s{a}="([\d.]+)"', svg).group(1)) for a in ("width", "height"))
    return round(w * height / h)


# ---------------------------------------------------------------- Lean highlighting (port of App/Design/LeanSyntax.swift)

KEYWORDS = set("""theorem lemma def example abbrev instance structure inductive class where deriving by fun let have show
from match with if then else do return import open namespace section end variable universe axiom private protected
noncomputable termination_by decreasing_by at in for mut""".split())
TACTICS = set("""intro intros exact apply refine constructor cases rcases obtain induction rw rewrite simp simp_all omega
decide rfl trivial left right exists unfold calc contradiction assumption exfalso next case repeat first all_goals
any_goals specialize use funext congr split native_decide linarith absurd subst injection change generalize revert clear
ext norm_num positivity""".split())
LEAN_TOKEN = re.compile(r"""--[^\n]*|/-[\s\S]*?-/|"(?:[^"\\\n]|\\.)*"?|'(?:[^'\\\n]|\\.)'|#?[A-Za-z_][A-Za-z0-9_'!?.]*|[∀∃→↔∧∨¬⟨⟩←·λ≠≤≥×∘⊢↦▸]""")


def highlight(source):
    out, last = [], 0
    for m in LEAN_TOKEN.finditer(source):
        token = m.group(0)
        if token.startswith(("--", "/-")):
            kind = "comment"
        elif token[0] in "\"'":
            kind = "string"
        elif token.startswith("#"):
            kind = "command"
        elif token == "sorry":
            kind = "sorry"
        elif token in KEYWORDS:
            kind = "keyword"
        elif token in TACTICS:
            kind = "tactic"
        elif len(token) == 1 and ord(token) > 127:
            kind = "symbol"
        else:
            continue
        out.append(esc(source[last:m.start()]))
        out.append(f'<span class="syn-{kind}">{esc(token)}</span>')
        last = m.end()
    out.append(esc(source[last:]))
    return "".join(out)


# ---------------------------------------------------------------- Markdown subset for Content/Legal (site.md §4)

MONTHS = {"en": "january february march april may june july august september october november december".split(),
          "ru": "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()}
VERSION = {"en": re.compile(r"^Version: (\d{1,2}) (\w+) (\d{4})\."), "ru": re.compile(r"^Версия от (\d{1,2}) (\w+) (\d{4}) года\.")}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def slug(text):
    return re.sub(r"[^\w]+", "-", text.lower()).strip("-")


def md_inline(text, where):
    """HTML-escape, then apply the inline rules: `code`, [text](link), <https://…>, e-mail, **bold**."""
    parts = re.split(r"(`[^`]*`)", text)
    out = []
    for i, part in enumerate(parts):
        if i % 2:
            out.append(f"<code>{esc(part[1:-1])}</code>")
            continue
        s = esc(part)
        held = []

        def hold(fragment):
            held.append(fragment)
            return f"\x00{len(held) - 1}\x00"

        def link(m):
            label, target = m.group(1), html.unescape(m.group(2))
            if target in (f"{p}.md" for p in LEGAL_PAGES):
                href = f"../{target[:-3]}/"
            elif target.startswith("https://"):
                href = attr(target)
            else:
                fail(f"{where}: unsupported link target {target!r}")
            return hold(f'<a href="{href}">{label}</a>')
        s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, s)
        s = re.sub(r"&lt;(https://[^\s]+?)&gt;",
                   lambda m: hold(f'<a href="{attr(html.unescape(m.group(1)))}">{m.group(1)}</a>'), s)
        s = EMAIL.sub(lambda m: hold(f'<a href="mailto:{m.group(0)}">{m.group(0)}</a>'), s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        leftover = re.search(r"[*\[\]\\`]|&lt;|&gt;|(?:^|\W)_\S|~~", s)
        if leftover:
            fail(f"{where}: Markdown outside the supported subset near {s[max(0, leftover.start() - 20):leftover.end() + 20]!r}")
        out.append(re.sub(r"\x00(\d+)\x00", lambda m: held[int(m.group(1))], s))
    if len(parts) % 2 == 0:
        fail(f"{where}: unbalanced backtick")
    return "".join(out)


def md_to_html(markdown, lang, where):
    """Returns (h1 text, body HTML, version date or None)."""
    title, body, version = None, [], None
    for block in re.split(r"\n\s*\n", markdown.strip()):
        lines = block.split("\n")
        first = lines[0]
        for line in lines:
            if re.match(r"\s|>|#{3,}|#[^# ]|\d+[.)]\s|[*+]\s|\||```|!\[|<(?!https://)|---|===|\*\*\*", line):
                fail(f"{where}: Markdown outside the supported subset: {line[:60]!r}")
        if first.startswith("# "):
            if title is not None or len(lines) > 1:
                fail(f"{where}: one '# ' title, on its own, is expected")
            title = first[2:].strip()
        elif first.startswith("## "):
            if len(lines) > 1:
                fail(f"{where}: a heading must be a block of its own")
            text = first[3:].strip()
            body.append(f'<h2 id="{slug(text)}">{md_inline(text, where)}</h2>')
        elif first.startswith("- "):
            if not all(line.startswith("- ") for line in lines):
                fail(f"{where}: a list block may only hold '- ' lines")
            items = "".join(f"<li>{md_inline(line[2:].strip(), where)}</li>" for line in lines)
            body.append(f"<ul>{items}</ul>")
        else:
            text = " ".join(line.strip() for line in lines)
            match = VERSION[lang].match(text)
            if match:
                day, month, year = match.groups()
                if month.lower() not in MONTHS[lang]:
                    fail(f"{where}: unknown month {month!r} in the version line")
                version = datetime.date(int(year), MONTHS[lang].index(month.lower()) + 1, int(day)).isoformat()
                body.append(f'<p class="meta">{md_inline(text, where)}</p>')
            elif text.startswith(("Version", "Версия")):
                fail(f"{where}: can't read the version date in {text[:40]!r}")
            else:
                body.append(f"<p>{md_inline(text, where)}</p>")
    if title is None:
        fail(f"{where}: no '# ' title")
    return title, "\n".join(body), version


# ---------------------------------------------------------------- page template (site.md §2)

def esc(text):
    """Text content."""
    return html.escape(text, quote=False)


def attr(text):
    """An attribute value."""
    return html.escape(text, quote=True)


def inline(text):
    """Copy with `code` spans."""
    return "".join(f"<code>{esc(p[1:-1])}</code>" if i % 2 else esc(p) for i, p in enumerate(re.split(r"(`[^`]*`)", text)))


def page_url(lang, path_en):
    return BASE_URL + ("ru/" if lang == "ru" else "") + path_en


def ld_json(data):
    return ('<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
            + "</script>")


def head(lang, path_en, title, description, rel, css_hash, extra=""):
    t = T[lang]
    url = page_url(lang, path_en)
    alternate = T["ru" if lang == "en" else "en"]["og_locale"]
    banner = f'\n<meta name="apple-itunes-app" content="app-id={APP_ID}">' if RELEASED else ""
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#F3F4F7" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0E1014" media="(prefers-color-scheme: dark)">
<title>{esc(title)}</title>
<meta name="description" content="{attr(description)}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{page_url('en', path_en)}">
<link rel="alternate" hreflang="ru" href="{page_url('ru', path_en)}">
<link rel="alternate" hreflang="x-default" href="{page_url('en', path_en)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Lean Playground">
<meta property="og:title" content="{attr(title)}">
<meta property="og:description" content="{attr(description)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE_URL}assets/og-{lang}.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{attr(t['og_alt'])}">
<meta property="og:locale" content="{t['og_locale']}">
<meta property="og:locale:alternate" content="{alternate}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{attr(title)}">
<meta name="twitter:description" content="{attr(description)}">
<meta name="twitter:image" content="{BASE_URL}assets/og-{lang}.png">
<meta name="twitter:image:alt" content="{attr(t['og_alt'])}">
{icons(rel, css_hash)}{extra}{banner}
</head>"""


def icons(rel, css_hash):
    return f"""<link rel="icon" href="{rel}favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="{rel}assets/icon-32.png" media="(prefers-color-scheme: light)">
<link rel="icon" type="image/png" sizes="32x32" href="{rel}assets/icon-dark-32.png" media="(prefers-color-scheme: dark)">
<link rel="apple-touch-icon" href="{rel}assets/apple-touch-icon.png">
<link rel="stylesheet" href="{rel}assets/site.css?v={css_hash}">"""


def header(lang, rel, home, other_href):
    """`home` is the relative link to the landing of the page's language ("" on the landing itself)."""
    t = T[lang]
    other = "ru" if lang == "en" else "en"
    nav = "".join(f'<li><a href="{home}#{anchor}">{esc(label)}</a></li>' for anchor, label in zip(ANCHORS, t["nav"]))
    return f"""<body>
<a class="skip" href="#main">{esc(t['skip'])}</a>
<header class="site-header">
<div class="container header-inner">
<a class="brand" href="{home or './'}"><img src="{rel}assets/icon-64.png" width="32" height="32" alt="">Lean Playground</a>
<nav class="site-nav" aria-label="{attr(t['nav_label'])}"><ul>{nav}</ul></nav>
<a class="lang-switch" href="{other_href}" hreflang="{other}" lang="{other}">{t['other_name']}</a>
</div>
</header>"""


def footer(lang, home, other_href):
    t = T[lang]
    other = "ru" if lang == "en" else "en"
    dot = '<span aria-hidden="true"> · </span>'
    links = dot.join([f"© {YEAR} Serhii Ziborov"]
                     + [f'<a href="{home}{page}/">{esc(label)}</a>' for page, label in zip(LEGAL_PAGES, t["footer_links"])]
                     + [f'<a href="{STORE_URL}">App Store</a>',
                        f'<a href="{other_href}" hreflang="{other}" lang="{other}">{t["other_name"]}</a>'])
    return f"""<footer class="site-footer">
<div class="container">
<p class="footer-links">{links}</p>
<p>{esc(t['independent'])}<br>{esc(t['open_source'])}</p>
<p>{esc(t['trademarks'])}</p>
</div>
</footer>
</body>
</html>
"""


def store_badge(lang, rel, colour_light, note_id, describe):
    """Apple's badge, unmodified; `colour_light` None means white in both modes, else black/white by scheme."""
    t = T[lang]
    white = f"{rel}assets/badges/appstore-white-{lang}.svg"
    width = badge_width(f"appstore-white-{lang}.svg")
    described = f' aria-describedby="{note_id}"' if describe else ""
    if colour_light is None:
        img = f'<img src="{white}" width="{width}" height="54" alt="{attr(t["badge_alt"])}">'
    else:
        black = f"{rel}assets/badges/appstore-black-{lang}.svg"
        img = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{white}">'
               f'<img src="{black}" width="{badge_width(f"appstore-black-{lang}.svg")}" height="54" '
               f'alt="{attr(t["badge_alt"])}"></picture>')
    return f'<a class="badge-link" href="{STORE_URL}"{described}>{img}</a>'


# ---------------------------------------------------------------- landing (site.md §3)

def landing(lang, data, css_hash):
    t = T[lang]
    rel = "" if lang == "en" else "../"
    other_href = "ru/" if lang == "en" else "../"
    soon = not RELEASED

    def section(anchor, heading, inner, cls="section"):
        return (f'<section id="{anchor}" class="{cls}" aria-labelledby="{anchor}-title">\n<div class="container">\n'
                f'<h2 id="{anchor}-title">{esc(heading)}</h2>\n{inner}\n</div>\n</section>')

    hero_w, hero_h = hero_size(lang)
    chips = "".join(f"<li>{esc(c)}</li>" for c in t["chips"])
    note = f'<p class="note" id="hero-soon">{esc(t["soon"])}</p>' if soon else ""
    hero = f"""<div class="container">
<section class="hero" aria-labelledby="hero-title">
<div class="hero-text">
<p class="eyebrow">{esc(t['eyebrow'])}</p>
<h1 id="hero-title">{esc(t['h1'])}</h1>
<p class="lead">{esc(t['lead'])}</p>
<div class="hero-store">
{store_badge(lang, rel, None, "hero-soon", soon)}
{note}
</div>
<p class="price">{esc(t['price'])}</p>
<p class="hero-more"><a href="#course">{esc(t['see_course'])}&nbsp;<span aria-hidden="true">↓</span></a></p>
<ul class="chips">{chips}</ul>
</div>
<div class="hero-device"><picture><source type="image/webp" srcset="{rel}assets/hero-steps-{lang}.webp"><img src="{rel}assets/hero-steps-{lang}.png" width="{hero_w}" height="{hero_h}" alt="{attr(t['device_alt'])}" fetchpriority="high"></picture></div>
</section>
</div>"""

    shots = "\n".join(
        f'<li><picture><source type="image/webp" srcset="{rel}assets/shots/iphone-{n}-{lang}.webp">'
        f'<img src="{rel}assets/shots/iphone-{n}-{lang}.jpg" width="560" height="1217" alt="{attr(alt)}" loading="lazy">'
        f"</picture></li>" for n, alt in enumerate(t["shots"], 1))
    screens = section("screens", t["screens_h"],
                      f'<ul class="strip" aria-label="{attr(t["strip_label"])}" tabindex="0">\n{shots}\n</ul>')

    features = "\n".join(
        f'<li class="card feature"><span class="pill" aria-hidden="true">{esc(pill)}</span><h3>{esc(h)}</h3>'
        f"<p>{inline(text)}</p></li>" for pill, h, text in t["features"])
    features = section("features", t["features_h"], f'<ul class="features">\n{features}\n</ul>')

    modules = {m["number"]: m for m in data["modules"]}
    columns = []
    for column in (GROUPS[:2], GROUPS[2:]):
        groups = []
        for names, numbers in column:
            rows = "\n".join(
                f'<li><span class="mod-num tint-{MODULE_TINTS[(n - 1) % len(MODULE_TINTS)]}" aria-hidden="true">{n}</span>'
                f'<span class="mod-body"><span class="mod-title">{esc(modules[n]["title"][lang])}</span>'
                f'<span class="mod-summary">{esc(modules[n]["summary"][lang])}</span></span>'
                f'<span class="mod-count">{esc(t["lessons_word"](data["per_module"][n]))}</span></li>'
                for n in numbers)
            name = names[LANGS.index(lang)]
            groups.append(f'<div class="group"><h3>{esc(name)}</h3>\n<ol class="modules card" start="{numbers[0]}">\n'
                          f"{rows}\n</ol></div>")
        columns.append('<div class="course-col">\n' + "\n".join(groups) + "\n</div>")
    course = section("course", t["course_h"], f'<p class="intro">{inline(t["course_intro"])}</p>\n'
                     f'<div class="course-cols">\n' + "\n".join(columns) + "\n</div>")

    labs = "\n".join(
        f'<li class="lab tint-{lab["accent"]}"><p class="label">{esc(t["lab_label"].format(n=lab["order"], m=lab["minutes"]))}</p>'
        f'<h3>{esc(lab["title"][lang])}</h3>'
        f'<p class="lab-value{" small" if len(lab["hero"]["value"]) > 9 else ""}">{esc(lab["hero"]["value"])}</p>'
        f'<p class="lab-sub">{esc(lab["subtitle"][lang])}</p></li>' for lab in data["labs"])
    labs = section("labs", t["labs_h"], f'<p class="intro">{esc(t["labs_intro"])}</p>\n<ul class="labs">\n{labs}\n</ul>')

    facts = "\n".join(f"<li><strong>{esc(label)}</strong> {inline(text)}</li>" for label, text in t["mathlib_facts"])
    code = highlight(MATHLIB_CODE.format(*t["comments"]))
    mathlib = f"""<section id="mathlib" class="section" aria-labelledby="mathlib-title">
<div class="container mathlib-grid">
<div class="mathlib-text">
<h2 id="mathlib-title">{esc(t['mathlib_h'])}</h2>
<p class="lead">{esc(t['mathlib_lead'])}</p>
<ul class="facts">
{facts}
</ul>
<p class="footnote">{esc(t['mathlib_credit'])}</p>
</div>
<figure class="code-figure">
<div class="code-card">
<div class="code-head"><span class="file">Ring.lean</span><span class="proved"><span aria-hidden="true">✓ </span>{esc(t['proved'])}</span></div>
<pre tabindex="0" role="region" aria-label="Ring.lean"><code>{code}</code></pre>
</div>
<figcaption class="footnote">{esc(t['code_caption'])}</figcaption>
</figure>
</div>
</section>"""

    privacy = "\n".join(f'<li class="card"><h3>{esc(h)}</h3><p>{esc(text)}</p></li>' for h, text in t["privacy"])
    privacy = section("privacy", t["privacy_h"], f'<ul class="privacy-grid">\n{privacy}\n</ul>\n'
                      f'<p class="privacy-more"><a href="privacy/">{esc(t["privacy_link"])}</a></p>')

    faq = "\n".join(f"<details><summary><h3>{esc(q)}</h3></summary><p>{esc(a)}</p></details>" for q, a in t["faq"])
    faq = section("faq", t["faq_h"], f'<div class="faq">\n{faq}\n</div>')

    closing_note = f'<p class="note" id="closing-soon">{esc(t["soon"])}</p>' if soon else ""
    closing = f"""<section class="section closing" aria-labelledby="closing-title">
<div class="container">
<h2 id="closing-title">{esc(t['closing_h'])}</h2>
{store_badge(lang, rel, "black", "closing-soon", soon)}
{closing_note}
</div>
</section>"""

    offer = {"@type": "Offer", "price": PRICE, "priceCurrency": CURRENCY, "url": STORE_URL}
    if RELEASED:
        offer["availability"] = "https://schema.org/InStock"
    app = {
        "@context": "https://schema.org", "@type": "MobileApplication", "name": "Lean Playground",
        "description": t["description"], "url": page_url(lang, ""), "installUrl": STORE_URL,
        "image": f"{BASE_URL}assets/icon-512.png",
        "screenshot": [f"{BASE_URL}assets/shots/iphone-{n}-{lang}.jpg" for n in range(1, 7)],
        "operatingSystem": "iOS", "softwareRequirements": "iOS 18.0 or later",
        "applicationCategory": "EducationalApplication", "inLanguage": ["en", "ru"], "isAccessibleForFree": False,
        "offers": offer,
        "author": {"@type": "Person", "name": "Serhii Ziborov"},
        "publisher": {"@type": "Person", "name": "Serhii Ziborov"},
    }
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in t["faq"]]}

    return (head(lang, "", t["title"], t["description"], rel, css_hash, "\n" + ld_json(app) + "\n" + ld_json(faq_ld))
            + "\n" + header(lang, rel, "", other_href)
            + '\n<main id="main">\n' + "\n".join([hero, screens, features, course, labs, mathlib, privacy, faq, closing])
            + "\n</main>\n" + footer(lang, "", other_href))


# ---------------------------------------------------------------- legal pages (site.md §4) and 404

def legal(lang, name, css_hash):
    where = f"Content/Legal/{lang}/{name}.md"
    source = (APP_REPO / where).read_text("utf-8")
    h1, body, version = md_to_html(source, lang, where)
    title, description = T[lang]["legal"][name]
    rel = "../" if lang == "en" else "../../"
    other_href = f"../ru/{name}/" if lang == "en" else f"../../{name}/"
    page = (head(lang, f"{name}/", title, description, rel, css_hash) + "\n" + header(lang, rel, "../", other_href)
            + f'\n<main id="main" class="container">\n<article class="legal">\n<h1>{md_inline(h1, where)}</h1>\n{body}\n'
            "</article>\n</main>\n" + footer(lang, "../", other_href))
    return page, version


def not_found(css_hash):
    """Served by GitHub Pages for any missing path, at any depth, so its links are root-relative (from BASE_URL)."""
    en, ru = NOT_FOUND["en"], NOT_FOUND["ru"]
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="robots" content="noindex">
<title>{esc(NOT_FOUND['title'])}</title>
{icons(BASE_PATH, css_hash)}
</head>
{header("en", BASE_PATH, BASE_PATH, BASE_PATH + "ru/")}
<main id="main" class="container notfound">
<h1><span>{esc(en[0])}</span> <span lang="ru">{esc(ru[0])}</span></h1>
<p>{esc(en[1])} <a href="{BASE_PATH}">{esc(en[2])}</a></p>
<p lang="ru">{esc(ru[1])} <a href="{BASE_PATH}ru/">{esc(ru[2])}</a></p>
</main>
{footer("en", BASE_PATH, BASE_PATH + "ru/")}"""


def sitemap(lastmod):
    urls = []
    for path_en in ("", *(f"{name}/" for name in LEGAL_PAGES)):
        for lang in LANGS:
            alternates = "".join(
                f'\n    <xhtml:link rel="alternate" hreflang="{code}" href="{page_url(target, path_en)}"/>'
                for code, target in (("en", "en"), ("ru", "ru"), ("x-default", "en")))
            urls.append(f"  <url>\n    <loc>{page_url(lang, path_en)}</loc>\n"
                        f"    <lastmod>{lastmod[(lang, path_en)]}</lastmod>{alternates}\n  </url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(urls) + "\n</urlset>\n")


# ---------------------------------------------------------------- build

def check_copy():
    for lang in LANGS:
        t = T[lang]
        pages = [("landing", t["title"], t["description"])] + [(n, *t["legal"][n]) for n in LEGAL_PAGES]
        for name, title, description in pages:
            if len(title) > 60:
                fail(f"{lang} {name}: title is {len(title)} characters")
            if not 120 <= len(description) <= 160:
                fail(f"{lang} {name}: description is {len(description)} characters (120–160)")
        if len(t["faq"]) != 8 or len(t["features"]) != 6 or len(t["shots"]) != 6:
            fail(f"{lang}: the landing needs 8 FAQ items, 6 features and 6 screenshots")


def write(rel_path, text):
    path = ROOT / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main():
    args = sys.argv[1:]
    if any(a not in ("--placeholders",) for a in args):
        fail("usage: build.py [--placeholders]")
    check_copy()
    data = load_data()
    check_images("--placeholders" in args)
    css_hash = hashlib.sha256((ROOT / "assets/site.css").read_bytes()).hexdigest()[:8]
    lastmod = {}
    for lang in LANGS:
        prefix = "ru/" if lang == "ru" else ""
        write(f"{prefix}index.html", landing(lang, data, css_hash))
        lastmod[(lang, "")] = UPDATED
        for name in LEGAL_PAGES:
            page, version = legal(lang, name, css_hash)
            write(f"{prefix}{name}/index.html", page)
            lastmod[(lang, f"{name}/")] = version or UPDATED
    write("404.html", not_found(css_hash))
    write("sitemap.xml", sitemap(lastmod))
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}sitemap.xml\n")
    write(".nojekyll", "")
    host = urllib.parse.urlparse(BASE_URL).hostname
    cname = ROOT / "CNAME"
    if host.endswith("github.io"):
        cname.unlink(missing_ok=True)
    else:
        write("CNAME", host + "\n")
    print(f"built {BASE_URL}: 8 pages, 404.html, sitemap.xml, robots.txt{', CNAME' if cname.exists() else ''}")


if __name__ == "__main__":
    main()
