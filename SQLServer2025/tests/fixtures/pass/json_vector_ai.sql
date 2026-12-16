-- expect: none
CREATE TABLE dbo.t (id int, doc nvarchar(max) CHECK (ISJSON(doc) = 1), v varbinary(8000));
SELECT JSON_VALUE(doc, '$.a'), JSON_OBJECT('a': 1), JSON_ARRAY(1, 2) FROM dbo.t;
SELECT dbo.VECTOR_DISTANCE(a, b), dbo.JSON_ARRAYAGG(v) FROM t;
SELECT 'CREATE JSON INDEX', 'VECTOR_SEARCH(' AS s; -- CREATE VECTOR INDEX
/* DROP EXTERNAL MODEL m; EXEC sp_invoke_external_rest_endpoint */
SELECT json_col, [vector] FROM t;
CREATE TABLE dbo.u (id int, doc dbo.json);
