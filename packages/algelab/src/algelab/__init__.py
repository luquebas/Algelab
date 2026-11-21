"""algelab — Álgebra Linear com aritmética exata e passo a passo.

Fase 1: Gauss, RREF, posto, classificação SPD/SPI/SI, solução paramétrica e inversa.
"""

from algelab.gauss import EchelonResult, gauss, is_echelon
from algelab.inverse import InverseResult, inverse
from algelab.matrix import Matrix, Scalar, format_fraction, to_fraction
from algelab.ops import add, apply, replay, scale, swap
from algelab.rank import RankResult, rank
from algelab.rref import is_rref, jordan, rref
from algelab.steps import Op, Step
from algelab.systems import (
    ParametricSolution,
    SolveResult,
    SystemClassification,
    SystemKind,
    classify,
    solve,
)

__version__ = "0.1.0"

__all__ = [
    "EchelonResult",
    "InverseResult",
    "Matrix",
    "Op",
    "ParametricSolution",
    "RankResult",
    "Scalar",
    "SolveResult",
    "Step",
    "SystemClassification",
    "SystemKind",
    "add",
    "apply",
    "classify",
    "format_fraction",
    "gauss",
    "inverse",
    "is_echelon",
    "is_rref",
    "jordan",
    "rank",
    "replay",
    "rref",
    "scale",
    "solve",
    "swap",
    "to_fraction",
]
