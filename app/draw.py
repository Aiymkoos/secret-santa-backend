import random

rng = random.SystemRandom()


def make_assignments(members: list[int], excluded: set[tuple[int, int]]) -> dict[int, int]:
    """Возвращает {даритель: получатель}.

    Каждый дарит ровно одному и получает ровно от одного, себе никто не дарит,
    пары из excluded не встречаются. Задача сводится к поиску совершенного
    паросочетания в двудольном графе (алгоритм Куна), порядок перемешиваем,
    чтобы результат был случайным.
    """
    if len(set(members)) < 3:
        raise ValueError("Для жеребьёвки нужно минимум 3 участника")

    options = {}
    for giver in members:
        options[giver] = [r for r in members if r != giver and (giver, r) not in excluded]
        rng.shuffle(options[giver])

    giver_of = {}  # получатель -> даритель

    def try_assign(giver, seen):
        for receiver in options[giver]:
            if receiver in seen:
                continue
            seen.add(receiver)
            if receiver not in giver_of or try_assign(giver_of[receiver], seen):
                giver_of[receiver] = giver
                return True
        return False

    order = members[:]
    rng.shuffle(order)
    for giver in order:
        if not try_assign(giver, set()):
            raise ValueError("С такими исключениями жеребьёвка невозможна — уберите часть исключений")

    return {giver: receiver for receiver, giver in giver_of.items()}
