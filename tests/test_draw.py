import pytest

from app.draw import make_assignments


def check(result, members, excluded):
    assert sorted(result) == sorted(members)            # каждый дарит
    assert sorted(result.values()) == sorted(members)   # каждый получает ровно один подарок
    for giver, receiver in result.items():
        assert giver != receiver
        assert (giver, receiver) not in excluded


@pytest.mark.parametrize("size", [3, 4, 6, 10, 50])
def test_everyone_gives_and_receives_once(size):
    members = list(range(1, size + 1))
    for _ in range(20):
        check(make_assignments(members, set()), members, set())


def test_exclusions_are_respected():
    members = [1, 2, 3, 4, 5, 6]
    excluded = {(1, 2), (2, 1), (3, 4), (4, 3), (5, 6)}  # две семьи + одно одностороннее
    for _ in range(50):
        check(make_assignments(members, excluded), members, excluded)


def test_result_is_random():
    results = {tuple(sorted(make_assignments([1, 2, 3, 4, 5], set()).items())) for _ in range(100)}
    assert len(results) > 1


def test_too_few_members():
    with pytest.raises(ValueError, match="draw_too_few"):
        make_assignments([1, 2], set())


def test_impossible_with_exclusions():
    # первому некому дарить
    with pytest.raises(ValueError, match="draw_impossible"):
        make_assignments([1, 2, 3], {(1, 2), (1, 3)})
    # никто не может дарить третьему
    with pytest.raises(ValueError, match="draw_impossible"):
        make_assignments([1, 2, 3, 4], {(1, 3), (2, 3), (4, 3)})
