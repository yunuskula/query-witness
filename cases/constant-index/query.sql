SELECT amount AS value
FROM offers FULL OUTER JOIN catalog ON upper(quoted) < NULL
LEFT OUTER JOIN prices ON 1
WHERE amount / 0.1;
