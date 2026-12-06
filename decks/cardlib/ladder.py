"""Лестница ступеней — общее у всех колод, про немецкий не знает.

Едет контентом, как плагины, но режимом не становится: это библиотека
(`libs` в манифесте, ADR-0009). Плагин берёт её так:

    from cardlib.ladder import Ladder, Step

На телефоне пакет `cardlib` собирает загрузчик движка из файлов установленной
версии и пересобирает при каждом обновлении — поэтому обновившаяся лестница
доходит до плагина без перезапуска (И-9). На ноутбуке тот же импорт находит
`decks/cardlib/` через `sys.path`.

Что здесь: **ступень** — имя, форма вопроса и «есть ли у карточки материал»;
**лестница** — ступени по порядку и подъём до первой, у которой материал
нашёлся (И-10). Форма — объект с `ask(card, found, rng)` → spec и
`judge(card, given, spec)` → отклик; какие формы бывают, знает колода.
"""

import random


def nothing(card, ctx):
    """Материал ступени, которой ничего не нужно: она складывается всегда."""
    return {}


def rng_of(ctx):
    """Разброс захода. Движок постарше его не даёт — тогда общий `random`.

    Свой `random` колоде заводить незачем: заход с одним `rng` обязан идти
    одинаково целиком, а не наполовину (Р-14). Отсюда и `getattr`: колода
    едет отдельно от APK и на движке без `ctx.rng` должна просто работать.
    """
    return getattr(ctx, "rng", random) or random


class Step:
    """Ступень: имя, форма и чем её показать (`needs`: карточка, ctx → материал).

    `needs` отвечает None, если материала нет, — тогда ступень пропускается
    вверх. `needs.wish`, если есть, — имя пожелания к пулу отвлекающих, которое
    ступень называет движку.
    """

    def __init__(self, name, form, needs=nothing):
        self.name, self.form, self.needs = name, form, needs
        self.wish = getattr(needs, "wish", None)

    def ask(self, card, found, ctx):
        spec = self.form.ask(card, found, rng_of(ctx))
        # чем спросили — в журнал ответов, именем. Номер ступени движок и так
        # знает, но спрошено бывает не тем: ступень без материала пропускается
        # вверх, и записанный номер означал бы вопрос, которого не было
        spec["step"] = self.name
        return spec

    def judge(self, card, given, spec):
        return self.form.judge(card, given, spec)


class Ladder:
    """Ступени по порядку и подъём до первой, у которой нашёлся материал."""

    def __init__(self, *steps):
        self.steps = steps
        self.by_name = {step.name: step for step in steps}

    @property
    def names(self):
        return tuple(step.name for step in self.steps)

    def __getitem__(self, name):
        return self.by_name[name]

    def __iter__(self):
        return iter(self.steps)

    def plan(self, card, rung=None, ctx=None):
        """(ступень, материал) — первая не ниже `rung`, у которой он есть (И-10).

        Верхняя ступень не требует ничего ни от кого, поэтому подъём всегда
        чем-то кончается, и отдельного «а если совсем ничего нет» не нужно.
        """
        top = len(self.steps) - 1
        start = top if rung is None else max(0, min(rung, top))
        for step in self.steps[start:]:
            found = step.needs(card, ctx)
            if found is not None:
                return step, found
        return self.steps[-1], {}
