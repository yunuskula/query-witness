SELECT json_group_array(json_object('tag', label)) AS value
FROM (SELECT label FROM tags ORDER BY label);
