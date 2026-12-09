<#
.SYNOPSIS
    Configura el puente de red Windows portproxy (puerto 8080) hacia WSL2/Docker
    para recibir webhooks de Yape desde Android Automate.
#>

param(
    [int]$ListenPort = 8080,
    [int]$TargetPort = 8080,
    [string]$TargetAddress = "127.0.0.1"
)

$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Warning "Este script requiere permisos de Administrador para ejecutar netsh interface portproxy."
    Write-Host "Vuelve a abrir PowerShell como Administrador y ejecuta: .\docker\start-yape-bridge.ps1"
    exit 1
}

# Detectar IPv4 activa (Wi-Fi / Hotspot / Ethernet)
$activeIp = (Get-NetIPAddress -AddressFamily IPv4 |
    Where-Object {
        $_.IPAddress -notlike "127.*" -and
        $_.IPAddress -notlike "169.254.*" -and
        $_.PrefixOrigin -in @("Dhcp", "Manual") -and
        $_.InterfaceAlias -notmatch "vEthernet|WSL|Loopback"
    } |
    Sort-Object InterfaceMetric |
    Select-Object -First 1 -ExpandProperty IPAddress)

Write-Host "Eliminando reglas portproxy previas en puerto $ListenPort..." -ForegroundColor Cyan
netsh interface portproxy delete v4tov4 listenport=$ListenPort listenaddress=0.0.0.0 2>$null | Out-Null

Write-Host "Creando puente 0.0.0.0:$ListenPort -> ${TargetAddress}:$TargetPort..." -ForegroundColor Cyan
netsh interface portproxy add v4tov4 listenport=$ListenPort listenaddress=0.0.0.0 connectport=$TargetPort connectaddress=$TargetAddress

# Asegurar regla de firewall entrante
$ruleName = "CCOMUNES-LMS-Yape-Webhook-$ListenPort"
if (-not (Get-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -DisplayName $ruleName -Direction Inbound -LocalPort $ListenPort -Protocol TCP -Action Allow | Out-Null
}

Write-Host "`n=== Puente Yape Webhook Activo ===" -ForegroundColor Green
netsh interface portproxy show v4tov4
if ($activeIp) {
    Write-Host "URL para configurar en Android Automate:" -ForegroundColor Yellow
    Write-Host "http://${activeIp}:${ListenPort}/api/method/lms.lms.yape.webhook_yape" -ForegroundColor White
}