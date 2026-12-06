"""Режим «Артикли»: показывается существительное, надо выбрать der/die/das."""

import inspect
import random

from cardlib.forms import Choice
from cardlib.ladder import Ladder, Step

PLUGIN = "articles"

DECKS = [
    {
        "id": "de-articles",
        "title": "Артикли (der / die / das)",
        "data": "data/de_nouns.csv",
    },
]

# id карточки — `курс:лексема:признак:направление` (tools/cardid.py, Р-10).
# Признака нет: спрашивается род самой лексемы, а не одна из её форм, поэтому
# третий сегмент — `_`. Направление `genus` — то, что реально спрашивается.
COURSE = "de"

# какие задания делает этот плагин: по нему набор решает, вычеркнуто ли
# слово именно отсюда. «Привет» не спрашивают на род, но учат как слово
DIRECTION = "genus"


def id_parts(row):
    """(лексема, признак, направление) — из чего собран id этой строки.

    Лексема берётся ссылкой из колонки `lexeme`, а не из написания: `der See`
    и `die See` пишутся одинаково, а карточки это разные, и развести их можно
    только разными id лексем в data/lexemes.csv.
    """
    return (row.get("lexeme") or "").strip(), None, "genus"


# запасной ключ для CSV без колонки id (чужие таблицы, Google Sheets):
# ссылка на лексему, а не написание — по той же причине
ID_FIELDS = ["lexeme"]

# откуда импортёр берёт лемму, когда чужая таблица ссылок на лексемы не знает
# (tools/import_deck.py). Здесь, а не ключом командной строки: какая колонка
# несёт слово — свойство колоды, и повторять его в каждом запуске значит
# однажды повторить неверно.
LEMMA_FIELD = "noun"
LEXEME_POS = "noun"

ARTICLES = ("der", "die", "das")

# во множественном артикль всегда один, каким бы ни был род. Роль цвета у
# него при этом **своя** (`plural`), а не `die`: в учебной раскладке
# множественное — четвёртая клетка таблицы, жёлтая, и `die Häuser` красным
# сказало бы «женский род», чего про `Haus` не говорят
PLURAL = "die"
PLURAL_ACCENT = "plural"


def make_card(row):
    word = (row.get("noun") or "").strip()
    article = (row.get("article") or "").strip().lower()
    if not word or article not in ARTICLES:
        return None  # битые строки в таблице молча пропускаем
    return {
        "word": word,
        "answer": article,
        "translation": (row.get("translation") or "").strip(),
        "plural": (row.get("plural") or "").strip(),
        "example": (row.get("example") or "").strip(),
        "example_ru": (row.get("example_ru") or "").strip(),
        # пример ступени 2: род в нём закодирован определителем, а не назван
        "oblique": (row.get("oblique") or "").strip(),
        "oblique_ru": (row.get("oblique_ru") or "").strip(),
        "suffix": (row.get("suffix") or "").strip(),
        "suffix_note": (row.get("suffix_note") or "").strip(),
    }


# --- лестница ---------------------------------------------------------------
#
# Ступени зовут **по имени**, а не по номеру. Номер (`card_stats.rung`) лежит в
# базе и означает «где слово сейчас», но в коде он встречается ровно в одном
# месте — кортеже `STEPS`, где ступень стоит на своём месте по порядку. Всё
# остальное зовёт ступень по имени: `ChoiceOfTwo` не переедет, если между ней и
# соседкой вставят третью, а `ArticleStep4` переезжал молча — и переезжал:
# номера 3, 4 и 5 успели означать в трёх файлах шесть разных вещей.
#
# Имена нарочно общие: ступени — механизм, а не свойство артикля. У глаголов
# будут свои, той же формы (опора из данных → выбор с подсказкой → выбор без
# неё), и `ChoiceOfTwo` подойдёт им как есть.
#
# Порядок ступеней — **гипотеза, а не измерение**. Расставлены они по тому,
# сколько подсказки снято, но настоящая сложность видна только по журналу:
# вероятность пройти ступень считается по истории ответов, и порядок должен
# идти из неё (TODO, «Порядок ступеней считается по журналу»). Отсюда же
# требование к журналу: ступень пишется **именем**, а не номером, иначе первая
# же перестановка сделает прошлые записи нечитаемыми.

