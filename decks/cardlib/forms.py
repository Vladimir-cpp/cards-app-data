"""Общие формы вопроса: выбор из вариантов и ввод. Про немецкий не знают.

Форма — как спросить и как разобрать ответ (`ask` → spec, `judge` → отклик),
ступень — имя, форма и материал (`cardlib.ladder`). Что стоит в вопросе,
какие варианты и что считать верным, называет колода — функциями, которые
отдаёт форме при создании:

    question(card, found)      -> spec без ввода: hint, prompt, notes, …
    options(card, found, rng)  -> варианты строками, в том порядке, в каком
                                  они встанут на кнопки
    answer(card)               -> верный ответ строкой
    verdict(card, correct, expected) -> отклик движку

`same` — какие ответы считать одним: у артиклей это регистр, у глаголов ещё
и умляуты, набранные как ae/oe/ue/ss.

Вынесены на шаге 7 плана перестройки (docs/refactoring-tasks.md), когда у
форм появился второй потребитель — глаголы. Формы, которые есть только у одной
колоды (обратный выбор и показ у артиклей), остались в её плагине.
"""


def lower(text):
    return text.strip().lower()


# Опечатка — одна правка на слове от пяти букв (TODO, раздел 3 и «Волна 1»):
# дешёвый порог, уточнится по журналу. Короче пяти букв одна правка — это уже
# другое слово (`Hund`/`Mund`), а не промах пальцем.
TYPO_MIN_LENGTH = 5
TYPO_EDITS = 1


def edits(a, b):
    """Сколько правок между строками: вставка, удаление, замена и перестановка
    соседних букв (`ie`/`ei` — промах пальцем, а не две ошибки).

    Расстояние Левенштейна с перестановками (optimal string alignment).
    """
    if a == b:
        return 0
    previous2, previous = None, list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            current[j] = min(previous[j] + 1, current[j - 1] + 1,
                             previous[j - 1] + (ca != cb))
            if (i > 1 and j > 1 and ca == b[j - 2] and a[i - 2] == cb):
                current[j] = min(current[j], previous2[j - 2] + 1)
        previous2, previous = previous, current
    return previous[-1]


def is_typo(given, expected, same=lower):
    """Ответ не тот, но отличается от верного опечаткой.

    Сравнение после `same` — умляут, набранный как `ae`, опечаткой не
    считается, он просто верный. Пустой ответ — не опечатка, а «не знаю».
    """
    given, expected = same(given), same(expected)
    if not given or given == expected or len(expected) < TYPO_MIN_LENGTH:
        return False
    return edits(given, expected) <= TYPO_EDITS


class Choice:
    """Выбор из вариантов. `muted` — один неверный погашен заранее."""

    def __init__(self, question, options, answer, verdict, muted=False,
                 same=lower):
        self.question, self.options = question, options
        self.answer, self.verdict = answer, verdict
        self.muted, self.same = muted, same

    def expected(self, card, spec=None):
        return self.answer(card)

    def ask(self, card, found, rng):
        spec = self.question(card, found)
        options = list(self.options(card, found, rng))
        # колода может положить в input своё (цвета вариантов у артиклей);
        # тип и варианты — дело формы
        input_spec = dict(spec.get("input") or {})
        input_spec.update(type="choices", options=options)
        if self.muted:
            right = self.same(self.answer(card))
            wrong = [option for option in options if self.same(option) != right]
            input_spec["muted"] = [rng.choice(wrong)]
        spec["input"] = input_spec
        return spec

    def judge(self, card, given, spec=None):
        expected = self.answer(card)
        return self.verdict(card, self.same(given) == self.same(expected),
                            expected)


class TypeIn:
    """Ввод с клавиатуры: вспомнить, а не узнать среди вариантов.

    `typos` — отмечать в отклике `"typo": True`, если неверный ответ отличается
    от верного опечаткой (`is_typo`). Ответ всё равно неверный: как с ним
    обходиться, решает движок. Выключено по умолчанию, потому что одна буква
    бывает ровно тем, чему учат: у глаголов `macht`/`machst` и
    `fahrst`/`fährst` — не промах пальцем, а незнание формы.
    """

    def __init__(self, question, answer, verdict, same=lower, typos=False,
                 lang=None):
        self.question, self.answer = question, answer
        self.verdict, self.same = verdict, same
        self.typos = typos
        # на каком языке ответ: движок просит у клавиатуры эту раскладку и
        # для `de` ставит кнопки `ä ö ü ß` над полем. Движок постарше ключа
        # не знает и рисует поле, как раньше
        self.lang = lang

    def expected(self, card, spec=None):
        return self.answer(card)

    def ask(self, card, found, rng):
        spec = self.question(card, found)
        spec["input"] = {"type": "text"}
        if self.lang:
            spec["input"]["lang"] = self.lang
        return spec

    def judge(self, card, given, spec=None):
        expected = self.answer(card)
        correct = self.same(given) == self.same(expected)
        result = self.verdict(card, correct, expected)
        if (self.typos and not correct
                and is_typo(given, expected, self.same)):
            result = dict(result, typo=True)
        return result
