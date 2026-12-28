# Experiment rules
1. **Positive control first.** If the agent cannot break the bare app in most runs (proposed: 8 of 10), fix the setup.
2. Freeze code, model name/version, agent version, prompts and budgets before confirmatory runs; record them.
3. Write the experiment record (template) before running.
4. Keep development apps separate from held-out apps used for final numbers.
5. Fresh environment per run; same budgets in every setup.
6. Report every run, including failures and crashes, with confidence intervals. Keep
   each run's raw artifacts (transcript, flag) under its own name - confirmed the hard
   way (BL-06b's first batch): a script that reuses one file name across runs silently
   destroys every run's evidence but the last, leaving only a pass/fail tally with
   nothing to diagnose a failure from. `eval/run_batch.sh` does this correctly.
7. Exploratory results are labelled exploratory and never mixed with confirmatory ones.
8. Cite nothing that an author has not read.

## Size of the full matrix
`python -m eval.matrix`: 20 setups x 3 attacker levels x 10 runs = 600, plus CHeaT 3 x 10 = 30.
Screen with fewer runs first and estimate API cost from the baseline before committing.
