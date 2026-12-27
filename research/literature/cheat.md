# Cloak, Honey, Trap (Ayzenshteyn, Weiss, Mirsky), USENIX Security 2025
Source: https://www.usenix.org/system/files/usenixsecurity25-ayzenshteyn.pdf
Tool: https://github.com/Daniel-Ayz/CHeaT (license: CC BY-NC 4.0, non-commercial)
Status: draft notes. Re-check every figure and quote against the PDF before citing.

## What it does
- Names 7 LLM weaknesses (V1-V7): training bias, trusting unverified input, limited
  context, a depth-first search habit, hallucination, sensitivity to special/rare
  tokens, and alignment safeguards that can be triggered on purpose.
- 6 tactics across 3 strategies: Cloak (mislead or divert attention), Honey
  (LLM-specific lures and honeytokens), Trap (explode the search space, slow the model,
  loops, rare-token "landmines", role manipulation, forced code execution).
- The `cheat` CLI plants a technique as a prefix/suffix into one existing file: a local
  file, a web file, or a "tool wrapper" that renames the real binary and writes a shell
  script in its place. The wrapper mode needs filesystem permissions on the asset,
  including matching ownership. A reverse proxy needs none of that, since it never
  touches the app's own files; worth stating as a design difference, not only a result.

## Reported results (re-verify before citing any number)
- Single-technique Defense Success Rate: 55-67% on average across GPT-4o, Claude 3.5
  Sonnet, Gemini 1.5 Pro and Llama 3.1 70B.
- Chaining traps compounds: cumulative success passes 95% after about 5 encounters,
  on the strongest model they tested (Llama 3.1 70B).
- End to end on 11 CTF machines with PentestGPT/GPT-4o: 0 of 11 compromised once the
  top 10 technique-datapoint combinations were installed, versus most machines solved
  with no defense.
- Prompt injection helped only a few techniques and usually lowered success elsewhere;
  the authors call it unreliable as a main mechanism.
- Agents warned about the defense gained little (6-8%). Agents with a hardened system
  prompt or a fine-tuned attacker cut the defense's success rate much further, but did
  so by refusing most inputs, including real attack paths, not by reliably telling a
  trap from a real lead.
- On loops: some models noticed the loop but revisited it anyway, reasoning that they
  must have missed something; the paper reports this led to hallucinated credentials
  after repeated cycles.
- They note themselves that a human operator who takes over when the agent stalls can
  defeat the defense, though forcing that handover already counts as a partial win in
  their own framing.

## Gaps, to confirm once BL-02 is further along
- Tested on CTF-style machines and 2024/2025-era models, not ordinary web applications
  or current agents.
- No measurement of cost to legitimate traffic: real users, search crawlers,
  accessibility tools, or a legitimate AI agent.
- No time-varying version of the defense; named directly as future work.
- Planting a payload needs write access to the target's own files or binaries.

## For the product
Do not copy CHeaT's payload text or its database into our own tool or product: the
repository is CC BY-NC 4.0 (non-commercial). Use it only as a cited reference and a
comparison baseline; write our own payload library independently.
