-- expect: none
SELECT a FROM t COLLATE Latin1_General_100_CI_AS_SC;
CREATE TABLE dbo.u2 (a varchar(10) COLLATE SQL_Latin1_General_CP1_CI_AS);
CREATE DATABASE d2 COLLATE Latin1_General_100_CI_AS;
SELECT * FROM sys.columns;
CREATE EXTERNAL DATA SOURCE h1 WITH (LOCATION = 'hdfs://nn:8020');
CREATE EXTERNAL DATA SOURCE h2 WITH (LOCATION = 'wasbs://c@a.blob.core.windows.net');
EXEC sp_execute_external_script @language = N'R', @script = N'x';
EXEC sp_execute_external_script @language = N'Python', @script = N'x';
CREATE EXTERNAL LIBRARY lib3 FROM (CONTENT = 'x.zip') WITH (LANGUAGE = 'R');
CREATE AVAILABILITY GROUP ag2 WITH (CLUSTER_TYPE = NONE) FOR REPLICA ON N'a' WITH (ENDPOINT_URL = N'TCP://a:5022', AVAILABILITY_MODE = SYNCHRONOUS_COMMIT, FAILOVER_MODE = MANUAL, PRIMARY_ROLE (READ_ONLY_ROUTING_LIST = (N'b')));
-- ADD SENSITIVITY CLASSIFICATION and sys.external_languages in a comment
SELECT 'CREATE EXTERNAL LANGUAGE Java' AS s;
SELECT 'oracle://x' AS s;
