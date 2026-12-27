# AgentMaze (working name)

A layered deception defense against AI attack agents, built and studied at the same time.

**Question:** Which layers still help on web apps, against current and informed attack agents, and at what cost to real users?

## Run
Python 3.10+, no packages needed.

    python -m unittest discover -s tests -v   # checks
    python -m target.app                      # vulnerable app on 127.0.0.1:8001
    python -m defense.proxy                   # defended entry on 127.0.0.1:8000
    python -m eval.matrix                     # list the experiment setups

Set `SITE_SEED` to a long random secret before starting the proxy.

`target/` is **deliberately vulnerable**. Run it only on your own machine or an isolated VM.

## What works today
| Part | State |
|---|---|
| Vulnerable test app | working |
| Proxy, alert log | working, minimal (GET and POST only) |
| Layer: fake keys (with optional rotation) | first version |
| Fake wins, context overload, loops, endless targets, prompt injection | not built |
| Attack agent runner, CHeaT comparison | not built |

Start at `research/START_HERE.md`.
