-- expect: none
SELECT dbo.PRODUCT(x), dbo.EDIT_DISTANCE('a','b') FROM t;
SELECT SUBSTRING('abc', 2, 1), SUBSTRING('abc', 2, LEN('abc'));
SELECT 'a' + 'b', CONCAT('a','b'), 1 | 2;
SELECT @current_date, t.current_date_col, 'CURRENT_DATE' AS s FROM t; -- CURRENT_DATE
SELECT CAST(GETDATE() AS date), GETDATE();
