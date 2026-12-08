-- Latency p50 / p95 per model and split, from live runs (imported runs have no per-call latency)
SELECT
    r.model,
    c.split,
    count() AS calls,
    round(quantile(0.5)(c.latency_ms), 1) AS p50_ms,
    round(quantile(0.95)(c.latency_ms), 1) AS p95_ms,
    round(max(c.latency_ms), 1) AS max_ms,
    round(avg(c.prompt_tokens), 1) AS avg_prompt_tokens,
    round(avg(c.completion_tokens), 2) AS avg_completion_tokens
FROM evals.calls AS c
INNER JOIN evals.runs AS r USING (run_id)
WHERE c.latency_ms IS NOT NULL
GROUP BY r.model, c.split
ORDER BY r.model, c.split
