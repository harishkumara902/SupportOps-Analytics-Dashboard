SELECT
    priority,
    status,
    COUNT(*) AS ticket_count
FROM tickets
GROUP BY priority, status
ORDER BY priority, status;
