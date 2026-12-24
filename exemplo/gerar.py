"""Histórico inventado para o modo --exemplo, sempre com um caso de cada problema na tela."""
from __future__ import annotations

import random
from datetime import datetime, timedelta

from agenda import Cron

FALTOU, FALHOU, RODANDO = "backup-fora", "certificados", "teste-vpn"


def gerar(config: dict, agora: datetime) -> dict[str, list[dict]]:
    saida = {}
    for r in (r for g in config["grupos"] for r in g["rotinas"]):
        sorte, cron, lista, quando = random.Random(r["id"]), Cron(r["cron"]), [], agora - timedelta(minutes=10)
        while len(lista) < 14 and (quando := cron.anterior(quando)):
            lista.append({"rotina": r["id"], "inicio": quando, "codigo": 0,
                          "fim": quando + timedelta(seconds=sorte.randint(15, 400))})
            quando -= timedelta(minutes=1)
        lista.reverse()
        if r["id"] == FALTOU:
            lista = [e for e in lista if agora - e["inicio"] > timedelta(hours=26)]
        elif r["id"] == FALHOU:
            lista[-1]["codigo"] = lista[4]["codigo"] = 1
        elif r["id"] == RODANDO:
            lista.append({"rotina": r["id"], "inicio": agora - timedelta(minutes=3), "fim": None, "codigo": None})
        for e in lista:  # nada termina no futuro
            if e["fim"] and e["fim"] > agora:
                e["fim"] = agora
        saida[r["id"]] = lista
    return saida
