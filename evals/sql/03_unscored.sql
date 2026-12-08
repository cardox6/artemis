-- Unscored rate per run: answers the app could not parse into a label (the app shows these as "detector offline", never as benign)
SELECT
    c.run_id,
    r.model,
    count() AS calls,
    sum(c.unscored) AS unscored,
    round(unscored / calls, 4) AS unscored_rate
FROM evals.calls AS c
INNER JOIN evals.runs AS r USING (run_id)
GROUP BY c.run_id, r.model
ORDER BY unscored_rate DESC, c.run_id
