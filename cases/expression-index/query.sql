SELECT count(*) AS value
FROM readings INDEXED BY positive
WHERE (SELECT count(*) FROM means WHERE mean BETWEEN 0 AND 0);
