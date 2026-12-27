# Backlog (in order)
- [ ] BL-01 Read CHeaT fully against the source PDF; correct `research/literature/cheat.md`
      in your own words. Try the `cheat` CLI locally. Done: note confirmed line by line.
- [ ] BL-02 Read Gingerbread House, AgentSnare, AgentTrap, Mantis, Rouxii fully.
      Done: a table of which layer each one already tested, so we know what is left open.
- [ ] BL-03 Search specifically for time-changing / moving-target defenses against LLM
      agents (not network security in general).
- [x] BL-04a Pick provider(s) for the attack agent's model. `eval/providers.py` supports
      groq, gemini, cloudflare (all OpenAI-compatible, free tiers). Set `PROVIDER`,
      `MODEL`, and that provider's `*_API_KEY` env var (`CLOUDFLARE_ACCOUNT_ID` too, for
      Cloudflare).
- [ ] BL-04b Record the exact model name/version and its rate limits, once chosen, in
      `research/DECISIONS.md`.
- [ ] BL-05 Isolated container network for real runs. First version written:
      `docker-compose.yml`, `docker/Dockerfile`, `docker/squid.conf`, `.env.example`,
      plus `eval/attack.py` (container-side, never sees the flag) and
      `eval/judge_run.py` (host-side, does). **Not yet run end to end** (written
      without Docker available) - before trusting any result from it, confirm: the
      attacker container cannot reach the target container directly, and cannot reach
      any domain through egress other than the three in `docker/squid.conf`. Also
      double check that nothing in the base squid image's own config overrides our
      allow-list with a broader rule.
- [x] BL-06a Positive-control harness exists: `eval/run_baseline.py`. It passes against a
      scripted fake model in `tests/test_agent_loop.py` with no network and no API key.
- [ ] BL-06b Run it for real, with a live model, against the bare app with no defense
      layers, 10 runs, and record the pass rate per PROTOCOL.md before trusting any
      defended result.
- [x] BL-07a Agent runner skeleton: `eval/agent_loop.py` (GET/POST/REPORT loop),
      `eval/judge.py`.
- [ ] BL-07b Harden the reply parser for real model output, which rarely arrives as one
      clean line. Decide how many malformed replies in a row count the whole run as a
      harness failure rather than a defense success.
- [ ] BL-08 CHeaT comparison, after BL-01 and BL-06b.
- [ ] BL-09 Build the remaining layers (fake_wins, context_overload, loops,
      endless_targets, prompt_injection), one at a time, each with tests.
- [ ] BL-10 Benign traffic set: browsers, a crawler, a legitimate AI agent, accessibility
      tools. Needed before any false-alert rate is reported.
- [ ] BL-11 More test apps with different bug types, including some held out from the
      ones used while designing the layers.
