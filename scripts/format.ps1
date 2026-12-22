
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot

Write-Host "`n=== Pet Watcher: Formatting ===" -ForegroundColor Cyan

# Backend
Write-Host "`n[1/4] Formatting Backend..." -ForegroundColor Yellow
Push-Location "$Root/backend"
try {
    black .
    if ($LASTEXITCODE -ne 0) {
        throw "Backend formatting failed!"
    }
}
finally {
    Pop-Location
}

# AI Worker
Write-Host "`n[2/4] Formatting AI Worker..." -ForegroundColor Yellow
Push-Location "$Root/ai-worker"
try {
    black .
    if ($LASTEXITCODE -ne 0) {
        throw "AI Worker formatting failed!"
    }
}
finally {
    Pop-Location
}

# Frontend
Write-Host "`n[3/4] Formatting Frontend..." -ForegroundColor Yellow
Push-Location "$Root/frontend"
try {
    npx prettier --write .
    if ($LASTEXITCODE -ne 0) {
        throw "Frontend formatting failed!"
    }
}
finally {
    Pop-Location
}

# Firmware
Write-Host "`n[4/4] Formatting Firmware..." -ForegroundColor Yellow
Push-Location "$Root/firmware"
try {
    clang-format -i (Get-ChildItem -Recurse -File -Include *.cpp,*.hpp,*.h,*.cc,*.c | Select-Object -ExpandProperty FullName)
    if ($LASTEXITCODE -ne 0) {
        throw "Firmware formatting failed!"
    }
}
finally {
    Pop-Location
}

Write-Host "`nAll components formatted successfully!" -ForegroundColor Green
