param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('Start', 'Stop')]
    [string]$Action
)

$ErrorActionPreference = 'Stop'
$stateDirectory = Join-Path $env:LOCALAPPDATA 'ChanganZooReview'
$stateFile = Join-Path $stateDirectory 'tunnel.json'
$tunnelLog = Join-Path $stateDirectory 'tunnel.log'
$origin = 'http://127.0.0.1:8069'

function Get-ManagedTunnel {
    if (!(Test-Path -LiteralPath $stateFile)) { return }
    $saved = Get-Content -LiteralPath $stateFile -Raw | ConvertFrom-Json
    $process = Get-Process -Id $saved.pid -ErrorAction SilentlyContinue
    if ($process -and $process.Path -eq $saved.path -and
        $process.StartTime.ToUniversalTime().Ticks.ToString() -eq $saved.started) {
        return $process
    }
    Remove-Item -LiteralPath $stateFile
}

function Get-TunnelUrl {
    if (Test-Path -LiteralPath $tunnelLog) {
        $log = [string](Get-Content -LiteralPath $tunnelLog -Raw)
        $url = [regex]::Match($log, 'https://[a-z0-9-]+\.trycloudflare\.com')
        if ($url.Success -and $log -match 'Registered tunnel connection') { return $url.Value }
    }
}

if (!(Test-Path -LiteralPath $stateDirectory)) {
    if ($Action -eq 'Stop') { Write-Output 'No managed tunnel is running.'; return }
    throw "Reviewer setup is missing in $stateDirectory. See docs\DEPLOYMENT.md."
}

$lock = [System.IO.File]::Open((Join-Path $stateDirectory 'tunnel.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
try {
    $running = Get-ManagedTunnel
    if ($Action -eq 'Stop') {
        if ($running) {
            Stop-Process -InputObject $running
            $running.WaitForExit()
            Remove-Item -LiteralPath $stateFile
            Write-Output 'Cloudflare Quick Tunnel stopped. Odoo is still running locally.'
        } else {
            Write-Output 'No managed tunnel is running.'
        }
        return
    }
    if ($running) {
        Write-Output (Get-TunnelUrl)
        return
    }

    $repository = Split-Path -Parent $PSScriptRoot
    $configPath = Join-Path (Split-Path -Parent $repository) 'odoo\odoo.conf'
    $settings = @{}
    foreach ($line in Get-Content -LiteralPath $configPath) {
        if ($line -match '^\s*(http_interface|http_port|db_name|dbfilter|list_db|proxy_mode)\s*=\s*(.*?)\s*$') {
            $settings[$Matches[1]] = $Matches[2]
        }
    }
    $required = @{ http_interface = '127.0.0.1'; http_port = '8069'; db_name = 'zoo_db';
                   dbfilter = '^zoo_db$'; list_db = 'False'; proxy_mode = 'True' }
    foreach ($name in $required.Keys) {
        if ($settings[$name] -ne $required[$name]) { throw "Review setup requires $name = $($required[$name])." }
    }

    $login = Invoke-WebRequest -Uri "$origin/web/login" -UseBasicParsing -TimeoutSec 15
    if ($login.StatusCode -ne 200 -or $login.Content -notmatch 'name="login"') {
        throw 'Odoo login is unavailable. Run run-odoo.bat and check the startup output.'
    }
    foreach ($route in @('/web/database/manager', '/web/database/selector')) {
        try {
            $null = Invoke-WebRequest -Uri "$origin$route" -UseBasicParsing -TimeoutSec 10
            throw "The Odoo database route is reachable: $route. Restart Odoo with run-odoo.bat."
        } catch [System.Net.WebException] {
            if (!$_.Exception.Response -or $_.Exception.Response.StatusCode.value__ -ne 404) { throw }
        }
    }

    $cloudflared = Join-Path $stateDirectory 'cloudflared.exe'
    if (!(Test-Path -LiteralPath $cloudflared)) { $cloudflared = (Get-Command cloudflared.exe -CommandType Application).Source }
    $pendingTunnel = $null
    try {
        $pendingTunnel = Start-Process -FilePath $cloudflared -WindowStyle Hidden -PassThru `
            -WorkingDirectory $stateDirectory `
            -ArgumentList @('tunnel', '--no-autoupdate', '--url', $origin) `
            -RedirectStandardOutput (Join-Path $stateDirectory 'tunnel.stdout.log') -RedirectStandardError $tunnelLog
        @{
            pid = $pendingTunnel.Id
            path = $cloudflared
            started = $pendingTunnel.StartTime.ToUniversalTime().Ticks.ToString()
        } | ConvertTo-Json | Set-Content -LiteralPath $stateFile -Encoding UTF8

        $deadline = (Get-Date).AddSeconds(45)
        do {
            if ($pendingTunnel.HasExited) { throw "Cloudflare exited. Check $tunnelLog." }
            $publicUrl = Get-TunnelUrl
            if ($publicUrl) { Write-Output $publicUrl; return }
            Start-Sleep -Milliseconds 500
        } while ((Get-Date) -lt $deadline)
        throw "Cloudflare timed out. Check $tunnelLog."
    } catch {
        if ($pendingTunnel -and !$pendingTunnel.HasExited) { Stop-Process -InputObject $pendingTunnel }
        if (Test-Path -LiteralPath $stateFile) { Remove-Item -LiteralPath $stateFile }
        throw
    }
} finally {
    $lock.Dispose()
}
