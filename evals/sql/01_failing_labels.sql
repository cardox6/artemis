-- Which labels fail most: error rate per gold label for the tuned students, and what they are mistaken for
SELECT
    r.model,
    c.split,
    c.gold,
    count() AS rows,
    countIf(c.correct = 0) AS errors,
    round(errors / rows, 3) AS error_rate,
    arrayStringConcat(arrayMap(x -> concat(x.1, ' x', toString(x.2)),
        arraySort(x -> -x.2, arrayFilter(x -> x.1 != c.gold, sumMap([c.pred], [toUInt64(1)])::Array(Tuple(String, UInt64))))), ', ') AS mistaken_for
FROM evals.calls AS c
INNER JOIN evals.runs AS r USING (run_id)
WHERE r.model LIKE '%-tuned' AND r.source = 'live' AND c.repeat = 0
GROUP BY r.model, c.split, c.gold
HAVING errors > 0
ORDER BY c.split, error_rate DESC, r.model
