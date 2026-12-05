SELECT group_concat(note) AS value
FROM notes GROUP BY bucket ORDER BY bucket;