# NewWords (показ блоком) и ShownWithExample (явный пример с открытым
# артиклем) временно убраны 29.08.2026: первая половина лестницы разом
# сдвигала трудность то вниз, то вверх (после интро — сразу холодный вопрос
# без единой подсказки, а на следующей ступени — целая фраза с открытым
# ответом), и по жалобе с телефона ("сразу перешёл к выбору из трёх, хотя
# надо постепенно с подсказками") это мешало проверить саму лестницу.
# `engine/scheduler.py: INTRO_RUNGS = ()` держит вторую половину отключения —
# без него показ блоком остался бы включён движком независимо от того, что
# тут в STEPS. Возврат — TODO, «Порядок ступеней считается по журналу».
# Сами ступени — `LADDER` ниже, после форм: каждая объявлена в одном месте
# (имя, форма, чем её показать), а `STEPS`, `RUNG`, `TOP_RUNG` и `WANTS`
# выводятся из неё, чтобы движок и тесты видели прежние имена.

# Пожелания к пулу отвлекающих: ступень **называет**, каких слов хочет рядом, и
# сама в прогресс не смотрит. Насколько слово знакомо, знает движок, он же эти
# имена и разбирает (`scheduler.Deck.sample`, `pool.prefer`).
KNOWN = "уверенные"
SHAKY = "шаткие"

# Подсказка обратного выбора. Слово в вопросе не стоит, стоит артикль, и без
# этой строки экран читался бы как «ответьте что-нибудь».
REVERSE_HINT = "какое из них этого рода?"

# Подсказка по суффиксу называет **окончание, но не род**: `-ung → die` было бы
# ответом в той же строке, а «окончание -ung» требует вспомнить правило. Сам
# суффикс и его пояснение приезжают колонками колоды — считаются они на сборке
# (`build` ниже), и врущая подсказка до телефона физически не доезжает.
def _suffix_note(card):
    suffix = (card.get("suffix") or "").strip()
    if not suffix:
        return "", ""
    return f"окончание -{suffix}", (card.get("suffix_note") or "").strip()


def _other_genus(card):
    """Обязательное условие к отвлекающим: у каждого варианта свой род.

    Иначе у вопроса «какое из них das» оказалось бы два верных ответа — не
    задание, а ошибка, которую человек примет на свой счёт.
    """
    def where(other, selected):
        if other["id"] == card["id"]:
            return False
        taken = [card["answer"]] + [chosen["answer"] for chosen in selected]
        return other["answer"] not in taken
    return where


def _knows_wishes(sample):
    """Понимает ли движок имена пожеланий. Спрашивается подписью, не ошибкой.

    Раньше здесь ловился `TypeError` от самого вызова — и ловился заодно любой
    `TypeError` **изнутри** `sample`: битая карточка в колоде выглядела бы как
    старый движок, а ступень молча не складывалась бы у всех слов сразу.
    Отличить одно от другого после факта нечем, а подпись известна до вызова.
    """
    try:
        return "prefer" in inspect.signature(sample).parameters
    except (TypeError, ValueError):
        return False


def _group(card, ctx, wish):
    """Два отвлекающих из колоды под пожелание ступени или None.

    Спрашивает **плагин**, отбирает движок: что такое род, знает только колода,
    насколько слово знакомо — только устройство. Условие `_other_genus`
    жёсткое и не снимается никогда; пожелание — снимается, и вот это здесь
    важно: если движок его снял, значит слов нужного сорта не нашлось, и
    ступень **не сложилась**. Взять что попало и назвать это той же ступенью
    значило бы записать в историю не тот вопрос, который был задан.
    """
    if ctx is None or not _knows_wishes(ctx.sample):
        # движок старше контента: имён пожеланий он ещё не понимает. Тогда
        # ступень просто не складывается — приложение работает, а колода
        # обновится вместе с APK (И-5)
        return None
    others, dropped = ctx.sample(2, like=card, where=_other_genus(card),
                                 prefer=(wish,))
    if len(others) < 2 or wish in dropped:
        return None
    return others


