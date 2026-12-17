# Chạy trong PowerShell con: powershell -NoProfile -ExecutionPolicy Bypass -File .\RUN_SANDBOX.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
function Read-PrivateValue([string]$Prompt) {
    $s = Read-Host $Prompt -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
}
try {
    $env:VR4_VNPAY_MODE = "sandbox"
    $env:VR4_VNPAY_TMN_CODE = Read-Host "Sandbox TmnCode"
    $env:VR4_VNPAY_HASH_SECRET = Read-PrivateValue "Sandbox HashSecret"
    $env:VR4_PUBLIC_BASE_URL = Read-Host "Public HTTPS base URL (no path)"
    $env:VR4_DEMO_PASSWORD = Read-PrivateValue "Private demo password (at least 12 characters)"
    if (Get-Command python -ErrorAction SilentlyContinue) {
        python -m app.server
    } else {
        py -3 -m app.server
    }
} finally {
    Remove-Item Env:VR4_VNPAY_MODE,Env:VR4_VNPAY_TMN_CODE,Env:VR4_VNPAY_HASH_SECRET,Env:VR4_PUBLIC_BASE_URL,Env:VR4_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
