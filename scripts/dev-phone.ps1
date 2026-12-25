<#
  Run the backend for a real Android phone connected by USB.

  Works on any network (university Wi-Fi, no Wi-Fi at all): `adb reverse` carries the phone's
  127.0.0.1:8000 over the USB cable to this computer, so Wi-Fi client isolation doesn't matter.

  Usage (from the repo root):   powershell -ExecutionPolicy Bypass -File scripts/dev-phone.ps1
  Then, in another terminal:    cd mobile; flutter run --dart-define-from-file=env/usb.json

  Phone: Settings > Developer options > USB debugging on, plug in, accept the "Allow USB
  debugging" prompt.
#>
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

# adb is not on PATH here: look in the Android SDK.
$sdks = @($env:ANDROID_HOME, $env:ANDROID_SDK_ROOT, 'C:\Android', "$env:LOCALAPPDATA\Android\Sdk") | Where-Object { $_ }
$adb = $sdks | ForEach-Object { Join-Path $_ 'platform-tools\adb.exe' } | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $adb) { throw 'adb.exe not found. Set ANDROID_HOME to your Android SDK folder.' }

$devices = & $adb devices | Select-Object -Skip 1 | Where-Object { $_ -match '\tdevice$' }
if (-not $devices) { throw 'No phone found. Plug it in by USB, turn on USB debugging and accept the prompt on the phone.' }

& $adb reverse tcp:8000 tcp:8000 | Out-Null
Write-Host "Phone port 8000 now reaches this computer (adb reverse)." -ForegroundColor Green
Write-Host "In another terminal:  cd mobile; flutter run --dart-define-from-file=env/usb.json" -ForegroundColor Cyan
Write-Host ''

Set-Location (Join-Path $root 'backend')
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
