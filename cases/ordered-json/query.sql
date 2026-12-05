SELECT json_group_array(json_object('tag', label) ORDER BY label) AS value
FROM tags;
