-- expect: none
SELECT 1 WHERE name LIKE 'a%';
SELECT dbo.REGEXP_LIKE(name, '^a') FROM t;
SELECT 'REGEXP_LIKE(x)' AS s; -- REGEXP_LIKE(x) in comment
SELECT * FROM STRING_SPLIT('a,b', ',');
SELECT [dbo].[REGEXP_LIKE](a, 'x') FROM t;
