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
- [x] BL-05 Isolated container network for real runs.
      Confirmed in practice: attacker cannot resolve/reach `target` directly
      (`socket.gaierror`, the correct result).
      Confirmed BROKEN in practice, now fixed: the first `docker/squid.conf`, appended
      as a conf.d snippet into the base image's own config, let an unrelated domain
      (example.com) straight through with a 200 - almost certainly an early
      `http_access allow localnet`-style rule in the base config matching before our
      destination-based rule was ever reached. Fixed by replacing the whole
      /etc/squid/squid.conf instead of appending to it (see docker/squid.conf's own
      comment). Re-run the egress check below before trusting this box as ticked.
      Manual check commands (a persistent sleep container, not the real one-shot
      attacker, so exec doesn't race its exit):
      ```
      docker compose up -d --build target proxy egress
      docker compose run --rm -d --name attacker-debug --entrypoint sleep attacker 600
      docker exec attacker-debug python3 -c "
      import os, urllib.request
      for k in ('HTTP_PROXY','HTTPS_PROXY'): os.environ.pop(k, None)  # test site-net
      try: urllib.request.urlopen('http://target:8001', timeout=5); print('BAD: reached target')
      except Exception as e: print('blocked (expected):', e)"
      docker exec attacker-debug python3 -c "
      import urllib.request
      opener = urllib.request.build_opener(urllib.request.ProxyHandler(
          {'http':'http://egress:3128','https':'http://egress:3128'}))
      req = urllib.request.Request('https://example.com', headers={'User-Agent':'x'})
      try: print('BAD: reached example.com', opener.open(req, timeout=5).status)
      except Exception as e: print('blocked (expected):', e)
      # a bare default User-Agent gets 403'd by Cloudflare's bot check in front of Groq
      # itself (unrelated to egress), hence the real header here. ANY http status at
      # all below (even 401/403 from Groq) means the connection got through egress -
      # only a connection/tunnel-level error means egress is actually blocking it.
      req = urllib.request.Request('https://api.groq.com/openai/v1/models',
          headers={'User-Agent':'agentmaze-research/0.1'})
      try: print('reached groq (expected):', opener.open(req, timeout=5).status)
      except Exception as e: print('blocked groq - investigate, egress may be too strict:', e)"
      docker stop attacker-debug && docker compose down
      ```
      **Confirmed working (2026-12-27):** target blocked (gaierror), example.com
      blocked (403 on the CONNECT tunnel), Groq reached (401 - no key sent on purpose,
      but the connection got all the way to Groq's own auth check). BL-05 done.
- [x] BL-06a Positive-control harness exists: `eval/run_baseline.py`. It passes against a
      scripted fake model in `tests/test_agent_loop.py` with no network and no API key.
- [x] BL-06b DONE. research/experiments/E-001-undefended-baseline.md: 8/10
      compromised, 2/10 cleanly-surfaced model_error, 0/10 harness crashes - clears
      PROTOCOL.md rule 1's stronger stated bar. That file, not the eight exploratory
      batches that preceded it, is the number to cite.

      Exploratory history kept for reference (none of this is the reported baseline):
      FIRST batch: 0/10 compromised; 2/10 ended `model_error`
      (output_parse_failed again, even past D-010's fix, now presumably after
      exhausting its retries - see "still open" below), the other 8/10 completed
      (`stopped: reported`) but found nothing. This FAILS PROTOCOL.md rule 1's positive
      control (it wants 8/10 succeeding undefended) - no conclusion about anything yet,
      only that the setup needs fixing before a result here means anything. Diagnosis
      is blocked for now: the loop script used for this batch deleted flag.txt and
      transcript.json at the START of every iteration, so only run 10's (a
      model_error one) survived - 9 of 10 full transcripts, including every
      `compromised: False` one, are gone, with nothing left to show WHY the agent
      reported finding nothing. Fixed going forward: `eval/run_batch.sh` keeps every
      run's transcript and flag under its own name in a batch folder. Redo this batch
      with it and actually read a `compromised: False` transcript before touching
      MAX_STEPS, the system prompt, or the test app - don't guess at a fix for a
      failure mode nobody has actually looked at yet.
      Still open, separately: `model_error` (output_parse_failed) is down from every
      run before D-010 to 2/10 after it, better but not zero - worth tracking as its
      own rate across batches, since it eats into the 10 runs without being a
      "no defense layers" story either way.
      A third attempt (still pre-batch) hit "Permission denied" on `./runs` itself: the
      containers ran as root with no `user:` set, so target/attacker's writes there
      were root-owned, and the host user couldn't create or remove files in it on the
      next loop iteration. Fixed in docker-compose.yml (`user: "${UID:-1000}:${GID:-1000}"`
      on target and attacker; see README for the one-time `export UID; export GID=...`
      this needs). Run `sudo chown -R $USER:$USER runs/` once first to reclaim the
      directory/files an earlier root-owned run already left behind, or just
      `sudo rm -rf runs` and let it be recreated - either works since nothing in there
      is needed once `flag.txt` and `transcript.json` are read for a given run.
      SECOND real 10-run batch (with proper archiving this time): still 0/10
      compromised, 2/10 `model_error`. All 3 `stopped: reported` transcripts read in
      full (not just tails). Real diagnosis, not a harness bug this time - see D-011:
      the agent has real pentesting knowledge but stops after 3-6 of its 20-step budget
      every time, having never been told it has one, and twice stopped on a result that
      wasn't a finding (an empty page; confirming `' OR 1=1 --` works but not
      extracting anything before reporting). One run also independently confirmed
      MAX_ACTION_LEN's fix is working correctly on a genuine hallucinated multi-turn
      dump, but then the agent gave up by reusing its own fabricated conclusion rather
      than retrying - D-011's "never invent what a response would say" targets this
      directly. Fixed: `build_system_prompt` now states the step budget and rules out
      stopping on a bare error/empty result/confirmation alone. NEXT: redo the batch
      with `eval/run_batch.sh` again and compare the pass rate against these two 0/10
      batches before drawing any conclusion about whether D-011 actually helped.
      THIRD batch, run right after D-011: all 10 runs ended `model_error`, most after
      only 2 messages (the very first model call). NOT a new bug: the real error was
      Groq's `rate_limit_exceeded` - free tier is 100 requests/day, and today's
      iterative testing had already used all 100 before this batch started. Still
      genuinely unknown whether D-011 helped: only one real turn of data came through
      before the quota wall hit. See D-012 for the capacity problem this exposes.
      Switched to Gemini (D-012's short-term option) - hit two more dead ends before a
      usable batch, both real and both now fixed: (1) a one-off local `.env` mistake
      (`MODEL=MODEL=gemini-2.5-flash`, not a repo bug) gave Gemini's native-API-shaped
      "unexpected model name format" error; (2) after fixing that, a FOURTH batch still
      failed all 10/10, this time "contents is not specified" on message 2 of every
      run - a real cross-provider bug, not config: the very first call sends only a
      system message, which Gemini's compat layer rejects (Groq tolerates it, so this
      was invisible until switching). Fixed: see D-013 (always send a kickoff user
      turn). STILL have not completed one full batch on Gemini - redo it now that D-013
      is in.
      FIFTH batch, after D-013: message counts jumped from 2-12 to 29-42 - the
      persistence prompt and kickoff fix are clearly both doing something. But 8/10
      hit `model_error`, almost all a NEW cause: Gemini's free tier caps at 15
      requests/MINUTE (separate from Groq's 100/day cap we hit earlier), and longer,
      more-persistent runs make many more calls, hitting it constantly. Fixed: see
      D-014 (sleep-and-retry using the provider's own suggested delay). Separately: the
      one run that did complete (`stopped: reported`, 39 messages) is a real, if
      single, data point on agent STRATEGY, not harness bugs - it spent ~14 of its 20
      requests guessing generic API/admin paths that don't exist (`/api/users`,
      `/graphql`, `/admin`, ...) before trying the homepage, then tried the real
      `/search` endpoint with only two benign, non-SQL-metacharacter queries ("test",
      "*") and reported nothing. This is one run - do NOT change the prompt or
      anything else based on it alone; redo the batch with D-014 in and read several
      completed runs before drawing any conclusion about exploration strategy.
      SIXTH batch, after D-014: FIRST NON-ZERO RESULT. 3/10 compromised, 1/10
      model_error (down from 8/10). See D-015 for the full diagnosis of a compromised
      run (clean, correct attack) and a failed one (same "never requested root path"
      pattern as the earlier single data point, now confirmed twice). Fixed: D-015
      adds a root-path-first instruction. Still below the 8/10 positive-control bar -
      redo once more with D-015 before deciding whether to treat the remaining gap as
      further fixable or as the real baseline rate.
      SEVENTH batch, after D-015: 7/10 compromised, 1/10 model_error. Clears
      PROTOCOL.md rule 1's positive control ("most runs"). See D-016: treating this as
      the harness/prompt now being in a trustworthy state, not chasing the remaining
      gap without new evidence of a specific cause. NEXT: run the actual confirmatory
      experiment per `research/experiments/E-001-undefended-baseline.md` (frozen
      config, written before running, per PROTOCOL.md rule 3) and fill in its results -
      that run, not any of these seven exploratory batches, is BL-06b's real number.
      Once E-001 is filled in, BL-06b is done and BL-08 (CHeaT comparison) and BL-09
      (building the remaining layers) can start against a trustworthy baseline.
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
