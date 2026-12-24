"""Roda um comando e anota início, fim e código de saída para o painel ler.

    python registrar.py backup-diario -- robocopy D:\\dados E:\\backup /MIR
    python registrar.py backup-diario --ok-ate 7 -- robocopy D:\\dados E:\\backup /MIR

Devolve o mesmo código do comando, para o agendador continuar vendo a falha.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import uuid
from datetime import datetime
from pathlib import Path

REGISTRO = Path(__file__).parent / "dados" / "execucoes.jsonl"


def anotar(arquivo: Path, **campos) -> None:
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    with arquivo.open("a", encoding="utf-8") as f:
        f.write(json.dumps({**campos, "quando": datetime.now().isoformat(timespec="seconds")}, ensure_ascii=False) + "\n")


def rodar(rotina: str, comando: list[str], arquivo: Path, ok_ate: int = 0) -> int:
    ident = uuid.uuid4().hex
    anotar(arquivo, evento="inicio", id=ident, rotina=rotina)
    codigo = 1
    try:
        codigo = subprocess.run(comando).returncode
    except OSError as erro:
        print(f"não consegui rodar o comando: {erro}", file=sys.stderr)
        codigo = 127
    finally:
        anotar(arquivo, evento="fim", id=ident, codigo=0 if 0 <= codigo <= ok_ate else codigo)
    return codigo


def main() -> int:
    args = sys.argv[1:]
    corte = args.index("--") if "--" in args else len(args)
    ap = argparse.ArgumentParser(description="Roda um comando e anota o resultado para o painel.",
                                 usage="registrar.py ROTINA [--ok-ate N] [--registro ARQUIVO] -- COMANDO ...")
    ap.add_argument("rotina")
    ap.add_argument("--ok-ate", type=int, default=0, help="maior código de saída que ainda é sucesso (robocopy usa 7)")
    ap.add_argument("--registro", type=Path, default=REGISTRO)
    a = ap.parse_args(args[:corte])
    comando = args[corte + 1:]
    if not comando:
        ap.error("falta o comando depois de --")
    return rodar(a.rotina, comando, a.registro, a.ok_ate)


if __name__ == "__main__":
    sys.exit(main())
