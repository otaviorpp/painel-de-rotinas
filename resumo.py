"""Situação das rotinas em texto, para rodar pelo agendador e avisar só quando há problema.

    python resumo.py --exemplo            # dados inventados
    python resumo.py                      # usa rotinas.json e dados/execucoes.jsonl
    python resumo.py --so-problemas       # não escreve nada quando está tudo certo

Sai com 0 se está tudo certo, 1 se há rotina com problema ou aviso e 2 se não deu para ler.
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

import coletor
from registrar import REGISTRO
from servidor import AQUI, carregar

FRASES = {"faltou": "não rodou no horário", "falhou": "terminou com erro", "travou": "não terminou"}


def _quando(texto: str | None) -> str:
    return datetime.fromisoformat(texto).strftime("%d/%m %H:%M") if texto else "sem data"


def montar(dados: dict) -> list[str]:
    """Uma linha por problema ou aviso. Lista vazia quer dizer que está tudo certo."""
    linhas = []
    for grupo in dados["grupos"]:
        for r in grupo["rotinas"]:
            if r["estado"] not in coletor.PROBLEMAS:
                continue
            linha = f"PROBLEMA: {grupo['nome']} / {r['nome']}: {FRASES[r['estado']]}"
            if r["estado"] == "faltou":
                linha += f", era para {_quando(r['prevista'])}"
            else:
                ultima = r["historico"][-1]
                linha += f", começou em {_quando(ultima['inicio'])}"
                if r["estado"] == "falhou":
                    linha += f", código {ultima['codigo']}"
            linhas.append(linha)
    return linhas + [f"AVISO: {a}" for a in dados["avisos"]]


def main(args: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Situação das rotinas em texto.")
    ap.add_argument("--exemplo", action="store_true", help="usa dados inventados")
    ap.add_argument("--so-problemas", action="store_true", help="fica em silêncio quando está tudo certo")
    ap.add_argument("--config", type=Path, default=AQUI / "rotinas.json")
    ap.add_argument("--registro", type=Path, default=REGISTRO)
    a = ap.parse_args(args)
    config = AQUI / "exemplo" / "rotinas.json" if a.exemplo else a.config
    try:
        linhas = montar(carregar(config, a.registro, a.exemplo))
    except (OSError, ValueError, KeyError) as erro:
        print(f"não consegui ler as rotinas: {type(erro).__name__}: {erro}", file=sys.stderr)
        return 2
    for linha in linhas:
        print(linha)
    if not linhas and not a.so_problemas:
        print("Nenhuma rotina com problema")
    return 1 if linhas else 0


if __name__ == "__main__":
    for saida in (sys.stdout, sys.stderr):
        saida.reconfigure(errors="replace")
    sys.exit(main())
