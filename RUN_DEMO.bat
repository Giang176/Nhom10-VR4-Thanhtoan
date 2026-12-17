@echo off
cd /d "%~dp0"
set VR4_VNPAY_MODE=mock
where py >nul 2>&1
if %errorlevel% equ 0 (
    py -3 -m app.server
) else (
    python -m app.server
)
pause
