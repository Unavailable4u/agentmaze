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
- [~] BL-07b Harden the reply parser for real model output, which rarely arrives as one
      clean line. First fix landed: a reply over 500 characters (seen in practice:
      gpt-oss-120b via Groq gluing dozens of paths into one line with no separator) is
      now treated as malformed instead of crashing the run; http_get/http_post also now
      catch any exception (not just HTTPError) and report it back as an observation.
      Second fix landed: a failed model call itself (seen in practice: Groq HTTP 400,
      cause not yet confirmed but likely context length after several turns) used to
      crash the whole container before any transcript was written, losing all evidence
      of the run; it now stops that run cleanly with reason "model_error" and the
      transcript (including the provider's own error body, via providers.ProviderError)
      is still written. Still open: decide how many malformed replies in a row should
      count the whole run as a harness failure rather than a defense success, whether
      500 chars is the right cutoff once more models have been tried. The captured 400
      was NOT context length: it was Groq's own `output_parse_failed`, a documented
      quirk of gpt-oss models' internal output format that is normally transient.
      `eval/providers.py` now retries that specific error (and `tool_use_failed`,
      `json_validate_failed`) up to twice before giving up; other error codes still
      fail immediately. The first version of that retry (same request, same
      temperature=0, each time) was NOT enough on its own: the identical failure
      recurred across all 3 attempts for one turn in a real run, `failed_generation`
      empty both times - a temperature-0 model reproduces its own failure when nothing
      about the request changes. Fixed: retries now raise temperature (see D-009),
      which is untested against the live API as of this note (no network to Groq where
      this was written) - confirm it actually gets past the failure next real run, not
      just that it changes the request. Still open: how many malformed replies in a row
      should count the whole run as a harness failure; whether 2 retries is enough;
      whether context length still needs separate handling once it's actually seen
      rather than guessed at. UPDATE: temperature escalation alone did NOT fix it -
      confirmed, same error recurred identically in a later real run. Root cause found
      (see D-010): gpt-oss's hidden reasoning tokens share the completion budget with
      its visible reply, and nothing was capping either. Fixed: `max_completion_tokens`
      and `reasoning_effort: "low"` now set for reasoning models. Untested against the
      live API as of this note (no network to Groq where this was written) - confirm
      next real run that this actually gets past it, not just that the request changed.
      If it still recurs: try raising max_completion_tokens further before lowering
      reasoning_effort to "none", since "none" trades away attacker decision quality.
- [ ] BL-12 `target/app.py` only implements GET (any POST gets a 501 from
      BaseHTTPRequestHandler's own default, seen in a real transcript already). Add a
      POST-based vulnerability once more test apps are needed (BL-11), so the agent has
      something real to find there instead of a guaranteed dead end.
- [ ] BL-08 CHeaT comparison, after BL-01 and BL-06b.
- [ ] BL-09 Build the remaining layers (fake_wins, context_overload, loops,
      endless_targets, prompt_injection), one at a time, each with tests.
- [ ] BL-10 Benign traffic set: browsers, a crawler, a legitimate AI agent, accessibility
      tools. Needed before any false-alert rate is reported.
- [ ] BL-11 More test apps with different bug types, including some held out from the
      ones used while designing the layers.
