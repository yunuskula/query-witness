SELECT count(1) AS value FROM (
    SELECT DISTINCT sku FROM inventory
    UNION ALL
    SELECT sku FROM arrivals
);