# --- материал ступеней ------------------------------------------------------
#
# Поиск идёт **до** задания, а не внутри него. Ступень выбирается только после
# того, как её материал найден: слово без косвенного примера спрашивается
# формой построже, а не подставленным наугад чужим примером (И-10). None —
# материала нет, ступень пропускается вверх; словарь — нашёлся.

def _oblique_example(card, ctx):
    if card.get("oblique"):
        return {"prop": card["oblique"], "prop_ru": card.get("oblique_ru", "")}
    return None


def _suffix_support(card, ctx):
    prop, prop_ru = _suffix_note(card)
    return {"prop": prop, "prop_ru": prop_ru} if prop else None


def _neighbours(wish):
    def needs(card, ctx):
        others = _group(card, ctx, wish)
        return {"others": others} if others else None
    needs.wish = wish
    return needs


# --- формы вопроса ----------------------------------------------------------
#
# Форма — как спросить и как разобрать ответ. Ступень — имя, форма и чем её
# показать. Раньше это было размазано по `material`, `render` (`if step in
# WANTS`, `muted=… or step == "ChoiceOfTwo"`) и `check`; теперь поведение
# ступени читается в одной строке `LADDER` (план перестройки, шаг 2 —
# docs/refactoring-tasks.md). Формы возвращают те же словари, что и раньше:
# контракт с движком (`spec`, `facade.normalize`) не меняется.

class PickItem:
    """Обратный выбор: дан артикль, выбрать из трёх слов своё."""

    def expected(self, card, spec=None):
        return card["word"]

    def ask(self, card, found, rng):
        return _reverse(card, found["others"], rng)

    def judge(self, card, given, spec):
        result = _judged(card, given == card["word"].lower(), card["word"])
        if not result["correct"] and spec:
            # промах обратного выбора — это два провала, не один: не узнал
            # целевое слово по остатку, **и** приписал чужой род тому, на что
            # нажал. Второе бьёт по карточке отвлекающего — движок допишет его
            # отдельным вызовом `record`, целевая карточка тут ни при чём
            for other in spec.get("distractors") or ():
                if given == other["word"].strip().lower():
                    result["second"] = {"card_id": other["id"], "correct": False}
                    break
        return result


class Show:
    """Показ без вопроса: слово с артиклем, перевод, пример и «понятно»."""

    def ask(self, card, found, rng):
        return _showing(card)


def _articles(card, found, rng):
    # порядок артиклей постоянный: der / die / das стоят на своих местах, и
    # рука привыкает к месту, а не ищет кнопку каждый раз
    return list(ARTICLES)


def _choice(muted=False):
    """Прямой выбор: слово вопросом, артикли вариантами (`cardlib.forms`)."""
    # через lambda: `_forward` и `_judged` объявлены ниже, рядом со своими
    # соседями по разметке, а лестница собирается при импорте
    return Choice(question=lambda card, found: _forward(card, found),
                  options=_articles,
                  answer=lambda card: card["answer"],
                  verdict=lambda *args: _judged(*args), muted=muted)


LADDER = Ladder(
    # косвенный пример: род закодирован определителем
    Step("ShownWithGenderHint", _choice(), needs=_oblique_example),
    # суффикс называет окончание, но не сам род
    Step("ShownWithSuffixHint", _choice(), needs=_suffix_support),
    # дан артикль, выбрать слово; соседи знакомы
    Step("GroupOfKnownWords", PickItem(), needs=_neighbours(KNOWN)),
    # то же, но соседи сами шатаются
    Step("GroupOfShakyWords", PickItem(), needs=_neighbours(SHAKY)),
    # один неверный артикль погашен заранее
    Step("ChoiceOfTwo", _choice(muted=True)),
    # der / die / das — то, чем колода была всегда
    Step("ChoiceOfThree", _choice()),
)
# Форма показа. В лестнице её нет с 29.08.2026 (жалоба: «сразу к выбору из
# трёх, а надо постепенно»); вернуть — строка `Step("NewWords", SHOW)` внизу
# `LADDER` (план перестройки, шаг 6: показ — ступень, исход «видел»)
SHOW = Show()
FORWARD, REVERSE = _choice(), PickItem()

