-- expect: SS2025_201:2, SS2025_201:3, SS2025_201:4, SS2025_202:5, SS2025_203:6, SS2025_203:7, SS2025_301:8, SS2025_301:9, SS2025_302:10, SS2025_308:11, SS2025_303:12, SS2025_303:13, SS2025_304:14, SS2025_304:15, SS2025_305:16, SS2025_306:17, SS2025_306:18
CREATE TABLE dbo.t (id int, doc json NOT NULL);
SELECT CAST(x AS JSON) FROM t;
DECLARE @j json = '{}';
CREATE JSON INDEX ix ON dbo.t (doc) FOR ('$.a');
SELECT JSON_OBJECTAGG(k : v) FROM t;
SELECT JSON_ARRAYAGG(v) FROM t;
CREATE TABLE dbo.e (id int, v VECTOR(3));
CREATE TABLE dbo.e2 (id int, v vector(3, float16));
SELECT VECTOR_DISTANCE('cosine', a, b) FROM t;
SELECT * FROM VECTOR_SEARCH(TABLE = dbo.t, COLUMN = v, SIMILAR_TO = @q, METRIC = 'cosine', TOP_N = 5) AS s;
CREATE VECTOR INDEX ix ON dbo.t (v) WITH (METRIC = 'cosine', TYPE = 'DiskANN');
SELECT * FROM sys.vector_indexes;
CREATE EXTERNAL MODEL m WITH (LOCATION = 'https://x', API_FORMAT = 'OpenAI');
DROP EXTERNAL MODEL m;
SELECT AI_GENERATE_EMBEDDINGS(N'text' USE MODEL m);
EXEC sp_invoke_external_rest_endpoint @url = N'https://x', @method = 'GET';
EXEC sys.sp_invoke_external_rest_endpoint @url = N'https://x';
