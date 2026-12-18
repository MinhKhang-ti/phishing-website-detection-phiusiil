-- Overlapping cohorts. Do not add their counts together.
WITH cohorts AS (
    SELECT 'all' AS cohort, * FROM test_scores
    UNION ALL SELECT 'www_home', * FROM test_scores WHERE homepage = 1
    UNION ALL SELECT 'other_url', * FROM test_scores WHERE homepage = 0
    UNION ALL SELECT 'without_web_app', * FROM test_scores WHERE is_web_app = 0
    UNION ALL SELECT 'html_102_plus', * FROM test_scores WHERE short_html = 0
), counts AS (
    SELECT model, cohort, COUNT(*) AS n, SUM(target) AS positives,
           SUM(target = 1 AND predicted = 1) AS tp,
           SUM(target = 0 AND predicted = 1) AS fp,
           SUM(target = 1 AND predicted = 0) AS fn,
           SUM(target = 0 AND predicted = 0) AS tn
    FROM cohorts GROUP BY model, cohort
)
SELECT *, 1.0*tp/NULLIF(tp+fp,0) AS precision_phish,
       1.0*tp/NULLIF(positives,0) AS recall_phish,
       2.0*tp/NULLIF(2*tp+fp+fn,0) AS f1_phish
FROM counts ORDER BY model, cohort;
