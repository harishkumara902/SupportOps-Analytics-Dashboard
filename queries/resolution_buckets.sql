SELECT
    CASE
        WHEN resolution_hours IS NULL THEN 'Open'
        WHEN resolution_hours <= 4 THEN '0-4h'
        WHEN resolution_hours <= 12 THEN '4-12h'
        WHEN resolution_hours <= 24 THEN '12-24h'
        WHEN resolution_hours <= 48 THEN '24-48h'
        ELSE '48h+'
    END AS bucket,
    COUNT(*) AS ticket_count
FROM tickets
GROUP BY bucket
ORDER BY CASE bucket
    WHEN '0-4h' THEN 1
    WHEN '4-12h' THEN 2
    WHEN '12-24h' THEN 3
    WHEN '24-48h' THEN 4
    WHEN '48h+' THEN 5
    WHEN 'Open' THEN 6
END;
