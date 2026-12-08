-- Cost and latency per 1,000 messages: tuned vs base vs teacher. Local cost is CPU time; teacher cost is the platform dry-run price spread over the job's rows (an estimate)
SELECT
    r.model,
    r.model_kind,
    countIf(c.repeat = 0) AS scored_calls,
    round(avg(c.correct), 3) AS accuracy,
    round(1000 * avg(r.usd_per_call), 3) AS usd_per_1k_messages,
    round(1000 * avg(c.latency_ms) / 1000, 1) AS seconds_per_1k_messages,
    round(1000 * avg(c.prompt_tokens + c.completion_tokens)) AS tokens_per_1k_messages
FROM evals.calls AS c
INNER JOIN evals.runs AS r USING (run_id)
WHERE (r.source = 'live' OR r.model_kind = 'platform') AND c.split = 'test'
GROUP BY r.model, r.model_kind
ORDER BY r.model_kind, accuracy DESC
