"""Compara o que devia ter rodado com o que rodou. Só lê arquivos, nunca grava."""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

from agenda import Cron

ADIANTAMENTO = timedelta(minutes=5)  # execução um pouco antes do horário ainda conta
HISTORICO = 14
PROBLEMAS = ("faltou", "falhou", "travou")


def ler_execucoes(arquivo: Path) -> tuple[dict[str, list[dict]], int]:
    """Junta as linhas de início e fim. Devolve as execuções por rotina e quantas linhas não deu para ler."""
    por_id: dict[str, dict] = {}
    ruins = 0
    if not arquivo.exists():
        return {}, 0
    with arquivo.open(encoding="utf-8", errors="replace") as linhas:
        for linha in linhas:
            if not linha.strip():
                continue
            try:
                r = json.loads(linha)
                if r["evento"] == "inicio":
                    por_id[r["id"]] = {"rotina": r["rotina"], "inicio": datetime.fromisoformat(r["quando"]),
                                       "fim": None, "codigo": None}
                else:
                    por_id[r["id"]].update(fim=datetime.fromisoformat(r["quando"]), codigo=int(r["codigo"]))
            except (ValueError, KeyError, TypeError):
                ruins += 1
    rotinas: dict[str, list[dict]] = {}
    for e in sorted(por_id.values(), key=lambda e: e["inicio"]):
        rotinas.setdefault(e["rotina"], []).append(e)
    return rotinas, ruins


def avaliar(rotina: dict, execucoes: list[dict], agora: datetime) -> dict:
    """Estado de uma rotina: rodando, travou, faltou, falhou, ok ou sem_registro."""
    cron = Cron(rotina["cron"])
    tolerancia = timedelta(minutes=rotina.get("tolerancia_min", 60))
    limite = timedelta(minutes=rotina.get("limite_min", 120))
    ultima = execucoes[-1] if execucoes else None

    cobrado = cron.anterior(agora - tolerancia)  # o último horário que já devia ter acontecido
    if cobrado and rotina.get("desde") and cobrado < datetime.fromisoformat(rotina["desde"]):
        cobrado = None  # rotina criada depois desse horário

    if ultima and ultima["fim"] is None:
        estado = "travou" if agora - ultima["inicio"] > limite else "rodando"
    elif cobrado and (not ultima or ultima["inicio"] < cobrado - ADIANTAMENTO):
        estado = "faltou"
    elif not ultima:
        estado = "sem_registro"
    else:
        estado = "ok" if ultima["codigo"] == 0 else "falhou"

    proxima = cron.proximo(agora)
    return {
        "id": rotina["id"], "nome": rotina["nome"], "faz": rotina.get("faz", ""), "estado": estado,
        "prevista": cobrado.isoformat() if cobrado else None,
        "proxima": proxima.isoformat() if proxima else None,
        "historico": [{"inicio": e["inicio"].isoformat(), "codigo": e["codigo"],
                       "segundos": round((e["fim"] - e["inicio"]).total_seconds()) if e["fim"] else None}
                      for e in execucoes[-HISTORICO:]],
    }


def coletar(config: dict, execucoes: dict[str, list[dict]], agora: datetime, ruins: int = 0) -> dict:
    avisos = [f"{ruins} linha(s) do registro não puderam ser lidas"] if ruins else []
    grupos = []
    for g in config["grupos"]:
        rotinas = []
        for r in g["rotinas"]:
            try:
                rotinas.append(avaliar(r, execucoes.get(r["id"], []), agora))
            except (ValueError, KeyError, TypeError) as erro:  # uma rotina mal configurada não derruba o painel
                avisos.append(f"Rotina {r.get('id', '?')} mal configurada: {erro}")
        grupos.append({"nome": g["nome"], "rotinas": rotinas})
    return {"agora": agora.isoformat(), "titulo": config.get("titulo", "Painel de rotinas"),
            "grupos": grupos, "avisos": avisos,
            "problemas": sum(r["estado"] in PROBLEMAS for g in grupos for r in g["rotinas"])}
