import json
from fractions import Fraction

import pytest

from algelab import Matrix, Step, add, apply, replay, scale, swap
from algelab.ops import describe

M = Matrix.from_rows([[2, 4, 5], [3, -2, 1]], aug=1)  # aula 02, observação


def test_swap() -> None:
    step = swap(M, 0, 1)
    assert step.matrix == Matrix.from_rows([[3, -2, 1], [2, 4, 5]], aug=1)
    assert (step.op, step.rows, step.factor) == ("swap", (0, 1), None)
    assert step.note == "L1 ↔ L2"


def test_scale_and_add_aula02_observacao() -> None:
    # L2 → (-2)L2 e depois L2 → L2 + 3L1 dão 16x2 = 13.
    s1 = scale(M, 1, -2)
    assert s1.matrix == Matrix.from_rows([[2, 4, 5], [-6, 4, -2]], aug=1)
    assert s1.note == "L2 → (-2)L2"
    s2 = add(s1.matrix, 1, 0, 3, purpose="zera x1")
    assert s2.matrix == Matrix.from_rows([[2, 4, 5], [0, 16, 13]], aug=1)
    assert s2.note == "L2 → L2 + 3L1: zera x1"


@pytest.mark.parametrize(
    ("op", "rows", "factor", "text"),
    [
        ("swap", (1, 2), None, "L2 ↔ L3"),
        ("scale", (2,), Fraction(1, 8), "L3 → (1/8)L3"),
        ("scale", (0,), Fraction(3), "L1 → 3L1"),
        ("add", (3, 0), Fraction(1), "L4 → L4 + L1"),
        ("add", (1, 0), Fraction(-2), "L2 → L2 - 2L1"),
        ("add", (3, 2), Fraction(-29, 8), "L4 → L4 - (29/8)L3"),
    ],
)
def test_describe(op: str, rows: tuple[int, ...], factor: Fraction | None, text: str) -> None:
    assert describe(op, rows, factor) == text  # type: ignore[arg-type]


def test_invalid_operations() -> None:
    with pytest.raises(ValueError):
        swap(M, 0, 0)
    with pytest.raises(ValueError):
        scale(M, 0, 0)
    with pytest.raises(ValueError):
        add(M, 1, 1, 2)
    with pytest.raises(ValueError):
        add(M, 0, 5, 1)


def test_operations_are_pure() -> None:
    before = M
    swap(M, 0, 1)
    scale(M, 0, 2)
    assert before == M == Matrix.from_rows([[2, 4, 5], [3, -2, 1]], aug=1)


def test_step_validation() -> None:
    with pytest.raises(ValueError):
        Step("scale", (0, 1), Fraction(2), None, M, "")
    with pytest.raises(ValueError):
        Step("scale", (0,), Fraction(0), None, M, "")
    with pytest.raises(ValueError):
        Step("swap", (0, 1), Fraction(1), None, M, "")
    with pytest.raises(ValueError):
        Step("add", (0, 1), None, None, M, "")
    with pytest.raises(ValueError):
        Step("add", (0, 7), Fraction(1), None, M, "")
    with pytest.raises(ValueError):
        Step("rot", (0, 1), None, None, M, "")  # type: ignore[arg-type]


def test_step_json_round_trip() -> None:
    step = add(M, 1, 0, Fraction(-3, 2), pivot=(0, 0), purpose="zera")
    data = json.loads(json.dumps(step.to_dict()))
    assert data["factor"] == "-3/2"
    assert data["pivot"] == [0, 0]
    assert Step.from_dict(data) == step


def test_step_from_dict_rejects_bad_payload() -> None:
    data = swap(M, 0, 1).to_dict()
    with pytest.raises(ValueError):
        Step.from_dict({**data, "op": "rot"})
    with pytest.raises(ValueError):
        Step.from_dict({**data, "pivot": [1]})


def test_apply_and_replay() -> None:
    steps = [swap(M, 0, 1)]
    steps.append(scale(steps[-1].matrix, 0, Fraction(1, 3)))
    steps.append(add(steps[-1].matrix, 1, 0, -2))
    assert apply(M, steps[0]) == steps[0].matrix
    assert replay(M, steps) == steps[-1].matrix
