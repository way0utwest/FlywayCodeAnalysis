<#
.SYNOPSIS
  Checks the SS19 fixtures against a live SQL Server 2017 instance.

.DESCRIPTION
  Sends every statement line from tests/fixtures/{fail,pass}/*.sql to the server
  with SET NOEXEC ON, so each line is compiled but NEVER executed. Nothing runs:
  no BACKUP, no CREATE LOGIN, no sp_configure.

  Expectations:
    fail fixtures  each line should be rejected by 2017 (compile error).
    pass fixtures  each line should be accepted by 2017 (no compile error).

  A fail line that compiles cleanly is reported as NOT REJECTED AT COMPILE. That is
  not necessarily a bad rule: some 2019 features are only rejected when the
  statement runs (for example COMPATIBILITY_LEVEL = 150, unknown scoped
  configuration names, EXEC of a missing procedure). Check those by hand.
  A pass line that fails to compile is a FALSE POSITIVE and sets exit code 1.

  Test split by platform: a fixture line ending in "-- platform: windows" can only be
  verified on a Windows server (for example CREATE EXTERNAL FILE FORMAT does not
  parse on SQL Server 2017 for Linux). On a Linux server those lines are SKIPPED.
  The platform is read from sys.dm_os_host_info; override it with -Platform.

  The script creates a scratch database (zz_ss19_fixture_check) holding one table,
  dbo.t(a, b, d, x, j, s), so SELECT ... FROM t binds. It drops the database at the
  end. Use a dev instance.

.EXAMPLE
  ./verify_on_2017.ps1 -Server localhost -User JoeDev
  (prompts for the password; nothing is saved)

.EXAMPLE
  ./verify_on_2017.ps1 -Server localhost -Integrated

  Run in Windows PowerShell 5.1 (uses System.Data.SqlClient).
#>
param(
    [string]$Server = 'localhost',
    [string]$User,
    [SecureString]$Password,
    [switch]$Integrated,
    [ValidateSet('Auto', 'Linux', 'Windows')][string]$Platform = 'Auto'
)

$ErrorActionPreference = 'Stop'

if ($Integrated) {
    $auth = 'Integrated Security=SSPI'
} else {
    if (-not $User) { throw 'Pass -User (SQL login) or -Integrated.' }
    if (-not $Password) { $Password = Read-Host -AsSecureString 'Password' }
    $plain = [System.Net.NetworkCredential]::new('', $Password).Password
    $auth = "User ID=$User;Password=$plain"
}
$base = "Server=$Server;$auth;TrustServerCertificate=True;Encrypt=True;Pooling=False"
$scratch = 'zz_ss19_fixture_check'

function Open-Conn([string]$db) {
    $c = New-Object System.Data.SqlClient.SqlConnection "$base;Database=$db"
    $c.Open()
    $c
}

function Invoke-Batch($conn, [string]$sql) {
    $cmd = $conn.CreateCommand()
    $cmd.CommandText = $sql
    $cmd.CommandTimeout = 60
    [void]$cmd.ExecuteNonQuery()
}

function Get-SqlError($errorRecord) {
    $ex = $errorRecord.Exception
    while ($ex.InnerException -and -not ($ex -is [System.Data.SqlClient.SqlException])) {
        $ex = $ex.InnerException
    }
    if ($ex -is [System.Data.SqlClient.SqlException]) {
        $e = $ex.Errors[0]
        return "Msg $($e.Number): $($e.Message)"
    }
    return $ex.Message
}

$master = Open-Conn 'master'
$conn = $null
$created = $false
$results = @()

try {
    $cmd = $master.CreateCommand()
    $cmd.CommandText = "SELECT CAST(SERVERPROPERTY('ProductVersion') AS nvarchar(50)), @@VERSION, DB_ID(N'$scratch')"
    $rd = $cmd.ExecuteReader()
    [void]$rd.Read()
    $productVersion = $rd.GetString(0)
    $fullVersion = $rd.GetString(1)
    $exists = -not $rd.IsDBNull(2)
    $rd.Close()

    Write-Host "`n== Version =="
    Write-Host $fullVersion
    $major = [int]($productVersion.Split('.')[0])
    if ($major -ne 14) {
        Write-Warning "Server major version is $major, not 14 (SQL Server 2017). Results are only meaningful on 2017."
    }
    if ($exists) { throw "Database $scratch already exists. Drop it first (leftover from an earlier run)." }

    $cmd.CommandText = 'SELECT host_platform FROM sys.dm_os_host_info'
    $hostPlatform = [string]$cmd.ExecuteScalar()
    if ($Platform -eq 'Auto') { $Platform = $hostPlatform }
    Write-Host "Platform: $Platform"

    Invoke-Batch $master "CREATE DATABASE [$scratch];"
    $created = $true
    $conn = Open-Conn $scratch
    Invoke-Batch $conn 'CREATE TABLE dbo.t (a int not null, b int, d date, x float, j nvarchar(max), s nvarchar(100));'
    Invoke-Batch $conn 'SET NOEXEC ON;'   # from here on: compile only, never execute

    $root = Join-Path $PSScriptRoot 'fixtures'
    foreach ($kind in 'fail', 'pass') {
        foreach ($f in Get-ChildItem (Join-Path $root $kind) -Filter *.sql | Sort-Object Name) {
            $n = 0
            foreach ($line in Get-Content $f.FullName) {
                $n++
                $t = $line.Trim()
                if ($t -eq '' -or $t.StartsWith('--')) { continue }
                if ($Platform -eq 'Linux' -and $t -match '--\s*platform:\s*windows\b') {
                    $results += [pscustomobject]@{
                        Where = "$kind/$($f.Name):$n"; Kind = $kind; Error = $null; Sql = $t; Skipped = $true
                    }
                    continue
                }
                $sql = $line
                # Declare @s only when used; a prefix would break CREATE FUNCTION (must be first in batch).
                if ($sql -match '@s\b') { $sql = "DECLARE @s nvarchar(100);`n$sql" }
                $err = $null
                try { Invoke-Batch $conn $sql } catch { $err = Get-SqlError $_ }
                $results += [pscustomobject]@{
                    Where = "$kind/$($f.Name):$n"; Kind = $kind; Error = $err; Sql = $t
                }
            }
        }
    }
}
finally {
    if ($conn) { $conn.Dispose() }
    if ($created) {
        try { Invoke-Batch $master "DROP DATABASE [$scratch];" }
        catch { Write-Warning "Could not drop $scratch, drop it manually: $($_.Exception.Message)" }
    }
    $master.Dispose()
}

$counts = @{ Rejected = 0; Accepted = 0; Skipped = 0; NotRejected = @(); FalsePositive = @() }
Write-Host "`n== Results =="
foreach ($r in $results) {
    if ($r.Skipped) {
        $counts.Skipped++
        Write-Host ("SKIPPED (windows-only)   {0}" -f $r.Where) -ForegroundColor DarkGray
    } elseif ($r.Kind -eq 'fail' -and $r.Error) {
        $counts.Rejected++
        Write-Host ("REJECTED   {0}  {1}" -f $r.Where, $r.Error) -ForegroundColor Green
    } elseif ($r.Kind -eq 'pass' -and -not $r.Error) {
        $counts.Accepted++
        Write-Host ("ACCEPTED   {0}" -f $r.Where) -ForegroundColor Green
    } elseif ($r.Kind -eq 'fail') {
        $counts.NotRejected += $r
        Write-Host ("NOT REJECTED AT COMPILE   {0}  {1}" -f $r.Where, $r.Sql) -ForegroundColor Yellow
    } else {
        $counts.FalsePositive += $r
        Write-Host ("FALSE POSITIVE   {0}  {1}  -> {2}" -f $r.Where, $r.Sql, $r.Error) -ForegroundColor Red
    }
}

Write-Host "`n== Summary =="
Write-Host "Fail lines rejected by 2017 : $($counts.Rejected)"
Write-Host "Fail lines NOT rejected     : $($counts.NotRejected.Count)  (check by hand, may be runtime-only errors)"
Write-Host "Pass lines accepted by 2017 : $($counts.Accepted)"
Write-Host "Pass lines FALSE POSITIVE   : $($counts.FalsePositive.Count)"
Write-Host "Skipped (windows-only)      : $($counts.Skipped)  (platform: $Platform)"
if ($counts.FalsePositive.Count -gt 0) { exit 1 }
