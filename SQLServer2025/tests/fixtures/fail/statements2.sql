-- expect: SS2025_601:2, SS2025_601:4, SS2025_603:5, SS2025_603:6, SS2025_603:7, SS2025_605:8, SS2025_605:9, SS2025_605:10, SS2025_606:11, SS2025_606:12, SS2025_607:13, SS2025_607:14, SS2025_607:15, SS2025_607:16, SS2025_608:17, SS2025_608:20
EXECUTE sys.sp_query_store_set_hints @query_id = 39, @query_hints = N'OPTION (USE HINT (''ABORT_QUERY_EXECUTION''))';
-- ABORT_QUERY_EXECUTION in a comment is ignored
EXEC sys.sp_query_store_set_hints @query_id = 1, @query_hints = N'OPTION (USE HINT (''abort_query_execution''))';
ALTER AVAILABILITY GROUP ag MODIFY LISTENER 'lst' (REMOVE IP ('10.0.0.1'));
ALTER AVAILABILITY GROUP ag MODIFY REPLICA ON N'r' WITH (SECONDARY_ROLE (READ_ONLY_ROUTING_URL = NONE));
ALTER AVAILABILITY GROUP ag MODIFY REPLICA ON N'r' WITH (PRIMARY_ROLE (READ_WRITE_ROUTING_URL = NONE));
BACKUP DATABASE d TO DISK = 'x.bak' WITH COMPRESSION (ALGORITHM = ZSTD);
BACKUP DATABASE d TO URL = 'https://x/y.bak' WITH COMPRESSION (ALGORITHM = ZSTD, LEVEL = HIGH);
EXEC sp_configure 'backup compression algorithm', 3;
CREATE NONCLUSTERED COLUMNSTORE INDEX ix ON dbo.t (a, b) ORDER (a);
CREATE COLUMNSTORE INDEX ix2 ON dbo.t (a, b) ORDER (a) WITH (ONLINE = ON);
EXEC sys.sp_enable_change_event_stream;
EXEC sys.sp_create_change_event_stream_group @stream_group_name = N'g';
EXEC sys.sp_add_object_to_event_stream_group N'g', N'dbo.t';
SELECT * FROM sys.dm_change_event_stream_errors;
CREATE EVENT SESSION s ON SERVER ADD EVENT sqlserver.sql_statement_completed
    WITH (MAX_DURATION = 30 MINUTES);
ALTER EVENT SESSION s ON SERVER STATE = START;
ALTER EVENT SESSION s ON SERVER WITH (MAX_DURATION = UNLIMITED);
