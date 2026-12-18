-- Relevance proxy for the offline exercise only. Labels are hidden during ranking.
SELECT q.target, q.homepage, COUNT(DISTINCT r.query_id) AS queries,
       COUNT(*) AS items, AVG(q.target = c.target) AS precision_at_5,
       AVG(r.cosine) AS mean_cosine
FROM recommendations r
JOIN cases q ON q.id = r.query_id
JOIN cases c ON c.id = r.reference_id
WHERE r.in_sample = 1
GROUP BY q.target, q.homepage ORDER BY q.target, q.homepage;
