$ErrorActionPreference = "Stop"

$LocalIP = "192.168.1.26"
$RtpStart = 16384
$RtpEnd = 16484
$SipPort = 5080

Write-Host ""
Write-Host "=============================================="
Write-Host "SALESGPT FREESWITCH UPNP"
Write-Host "=============================================="
Write-Host ""

Write-Host "[1] UPnP servisleri baslatiliyor..."

Set-Service SSDPSRV -StartupType Manual
Set-Service upnphost -StartupType Manual

if ((Get-Service SSDPSRV).Status -ne "Running") {
    Start-Service SSDPSRV
}

if ((Get-Service upnphost).Status -ne "Running") {
    Start-Service upnphost
}

Start-Sleep -Seconds 2

Get-Service SSDPSRV, upnphost

Write-Host ""
Write-Host "[2] Windows Firewall ayarlaniyor..."

Get-NetFirewallRule -DisplayName "FreeSWITCH RTP" -ErrorAction SilentlyContinue |
    Remove-NetFirewallRule -ErrorAction SilentlyContinue

New-NetFirewallRule `
    -DisplayName "FreeSWITCH RTP" `
    -Direction Inbound `
    -Action Allow `
    -Protocol UDP `
    -LocalPort "16384-16484" | Out-Null

Get-NetFirewallRule -DisplayName "FreeSWITCH SIP 5080" -ErrorAction SilentlyContinue |
    Remove-NetFirewallRule -ErrorAction SilentlyContinue

New-NetFirewallRule `
    -DisplayName "FreeSWITCH SIP 5080" `
    -Direction Inbound `
    -Action Allow `
    -Protocol UDP `
    -LocalPort 5080 | Out-Null

Write-Host "Firewall OK."

Write-Host ""
Write-Host "[3] UPnP router araniyor..."

try {
    $nat = New-Object -ComObject HNetCfg.NATUPnP
    Start-Sleep -Seconds 2
    $mappings = $nat.StaticPortMappingCollection
}
catch {
    Write-Host ""
    Write-Host "UPnP COM servisi kullanilamadi."
    Write-Host $_.Exception.Message
    exit 1
}

if ($null -eq $mappings) {
    Write-Host ""
    Write-Host "=============================================="
    Write-Host "UPnP PORT MAPPING KULLANILAMIYOR"
    Write-Host "=============================================="
    Write-Host ""
    Write-Host "Modemde UPnP kapali olabilir veya desteklenmiyor."
    exit 2
}

Write-Host "UPnP router bulundu."
Write-Host ""

Write-Host "[4] RTP portlari aciliyor..."
Write-Host "$RtpStart-$RtpEnd UDP -> $LocalIP"

$success = 0
$failed = 0

for ($port = $RtpStart; $port -le $RtpEnd; $port++) {

    try {

        try {
            $mappings.Remove($port, "UDP")
        }
        catch {
        }

        $null = $mappings.Add(
            $port,
            "UDP",
            $port,
            $LocalIP,
            $true,
            "SalesGPT RTP $port"
        )

        $success++

        Write-Host -NoNewline "`rPort: $port"

    }
    catch {

        $failed++

        Write-Host ""
        Write-Host "HATA port $port : $($_.Exception.Message)"
    }
}

Write-Host ""
Write-Host ""
Write-Host "RTP basarili : $success"
Write-Host "RTP basarisiz: $failed"

Write-Host ""
Write-Host "[5] SIP 5080 aciliyor..."

try {

    try {
        $mappings.Remove($SipPort, "UDP")
    }
    catch {
    }

    $null = $mappings.Add(
        $SipPort,
        "UDP",
        $SipPort,
        $LocalIP,
        $true,
        "SalesGPT SIP 5080"
    )

    Write-Host "SIP 5080 mapping OK."

}
catch {

    Write-Host "SIP 5080 mapping basarisiz."
    Write-Host $_.Exception.Message
}

Write-Host ""
Write-Host "=============================================="
Write-Host "SONUC"
Write-Host "=============================================="

Write-Host "RTP basarili : $success"
Write-Host "RTP basarisiz: $failed"

if ($success -eq 101) {
    Write-Host ""
    Write-Host "BASARILI - TUM RTP PORTLARI ACILDI"
}
else {
    Write-Host ""
    Write-Host "UPnP TAM OLARAK BASARILI OLMADI"
}

Write-Host ""