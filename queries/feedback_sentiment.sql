SELECT
    sentiment,
    COUNT(*) AS response_count,
    ROUND(AVG(csat_score), 2) AS avg_csat,
    ROUND(AVG(nps_score), 1) AS avg_nps
FROM feedback
GROUP BY sentiment
ORDER BY response_count DESC;
