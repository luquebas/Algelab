from typing import Any

from fastapi import APIRouter, HTTPException, status

from app.schemas import LabIn
from app.services.lab import ALGORITHMS, run_lab
from app.services.matrices import parse_matrix

router = APIRouter(prefix="/lab", tags=["lab"])


@router.post("/{algoritmo}")
async def lab(algoritmo: str, data: LabIn) -> dict[str, Any]:
    """Roda o algoritmo e devolve o resultado com cada operação elementar."""
    if algoritmo not in ALGORITHMS:
        disponiveis = ", ".join(sorted(ALGORITHMS))
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            detail=f"Algoritmo desconhecido: {algoritmo}. Disponíveis: {disponiveis}",
        )
    return run_lab(algoritmo, parse_matrix(data.matrix))
