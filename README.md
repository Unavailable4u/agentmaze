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
    PROVIDER=groq MODEL=llama-3.3-70b-versatile GROQ_API_KEY=... python -m eval.run_baseline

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

Start at `research/START_HERE.md`.
