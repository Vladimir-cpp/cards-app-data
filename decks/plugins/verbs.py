"""Режим «Формы глаголов»: показан инфинитив и местоимение, надо ввести форму.

Умляуты можно вводить как ae/oe/ue/ss: "du faehrst" засчитается как "du fährst".

Лестница (шаг 7 плана перестройки, docs/refactoring-tasks.md) — на общих
формах из `cardlib.forms`, тех же, что у артиклей: сначала узнать форму среди
форм того же глагола, потом вспомнить и набрать. Порядок — гипотеза, как и у
артиклей (TODO, «Порядок ступеней считается по журналу»).
"""

from cardlib.forms import Choice, TypeIn
from cardlib.ladder import Ladder, Step

PLUGIN = "verbs"

# id карточки — `курс:лексема:признак:направление` (tools/cardid.py, Р-10).
# Время в признаке выписано, а не подразумевается: появится Präteritum — он
# добавит новые id и не тронет ни одного существующего.
COURSE = "de"

# какие задания делает этот плагин: по нему набор решает, вычеркнуто ли
# слово именно отсюда. «Привет» не спрашивают на род, но учат как слово
DIRECTION = "produce"

TENSE = "praes"  # в колоде пока только презенс; Präteritum придёт колонкой

# местоимение в CSV — это подпись на экране, а в id идёт лицо с числом.
# «sie» и «Sie» сюда не вписаны нарочно: у них форма 3-го лица множественного,
# и решать, одна это карточка или две, надо в тот момент, когда они появятся в
# колоде, — а не задним числом обнаружить, что они склеились.
PERSON = {"ich": "1sg", "du": "2sg", "er": "3sg", "er/sie/es": "3sg",
          "wir": "1pl", "ihr": "2pl"}


# для сборки из словаря нужна обратная карта: у ячейки местоимение одно, хотя
# у местоимения ячейка не одна («er», «sie», «es» — все praes.3sg). Какое из
# них показывать — решение колоды, а не словаря
PRONOUN = {"1sg": "ich", "2sg": "du", "3sg": "er",
           "1pl": "wir", "2pl": "ihr"}


def build(view):
    """Карточки этой колоды из словаря (tools/build_deck.py).

    По карточке на ячейку парадигмы, и только на те ячейки, которые открыты
    набором: на A1 это презенс, а `ginge` подождёт своего уровня.
    """
    for lexeme in view.lexemes:
        row = view.row(lexeme)
        if (row.get("pos") or "").strip() != "verb":
            continue
        translation = view.sense(lexeme)
        for person, pronoun in PRONOUN.items():
            feature = f"{TENSE}.{person}"
            if not view.allows(feature):
                continue
            form = view.form(lexeme, feature)
            if not form:
                continue
            yield {"lexeme": lexeme, "infinitive": (row.get("lemma") or "").strip(),
                   "pronoun": pronoun, "form": form, "translation": translation}


def id_parts(row):
    """(лексема, признак, направление); None — строка на карточку не годится."""
    person = PERSON.get((row.get("pronoun") or "").strip())
    if not person:
        return None
    return (row.get("lexeme") or "").strip(), f"{TENSE}.{person}", "produce"


# запасной ключ для CSV без колонки id: пара «лексема + местоимение».
# Сама форма — это ответ, её правка не должна обнулять прогресс
ID_FIELDS = ["lexeme", "pronoun"]

# откуда импортёр берёт лемму (tools/import_deck.py): у глагола это инфинитив,
# а не форма — формы разных лиц принадлежат одной лексеме
LEMMA_FIELD = "infinitive"
LEXEME_POS = "verb"

DECKS = [
    {
        "id": "de-verbs",
        "title": "Формы глаголов (Präsens)",
        "data": "data/de_verbs.csv",
    },
]


def make_card(row):
    infinitive = (row.get("infinitive") or "").strip()
    pronoun = (row.get("pronoun") or "").strip()
    form = (row.get("form") or "").strip()
    if not infinitive or not pronoun or not form:
        return None
    return {
        "infinitive": infinitive,
        "pronoun": pronoun,
        "form": form,
        "translation": (row.get("translation") or "").strip(),
    }


def _norm(s):
    s = s.strip().lower()
    for umlaut, ascii_ in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        s = s.replace(umlaut, ascii_)
    return s


# --- лестница ---------------------------------------------------------------

def _other_forms(card, ctx):
    """Две другие формы того же глагола — отвлекающие, или None.

    Того же глагола, а не любые: `bist` против `habe` решается по инфинитиву
    в вопросе, а `bist` против `bin` и `ist` — только знанием спряжения.
    Совпавшие формы (`er macht` и `ihr macht`) в одном вопросе не стоят:
    два одинаковых варианта — не задание, а лотерея. Пожеланий к знакомости
    соседей нет (`prefer=()`): выбор идёт среди форм, а не слов, и шаткие
    формы того же глагола — как раз то, что надо различать.
    """
    sample = getattr(ctx, "sample", None)
    if sample is None:
        return None

    def where(other, selected):
        if other["infinitive"] != card["infinitive"]:
            return False
        taken = {_norm(card["form"])} | {_norm(o["form"]) for o in selected}
        return _norm(other["form"]) not in taken

    others, _dropped = sample(2, like=card, where=where, prefer=())
    return {"others": others} if len(others) == 2 else None


def _question(card, found):
    hint = f" — {card['translation']}" if card["translation"] else ""
    return {"prompt": f"{card['infinitive']}{hint}\n{card['pronoun']} ___"}


def _forms(card, found, rng):
    options = [other["form"] for other in found["others"]] + [card["form"]]
    rng.shuffle(options)
    return options


def _answer(card):
    return card["form"]


def _verdict(card, correct, expected):
    return {"correct": correct, "answer": expected,
            "feedback": f"{card['pronoun']} {card['form']}"}


LADDER = Ladder(
    # три формы того же глагола, одна неверная погашена
    Step("ChoiceOfTwo", Choice(_question, _forms, _answer, _verdict,
                               muted=True, same=_norm), needs=_other_forms),
    # три формы, выбрать свою
    Step("ChoiceOfThree", Choice(_question, _forms, _answer, _verdict,
                                 same=_norm), needs=_other_forms),
    # набрать самому — то, чем колода была всегда. Опечаток не прощаем:
    # одна буква у формы глагола — это и есть спряжение (`macht`/`machst`)
    Step("TypeIn", TypeIn(_question, _answer, _verdict, same=_norm,
                          typos=False, lang="de")),
)
STEPS = LADDER.names
TYPE_IN = LADDER["TypeIn"]


def render(card, rung=None, ctx=None, **_old):
    """Вопрос по ступени карточки. `easier`/`intro` движка постарше — в `_old`.

    Карточка, у которой в базе ступени ещё нет именем (вся история глаголов
    до шага 7), стоит на верхней — ввод, как и было: прогресс не обнуляется,
    лестница достаётся новым словам.
    """
    step, found = LADDER.plan(card, rung, ctx)
    return step.ask(card, found, ctx)


def check(card, answer, spec=None):
    """Разбор ответа той формой, что спросила; без spec — как ввод."""
    step = LADDER.by_name.get((spec or {}).get("step"), TYPE_IN)
    return step.judge(card, answer, spec)
