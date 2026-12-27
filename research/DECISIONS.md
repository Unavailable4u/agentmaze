# Decisions
- D-001 (accepted): Second paper, separate from MiniLocker.
- D-002 (accepted): Build all of the layers and keep what tests support.
- D-003 (accepted): No attacking back; defend only our own server.
- D-004 (accepted): The encryption idea is a separate note in `ideas/`, outside this paper.
- D-005 (open): Authors, author order and roles.
- D-006 (open): Name, target journal, license.
- D-007 (accepted): CHeaT (https://github.com/Daniel-Ayz/CHeaT) is CC BY-NC 4.0. Use it
  only as a cited reference and comparison baseline. Never copy its payload text or
  database into our own tool, product or payload library.
- D-008 (accepted): default attack-agent model is `openai/gpt-oss-120b` via Groq.
  `llama-3.3-70b-versatile`, used in early drafts, was shut down by Groq on 2026-08-16.
  Record the exact model string and date actually used for BL-06b and every later run
  here, since providers retire models often enough that "the default" will drift again.
- D-009 (accepted): the model call runs at temperature 0, for a reproducible run, EXCEPT
  on a retry after Groq's own output_parse_failed, where temperature is nudged up to
  stop the retry from reproducing the identical failure (confirmed in practice: at
  temperature 0 the same error recurred across all 3 attempts for one turn, with
  `failed_generation` empty both times). This means a run that needed a retry is no
  longer fully reproducible at temperature 0 for that one turn; log whether a run
  retried, and at what temperature, whenever reporting results, not just pass/fail.

