# Scheduled jobs dashboard

[Português](README.md)

Shows which scheduled jobs ran, which failed and, above all, **which never started**.

![Dashboard with three groups of jobs; the external copy did not run on time and the certificate check ended with an error](imagens/painel.png)

A job that fails usually leaves an error somewhere. A job that does not run leaves nothing, and you only notice on the day someone needs the backup. This dashboard compares the expected schedule with what was recorded and points out the difference.

## See it running

[Open the online demo](https://otaviorpp.github.io/painel/), or run it with Python 3.12 and no packages:

```
python servidor.py --exemplo
```

Then open http://localhost:8780/. The data in this mode is made up. The interface is in Portuguese.

## Use it with your own jobs

1. Copy `exemplo/rotinas.json` to `rotinas.json` and describe your jobs.
2. In your scheduler (cron or Windows Task Scheduler), call the command through `registrar.py`:

   ```
   python registrar.py backup-banco -- pg_dump -f banco.sql my_database
   ```

   It records start, end and exit code in `dados/execucoes.jsonl` and returns the same code to the scheduler.
3. Run `python servidor.py`.

To get only the problems as text, for an alert: `python resumo.py --so-problemas`. It exits with code 1 when there is a problem.

## Decisions

- **Read only.** The dashboard never starts, stops or changes a job.
- **This computer only.** It listens on `127.0.0.1` and refuses requests with another host name, so a website open in the browser cannot read the data.
- **One error does not hide the rest.** A badly configured job or an unreadable line becomes a warning on screen.

## Limits

- It does not schedule jobs or send messages by itself.
- It watches a single computer. If that computer is off, missed jobs only show up when it is back.
- The log grows with no automatic cleanup.

## Tests

```
python -m unittest discover -s testes
```

Generic version of a dashboard I use to follow my own automations. Built with AI assistance (Claude Code). [MIT license](LICENSE).
