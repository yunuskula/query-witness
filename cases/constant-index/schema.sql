CREATE VIRTUAL TABLE catalog USING fts5(title, category UNINDEXED);
CREATE TABLE prices(amount REAL);
CREATE INDEX constant_key ON prices(NULL);
CREATE VIEW offers(quoted) AS SELECT DISTINCT amount FROM prices;
