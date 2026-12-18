SELECT split, target, COUNT(*) AS n, COUNT(DISTINCT domain_id) AS domains,
       SUM(homepage) AS www_home, SUM(short_html) AS short_html,
       SUM(similarity100) AS similarity100, SUM(is_web_app) AS web_app,
       ROUND(AVG(url_length), 2) AS mean_url_length
FROM cases GROUP BY split, target ORDER BY split, target;
