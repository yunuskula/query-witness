SELECT count(*) AS value
FROM readings NOT INDEXED
WHERE EXISTS (SELECT 1 FROM means WHERE mean = 0);
