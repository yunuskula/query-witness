SELECT group_concat(note) OVER (PARTITION BY bucket) AS value
FROM notes ORDER BY bucket;
