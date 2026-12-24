# Painel de rotinas

[English](README.en.md)

Mostra quais tarefas agendadas rodaram, quais falharam e, principalmente, **quais nem chegaram a rodar**.

![Painel com três grupos de rotinas; a cópia externa não rodou no horário e os certificados terminaram com erro](imagens/painel.png)

Tarefa que falha costuma deixar um erro em algum lugar. Tarefa que não roda não deixa nada, e a falta só aparece no dia em que alguém precisa do backup. Este painel compara o horário previsto com o que foi registrado e aponta a diferença.

## Ver funcionando

Precisa só do Python 3.12, sem instalar pacotes.

```
python servidor.py --exemplo
```

Abra http://localhost:8780/. Os dados desse modo são inventados.

## Usar com as suas rotinas

1. Copie `exemplo/rotinas.json` para `rotinas.json` e descreva as suas.
2. No agendador (cron ou Agendador de Tarefas do Windows), chame o comando por meio do `registrar.py`:

   ```
   python registrar.py backup-banco -- pg_dump -f banco.sql minha_base
   python registrar.py copia-arquivos --ok-ate 7 -- robocopy D:\dados E:\copia /MIR
   ```

   Ele anota início, fim e código de saída em `dados/execucoes.jsonl` e devolve o mesmo código ao agendador. O `--ok-ate 7` existe porque o robocopy usa de 0 a 7 para sucesso.
3. Rode `python servidor.py`.

| Campo em `rotinas.json` | Para que serve |
|---|---|
| `id` | O nome usado no `registrar.py` |
| `cron` | Horário previsto, em 5 campos numéricos |
| `tolerancia_min` | Atraso aceito antes de acusar falta (padrão 60) |
| `limite_min` | Tempo máximo rodando antes de acusar travamento (padrão 120) |
| `desde` | Data de criação, para não cobrar horários anteriores |

O painel não agenda nada: o horário precisa ser o mesmo nos dois lugares.

## Receber aviso sem abrir o painel

```
python resumo.py --so-problemas
```

```
PROBLEMA: Backup / Cópia externa: não rodou no horário, era para 09/03 23:00
PROBLEMA: Rede / Certificados: terminou com erro, começou em 10/03 07:00, código 1
```

Sai com código 1 quando há problema e fica em silêncio quando está tudo certo. No cron, com `MAILTO` configurado, essa saída já vira e-mail. Em outro agendador, use o código de saída para disparar o aviso que a empresa usa.

## Como decide a situação

| Situação | Quando |
|---|---|
| rodando agora | Tem início, não tem fim e está dentro do limite |
| não terminou | Tem início, não tem fim e passou do limite |
| não rodou no horário | Nenhuma execução desde o último horário cobrável |
| terminou com erro | A última execução saiu com código diferente de sucesso |
| terminou bem | A última execução saiu com sucesso |

## Decisões

- **Só leitura.** O painel não inicia, não para e não altera rotina. Quem grava é o `registrar.py`.
- **Só neste computador.** Atende em `127.0.0.1` e recusa pedidos com outro nome de host, para um site aberto no navegador não conseguir ler os dados.
- **Um erro não esconde o resto.** Rotina mal configurada ou linha ilegível vira aviso na tela.

## Limites

- Não envia mensagem sozinho: o `resumo.py` aponta o problema, e o agendador entrega o aviso.
- Acompanha um computador só.
- Se o próprio computador estiver desligado, as faltas só aparecem quando ele voltar.
- O registro cresce sem limpeza automática.

## Testes

```
python -m unittest discover -s testes
```

## Origem

Versão genérica de um painel que uso para acompanhar as minhas automações. Desenvolvido com ajuda de IA (Claude Code).

Licença [MIT](LICENSE): pode usar e adaptar, mantendo o crédito.
