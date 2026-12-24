"""Painel local. Só atende este computador (127.0.0.1) e só aceita leitura (GET).

    python servidor.py --exemplo     # dados inventados, para conhecer
    python servidor.py               # usa rotinas.json e dados/execucoes.jsonl
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import coletor
from exemplo.gerar import gerar
from registrar import REGISTRO

AQUI = Path(__file__).parent


def carregar(config: Path, registro: Path, exemplo: bool) -> dict:
    agora = datetime.now()
    cfg = json.loads(config.read_text(encoding="utf-8"))
    execucoes, ruins = (gerar(cfg, agora), 0) if exemplo else coletor.ler_execucoes(registro)
    return {**coletor.coletar(cfg, execucoes, agora, ruins), "exemplo": exemplo}


def criar(porta: int, dados) -> ThreadingHTTPServer:
    class Painel(BaseHTTPRequestHandler):
        def do_GET(self):
            real = self.server.server_address[1]
            # recusa outro nome de host: impede que um site aberto no navegador leia o painel (DNS rebinding)
            if self.headers.get("Host") not in (f"localhost:{real}", f"127.0.0.1:{real}"):
                return self.send_error(403)
            if self.path == "/":
                return self._enviar(200, (AQUI / "index.html").read_bytes(), "text/html")
            if self.path == "/dados.json":
                try:
                    return self._enviar(200, json.dumps(dados(), ensure_ascii=False).encode("utf-8"), "application/json")
                except (OSError, ValueError, KeyError) as erro:
                    corpo = json.dumps({"erro": f"{type(erro).__name__}: {erro}"}, ensure_ascii=False)
                    return self._enviar(500, corpo.encode("utf-8"), "application/json")
            return self.send_error(404)

        def _enviar(self, codigo: int, corpo: bytes, tipo: str):
            self.send_response(codigo)
            self.send_header("Content-Type", f"{tipo}; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def log_message(self, *a):
            pass

    class Servidor(ThreadingHTTPServer):
        allow_reuse_address = sys.platform != "win32"  # no Windows, dois painéis abririam na mesma porta

    return Servidor(("127.0.0.1", porta), Painel)


def main() -> None:
    ap = argparse.ArgumentParser(description="Painel local de rotinas agendadas.")
    ap.add_argument("--exemplo", action="store_true", help="mostra dados inventados")
    ap.add_argument("--porta", type=int, default=8780)
    ap.add_argument("--config", type=Path, default=AQUI / "rotinas.json")
    ap.add_argument("--registro", type=Path, default=REGISTRO)
    a = ap.parse_args()
    config = AQUI / "exemplo" / "rotinas.json" if a.exemplo else a.config
    if not config.exists():
        ap.error(f"não achei {config}. Copie exemplo/rotinas.json para rotinas.json ou use --exemplo")
    servidor = criar(a.porta, lambda: carregar(config, a.registro, a.exemplo))
    print(f"Painel em http://localhost:{a.porta}/ (Ctrl+C para sair)", flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
