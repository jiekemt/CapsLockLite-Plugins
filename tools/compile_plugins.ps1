param(
    [string]$RegistryPath = (Join-Path $PSScriptRoot '..\plugins.json'),
    [string]$HostExe = ''
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$tempRoot = Join-Path $env:TEMP ('capslocklite-market-compile-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $tempRoot -Force | Out-Null
try {
    $token = $env:GITHUB_TOKEN
    if ([string]::IsNullOrWhiteSpace($token)) { $token = $env:GH_TOKEN }
    $headers = @{ 'User-Agent' = 'CapsLockLite-Market-CI'; 'Accept' = 'application/vnd.github+json' }
    if (-not [string]::IsNullOrWhiteSpace($token)) { $headers['Authorization'] = 'Bearer ' + $token }

    if ([string]::IsNullOrWhiteSpace($HostExe)) {
        $release = Invoke-RestMethod -Uri 'https://api.github.com/repos/jiekemt/CapsLockLite/releases/latest' -Headers $headers -TimeoutSec 30
        $asset = $release.assets | Where-Object { $_.name -eq 'CapsLockLite.exe' } | Select-Object -First 1
        if ($null -ne $asset) {
            $HostExe = Join-Path $tempRoot 'CapsLockLite.exe'
            Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $HostExe -UseBasicParsing -TimeoutSec 60
        } else {
            $zipAsset = $release.assets | Where-Object { $_.name -match '^CapsLockLite-v.+ -win64\.zip$' } | Select-Object -First 1
            if ($null -eq $zipAsset) { $zipAsset = $release.assets | Where-Object { $_.name -like 'CapsLockLite-*-win64.zip' } | Select-Object -First 1 }
            if ($null -eq $zipAsset) { throw 'Latest CapsLockLite release has no executable or win64 zip asset.' }
            $zipPath = Join-Path $tempRoot 'release.zip'
            Invoke-WebRequest -Uri $zipAsset.browser_download_url -OutFile $zipPath -UseBasicParsing -TimeoutSec 60
            Expand-Archive -LiteralPath $zipPath -DestinationPath (Join-Path $tempRoot 'host') -Force
            $found = Get-ChildItem -LiteralPath (Join-Path $tempRoot 'host') -Filter 'CapsLockLite.exe' -Recurse -File | Select-Object -First 1
            if ($null -eq $found) { throw 'CapsLockLite.exe not found in release zip.' }
            $HostExe = $found.FullName
        }
    }
    if (-not (Test-Path -LiteralPath $HostExe -PathType Leaf)) { throw ('Host executable not found: ' + $HostExe) }

    $framework = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
    $csc = Join-Path $framework 'csc.exe'
    if (-not (Test-Path -LiteralPath $csc -PathType Leaf)) {
        $framework = Join-Path $env:WINDIR 'Microsoft.NET\Framework\v4.0.30319'
        $csc = Join-Path $framework 'csc.exe'
    }
    if (-not (Test-Path -LiteralPath $csc -PathType Leaf)) { throw 'Cannot find .NET Framework 4.x csc.exe.' }

    function Compile-Plugin([string]$SourcePath, [string]$Label) {
        $dll = Join-Path $tempRoot (([guid]::NewGuid().ToString('N')) + '.dll')
        $arguments = @(
            '/nologo', '/target:library', '/langversion:5', '/optimize+', '/debug-',
            ('/out:' + $dll),
            ('/r:' + (Join-Path $framework 'System.dll')),
            ('/r:' + (Join-Path $framework 'System.Core.dll')),
            ('/r:' + (Join-Path $framework 'System.Drawing.dll')),
            ('/r:' + (Join-Path $framework 'System.Windows.Forms.dll')),
            ('/r:' + $HostExe),
            $SourcePath
        )
        $output = & $csc @arguments 2>&1 | Out-String
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $dll -PathType Leaf)) {
            throw ('Compile failed for ' + $Label + ':' + [Environment]::NewLine + $output.Trim())
        }
        Write-Output ('Compiled: ' + $Label)
    }

    $registry = Get-Content -LiteralPath $RegistryPath -Raw -Encoding UTF8 | ConvertFrom-Json
    $count = 0
    foreach ($entry in @($registry.plugins)) {
        if ($null -eq $entry) { continue }
        $url = [string]$entry.repo
        $match = [regex]::Match($url, '^https://github\.com/([A-Za-z0-9][A-Za-z0-9-]{0,38})/(capslocklite-plugin-[a-z0-9]+(?:-[a-z0-9]+)*)$')
        if (-not $match.Success) { throw ('Invalid repository URL in registry: ' + $url) }
        $owner = $match.Groups[1].Value
        $repo = $match.Groups[2].Value
        $release = Invoke-RestMethod -Uri ('https://api.github.com/repos/' + $owner + '/' + $repo + '/releases/latest') -Headers $headers -TimeoutSec 30
        $tag = [string]$release.tag_name
        if ($tag -notmatch '^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$') { throw ('Invalid release tag for ' + $repo + ': ' + $tag) }
        $encodedTag = [uri]::EscapeDataString($tag)
        $sourceUrl = 'https://raw.githubusercontent.com/' + $owner + '/' + $repo + '/' + $encodedTag + '/plugin.cs'
        $sourcePath = Join-Path $tempRoot (([guid]::NewGuid().ToString('N')) + '.cs')
        Invoke-WebRequest -Uri $sourceUrl -OutFile $sourcePath -UseBasicParsing -TimeoutSec 60
        Compile-Plugin $sourcePath ([string]$entry.name + ' @ ' + $tag)
        $count++
    }
    $templateSource = Join-Path $root 'examples\plugin-template\plugin.cs'
    Compile-Plugin $templateSource 'plugin-template'
    Write-Output ('Compiled ' + $count + ' registry plugin(s) and the template successfully.')
}
finally {
    try { if (Test-Path -LiteralPath $tempRoot) { Remove-Item -LiteralPath $tempRoot -Recurse -Force } } catch { }
}
