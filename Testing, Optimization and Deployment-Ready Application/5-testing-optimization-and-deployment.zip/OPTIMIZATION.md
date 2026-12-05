# Prompt and Performance Optimization

## Method
1. Keep prompt variants in `prompts/variants.py`.
2. Run `python scripts/prompt_benchmark.py --real --runs 5` on representative topics.
3. Compare valid rate first, then latency, then prompt size. Adopt a variant only if its valid rate is not lower.
4. Record the result below and keep the old variant for rollback.

## Levers
- Explicit rules (distinct options, no 'all of the above', explanation required) usually raise valid rate.
- `response_mime_type=application/json` reduces parse failures.
- Lower temperature (0.2-0.4) improves format consistency.
- Repair retry with the exact validator errors recovers most invalid responses, at the cost of an extra call.
- Cache generated quizzes per concept and notes hash to avoid repeat calls.
- Generate quizzes for several topics concurrently (thread pool) to cut dashboard waiting time.
- Cap notes length sent as source material.

## Results log
| Date | Variant | Valid rate | Avg latency | Notes |
|---|---|---|---|---|
| (fill after a real run) | | | | |

The included mock LLM ignores prompt wording, so mock runs only verify the harness.
