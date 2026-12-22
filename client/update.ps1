# Frostbound client updater: syncs mods/configs from the manifest into the game folder.
# Called by update-frostbound.bat; works on stock Windows PowerShell 5.1, no Java needed.
param(
    [Parameter(Mandatory = $true)][string]$ManifestUrl,
    [Parameter(Mandatory = $true)][string]$GameDir
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$baseUrl = $ManifestUrl.Substring(0, $ManifestUrl.LastIndexOf('/') + 1) -replace 'dist/$', ''
$stateFile = Join-Path $GameDir '.frostbound-state.json'

Write-Host "Frostbound: загружаю список файлов..." -ForegroundColor Cyan
$manifest = Invoke-RestMethod -Uri ($ManifestUrl + '?t=' + [DateTime]::UtcNow.Ticks)
Write-Host ("Сборка {0} {1} (Minecraft {2}, NeoForge {3})" -f $manifest.name, $manifest.version, $manifest.minecraft, $manifest.neoforge)

$previous = @()
if (Test-Path -LiteralPath $stateFile) { $previous = ConvertFrom-Json ([IO.File]::ReadAllText($stateFile)) }

$wanted = @($manifest.files | Where-Object { $_.side -ne 'server' })
$wantedPaths = @{}
foreach ($f in $wanted) { $wantedPaths[$f.path] = $true }

# Remove files we installed earlier that are no longer in the pack.
foreach ($old in $previous) {
    if (-not $wantedPaths.ContainsKey($old)) {
        $p = Join-Path $GameDir $old
        if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force; Write-Host "  удалён: $old" -ForegroundColor DarkYellow }
    }
}

$downloaded = 0; $failed = 0; $i = 0
foreach ($f in $wanted) {
    $i++
    $dest = Join-Path $GameDir ($f.path -replace '/', '\')
    if (Test-Path -LiteralPath $dest) {
        if ((Get-FileHash -LiteralPath $dest -Algorithm $f.hashAlgo).Hash -eq $f.hash.ToUpper()) { continue }
    }
    $url = $f.url
    if ($url -notmatch '^https?://') { $url = $baseUrl + $url }
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($dest)) | Out-Null
    Write-Host ("  [{0}/{1}] {2}" -f $i, $wanted.Count, $f.path)
    $tmp = [IO.Path]::GetTempFileName()
    try {
        (New-Object Net.WebClient).DownloadFile($url, $tmp)
        if ((Get-FileHash -LiteralPath $tmp -Algorithm $f.hashAlgo).Hash -ne $f.hash.ToUpper()) { throw "хэш не совпал" }
        if ([IO.File]::Exists($dest)) { [IO.File]::Delete($dest) }
        [IO.File]::Move($tmp, $dest)
        $downloaded++
    } catch {
        Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue
        Write-Host "    ОШИБКА: $($_.Exception.Message)" -ForegroundColor Red
        $failed++
    }
}

[IO.File]::WriteAllText($stateFile, (ConvertTo-Json -InputObject @($wanted | ForEach-Object { $_.path })))

if ($failed -gt 0) {
    Write-Host "Готово с ошибками: скачано $downloaded, не удалось $failed. Запусти ещё раз." -ForegroundColor Red
    exit 1
}
Write-Host "Готово! Обновлено файлов: $downloaded. Запускай NeoForge $($manifest.neoforge) в TLauncher." -ForegroundColor Green