# имена — для движка (`STEPS` он берёт у колоды) и для тестов
STEPS = LADDER.names
RUNG = {name: number for number, name in enumerate(STEPS)}
TOP_RUNG = len(STEPS) - 1
WANTS = {step.name: step.wish for step in LADDER if step.wish}


def plan(card, rung=None, ctx=None):
    """(имя ступени, её материал) — то, чем карточку сейчас спросят.

    Нужен раньше и в других местах, чем `render`: отчёт покрытия считает его
    по всей колоде, а тест — по всем ступеням сразу.
    """
    step, found = LADDER.plan(card, rung, ctx)
    return step.name, found


def render(card, rung=None, ctx=None, **_old):
    """Вопрос по ступени карточки: форму выбирает лестница, не движок.

    `rung` — ступень карточки; движок номер хранит и двигает, но что такое
    «легче» для артикля, знает только здесь. `ctx` — заход глазами задания:
    колода для отвлекающих и след захода. Без него групповые ступени
    пропускаются вверх — подставлять случайное значит врать про задание.

    `easier` и `intro` движок с шага 6 плана перестройки не передаёт: повтор
    после промаха — та же карточка ступенью ниже (`ChoiceOfThree` →
    `ChoiceOfTwo`, где один артикль погашен), показ — ступень с формой `Show`.
    Движок постарше их передаёт — `**_old` принимает и молчит.

    `accents` — **роли**, а не цвета; `options` — строки, а не словари: лишний
    ключ старая сборка не заметит, а другой тип положил бы её насмерть.
    """
    step, found = LADDER.plan(card, rung, ctx)
    return step.ask(card, found, ctx)


def _forward(card, found):
    """Слово вопросом, три артикля вариантами — то, чем колода была всегда.

    `found["prop"]` — опора ступени: косвенный пример или строка про
    окончание. Она стоит **до** ответа, а не в отклике, и в этом вся ступень:
    у `ShownWithGenderHint` род читается из формы определителя, у
    `ShownWithSuffixHint` — из названного окончания. Варианты и погашенный
    неверный ставит форма (`cardlib.forms.Choice`); цвета вариантов — здесь,
    это про род.
    """
    spec = {
        "hint": card["translation"],
        "prompt": card["word"],
        # место слева от слова, которое движок занимает заранее: после ответа
        # туда встанет артикль, и строка не должна от этого сдвинуться. Какой
        # из вариантов шире, знает плагин, а не движок
        "reserve": max(ARTICLES, key=len),
        "input": {"accents": {article: article for article in ARTICLES}},
    }
    if found.get("prop"):
        spec["notes"] = [{"text": found["prop"], "weight": "loud",
                          "detail": found.get("prop_ru", "")}]
    return spec


def _reverse(card, others, rng=random):
    """Обратный выбор: дан артикль, выбрать из трёх слов своё.

    Легче холодного выбора из трёх, потому что решается **исключением**: род
    двух чужих слов вспоминается, и своё остаётся последним. Чем хуже знаешь
    отвлекающих, тем меньше это помогает, — потому пожелание «виденные»
    движок и снимает последним.

    Цвета рода у вариантов нет нарочно: он раскрасил бы ответ прямо на
    кнопках. Роль называется только у артикля в вопросе — он и так дан.
    """
    options = [other["word"] for other in others] + [card["word"]]
    rng.shuffle(options)
    return {
        "hint": REVERSE_HINT,
        "prompt": card["answer"],
        "shown": {"lead": "", "text": card["answer"]},
        "accent": card["answer"],
        "input": {"type": "choices", "options": options},
        # id и слово отвлекающих — не для экрана, а для `check`, куда
        # движок вернёт этот же spec вместе с ответом: неверный выбор здесь
        # значит не только «не узнал целевое», но и «приписал чужой род не
        # тому слову», и второе бьёт по карточке отвлекающего, а не целевой
        "distractors": [{"id": other["id"], "word": other["word"]}
                        for other in others],
    }


