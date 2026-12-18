-- Use one threshold to separate the effect of the features from threshold tuning.
SELECT model, SUM(score>=0.5 AND target=0) AS fp,
       SUM(score<0.5 AND target=1) AS fn,
       SUM(score>=0.5 AND target=1 AND homepage=1) AS home_tp,
       SUM(homepage=1 AND target=1) AS home_positives
FROM test_scores GROUP BY model ORDER BY model;
