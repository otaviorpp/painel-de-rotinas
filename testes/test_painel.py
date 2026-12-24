import json
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta
from http.client import HTTPConnection
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import coletor  # noqa: E402
from agenda import Cron  # noqa: E402
from exemplo.gerar import FALHOU, FALTOU, RODANDO, gerar  # noqa: E402
from registrar import rodar  # noqa: E402
from servidor import criar  # noqa: E402

AGORA = datetime(2026, 3, 10, 18, 0)  # terça-feira
D = datetime


class Horarios(unittest.TestCase):
    def confere(self, cron, anterior, proximo):
        self.assertEqual((Cron(cron).anterior(AGORA), Cron(cron).proximo(AGORA)), (anterior, proximo))

    def test_diario(self):
        self.confere("0 13 * * *", D(2026, 3, 10, 13), D(2026, 3, 11, 13))

    def test_passo_dentro_de_faixa(self):
        self.confere("20 1-7/2 * * *", D(2026, 3, 10, 7, 20), D(2026, 3, 11, 1, 20))

    def test_domingo_como_0_e_7(self):
        for d in "07":
            self.confere(f"0 17 * * {d}", D(2026, 3, 8, 17), D(2026, 3, 15, 17))

    def test_mensal(self):
        self.confere("0 9 1 * *", D(2026, 3, 1, 9), D(2026, 4, 1, 9))

    def test_dia_do_mes_ou_da_semana(self):
        self.confere("0 9 9 * 5", D(2026, 3, 9, 9), D(2026, 3, 13, 9))

    def test_horario_exato_conta_como_anterior(self):
        self.confere("0 18 * * *", AGORA, AGORA + timedelta(days=1))

    def test_cron_invalido(self):
        for ruim in ("0 13 * *", "61 * * * *", "0 5-2 * * *", "*/0 * * * *", "x * * * *"):
            with self.subTest(ruim), self.assertRaises(ValueError):
                Cron(ruim)


class Estados(unittest.TestCase):
    def estado(self, *execs, agora=AGORA, **rotina):
        lista = [{"rotina": "r", "inicio": i, "fim": f, "codigo": c} for i, f, c in execs]
        return coletor.avaliar({"id": "r", "nome": "R", "cron": "0 13 * * *", **rotina}, lista, agora)["estado"]

    def test_ok_e_falhou(self):
        i = D(2026, 3, 10, 13)
        self.assertEqual(self.estado((i, i, 0)), "ok")
        self.assertEqual(self.estado((i, i, 3)), "falhou")

    def test_faltou(self):
        ontem = D(2026, 3, 9, 13)
        self.assertEqual(self.estado((ontem, ontem, 0)), "faltou")
        self.assertEqual(self.estado(), "faltou")

    def test_dentro_da_tolerancia_nao_cobra(self):
        ontem = D(2026, 3, 9, 13)
        self.assertEqual(self.estado((ontem, ontem, 0), agora=D(2026, 3, 10, 13, 40)), "ok")

    def test_falta_antiga_nao_some_na_tolerancia_da_proxima(self):
        i = D(2026, 3, 8, 13)
        self.assertEqual(self.estado((i, i, 0), agora=D(2026, 3, 10, 13, 40)), "faltou")

    def test_rodando_e_travou(self):
        self.assertEqual(self.estado((AGORA - timedelta(minutes=5), None, None)), "rodando")
        self.assertEqual(self.estado((AGORA - timedelta(hours=5), None, None)), "travou")

    def test_rotina_nova_nao_e_cobrada(self):
        self.assertEqual(self.estado(desde="2026-03-10T15:00"), "sem_registro")

    def test_configuracao_ruim_vira_aviso(self):
        cfg = {"grupos": [{"nome": "g", "rotinas": [{"id": "a", "nome": "A", "cron": "errado"},
                                                    {"id": "b", "nome": "B", "cron": "0 13 * * *"}]}]}
        d = coletor.coletar(cfg, {}, AGORA)
        self.assertEqual([r["id"] for r in d["grupos"][0]["rotinas"]], ["b"])
        self.assertEqual(len(d["avisos"]), 1)


class Registro(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.arq = Path(pasta.name) / "dados" / "e.jsonl"

    def sair(self, codigo, **k):
        return rodar("r", [sys.executable, "-c", f"raise SystemExit({codigo})"], self.arq, **k)

    def test_guarda_e_devolve_o_codigo(self):
        self.assertEqual((self.sair(0), self.sair(3)), (0, 3))
        execs, ruins = coletor.ler_execucoes(self.arq)
        self.assertEqual(([e["codigo"] for e in execs["r"]], ruins), ([0, 3], 0))

    def test_codigo_de_sucesso_do_robocopy(self):
        self.assertEqual(self.sair(3, ok_ate=7), 3)
        self.assertEqual(coletor.ler_execucoes(self.arq)[0]["r"][0]["codigo"], 0)

    def test_comando_que_nao_existe(self):
        self.assertEqual(rodar("r", ["comando-que-nao-existe-123"], self.arq), 127)
        self.assertEqual(coletor.ler_execucoes(self.arq)[0]["r"][0]["codigo"], 127)

    def test_linha_quebrada_nao_derruba(self):
        self.sair(0)
        with self.arq.open("a", encoding="utf-8") as f:
            f.write('{"evento": "ini\n[]\n')
        execs, ruins = coletor.ler_execucoes(self.arq)
        self.assertEqual((len(execs["r"]), ruins), (1, 2))


class Exemplo(unittest.TestCase):
    def test_mostra_cada_problema_em_qualquer_hora(self):
        cfg = json.loads((RAIZ / "exemplo/rotinas.json").read_text(encoding="utf-8"))
        for h in range(0, 24 * 7):
            agora = AGORA + timedelta(hours=h, minutes=h % 60)
            d = coletor.coletar(cfg, gerar(cfg, agora), agora)
            est = {r["id"]: r["estado"] for g in d["grupos"] for r in g["rotinas"]}
            self.assertEqual((est.pop(FALTOU), est.pop(FALHOU), est.pop(RODANDO)), ("faltou", "falhou", "rodando"), agora)
            self.assertEqual(set(est.values()), {"ok"}, agora)


class Servidor(unittest.TestCase):
    def setUp(self):
        self.srv = criar(0, lambda: {"ok": True})
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def pedir(self, caminho, metodo="GET", host=None):
        porta = self.srv.server_address[1]
        c = HTTPConnection("127.0.0.1", porta, timeout=5)
        self.addCleanup(c.close)
        c.request(metodo, caminho, headers={"Host": host or f"localhost:{porta}"})
        return c.getresponse()

    def test_respostas(self):
        self.assertEqual(json.loads(self.pedir("/dados.json").read()), {"ok": True})
        self.assertEqual(self.pedir("/").status, 200)
        self.assertEqual(self.pedir("/servidor.py").status, 404)

    def test_recusa_outro_host_e_escrita(self):
        self.assertEqual(self.pedir("/dados.json", host="site-qualquer.com").status, 403)
        self.assertEqual(self.pedir("/dados.json", metodo="POST").status, 501)


if __name__ == "__main__":
    unittest.main()
