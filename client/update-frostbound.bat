@echo off
chcp 65001 >nul
rem Put this file into the Frostbound game folder and run it before playing.
set "REPO=https://raw.githubusercontent.com/XionXGorDei/frostbound/main"
powershell -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; [Net.ServicePointManager]::SecurityProtocol='Tls12'; & ([scriptblock]::Create([Text.Encoding]::UTF8.GetString((New-Object Net.WebClient).DownloadData('%REPO%/client/update.ps1')))) -ManifestUrl '%REPO%/dist/manifest.json' -GameDir '%~dp0.'"
pause
