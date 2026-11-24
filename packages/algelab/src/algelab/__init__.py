"""algelab — Álgebra Linear com aritmética exata e passo a passo.

Fase 1: Gauss, RREF, posto, classificação SPD/SPI/SI, solução paramétrica e inversa.
Fase 6: combinação linear, teste LI/LD, base e dimensão, núcleo e imagem, matriz de uma
transformação linear (e mudança de base) e composição.
"""

from algelab.explain import Stage
from algelab.gauss import EchelonResult, gauss, is_echelon
from algelab.inverse import InverseResult, inverse
from algelab.matrix import Matrix, Scalar, format_fraction, to_fraction
from algelab.ops import add, apply, replay, scale, swap
from algelab.product import ProductResult, multiply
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
from algelab.transformations import (
    CompositionResult,
    KernelImageResult,
    TransformationMatrixResult,
    change_of_basis,
    compose,
    kernel_image,
    transformation_matrix,
)
from algelab.vectors import (
    BasisResult,
    CombinationResult,
    IndependenceResult,
    extract_basis,
    independence,
    linear_combination,
)

__version__ = "0.1.0"

__all__ = [
    "BasisResult",
    "CombinationResult",
    "CompositionResult",
    "EchelonResult",
    "IndependenceResult",
    "InverseResult",
    "KernelImageResult",
    "Matrix",
    "Op",
    "ParametricSolution",
    "ProductResult",
    "RankResult",
    "Scalar",
    "SolveResult",
    "Stage",
    "Step",
    "SystemClassification",
    "SystemKind",
    "TransformationMatrixResult",
    "add",
    "apply",
    "change_of_basis",
    "classify",
    "compose",
    "extract_basis",
    "format_fraction",
    "gauss",
    "independence",
    "inverse",
    "is_echelon",
    "is_rref",
    "jordan",
    "kernel_image",
    "linear_combination",
    "multiply",
    "rank",
    "replay",
    "rref",
    "scale",
    "solve",
    "swap",
    "to_fraction",
    "transformation_matrix",
]
