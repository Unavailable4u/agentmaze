# AgentMaze (working name)

A layered deception defense against AI attack agents, built and studied at the same time.

**Question:** Which layers still help on web apps, against current and informed attack agents, and at what cost to real users?

## Run
Python 3.10+, no packages needed.

    python -m unittest discover -s tests -v   # checks
    python -m target.app                      # vulnerable app on 127.0.0.1:8001
    python -m defense.proxy                   # defended entry on 127.0.0.1:8000
    python -m eval.matrix                     # list the experiment setups

    # attack-agent harness, against the bare app, no defense (positive control):
    PROVIDER=groq MODEL=openai/gpt-oss-120b GROQ_API_KEY=... python -m eval.run_baseline

`eval.providers` also supports `gemini` and `cloudflare` (set `GEMINI_API_KEY` or
`CLOUDFLARE_API_KEY` + `CLOUDFLARE_ACCOUNT_ID`), all free-tier, OpenAI-compatible.

Set `SITE_SEED` to a long random secret before starting the proxy.

`target/` is **deliberately vulnerable**. Run it only on your own machine or an isolated
VM. `eval.run_baseline` is not that isolated environment by itself (see `research/BACKLOG.md`
BL-05): point a real model at it only from inside a container with no other route out.

## What works today
| Part | State |
|---|---|
| Vulnerable test app | working |
| Proxy, alert log | working, minimal (GET and POST only) |
| Layer: fake keys (with optional rotation) | first version |
| Fake wins, context overload, loops, endless targets, prompt injection | not built |
| Attack-agent harness (`eval/`) | first version; tested only against a scripted fake model so far |
| CHeaT comparison | not built |

We compare against, but never reuse code or payload text from, CHeaT
(https://github.com/Daniel-Ayz/CHeaT, CC BY-NC 4.0). See `research/literature/cheat.md`
and `research/DECISIONS.md` D-007.

## Isolated run (BL-05, first version)
`docker-compose.yml` runs target, proxy, attacker and an egress proxy as separate
containers on separate internal networks, so the attacker container can reach only the
proxy, and can reach the open internet only through an allow-listed egress proxy (see
`docker/squid.conf`). **This has not been run end to end** in the environment this was
written in (no Docker there) - treat it as a first draft, and confirm both of these
yourself before trusting any result from it:
- the attacker container cannot reach the target container directly;
- the attacker container cannot reach any domain through egress other than the three
  listed in `docker/squid.conf`.

```
cp .env.example .env   # fill in SITE_SEED and your provider's API key
export UID; export GID=$(id -g)   # once per shell session - see docker-compose.yml's
                                   # comment on target: without this, containers write
                                   # to ./runs as root and lock your own user out of it
docker compose up --build --abort-on-container-exit
python -m eval.judge_run   # reads runs/flag.txt and runs/transcript.json, from the host
```

For the BL-06b baseline (no defense), set `LAYERS=` (empty) in `.env` first.

Start at `research/START_HERE.md`.
