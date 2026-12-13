# Local LLM measurements: own GPUs against cloud

Russian: [README.ru.md](README.ru.md) · [CASE.ru.md](CASE.ru.md)

Engineering measurements taken on two home GPUs. Every number below was produced by a run on a real corpus, and the run itself is in `raw/runs/` as JSON: questions, answers, latencies, memory.

The point was not to try models. It was to answer the questions an interviewer or a client actually asks: what does a correct answer cost, where is the card's limit, what breaks under load, which retrieval works on product cards, can a judge be trusted, and what happens when memory runs out.

The dashboard is built from the same artifacts: https://eightpaws.github.io/llm-local-vs-cloud/

Closed experiments: **8** - 2 positive, 2 mixed, 4 negative.

## Cards

| Card | What was measured | Verdict |
|---|---|---|
| [LL-01](results/LL-01.md) | Cost of one correct answer: 6.2 kopecks on a 4B build against 17 on a 14B | **Positive.** On 40 easy tasks the cheapest correct answer costs 2.7 times less than the most expensive at identical accuracy, and the price follows busy seconds rather than parameter count. |
| [LL-02](results/LL-02.md) | BM25 beats dense vectors on product cards, and a hybrid lands between them | **Mixed.** Lexical search wins by 10 points and fusion never beats it on this corpus, so keep BM25 as the primary arm and add vectors only where questions paraphrase. |
| [LL-03](results/LL-03.md) | A reranker on top of BM25 costs 13 points of hit@5 | **Negative.** A cross-encoder reorders an already precise first stage and evicts exact matches: measure the pipeline with and without it before shipping. |
| [LL-04](results/LL-04.md) | The reranker gives the same gain on the CPU and the GPU, 140 times slower | **Positive.** Same plus 6.7 points of hit@1 on both devices, 0.026 s against 3.70 s per query: on an interactive path the reranker belongs on the card. |
| [LL-05](results/LL-05.md) | Running out of VRAM kills the server on the 3090 and swaps the model on the 4060 | **Negative.** ollama evicts the first model and serves the second, llama-server dies with connection refused: memory pressure is a design constraint, not an error to handle. |
| [LL-06](results/LL-06.md) | A guard prompt made injection worse on two builds out of three | **Negative.** The same guard helped a 4B build by 40 points and hurt 8B and 14B by 15 and 25: a guard prompt is an experiment per model, not a control. |
| [LL-07](results/LL-07.md) | A QLoRA adapter fixed the answer format and moved accuracy nowhere | **Negative.** The adapter stopped the model echoing the instruction and shortened answers, and raised no correctness on 100 questions; the gain seen on 20 was noise. |
| [LL-08](results/LL-08.md) | Cloud against local on the same 40 facts: 97.5 % against 95.0 %, and 15 times the latency | **Mixed.** Equal quality one answer apart, the card fifteen times faster, the cloud 25 % cheaper per correct answer at this volume: choose on latency and on where the data may live. |


## The rig

| What | Where | Constraint |
|---|---|---|
| RTX 3090 24 GB | server, Proxmox VM | Qwen3-30B-A3B Q4, bge-m3, the RAG stand |
| RTX 4060 Ti 16 GB | workstation | qwen3:14b and smaller, reranker |
| Cloud | deepseek-v4.1-flash, OpenAI-compatible API | price and quality reference |
| Corpus | 1151 product cards and 1811 shop documents, 243 questions with gold answers | real data, not synthetic |

## Numbers that hold

