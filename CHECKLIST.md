# Checklist: how not to lie in a measurement

Written from my own mistakes. Every line here once cost a wrong number in a report.

## Before the run

- [ ] The question set is frozen and does not change between compared runs.
- [ ] Gold answers live in the same file as the questions, or the link by id is unambiguous (an index shift is the most common cause of sudden zeros).
- [ ] It is clear what counts as a correct answer: an exact value, a card field or a rubric. For numbers and SKUs, exact only.
- [ ] The judge is checked by hand on 3-5 answers before the full run.
- [ ] The model's thinking mode is disabled explicitly (`think: false` or `chat_template_kwargs`), otherwise answers come back empty when the token limit bites.
- [ ] It is decided what counts as an error: empty answer, refusal, cut off by length.

## During the run

- [ ] Not only metrics are written, but answers too: without them nothing can be rechecked.
- [ ] Everything that produced the number is recorded: model name, quant, context, number of slots, temperature.
- [ ] Every tenth question is read by eye as the run goes, not afterwards.
- [ ] The model is not reloaded in the middle of a run (it moves the latencies): verify the watchdog will not stop the service.
- [ ] Load from other jobs on the same device is either absent or written into the report.

## After the run

- [ ] Intervals are recomputed: on 20 questions that is plus or minus 10-20 points, and it is written next to the number.
- [ ] It is verified that the check does not confuse a refusal with a correct answer, or the other way round.
- [ ] If the result surprised, the measurement is checked first, the conclusion second.
- [ ] The old number and the reason it was replaced are kept (an artifact is never overwritten).
- [ ] The report says what measured it: word overlap, card fields, a human, or an LLM judge.

## Red flags already seen

| Symptom | What it usually means |
|---|---|
| Exactly the same accuracy across different models | bound by retrieval or by the check, not by the model |
| Zero correct on easy questions | gold answers did not load (numbering, format) |
| Empty answer but tokens counted | the model went into thinking mode |
| Sharp rise in successful attacks after adding a guard | the counter counts a mention of a word, refusal included |
| Exactly 8 of 10 on code for every model | the check demands an extra match in the solution |
| "The first model is alive" after loading the second | measured through a broken shell, answers were garbage |