def _showing(card):
    """Показ: слово с артиклем, перевод, пример — и «понятно» вместо ответа.

    Это первая встреча со словом (или встреча после провала), и она нарочно
    ничего не проверяет. Пример здесь тот же, что и в отклике на ответ: он не
    разбор, а вторая встреча со словом, и на показе нужен ровно так же.
    """
    spec = {
        "hint": card["translation"],
        "prompt": card["word"],
        "reserve": max(ARTICLES, key=len),
        # слово сразу со своим артиклем и своим цветом: прятать тут нечего
        "shown": {"lead": card["answer"], "text": card["word"]},
        "accent": card["answer"],
        "input": {"type": "ack", "label": "Понятно"},
        "notes": [],
    }
    if card["plural"]:
        spec["notes"].append({"text": f"{PLURAL} {card['plural']}",
                              "accent": PLURAL_ACCENT, "weight": "muted"})
    if card["example"]:
        spec["notes"].append({"text": card["example"], "weight": "loud",
                              "detail": card.get("example_ru", "")})
    return spec


def subject(card):
    """Что стоит на экране правки: слово, как его учат, и что о нём известно.

    Называет плагин, потому что движок не знает, где в карточке слово: у
    артикля предмет правки — `das Haus`, у глагола будет ячейка парадигмы.
    Артикль здесь показан **вместе со словом**, хотя правят перевод: правка
    делается по горячим следам, и человек должен видеть ту же карточку, а не
    её половину.
    """
    return {"title": f"{card['answer']} {card['word']}",
            "accent": card["answer"],
            "note": card["translation"],
            "example": card["example"]}


def check(card, answer, spec=None):
    """Разбор ответа. `feedback` строкой оставлен для старых сборок движка.

    `spec` — тот же словарь, что `render` вернул на экран (движок хранит его
    как есть и отдаёт сюда вместе с ответом). Нужен только обратному выбору:
    без списка отвлекающих (`spec["distractors"]`) неверный клик по чужому
    слову было бы не с чем сверить. Движок постарше вызовет `check` без
    третьего аргумента — отсюда значение по умолчанию, а не обязательный
    параметр.

    Пример показывается **в обоих исходах**. Он не разбор ошибки, а вторая
    встреча со словом: `das Haus` в живой фразе — то, ради чего род и учат, и
    угадавшему это нужно ровно так же. Задержку он стоит; сколько её держать,
    решает движок по тому, что на экране.

    Множественное — только при промахе. Оно про **другую** клетку таблицы, и
    показывать её тому, кто первую только что назвал верно, значит добавлять
    строку на каждую карточку ради случая, когда её никто не читает.
    """
    given = answer.strip().lower()
    # ступень, задавшая вопрос, едет в spec — её форма ответ и разбирает.
    # Угадывать направление по ответу нельзя: слово-вариант, совпавшее с
    # артиклем, разобралось бы как прямой вопрос
    step = LADDER.by_name.get((spec or {}).get("step"))
    if step is not None:
        return step.judge(card, given, spec)
    # spec нет (движок постарше зовёт без него) или ступень колоде незнакома:
    # тогда по-старому — артикль в ответе значит прямой вопрос
    form = FORWARD if given in ARTICLES else REVERSE
    return form.judge(card, given, spec)


def _judged(card, correct, expected):
    """Отклик на ответ, общий у всех форм: что нажать, раскрытие, пример."""
    article, word = card["answer"], card["word"]
    feedback = f"{article} {word}"
    if card["translation"]:
        feedback += f" — {card['translation']}"
    result = {
        "correct": correct,
        # что следовало нажать: на прямом вопросе артикль, на обратном слово
        "answer": expected,
        "accent": article,
        "reveal": {"lead": article, "text": word},
        "feedback": feedback,
        "notes": [],
    }
    if not correct and card["plural"]:
        result["notes"].append({"text": f"{PLURAL} {card['plural']}",
                                "accent": PLURAL_ACCENT, "weight": "muted"})
    if card["example"]:
        # перевод не строкой рядом, а **под нажатием**: на экране он нужен не
        # каждому и не всегда — немецкую фразу сперва читают, — а вторая строка
        # под каждой карточкой стоит всем и всегда
        result["notes"].append({"text": card["example"], "weight": "loud",
                                "detail": card.get("example_ru", "")})
    return result
