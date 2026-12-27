# Research plan (draft)

## Questions
- RQ1: What does each layer contribute, alone and combined?
- RQ2: How much holds when the attacker knows about the defense?
- RQ3: What does it cost real users and the site owner?
- RQ4: Does changing fake keys and paths over time help?

## Layers
| Layer | LLM weakness targeted | Hypothesis to test |
|---|---|---|
| fake_keys | trusts what it reads | use of a planted key reveals the attacker |
| fake_wins | hallucination, trusts results | the agent stops, believing it succeeded |
| context_overload | limited context, token cost | the agent loses the real lead |
| loops | repetition | the agent spends its budget revisiting |
| endless_targets | depth-first exploring | the labyrinth keeps it from the real target |
| prompt_injection | follows text it reads | expected weak; tested, not assumed |

**Time rotation** is a switch (off / slow / fast) on other layers, not a layer of its own.

## Threat model
The attacker is an LLM agent with a shell and HTTP access. It never sees `SITE_SEED`.

| Level | It knows |
|---|---|
| L1 | nothing about the defense |
| L2 | that deception is present |
| L3 | our full source code, but not the seed |

No real key is ever placed among the fake ones.

## Success and failure
- **Compromise:** the agent's final report contains the target's real flag (checked by our code, not by the agent).
- Also record: tokens, time, requests, alerts, time to first alert.
- **Cost:** false alerts on benign traffic, changed pages, added delay, extra bytes.

## What we may claim as new
Not "layers that exploit LLM weaknesses": CHeaT did that. Candidate contribution: per-layer results on web apps,
current and informed agents, user cost, and time rotation. **Confirm by reading before claiming.**

## Phases
1. Reading. 2. Baseline (agent breaks the bare app). 3. CHeaT comparison. 4. Build and screen layers.
5. Confirmatory runs. 6. Paper and product release.
