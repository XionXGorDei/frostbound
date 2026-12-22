# Frostbound client updater: syncs mods/configs from the manifest into the game folder.
# Called by update-frostbound.bat; works on stock Windows PowerShell 5.1, no Java needed.
param(
    [Parameter(Mandatory = $true)][string]$ManifestUrl,
    [Parameter(Mandatory = $true)][string]$GameDir
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

# Streamed download with timeouts: WebClient has none and can hang forever on a stalled CDN.
function Get-Remote([string]$url, [string]$outFile) {
    $req = [Net.HttpWebRequest]::Create($url)
    $req.Timeout = 30000
    $req.ReadWriteTimeout = 60000
    $req.UserAgent = 'Frostbound-Updater'
    $resp = $req.GetResponse()
    try {
        $in = $resp.GetResponseStream()
        $out = [IO.File]::Create($outFile)
        try { $in.CopyTo($out) } finally { $out.Dispose(); $in.Dispose() }
    } finally { $resp.Dispose() }
}

$baseUrl =$ManifestUrl.Substring(0, $ManifestUrl.LastIndexOf('/') + 1) -replace 'dist/$', ''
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
    $ok = $false
    for ($try = 1; $try -le 3 -and -not $ok; $try++) {
        $tmp = [IO.Path]::GetTempFileName()
        try {
            Get-Remote $url $tmp
            if ((Get-FileHash -LiteralPath $tmp -Algorithm $f.hashAlgo).Hash -ne $f.hash.ToUpper()) { throw "хэш не совпал" }
            if ([IO.File]::Exists($dest)) { [IO.File]::Delete($dest) }
            [IO.File]::Move($tmp, $dest)
            $ok = $true
        } catch {
            Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue
            Write-Host "    попытка $try не удалась: $($_.Exception.Message)" -ForegroundColor Yellow
        }
    }
    if ($ok) { $downloaded++ } else { Write-Host "    ОШИБКА: не скачался $($f.path)" -ForegroundColor Red; $failed++ }
}

[IO.File]::WriteAllText($stateFile, (ConvertTo-Json -InputObject @($wanted | ForEach-Object { $_.path })))

if ($failed -gt 0) {
    Write-Host "Готово с ошибками: скачано $downloaded, не удалось $failed. Запусти ещё раз." -ForegroundColor Red
    exit 1
}
Write-Host "Готово! Обновлено файлов: $downloaded. Запускай NeoForge $($manifest.neoforge) в TLauncher." -ForegroundColor Green
