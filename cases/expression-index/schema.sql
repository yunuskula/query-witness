CREATE TABLE readings(value INTEGER);
CREATE INDEX positive ON readings(value > 0);
CREATE VIEW means(mean) AS
    SELECT avg(value) FROM readings GROUP BY 1 > value;
