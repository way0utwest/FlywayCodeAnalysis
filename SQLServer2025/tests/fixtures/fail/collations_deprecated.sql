-- expect: SS2025_701:2, SS2025_303:3, SS2025_701:4, SS2025_701:5, SS2025_801:6, SS2025_801:7
CREATE TABLE dbo.t (n nvarchar(10) COLLATE Chinese_Simplified_Pinyin_160_CI_AS_SC_UTF8);
CREATE VECTOR INDEX ix ON dbo.t (v);
CREATE DATABASE d COLLATE Chinese_Simplified_Stroke_Order_160_CS_AS_WS_SC_UTF8;
SELECT a FROM t ORDER BY a COLLATE chinese_simplified_pinyin_160_ci_ai_sc_utf8;
EXEC sp_configure 'lightweight pooling', 1;
EXEC sp_configure N'lightweight pooling', 0;
