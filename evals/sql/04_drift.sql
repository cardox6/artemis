-- Drift: the same model file on the same rows, in different runs or repeats. Any change is nondeterminism or an environment change
WITH calls AS (
    SELECT r.model_sha256 AS sha, r.model, c.split, c.run_id, c.repeat, c.row_id, c.pred
    FROM evals.calls AS c
    INNER JOIN evals.runs AS r USING (run_id)
    WHERE r.model_sha256 != ''
)
SELECT
    a.model,
    a.split,
    concat(a.run_id, ' #', toString(a.repeat)) AS run_a,
    concat(b.run_id, ' #', toString(b.repeat)) AS run_b,
    count() AS rows_compared,
    countIf(a.pred != b.pred) AS labels_changed
FROM calls AS a
INNER JOIN calls AS b ON a.sha = b.sha AND a.split = b.split AND a.row_id = b.row_id
WHERE (a.run_id, a.repeat) < (b.run_id, b.repeat)
GROUP BY a.model, a.split, run_a, run_b
ORDER BY a.model, a.split, run_a, run_b
