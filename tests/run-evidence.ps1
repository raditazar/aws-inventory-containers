param(
    [Parameter(Mandatory = $true)][string]$BaseIp,
    [ValidateSet("functional", "persist-seed", "persist-check", "security", "health")]
    [string]$Mode = "functional"
)

$Api = "http://${BaseIp}:8000"
$Audit = "http://${BaseIp}:8001"
$LogDir = Join-Path $PSScriptRoot "..\docs\evidence\logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$LogFile = Join-Path $LogDir ("{0}-{1}.txt" -f (Get-Date -Format "yyyyMMdd-HHmmss"), $Mode)

function Write-Log([string]$Text) {
    Write-Host $Text
    Add-Content -Path $LogFile -Value $Text -Encoding utf8
}

function Invoke-Api([string]$Method, [string]$Url, $Body = $null, [int]$Expect = 200) {
    $params = @{ Uri = $Url; Method = $Method; DisableKeepAlive = $true; UseBasicParsing = $true; TimeoutSec = 15 }
    if ($null -ne $Body) {
        $params.Body = ($Body | ConvertTo-Json -Compress)
        $params.ContentType = "application/json"
    }
    try {
        $res = Invoke-WebRequest @params
        $code = [int]$res.StatusCode
        $content = $res.Content
    } catch {
        if ($_.Exception.Response) {
            $code = [int]$_.Exception.Response.StatusCode
            $content = $_.ErrorDetails.Message
        } else {
            $code = 0
            $content = $_.Exception.Message
        }
    }
    $verdict = if ($code -eq $Expect) { "PASS" } else { "FAIL" }
    Write-Log ("[{0}] {1} {2}  -> {3} (expected {4})" -f $verdict, $Method, $Url, $code, $Expect)
    if ($null -ne $Body) { Write-Log ("  request : " + ($Body | ConvertTo-Json -Compress)) }
    Write-Log ("  response: " + $content)
    Write-Log ""
}

Write-Log ("# Evidence run mode={0} target={1} at {2}" -f $Mode, $BaseIp, (Get-Date -Format "yyyy-MM-dd HH:mm:ss zzz"))
Write-Log ""

$item = @{ item_id = "INV-002"; name = "USB-C Hub 7-in-1"; category = "Accessories"; quantity = 15; unit_price = 185000.0 }
$update = @{ name = "USB-C Hub 7-in-1"; category = "Accessories"; quantity = 4; unit_price = 179000.0 }
$persist = @{ item_id = "INV-100"; name = "Persistence Test Router"; category = "Networking"; quantity = 7; unit_price = 450000.0 }

switch ($Mode) {
    "functional" {
        Invoke-Api GET "$Api/health"
        Invoke-Api GET "$Audit/health"
        Invoke-Api GET "$Api/items"
        Invoke-Api POST "$Api/items" $item 201
        Invoke-Api GET "$Api/items/INV-002"
        Invoke-Api PUT "$Api/items/INV-002" $update
        Invoke-Api GET "$Audit/audit?item_id=INV-002"
        Invoke-Api GET "$Audit/alerts/low-stock?threshold=10"
        Invoke-Api DELETE "$Api/items/INV-002"
        Invoke-Api GET "$Api/items/INV-002" $null 404
        Invoke-Api GET "$Audit/audit?item_id=INV-002&limit=1"
    }
    "persist-seed" {
        Invoke-Api POST "$Api/items" $persist 201
        Invoke-Api GET "$Api/items/INV-100"
    }
    "persist-check" {
        Invoke-Api GET "$Api/health"
        Invoke-Api GET "$Api/items/INV-100"
        Invoke-Api GET "$Audit/audit?item_id=INV-100"
    }
    "security" {
        Invoke-Api POST "$Api/items" @{ item_id = "INV-BAD"; name = "Bad"; category = "X"; quantity = -5; unit_price = 1000 } 422
        Invoke-Api POST "$Api/items" @{ item_id = "INV-BAD2" } 422
        Invoke-Api POST "$Api/items" @{ item_id = "INV-001"; name = "Dup"; category = "X"; quantity = 1; unit_price = 1 } 409
        Invoke-Api GET "$Audit/audit?limit=99999" $null 422
        Invoke-Api GET "$Api/items/'%20OR%201=1--" $null 404
    }
    "health" {
        Invoke-Api GET "$Api/health"
        Invoke-Api GET "$Audit/health"
    }
}

Write-Log ("Log saved to " + (Resolve-Path $LogFile))