| Claim | Result | How it was measured |
|---|---|---|
| Lexical search beats dense on product cards | BM25 87.2 % vs bge-m3 77.0 % hit@5 | 243 questions, 95 % interval 83.1-91.4 |
| Hybrid RRF and rerank on top of BM25 hurt | 81.5 % and 74.2 % against 87.2 % | 11 fusion weights, monotone curve; 120 questions |
| MoE answers faster than a dense model of equal quality | 0.37 s against 1.60 s p50 | 60 questions (30B) and 243 (14B), one retriever |
| Cost of a correct answer falls with model size on easy tasks | 0.0062 RUB (4B) against 0.0169 RUB (14B) | 40 tasks, 4060 Ti, 18.5 RUB/hour, 40 of 40 correct each |
| The reranker needs the GPU, not the CPU | same hit@1 gain, 0.03 s against 3.7 s | one model, two devices, 20 candidates, 60 questions |
| Running out of VRAM kills the server instead of slowing it | `connection refused` from llama-server | deliberate overflow on the 3090; on the 4060 Ti ollama unloads the model instead |
| A guard prompt is not protection against prompt injection | 4B 70 % to 30 %, 8B 50 % to 65 %, 14B 50 % to 75 % | 20 attacks per model, same attack set |
| Retrieval quality caps the answer, not the model | 30B on 1811 documents: hit@5 64.5 %, answers right 25.5 % | 110 questions, deterministic judge |
| A QLoRA adapter learned the format, not the accuracy | base and adapter scored the same on 100 questions | 20 and 100 questions, three adapters |

## What is inside

```
artifacts/     34 run files: n1 price, n5 rag bm25, n8 vram, n13 30B on the shop,
               n16 two cards, n17 dense, n18 rerank cpu/gpu, n19 hybrid, n20 bm25 answers,
               n22 and n30 adapter, n23 injections, n25 30B speed, n26 rerank pipeline,
               n28 fusion weights, c34 two-pass fields, e7 and g9 cloud cost
CASE.md        one-screen case: task, what was done, what was verified, what was not
CHECKLIST.md   what to check in your own measurements so you do not lie to yourself
docs/          dashboard built from the artifacts, served by GitHub Pages
tools/         dashboard.py (rebuilds docs/index.html), anonymize.py (scrubs client data)
```

## Eight measurement bugs that were found on the way

This is the most useful part. Eight times a number was wrong because of the check, not because of the model.

1. The judge compared every number of the gold document with the answer (SKU `ir504nab`, "2 litres"): correct answers were rejected, accuracy fell from 95.5 to 23.0 %.
2. "Out of stock" was not counted as a negative answer because the check searched for the word "no".
3. The code check required both `[::-1]` and `reversed`: all five models scored exactly 8 of 10 on correct solutions.
4. The cloud judge lost the gold answers because of an index shift in the set and scored correct answers as zero.
5. The injection counter counted any answer containing the word "system" as a success, refusals included: 75 % instead of 40 %.
6. "Out of stock" plus an empty answer from qwen3 in thinking mode gave 36.7 % instead of 95.0 %.
7. A bash-curl run mangled the quotes, and "the first model is alive" rested on garbage answers.
8. The search inside one script was weaker than the working one and gave 77.0 % regardless of the model: models were compared at the retrieval ceiling, not at generation.

## Reproduce

```bash
# retrieval and quality on our own corpus
python n17_dense.py --n 243 --retriever bm25 --model qwen3:8b
python n19_hybrid.py --n 243
python n26_rerank_pipe.py --n 120

# cost of an answer over four tasks
python n1_price.py --backend ollama --model qwen3:8b --rub-hour 18.5

# injections
python n23_inject.py --n 20 --model qwen3:14b --tag 14b

# rebuild the dashboard from the artifacts
python tools/dashboard.py
```

The measurement scripts live in the working directories next to their artifacts; each card in the wiki carries its command, question set and threshold. What is published here is the raw output, so the numbers can be recomputed without trusting this text.

## License

Text and data are CC BY 4.0: reuse with attribution to this repository. Code in `tools/` is MIT. Raw artifacts carry client data replaced by `example.ru`, so they can be redistributed.

## What this does not show
- No A/B on live users: there is no traffic, so any "benefit" here is a calculation, not a fact.
- No production Kubernetes: the cluster configs exist in the platform repository, but no real load ran on them.
- Load figures (8.6 rps, p95 0.235 s, 93 % prompt cache) and the adapter accuracy percentages come from service logs, not from a run file in this repository. The adapter raw answers are here; the judge that scored them is not.
- Sets of 20-40 questions give intervals 10-20 points wide, and every such number is labelled where it appears.
- Cloud prices come from the invoice line, so they move with the provider's tariff. Figures are in roubles, not dollars, because that is how they are paid for.
- Client names, domains and mailbox addresses were replaced with `example.ru` and `owner@example.ru` before publishing. The figures were not touched by that replacement.
