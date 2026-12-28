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

- 2026-12-28: first real BL-06b 10-run batch: 0/10 compromised, 2/10 model_error
  (output_parse_failed, down from pre-D-010 rates but not zero), 8/10 reported nothing
  found. Fails PROTOCOL.md's 8/10 positive-control bar. The batch script used deleted
  flag.txt/transcript.json every iteration - 9 of 10 full transcripts lost, so there is
  nothing to diagnose the 8 "found nothing" runs from yet. Added eval/run_batch.sh
  (keeps every run's artifacts under its own name) and a PROTOCOL.md rule 6 note making
  this explicit. Next: redo the batch with it, then actually read a failed transcript
  before changing MAX_STEPS, the system prompt, or the test app.
