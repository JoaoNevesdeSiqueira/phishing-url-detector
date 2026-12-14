"""Local defensive triage. URLs are never fetched or returned."""

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from .features import NAMES, extract
from .scoring import score

ROOT = Path(__file__).resolve().parents[1]
MODEL = json.loads((ROOT / "model/forest.json").read_text())
if MODEL["features"] != list(NAMES):
    raise RuntimeError("Feature schema mismatch")
app = FastAPI(
    title="Triagem de URLs",
    version="1.0.0",
    description="Análise lexical local. Não envie dados pessoais ou credenciais.",
)
MESSAGES = dict(
    zip(
        NAMES,
        [
            "Tamanho da URL",
            "Tamanho do host",
            "Níveis de subdomínio",
            "Host numérico",
            "Presença de arroba",
            "Hífens no host",
            "Tamanho da extensão do domínio",
            "Entropia dos caracteres",
            "Termos sensíveis",
            "Domínio em punycode",
            "Quantidade de dígitos",
            "Segmentos do caminho",
            "Tamanho da consulta",
            "Sinais de porcentagem",
        ],
        strict=True,
    )
)


class Address(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str = Field(min_length=1, max_length=4096, examples=["https://example.org/"])


class Reason(BaseModel):
    feature: str
    description: str
    contribution: float


class Analysis(BaseModel):
    score: float
    review: bool
    threshold: float
    reasons: list[Reason]


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(
        {"detail": "Informe apenas o campo url com até 4096 caracteres."},
        status_code=422,
    )


@app.get("/", include_in_schema=False)
def demo():
    return FileResponse(ROOT / "web/index.html")


@app.get("/health")
def health():
    return {"status": "ok", "version": app.version}


@app.post("/analyze", response_model=Analysis)
def analyze(body: Address):
    try:
        _, values = extract(body.url)
    except ValueError:
        raise HTTPException(status_code=422, detail="URL HTTP(S) inválida.") from None
    result, _, changes = score(MODEL["trees"], values)
    main = sorted(
        zip(NAMES, changes, strict=True), key=lambda item: abs(item[1]), reverse=True
    )[:3]
    return Analysis(
        score=result,
        review=result >= 0.5,
        threshold=0.5,
        reasons=[
            Reason(
                feature=name, description=MESSAGES[name], contribution=round(delta, 6)
            )
            for name, delta in main
        ],
    )
