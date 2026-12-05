SELECT (SELECT count(*) FROM (SELECT DISTINCT sku FROM inventory))
     + (SELECT count(*) FROM arrivals) AS value;
