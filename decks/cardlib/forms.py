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
    """Ввод с клавиатуры: вспомнить, а не узнать среди вариантов."""

    def __init__(self, question, answer, verdict, same=lower):
        self.question, self.answer = question, answer
        self.verdict, self.same = verdict, same

    def expected(self, card, spec=None):
        return self.answer(card)

    def ask(self, card, found, rng):
        spec = self.question(card, found)
        spec["input"] = {"type": "text"}
        return spec

    def judge(self, card, given, spec=None):
        expected = self.answer(card)
        return self.verdict(card, self.same(given) == self.same(expected),
                            expected)
