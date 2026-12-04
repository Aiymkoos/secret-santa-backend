"""Randomized bipartite matching: every giver and receiver occurs exactly once."""
import secrets


def make_assignments(members: list[int], excluded: set[tuple[int, int]]) -> dict[int, int]:
    if len(members) < 3 or len(set(members)) != len(members):
        raise ValueError("Для жеребьёвки нужно не менее трёх разных участников")
    rng = secrets.SystemRandom()
    candidates = {}
    for giver in members:
        choices = [r for r in members if r != giver and (giver, r) not in excluded]
        rng.shuffle(choices)
        candidates[giver] = choices
    order = list(members)
    rng.shuffle(order)
    receiver_to_giver: dict[int, int] = {}

    def augment(giver: int, visited: set[int]) -> bool:
        for receiver in candidates[giver]:
            if receiver in visited:
                continue
            visited.add(receiver)
            if receiver not in receiver_to_giver or augment(receiver_to_giver[receiver], visited):
                receiver_to_giver[receiver] = giver
                return True
        return False

    for giver in order:
        if not augment(giver, set()):
            raise ValueError("Жеребьёвка невозможна с этими исключениями")
    return {giver: receiver for receiver, giver in receiver_to_giver.items()}
