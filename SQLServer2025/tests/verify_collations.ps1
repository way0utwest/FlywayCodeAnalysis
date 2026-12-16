<#
.SYNOPSIS
  Checks the SS25_701 assumption on a live SQL Server: that 2025 adds Chinese
  "_160" collations. Run it against a 2025 instance, then (optionally) a 2022 one.

.EXAMPLE
  ./verify_collations.ps1 -Server localhost -User JoeDev
  (prompts for the password; nothing is saved)
#>
param(
    [string]$Server = 'localhost',
    [Parameter(Mandatory)][string]$User,
    [SecureString]$Password = (Read-Host -AsSecureString 'Password')
)

$plain = [System.Net.NetworkCredential]::new('', $Password).Password
$cs = "Server=$Server;User ID=$User;Password=$plain;TrustServerCertificate=True;Encrypt=True"

function Invoke-Q($sql) {
    $conn = New-Object System.Data.SqlClient.SqlConnection $cs
    try {
        $conn.Open()
        $cmd = $conn.CreateCommand(); $cmd.CommandText = $sql
        $dt = New-Object System.Data.DataTable
        $dt.Load($cmd.ExecuteReader())
        $dt
    } finally { $conn.Dispose() }
}

Write-Host "`n== Version =="
(Invoke-Q "SELECT @@VERSION AS v").v

Write-Host "`n== _160 collations =="
$c = Invoke-Q "SELECT name FROM sys.fn_helpcollations() WHERE name LIKE '%[_]160[_]%' ORDER BY name"
Write-Host "Count: $($c.Rows.Count)"
$c | ForEach-Object { $_.name }
$nonChinese = @($c | Where-Object { $_.name -notlike 'Chinese_*' })
Write-Host "Non-Chinese _160 names: $($nonChinese.Count)"
$nonChinese | ForEach-Object { "  $($_.name)" }

Write-Host "`n== Does the server accept one? =="
if ($c.Rows.Count -gt 0) {
    $name = $c.Rows[0].name
    try {
        Invoke-Q "SELECT CAST(N'x' AS nvarchar(10)) COLLATE $name AS ok" | Out-Null
        Write-Host "$name : accepted"
    } catch { Write-Host "$name : REJECTED - $($_.Exception.Message)" }
} else {
    $probe = 'Chinese_Simplified_Pinyin_160_CI_AS_SC_UTF8'
    try {
        Invoke-Q "SELECT CAST(N'x' AS nvarchar(10)) COLLATE $probe AS ok" | Out-Null
        Write-Host "$probe : accepted"
    } catch { Write-Host "$probe : REJECTED - $($_.Exception.Message)" }
}
