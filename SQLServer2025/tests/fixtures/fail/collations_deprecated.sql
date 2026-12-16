-- expect: SS25_701:2, SS25_303:3, SS25_701:4, SS25_701:5, SS25_801:6, SS25_801:7
CREATE TABLE dbo.t (n nvarchar(10) COLLATE Chinese_Simplified_Pinyin_160_CI_AS_SC_UTF8);
CREATE VECTOR INDEX ix ON dbo.t (v);
CREATE DATABASE d COLLATE Chinese_PRC_Stroke_160_CS_AS;
SELECT a FROM t ORDER BY a COLLATE chinese_prc_160_ci_as;
EXEC sp_configure 'lightweight pooling', 1;
EXEC sp_configure N'lightweight pooling', 0;
