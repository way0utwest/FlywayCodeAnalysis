-- expect: none
CREATE TABLE dbo.t (n nvarchar(10) COLLATE Chinese_PRC_100_CI_AS_SC);
CREATE TABLE dbo.u (n nvarchar(10) COLLATE Latin1_General_100_CI_AS_SC_UTF8);
-- COLLATE Chinese_Simplified_Pinyin_160_CI_AS_SC_UTF8 in a comment
SELECT 'COLLATE Chinese_Simplified_Pinyin_160_CI_AS_SC_UTF8' AS s;
ALTER DATABASE d SET COMPATIBILITY_LEVEL = 160;
EXEC sp_configure 'max degree of parallelism', 4;
SELECT 'lightweight pooling' AS x;
