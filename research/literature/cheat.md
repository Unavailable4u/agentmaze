# Cloak, Honey, Trap (Ayzenshteyn, Weiss, Mirsky)
Status: AI-seen, not verified by an author. Tool: https://github.com/Daniel-Ayz/CHeaT

- 6 tactics, 15 techniques; most need no prompt injection.
- Tested on PentestGPT, AutoAttacker, PenHeal; end to end on 11 CTF machines (PentestGPT with GPT-4o):
  no successful compromise with the defense on.
- Traps include loops, fake-lead flooding and huge outputs; loops led to hallucinated credentials.
- Prompt-injection framing generally lowered success.
- Defense-aware attackers: context awareness gained little; hardened prompts and fine-tuning beat many traps
  but rejected much benign input.
- Moving target defense is named as future work.

Check while reading: is each claim right, and was any cost to legitimate users measured?
