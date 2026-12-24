"""Leitura de horários no formato cron (minuto, hora, dia, mês, dia da semana), no fuso do computador."""
from __future__ import annotations

from datetime import date, datetime, timedelta

LIMITES = [(0, 59), (0, 23), (1, 31), (1, 12), (0, 7)]
MAX_DIAS = 366


def _campo(texto: str, menor: int, maior: int) -> set[int]:
    valores: set[int] = set()
    for parte in texto.split(","):
        base, _, passo = parte.partition("/")
        if base == "*":
            inicio, fim = menor, maior
        elif "-" in base:
            inicio, fim = (int(x) for x in base.split("-"))
        else:
            inicio = int(base)
            fim = maior if passo else inicio
        salto = int(passo) if passo else 1
        if not (menor <= inicio <= fim <= maior) or salto < 1:
            raise ValueError(f"campo cron fora do limite: {texto!r}")
        valores |= set(range(inicio, fim + 1, salto))
    return valores


class Cron:
    def __init__(self, texto: str):
        campos = texto.split()
        if len(campos) != 5:
            raise ValueError(f"cron precisa de 5 campos: {texto!r}")
        minutos, horas, self.dias, self.meses, semana = (
            _campo(c, *limite) for c, limite in zip(campos, LIMITES))
        self.semana = {d % 7 for d in semana}  # 0 e 7 são domingo
        self.horarios = sorted((h, m) for h in horas for m in minutos)
        self.dia_livre, self.semana_livre = campos[2] == "*", campos[4] == "*"

    def _vale(self, d: date) -> bool:
        if d.month not in self.meses:
            return False
        no_dia, na_semana = d.day in self.dias, (d.weekday() + 1) % 7 in self.semana
        if self.dia_livre or self.semana_livre:
            return no_dia and na_semana
        return no_dia or na_semana  # regra do cron: com os dois preenchidos, basta um

    def anterior(self, momento: datetime) -> datetime | None:
        """Último horário previsto até o momento, inclusive."""
        for i in range(MAX_DIAS + 1):
            dia = momento - timedelta(days=i)
            if self._vale(dia.date()):
                for h, m in reversed(self.horarios):
                    quando = dia.replace(hour=h, minute=m, second=0, microsecond=0)
                    if quando <= momento:
                        return quando
        return None

    def proximo(self, momento: datetime) -> datetime | None:
        """Primeiro horário previsto depois do momento."""
        for i in range(MAX_DIAS + 1):
            dia = momento + timedelta(days=i)
            if self._vale(dia.date()):
                for h, m in self.horarios:
                    quando = dia.replace(hour=h, minute=m, second=0, microsecond=0)
                    if quando > momento:
                        return quando
        return None
