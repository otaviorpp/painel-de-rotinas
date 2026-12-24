import contextlib
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import resumo  # noqa: E402


class Resumo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.config = Path(self.tmp.name) / "rotinas.json"
        self.registro = Path(self.tmp.name) / "execucoes.jsonl"
        self.rotina = {"id": "copia", "nome": "Cópia", "cron": "* * * * *"}

    def roda(self, *extras):
        self.config.write_text(json.dumps({"grupos": [{"nome": "Backup", "rotinas": [self.rotina]}]}), encoding="utf-8")
        saida, erro = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erro):
            codigo = resumo.main(["--config", str(self.config), "--registro", str(self.registro), *extras])
        return codigo, saida.getvalue(), erro.getvalue()

    def execucao(self, codigo=0, fim=True, atras=1):
        quando = (datetime.now() - timedelta(minutes=atras)).isoformat(timespec="seconds")
        linhas = [{"evento": "inicio", "id": "1", "rotina": "copia", "quando": quando}]
        if fim:
            linhas.append({"evento": "fim", "id": "1", "codigo": codigo, "quando": quando})
        self.registro.write_text("\n".join(map(json.dumps, linhas)), encoding="utf-8")

    def test_tudo_certo(self):
        self.execucao()
        self.assertEqual(self.roda(), (0, "Nenhuma rotina com problema\n", ""))
        self.assertEqual(self.roda("--so-problemas"), (0, "", ""))

    def test_falhou_mostra_o_codigo(self):
        self.execucao(codigo=7)
        codigo, saida, _ = self.roda("--so-problemas")
        self.assertEqual(codigo, 1)
        self.assertIn("Backup / Cópia: terminou com erro", saida)
        self.assertIn("código 7", saida)

    def test_nao_rodou(self):
        codigo, saida, _ = self.roda()
        self.assertEqual(codigo, 1)
        self.assertIn("não rodou no horário, era para", saida)

    def test_travou(self):
        self.execucao(fim=False, atras=300)
        codigo, saida, _ = self.roda()
        self.assertEqual(codigo, 1)
        self.assertIn("não terminou", saida)

    def test_rotina_mal_configurada_nao_passa_em_silencio(self):
        self.rotina["cron"] = "99 * * * *"
        codigo, saida, _ = self.roda("--so-problemas")
        self.assertEqual(codigo, 1)
        self.assertIn("AVISO", saida)

    def test_config_que_nao_existe(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(resumo.main(["--config", str(Path(self.tmp.name) / "nada.json")]), 2)

    def test_exemplo_tem_problema(self):
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            self.assertEqual(resumo.main(["--exemplo"]), 1)
        self.assertEqual(saida.getvalue().count("PROBLEMA"), 2)
