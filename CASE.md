# One-screen case

## Task

A plant shop: 1811 documents, 1151 product cards. The assistant has to answer from the shop's own data and never invent a price. The hardware is what was there: an RTX 3090 24 GB and an RTX 4060 Ti 16 GB. Cloud was available, but money was counted.

## What was done

1. Built a RAG stand: inference on the 3090 (Qwen3-30B-A3B Q4, llama.cpp), fallback on the 4060 Ti (qwen3:14b), bge-m3 embeddings, bge-reranker-v2-m3 reranker, retrieval over product cards and shop pages.
2. Assembled 243 questions with gold answers and a judge per question type: price, SKU, stock, retelling. The judge was calibrated against a second judge and a human.
3. Ran 34 measurement cards: token and correct-answer cost, retrieval quality, card capacity, behaviour under memory overflow, injections, load survival, rollback.
4. Found and fixed eight measurement bugs along the way, each one inflating or deflating a result by 2 to 20 times.

## Numbers that can be defended

| Claim | Number | Method |
|---|---|---|
| Lexical search beats dense on product cards | 87.2 % against 77.0 % hit@5 | 243 questions, 95 % interval 83.1-91.4, bootstrap |
| Hybrid and rerank on top of BM25 hurt | 81.5 % and 74.2 % against 87.2 % | 11 fusion weights, 120 questions |
| MoE is faster than a dense model of the same quality | 0.37 s against 1.60 s per answer | one retriever, 60 and 243 questions |
| Cost of a correct answer falls with size on easy tasks | 0.0062 RUB (4B) against 0.0169 RUB (14B) | 40 tasks on the 4060 Ti, 18.5 RUB/hour |
| The reranker belongs on the GPU, not the CPU | same gain, 0.03 s against 3.7 s | one model, two devices |
| Running out of memory kills the server, it does not degrade | `connection refused` from llama-server | deliberate VRAM overflow |
| A prompt is not protection against injection | 4B 70 % to 30 % with a guard; 8B and 14B the other way | 20 attacks per model |
| Retrieval, not the model, caps the answer | 30B on 1811 documents: hit@5 64.5 %, answers right 25.5 % | 110 questions |

## How it is verified

- Every result is a JSON file with questions, answers and metrics in `artifacts/`.
- Intervals are computed by bootstrap on 10 000 resamples, not by eye.
- Where a number rests on 20 questions, that is stated next to it: the interval is then plus or minus 10-20 points.
- All eight measurement fixes are written down with the number before and after, so it is visible where a change came from.

## What this does not show, said plainly

- No A/B on live users: there is no traffic, so "benefit" is a calculation, not a fact.
- No production Kubernetes: the cluster configs are written and live in the platform repository, but no real load ran on them.
- No feature store, Spark or Kubeflow: at 2.7 million tokens a day that is extra infrastructure; Airflow and MLflow cover the role.
- No model trained from scratch: a QLoRA adapter learned the answer format (it stopped repeating the system instruction) and shortened answers, but did not raise accuracy above the base on 100 questions. The gain visible on 20 questions turned out to be noise, and it was withdrawn.
