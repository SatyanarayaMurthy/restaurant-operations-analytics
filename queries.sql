SELECT hour, COUNT(*) AS orders, SUM(amount) AS revenue FROM source_rows GROUP BY hour ORDER BY hour;
