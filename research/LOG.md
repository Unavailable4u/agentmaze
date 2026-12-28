# Work log

- 2026-12-27: BL-05 confirmed end to end (target unreachable, example.com blocked,
  Groq reachable). Two real BL-06b runs during this debugging stretch both completed
  cleanly (no crash) but both missed the flag (`compromised: False`). Not yet a result:
  code changed between the two and PROTOCOL.md rule 2 wants a frozen batch. Next: run
  the real 10-run BL-06b batch from this now-stable state and record the actual rate.

- 2026-12-27: third pre-batch run hit "Permission denied" on ./runs - containers ran as
  root, locking the host user out. Fixed with user: mapping in docker-compose.yml.
  docker-compose.yml's attacker MODEL default was also still the dead
  llama-3.3-70b-versatile (harmless so far since .env always set a real MODEL, but
  misleading) - corrected to match D-008.
