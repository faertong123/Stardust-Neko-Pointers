param(
    [ValidateSet('Install', 'Restore', 'Validate', 'Menu', 'CheckUpdate')]
    [string]$Action = 'Validate',

    [ValidateSet('', 'Soft-Companion-Light', 'Soft-Companion-Dark', 'Pure-Sparkle-Light', 'Pure-Sparkle-Dark')]
    [string]$Theme = '',

    [ValidateSet('', '30', '60')]
    [string]$Fps = '',

    [ValidateSet('', 'Small', 'Medium', 'Large', '1', '2', '3', '32', '48', '64')]
    [string]$Size = '',

    [ValidateSet('Basic17', 'Full32')]
    [string]$Mode = 'Basic17',

    [string]$RootDir = $PSScriptRoot,

    [string]$RegistryPath = 'Control Panel\Cursors',

    [string]$AccessibilityRegistryPath = '',

    [switch]$SkipReload,

    [switch]$CheckOnly,

    [switch]$Yes,

    [string]$UpdateApiUrl = '',

    [string[]]$UpdateMirrorPrefixes = @(),

    [string]$UpdateAssetUrl = ''
)

$ErrorActionPreference = 'Stop'

if ([string]::IsNullOrWhiteSpace($RootDir)) {
    $RootDir = $PSScriptRoot
}

$effectiveAccPath = if (-not [string]::IsNullOrWhiteSpace($AccessibilityRegistryPath)) {
    $AccessibilityRegistryPath
} elseif ($RegistryPath -ieq 'Control Panel\Cursors') {
    'Software\Microsoft\Accessibility'
} else {
    ''
}

$allThemes = @(
    'Soft-Companion-Light',
    'Soft-Companion-Dark',
    'Pure-Sparkle-Light',
    'Pure-Sparkle-Dark'
)
$schemeDisplayNames30 = @{
    'Soft-Companion-Light' = 'Stardust Neko (Soft-Companion Light)'
    'Soft-Companion-Dark'  = 'Stardust Neko (Soft-Companion Dark)'
    'Pure-Sparkle-Light'   = 'Stardust Neko (Pure-Sparkle Light)'
    'Pure-Sparkle-Dark'    = 'Stardust Neko (Pure-Sparkle Dark)'
}
$schemeDisplayNames60 = @{
    'Soft-Companion-Light' = 'Stardust Neko (Soft-Companion Light 60fps)'
    'Soft-Companion-Dark'  = 'Stardust Neko (Soft-Companion Dark 60fps)'
    'Pure-Sparkle-Light'   = 'Stardust Neko (Pure-Sparkle Light 60fps)'
    'Pure-Sparkle-Dark'    = 'Stardust Neko (Pure-Sparkle Dark 60fps)'
}
$roles = @(
    'Arrow', 'Help', 'AppStarting', 'Wait', 'Crosshair', 'IBeam',
    'NWPen', 'No', 'SizeNS', 'SizeWE', 'SizeNWSE', 'SizeNESW',
    'SizeAll', 'UpArrow', 'Hand', 'Pin', 'Person'
)
$coreTracked = @('', 'Scheme Source') + $roles
$tracked = @('', 'Scheme Source', 'CursorBaseSize') + $roles
$relPathPattern = '^(Normal-Still\.cur|(Motions|Shapes|Extended)/[a-z0-9-]+\.(ani|cur))$'
$extendedRoles = @(
    'PanCenter', 'PanUp', 'PanDown', 'PanLeft', 'PanRight',
    'Grab', 'Grabbing', 'ZoomIn', 'ZoomOut', 'Copy', 'Alias',
    'ColResize', 'RowResize', 'Cell', 'VerticalText'
)

$localAppData = $env:LOCALAPPDATA
if ([string]::IsNullOrWhiteSpace($localAppData)) {
    throw 'LOCALAPPDATA environment variable is not set.'
}
$installRoot = Join-Path $localAppData 'Stardust-Neko-Pointers'
$snapshotPath = Join-Path $installRoot 'previous-pointers.clixml'
$InstallerVersion = '4.0.0'
$UpdateApiUrlDefault = 'https://api.github.com/repos/faertong123/Stardust-Neko-Pointers/releases/latest'
$UpdateWebUrlDefault = 'https://github.com/faertong123/Stardust-Neko-Pointers/releases/latest'
$UpdateReleasesPageUrl = 'https://github.com/faertong123/Stardust-Neko-Pointers/releases'
$QuarkPanUrl = 'https://pan.quark.cn/s/b62da75fca55'
$DefaultMirrorPrefixes = @(
    'https://gh-proxy.com/',
    'https://ghproxy.net/',
    'https://ghfast.top/'
)

function Get-AssetsRoot([int]$FpsValue) {
    return (Join-Path $installRoot "v3.0-${FpsValue}fps")
}

function Get-SchemeDisplayName([string]$ThemeName, [int]$FpsValue) {
    if ($FpsValue -eq 60) {
        return [string]$schemeDisplayNames60[$ThemeName]
    }
    return [string]$schemeDisplayNames30[$ThemeName]
}

function Get-EditionLabel([int]$FpsValue) {
    if ($FpsValue -eq 60) {
        return '60 FPS 版'
    }
    return '30 FPS 版'
}

function Resolve-SizeSpec([string]$SizeInput) {
    if ([string]::IsNullOrWhiteSpace($SizeInput)) {
        return $null
    }
    switch ($SizeInput.Trim().ToLowerInvariant()) {
        'small'  { return [pscustomobject]@{ Key = 'Small';  Label = '标准 / 小号 (32px · 系统 1 档)'; BaseSize = 32; AccSize = 1 } }
        '1'      { return [pscustomobject]@{ Key = 'Small';  Label = '标准 / 小号 (32px · 系统 1 档)'; BaseSize = 32; AccSize = 1 } }
        '32'     { return [pscustomobject]@{ Key = 'Small';  Label = '标准 / 小号 (32px · 系统 1 档)'; BaseSize = 32; AccSize = 1 } }
        'medium' { return [pscustomobject]@{ Key = 'Medium'; Label = '适中 / 中号 (48px · 系统 2 档)'; BaseSize = 48; AccSize = 2 } }
        '2'      { return [pscustomobject]@{ Key = 'Medium'; Label = '适中 / 中号 (48px · 系统 2 档)'; BaseSize = 48; AccSize = 2 } }
        '48'     { return [pscustomobject]@{ Key = 'Medium'; Label = '适中 / 中号 (48px · 系统 2 档)'; BaseSize = 48; AccSize = 2 } }
        'large'  { return [pscustomobject]@{ Key = 'Large';  Label = '大号 / 醒目 (64px · 系统 3 档)'; BaseSize = 64; AccSize = 3 } }
        '3'      { return [pscustomobject]@{ Key = 'Large';  Label = '大号 / 醒目 (64px · 系统 3 档)'; BaseSize = 64; AccSize = 3 } }
        '64'     { return [pscustomobject]@{ Key = 'Large';  Label = '大号 / 醒目 (64px · 系统 3 档)'; BaseSize = 64; AccSize = 3 } }
        default  { throw "Invalid cursor size option: '$SizeInput'" }
    }
}

function Get-CurrentCursorBaseSize([string]$CursorRegPath) {
    $k = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey($CursorRegPath, $false)
    if (-not $k) {
        return 32
    }
    try {
        $raw = $k.GetValue('CursorBaseSize', $null)
        if ($null -eq $raw) {
            return 32
        }
        $parsed = [int]$raw
        if ($parsed -gt 0) {
            return $parsed
        }
        return 32
    } catch {
        return 32
    } finally {
        $k.Dispose()
    }
}

function ConvertTo-NormalizedVersion([string]$RawVersion) {
    if ([string]::IsNullOrWhiteSpace($RawVersion)) {
        return $null
    }
    $clean = $RawVersion.Trim() -replace '^[vV]', ''
    $m = [regex]::Match($clean, '^(\d+)\.(\d+)\.(\d+)(?:[-+].*)?$')
    if ($m.Success) {
        return [version]("$($m.Groups[1].Value).$($m.Groups[2].Value).$($m.Groups[3].Value)")
    }
    $m2 = [regex]::Match($clean, '^(\d+)\.(\d+)(?:[-+].*)?$')
    if ($m2.Success) {
        return [version]("$($m2.Groups[1].Value).$($m2.Groups[2].Value).0")
    }
    return $null
}

function Get-ManifestVersion($Manifest) {
    if ($Manifest) {
        $verProp = $Manifest.PSObject.Properties['Version']
        if ($verProp -and $verProp.Value) {
            $parsed = ConvertTo-NormalizedVersion ([string]$verProp.Value)
            if ($null -ne $parsed) {
                return $parsed
            }
        }
    }
    $fallback = ConvertTo-NormalizedVersion $InstallerVersion
    if ($null -eq $fallback) {
        return [version]'0.0.0'
    }
    return $fallback
}

function Get-CurrentKnownVersion($Probe) {
    $best = $null
    if ($Probe -and $Probe.Packages) {
        $sel = $Probe.Packages[$Probe.SelectedTheme]
        if ($sel -and $sel.Manifest) {
            $best = Get-ManifestVersion $sel.Manifest
        }
    }
    if ($null -eq $best) {
        $best = ConvertTo-NormalizedVersion $InstallerVersion
        if ($null -eq $best) {
            $best = [version]'0.0.0'
        }
    }
    $verFile = Join-Path $installRoot 'installed-version.txt'
    if (Test-Path -LiteralPath $verFile -PathType Leaf) {
        try {
            $raw = [IO.File]::ReadAllText($verFile, [Text.Encoding]::UTF8).Trim()
            $instVer = ConvertTo-NormalizedVersion $raw
            if ($null -ne $instVer -and $instVer -gt $best) {
                return $instVer
            }
        } catch {
        }
    }
    return $best
}

function Format-VersionLabel([version]$Ver) {
    return "v$($Ver.Major).$($Ver.Minor).$($Ver.Build)"
}

function Enable-Tls12 {
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    } catch {
    }
}

function Invoke-WebTextWithUri([string]$Url, [int]$TimeoutSec = 6) {
    Enable-Tls12
    $req = [Net.WebRequest]::Create($Url)
    $req.Method = 'GET'
    $req.UserAgent = "Stardust-Neko-Pointers/$InstallerVersion"
    $req.Accept = 'application/vnd.github+json, application/json, text/html;q=0.9, */*;q=0.5'
    $req.Timeout = $TimeoutSec * 1000
    $req.ReadWriteTimeout = $TimeoutSec * 1000
    $req.AllowAutoRedirect = $true
    $resp = $req.GetResponse()
    try {
        $finalUri = $resp.ResponseUri.AbsoluteUri
        $stream = $resp.GetResponseStream()
        $reader = New-Object System.IO.StreamReader($stream, [System.Text.Encoding]::UTF8)
        try {
            $text = $reader.ReadToEnd()
        } finally {
            $reader.Dispose()
        }
        return [pscustomobject]@{ Text = $text; FinalUri = $finalUri }
    } finally {
        $resp.Close()
    }
}

function Invoke-WebText([string]$Url, [int]$TimeoutSec = 6) {
    $res = Invoke-WebTextWithUri -Url $Url -TimeoutSec $TimeoutSec
    return $res.Text
}

function Get-MirrorPrefixList([string[]]$CustomPrefixes) {
    $list = New-Object System.Collections.Generic.List[string]
    $seen = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($raw in @($CustomPrefixes)) {
        if ([string]::IsNullOrWhiteSpace($raw)) {
            continue
        }
        foreach ($part in ($raw -split '[;,\r\n]+')) {
            $p = $part.Trim()
            if ([string]::IsNullOrWhiteSpace($p)) {
                continue
            }
            if (-not $p.EndsWith('/')) {
                $p += '/'
            }
            if ($seen.Add($p)) {
                $list.Add($p)
            }
        }
    }
    return $list.ToArray()
}

function Get-UpdateMirrorPrefixes {
    $explicit = @(Get-MirrorPrefixList $UpdateMirrorPrefixes)
    if ($explicit.Count -gt 0) {
        return $explicit
    }
    $list = New-Object System.Collections.Generic.List[string]
    $seen = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    if (-not [string]::IsNullOrWhiteSpace($env:STARDUST_NEKO_MIRROR)) {
        foreach ($m in @(Get-MirrorPrefixList @($env:STARDUST_NEKO_MIRROR))) {
            if ($seen.Add($m)) {
                $list.Add($m)
            }
        }
    }
    foreach ($m in $DefaultMirrorPrefixes) {
        if ($seen.Add($m)) {
            $list.Add($m)
        }
    }
    return $list.ToArray()
}

function Get-ReleaseMetadata {
    $prefixes = @(Get-UpdateMirrorPrefixes)
    $isCustomApi = -not [string]::IsNullOrWhiteSpace($UpdateApiUrl)
    $apiUrl = if ($isCustomApi) { $UpdateApiUrl.Trim() } else { $UpdateApiUrlDefault }

    $apiCandidates = New-Object System.Collections.Generic.List[string]
    $apiCandidates.Add($apiUrl)
    foreach ($p in $prefixes) {
        $apiCandidates.Add($p + $apiUrl)
    }

    $lastError = ''
    foreach ($cand in $apiCandidates) {
        try {
            $text = Invoke-WebText -Url $cand -TimeoutSec 6
            $obj = $text | ConvertFrom-Json
            if ($obj -and $obj.tag_name) {
                $ver = ConvertTo-NormalizedVersion ([string]$obj.tag_name)
                if ($null -eq $ver) {
                    throw "无法识别版本号：$($obj.tag_name)"
                }
                $assets = @()
                if ($obj.assets) {
                    foreach ($a in @($obj.assets)) {
                        $assets += [pscustomobject]@{
                            Name        = [string]$a.name
                            DownloadUrl = [string]$a.browser_download_url
                        }
                    }
                }
                $pageUrl = $UpdateReleasesPageUrl
                if ($obj.html_url) {
                    $pageUrl = [string]$obj.html_url
                }
                $usedMirror = ''
                if ($cand -ne $apiUrl) {
                    $usedMirror = $cand
                }
                $bodyText = ''
                if ($obj.body) {
                    $bodyText = [string]$obj.body
                }
                return [pscustomobject]@{
                    Tag     = [string]$obj.tag_name
                    Version = $ver
                    Body    = $bodyText
                    Assets  = $assets
                    PageUrl = $pageUrl
                    Mirror  = $usedMirror
                }
            }
        } catch {
            $lastError = $_.Exception.Message
        }
    }

    if ($isCustomApi) {
        throw "检查更新失败：$lastError"
    }

    $webUrl = $UpdateWebUrlDefault
    $webCandidates = New-Object System.Collections.Generic.List[string]
    $webCandidates.Add($webUrl)
    foreach ($p in $prefixes) {
        $webCandidates.Add($p + $webUrl)
    }
    foreach ($cand in $webCandidates) {
        try {
            $res = Invoke-WebTextWithUri -Url $cand -TimeoutSec 6
            $tag = ''
            $mUri = [regex]::Match($res.FinalUri, '/releases/tag/([^/?#]+)')
            if ($mUri.Success) {
                $tag = [uri]::UnescapeDataString($mUri.Groups[1].Value)
            }
            if (-not $tag -and $res.Text) {
                $mHtml = [regex]::Match($res.Text, '/releases/tag/(v?\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?)')
                if ($mHtml.Success) {
                    $tag = $mHtml.Groups[1].Value
                }
            }
            if ($tag) {
                $ver = ConvertTo-NormalizedVersion $tag
                if ($null -ne $ver) {
                    $usedMirror = ''
                    if ($cand -ne $webUrl) {
                        $usedMirror = $cand
                    }
                    return [pscustomobject]@{
                        Tag     = $tag
                        Version = $ver
                        Body    = ''
                        Assets  = @()
                        PageUrl = "$UpdateReleasesPageUrl/tag/$tag"
                        Mirror  = $usedMirror
                    }
                }
            }
        } catch {
            $lastError = $_.Exception.Message
        }
    }

    throw "无法连接 GitHub 或镜像获取版本信息（$lastError）。"
}

function Resolve-UpdateAsset($Release, [int]$FpsValue, [string]$ThemeName, [bool]$Standalone) {
    if (-not [string]::IsNullOrWhiteSpace($UpdateAssetUrl)) {
        $trimmed = $UpdateAssetUrl.Trim()
        return [pscustomobject]@{
            Name        = [System.IO.Path]::GetFileName($trimmed)
            DownloadUrl = $trimmed
        }
    }
    $tag = [string]$Release.Tag
    $fpsText = "${FpsValue}fps"
    $wantedNames = New-Object System.Collections.Generic.List[string]
    if ($Standalone -and -not [string]::IsNullOrWhiteSpace($ThemeName)) {
        $wantedNames.Add("Stardust-Neko-Pointers-$tag-$fpsText-$ThemeName.zip")
    }
    $wantedNames.Add("Stardust-Neko-Pointers-$tag-$fpsText-All-Themes.zip")

    foreach ($wn in $wantedNames) {
        foreach ($a in @($Release.Assets)) {
            if ($a.Name -ieq $wn -and -not [string]::IsNullOrWhiteSpace($a.DownloadUrl)) {
                return [pscustomobject]@{ Name = $a.Name; DownloadUrl = $a.DownloadUrl }
            }
        }
    }
    foreach ($a in @($Release.Assets)) {
        if ($a.Name -imatch "-${fpsText}-.*\.zip$" -and -not [string]::IsNullOrWhiteSpace($a.DownloadUrl)) {
            if ($a.Name -imatch 'All-Themes\.zip$') {
                return [pscustomobject]@{ Name = $a.Name; DownloadUrl = $a.DownloadUrl }
            }
            if ($Standalone -and -not [string]::IsNullOrWhiteSpace($ThemeName) -and ($a.Name -imatch [regex]::Escape("-$ThemeName.zip"))) {
                return [pscustomobject]@{ Name = $a.Name; DownloadUrl = $a.DownloadUrl }
            }
        }
    }

    $fileName = if ($Standalone -and -not [string]::IsNullOrWhiteSpace($ThemeName)) {
        "Stardust-Neko-Pointers-$tag-$fpsText-$ThemeName.zip"
    } else {
        "Stardust-Neko-Pointers-$tag-$fpsText-All-Themes.zip"
    }
    $url = "https://github.com/faertong123/Stardust-Neko-Pointers/releases/download/$tag/$fileName"
    return [pscustomobject]@{ Name = $fileName; DownloadUrl = $url }
}

function Invoke-DownloadFileWithMirrors([string]$DirectUrl, [string]$DestPath) {
    $prefixes = @(Get-UpdateMirrorPrefixes)
    $candidates = New-Object System.Collections.Generic.List[string]
    $candidates.Add($DirectUrl)
    foreach ($p in $prefixes) {
        $candidates.Add($p + $DirectUrl)
    }

    $lastErr = ''
    foreach ($cand in $candidates) {
        try {
            Enable-Tls12
            $req = [Net.WebRequest]::Create($cand)
            $req.Method = 'GET'
            $req.UserAgent = "Stardust-Neko-Pointers/$InstallerVersion"
            $req.Timeout = 20000
            $req.ReadWriteTimeout = 300000
            $req.AllowAutoRedirect = $true
            $resp = $req.GetResponse()
            try {
                $inStream = $resp.GetResponseStream()
                $outStream = [System.IO.File]::Open($DestPath, [System.IO.FileMode]::Create, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
                try {
                    $inStream.CopyTo($outStream)
                } finally {
                    $outStream.Dispose()
                }
            } finally {
                $resp.Close()
            }
            if ((Test-Path -LiteralPath $DestPath -PathType Leaf) -and (Get-Item -LiteralPath $DestPath).Length -gt 0) {
                $usedMirror = $cand -ne $DirectUrl
                return [pscustomobject]@{ SourceUrl = $cand; UsedMirror = $usedMirror }
            }
            throw '下载的文件为空。'
        } catch {
            $lastErr = $_.Exception.Message
            if (Test-Path -LiteralPath $DestPath -PathType Leaf) {
                Remove-Item -LiteralPath $DestPath -Force -ErrorAction SilentlyContinue
            }
        }
    }
    throw "下载失败（$lastErr）"
}

function Expand-UpdateZip([string]$ZipPath, [string]$ExtractDir) {
    try {
        Add-Type -AssemblyName System.IO.Compression.FileSystem
    } catch {
    }
    [void][System.IO.Directory]::CreateDirectory($ExtractDir)
    $archive = [System.IO.Compression.ZipFile]::OpenRead($ZipPath)
    try {
        if ($archive.Entries.Count -eq 0) {
            throw '下载的压缩包为空。'
        }
    } finally {
        $archive.Dispose()
    }
    [System.IO.Compression.ZipFile]::ExtractToDirectory($ZipPath, $ExtractDir)
    $scriptPath = Join-Path $ExtractDir 'Install-Cursors.ps1'
    if (Test-Path -LiteralPath $scriptPath -PathType Leaf) {
        return $ExtractDir
    }
    $dirs = @(Get-ChildItem -LiteralPath $ExtractDir -Directory)
    if ($dirs.Count -eq 1) {
        $nested = Join-Path $dirs[0].FullName 'Install-Cursors.ps1'
        if (Test-Path -LiteralPath $nested -PathType Leaf) {
            return $dirs[0].FullName
        }
    }
    throw '压缩包里缺少 Install-Cursors.ps1。'
}

function Get-CurrentInstallState($Probe, [string]$CursorRegPath, [string]$AccRegPath) {
    $detectedTheme = ''
    $detectedFps = $null
    $arrowPath = ''
    $schemeName = ''
    $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey($CursorRegPath, $false)
    if ($key) {
        try {
            $arrowRaw = $key.GetValue('Arrow', '')
            if ($null -ne $arrowRaw) {
                $arrowPath = ([string]$arrowRaw) -replace '/', '\'
            }
            $schemeRaw = $key.GetValue('', '')
            if ($null -ne $schemeRaw) {
                $schemeName = [string]$schemeRaw
            }
        } finally {
            $key.Dispose()
        }
    }
    if ($arrowPath) {
        $m = [regex]::Match($arrowPath, 'Stardust-Neko-Pointers\\v3\.0-(30|60)fps\\(Soft-Companion-Light|Soft-Companion-Dark|Pure-Sparkle-Light|Pure-Sparkle-Dark)\\')
        if ($m.Success) {
            $detectedFps = [int]$m.Groups[1].Value
            $detectedTheme = $m.Groups[2].Value
        }
    }
    if (-not $detectedTheme -and $schemeName) {
        foreach ($t in $allThemes) {
            if ($schemeName -ieq [string]$schemeDisplayNames60[$t]) {
                $detectedTheme = $t
                $detectedFps = 60
                break
            }
            if ($schemeName -ieq [string]$schemeDisplayNames30[$t]) {
                $detectedTheme = $t
                $detectedFps = 30
                break
            }
        }
    }
    $installed = -not [string]::IsNullOrWhiteSpace($detectedTheme)
    if (-not $detectedTheme) {
        if ($Probe -and $Probe.SelectedTheme) {
            $detectedTheme = [string]$Probe.SelectedTheme
        } else {
            $detectedTheme = 'Soft-Companion-Light'
        }
    }
    if ($null -eq $detectedFps) {
        if ($Probe -and $Probe.EditionFps) {
            $detectedFps = [int]$Probe.EditionFps
        } else {
            $detectedFps = 60
        }
    }
    $curBase = Get-CurrentCursorBaseSize $CursorRegPath
    $sizeArg = ''
    if ($curBase -in @(32, 48, 64)) {
        $sizeArg = "$curBase"
    }
    $mode = 'Basic17'
    if ($CursorRegPath -ieq 'Control Panel\Cursors') {
        $modKeyPath = 'SOFTWARE\Windhawk\Engine\Mods\local@stardust-neko-extra-cursors'
        try {
            $mk = [Microsoft.Win32.Registry]::LocalMachine.OpenSubKey($modKeyPath, $false)
            if ($mk) {
                try {
                    $disabled = $mk.GetValue('Disabled', 0)
                    if ($null -ne $disabled -and [int]$disabled -eq 0) {
                        $mode = 'Full32'
                    }
                } finally {
                    $mk.Dispose()
                }
            }
        } catch {
        }
    }
    return [pscustomobject]@{
        Installed                 = $installed
        Theme                     = $detectedTheme
        Fps                       = $detectedFps
        SizeArg                   = $sizeArg
        Mode                      = $mode
        RegistryPath              = $CursorRegPath
        AccessibilityRegistryPath = $AccRegPath
    }
}

function Invoke-CheckAndUpdate($Probe) {
    $currentVer = Get-CurrentKnownVersion $Probe
    $currentLabel = Format-VersionLabel $currentVer
    Write-Host "  当前版本：$currentLabel，正在检查更新..." -ForegroundColor Gray

    $release = Get-ReleaseMetadata
    $latestVer = [version]$release.Version
    if ($latestVer -le $currentVer) {
        Write-Host "  当前已是最新版本（$currentLabel）。" -ForegroundColor Green
        return
    }

    $latestTag = [string]$release.Tag
    Write-Host "  发现新版本：$latestTag（当前 $currentLabel）" -ForegroundColor Cyan
    if (-not [string]::IsNullOrWhiteSpace($release.Body)) {
        Write-Host ''
        $lines = @($release.Body -replace "`r`n", "`n" -split "`n")
        $shown = 0
        foreach ($ln in $lines) {
            if ($shown -ge 25) {
                Write-Host '  ...（完整说明见发布页）' -ForegroundColor DarkGray
                break
            }
            if ($ln.Trim() -eq '') {
                continue
            }
            Write-Host "  $ln" -ForegroundColor DarkGray
            $shown++
        }
        Write-Host ''
    }

    $state = Get-CurrentInstallState -Probe $Probe -CursorRegPath $RegistryPath -AccRegPath $effectiveAccPath
    $fpsForAsset = [int]$state.Fps
    if ($Probe -and $Probe.EditionFps) {
        $fpsForAsset = [int]$Probe.EditionFps
    }
    $standalone = $false
    if ($Probe -and $Probe.IsStandalone) {
        $standalone = [bool]$Probe.IsStandalone
    }
    $asset = Resolve-UpdateAsset -Release $release -FpsValue $fpsForAsset -ThemeName ([string]$state.Theme) -Standalone $standalone
    $directUrl = [string]$asset.DownloadUrl
    $mirrorPreview = @(Get-UpdateMirrorPrefixes)
    $mirrorHint = $directUrl
    if ($mirrorPreview.Count -gt 0 -and $directUrl -match '^https?://(github\.com|api\.github\.com|objects\.githubusercontent\.com)/') {
        $mirrorHint = $mirrorPreview[0] + $directUrl
    }

    if ($CheckOnly) {
        Write-Host "  下载包：$($asset.Name)" -ForegroundColor Gray
        Write-Host "  发布页：$($release.PageUrl)" -ForegroundColor Gray
        Write-Host "  下载地址：$directUrl" -ForegroundColor Gray
        if ($mirrorHint -ne $directUrl) {
            Write-Host "  国内镜像：$mirrorHint" -ForegroundColor Gray
        }
        return
    }

    $sizeText = '保持当前大小'
    if ($state.SizeArg) {
        $sizeText = "$($state.SizeArg)px"
    }
    $modeText = if ($state.Mode -eq 'Full32') { '完整 32 件套' } else { '仅基础 17 件套' }
    Write-Host "  更新后保持当前设置：$($state.Theme) · ${fpsForAsset} FPS · $sizeText · $modeText" -ForegroundColor Gray

    $proceed = $true
    if (-not $Yes) {
        $ans = ''
        try {
            $ans = [string](Read-Host '  是否下载并更新？[Y/n]')
        } catch {
        }
        $ans = $ans.Trim()
        if ($ans -match '^(n|no|否)$') {
            $proceed = $false
        }
    }
    if (-not $proceed) {
        Write-Host "  已取消。可手动下载：$directUrl" -ForegroundColor Yellow
        if ($mirrorHint -ne $directUrl) {
            Write-Host "  国内镜像：$mirrorHint" -ForegroundColor Yellow
        }
        Write-Host "  夸克网盘：$QuarkPanUrl" -ForegroundColor Yellow
        return
    }

    $workDir = Join-Path $env:TEMP ("Stardust-Neko-Pointers-update-" + [guid]::NewGuid().ToString('N'))
    [void][System.IO.Directory]::CreateDirectory($workDir)
    $zipPath = Join-Path $workDir ([string]$asset.Name)
    $extractDir = Join-Path $workDir 'pkg'
    try {
        Write-Host "  正在下载 $($asset.Name)..." -ForegroundColor Cyan
        $dl = Invoke-DownloadFileWithMirrors -DirectUrl $directUrl -DestPath $zipPath
        if ($dl.UsedMirror) {
            Write-Host '  已通过镜像下载完成，正在解压...' -ForegroundColor Cyan
        } else {
            Write-Host '  下载完成，正在解压...' -ForegroundColor Cyan
        }
        $pkgRoot = Expand-UpdateZip -ZipPath $zipPath -ExtractDir $extractDir
        $newScript = Join-Path $pkgRoot 'Install-Cursors.ps1'
        $argList = @(
            '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $newScript,
            '-Action', 'Install',
            '-Theme', [string]$state.Theme,
            '-Fps', "$fpsForAsset",
            '-Mode', [string]$state.Mode,
            '-RegistryPath', [string]$state.RegistryPath
        )
        if (-not [string]::IsNullOrWhiteSpace([string]$state.AccessibilityRegistryPath)) {
            $argList += @('-AccessibilityRegistryPath', [string]$state.AccessibilityRegistryPath)
        }
        if (-not [string]::IsNullOrWhiteSpace([string]$state.SizeArg)) {
            $argList += @('-Size', [string]$state.SizeArg)
        }
        if ($SkipReload) {
            $argList += '-SkipReload'
        }
        & powershell.exe @argList
        if ($LASTEXITCODE -ne 0) {
            throw "新版本安装失败（退出码 $LASTEXITCODE）。"
        }
        Write-Host "  已更新到 $latestTag。" -ForegroundColor Green
        if ($state.Mode -eq 'Full32') {
            Write-Host '  之前已打开的浏览器或桌面软件需要重启一次。' -ForegroundColor Gray
        }
    } finally {
        if (Test-Path -LiteralPath $workDir -PathType Container) {
            Remove-Item -LiteralPath $workDir -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
}

function Read-SchemeManifest([string]$ThemeDir) {
    $schemeFile = Join-Path $ThemeDir 'Scheme.json'
    if (-not (Test-Path -LiteralPath $schemeFile -PathType Leaf)) {
        return $null
    }
    $raw = Get-Content -Raw -Encoding UTF8 -LiteralPath $schemeFile
    return ($raw | ConvertFrom-Json)
}

function Get-ManifestFps($Manifest) {
    $fpsProp = $Manifest.PSObject.Properties['Fps']
    if ($fpsProp -and $null -ne $fpsProp.Value) {
        $v = [int]$fpsProp.Value
        if ($v -eq 30 -or $v -eq 60) {
            return $v
        }
        throw "Unsupported Fps value in Scheme.json: $v (expected 30 or 60)"
    }
    return 30
}

function Test-ThemePackage([string]$ExpectedTheme, [string]$ThemeDir) {
    $manifest = Read-SchemeManifest $ThemeDir
    if (-not $manifest) {
        throw "Missing Scheme.json in $ThemeDir"
    }
    $manifestTheme = [string]$manifest.Theme
    if ($manifestTheme -cne $ExpectedTheme) {
        throw "Theme mismatch in ${ThemeDir}\Scheme.json: expected '$ExpectedTheme', found '$manifestTheme'."
    }
    $fpsVal = Get-ManifestFps $manifest
    if (-not $manifest.Roles) {
        throw "Missing Roles object in $ThemeDir\Scheme.json"
    }

    $provided = @($manifest.Roles.PSObject.Properties.Name)
    if ($provided.Count -ne $roles.Count -or (Compare-Object $roles $provided -CaseSensitive)) {
        throw "Invalid role list in $ThemeDir\Scheme.json"
    }

    foreach ($role in $roles) {
        $relPath = [string]$manifest.Roles.$role
        if ($relPath -cnotmatch $relPathPattern) {
            throw "Invalid cursor path for '$role' in ${ThemeDir}\Scheme.json: $relPath"
        }
        $diskPath = Join-Path $ThemeDir ($relPath -replace '/', '\')
        if (-not (Test-Path -LiteralPath $diskPath -PathType Leaf)) {
            throw "Missing cursor file for '$role': $diskPath"
        }
    }

    $extProp = $manifest.PSObject.Properties['ExtendedRoles']
    if ($extProp -and $extProp.Value) {
        $extProvided = @($extProp.Value.PSObject.Properties.Name)
        if ($extProvided.Count -ne $extendedRoles.Count -or (Compare-Object $extendedRoles $extProvided -CaseSensitive)) {
            throw "Invalid ExtendedRoles list in $ThemeDir\Scheme.json"
        }
        foreach ($erole in $extendedRoles) {
            $erel = [string]$extProp.Value.$erole
            if ($erel -cnotmatch $relPathPattern) {
                throw "Invalid extended cursor path for '$erole' in ${ThemeDir}\Scheme.json: $erel"
            }
            $edisk = Join-Path $ThemeDir ($erel -replace '/', '\')
            if (-not (Test-Path -LiteralPath $edisk -PathType Leaf)) {
                throw "Missing extended cursor file for '$erole': $edisk"
            }
        }
    }

    return [pscustomobject]@{
        Manifest = $manifest
        Fps      = $fpsVal
    }
}

function Resolve-ThemePackages([string]$BaseRoot, [string]$RequestedTheme, [string]$RequestedFps = '') {
    if (-not (Test-Path -LiteralPath $BaseRoot -PathType Container)) {
        throw "Root directory does not exist: $BaseRoot"
    }

    $discovered = [ordered]@{}
    $requireAll = $false
    $isStandalone = $false
    $selectedTheme = $RequestedTheme

    $localSchemePath = Join-Path $BaseRoot 'Scheme.json'
    $themesSubdir = Join-Path $BaseRoot 'themes'
    $themes30Dir = Join-Path $themesSubdir '30fps'
    $themes60Dir = Join-Path $themesSubdir '60fps'

    if (Test-Path -LiteralPath $localSchemePath -PathType Leaf) {
        # Standalone single theme directory (e.g., themes/60fps/Soft-Companion-Light or extracted single-theme zip)
        $isStandalone = $true
        $localManifest = Read-SchemeManifest $BaseRoot
        $localThemeName = [string]$localManifest.Theme
        if ($localThemeName -notin $allThemes) {
            throw "Unknown theme '$localThemeName' in $localSchemePath"
        }
        $localFps = Get-ManifestFps $localManifest
        $discovered[$localThemeName] = $BaseRoot
        if ([string]::IsNullOrWhiteSpace($selectedTheme)) {
            $selectedTheme = $localThemeName
        }

        $parentDir = Split-Path $BaseRoot -Parent
        if ($parentDir -and (Test-Path -LiteralPath $parentDir -PathType Container)) {
            foreach ($candidate in $allThemes) {
                if (-not $discovered.Contains($candidate)) {
                    $siblingDir = Join-Path $parentDir $candidate
                    $siblingManifest = Read-SchemeManifest $siblingDir
                    if ($siblingManifest -and ([string]$siblingManifest.Theme -ceq $candidate) -and ((Get-ManifestFps $siblingManifest) -eq $localFps)) {
                        $discovered[$candidate] = $siblingDir
                    }
                }
            }
        }
    } elseif ((Test-Path -LiteralPath $themes60Dir -PathType Container) -or (Test-Path -LiteralPath $themes30Dir -PathType Container)) {
        # Dual-edition repository root: route strictly to requested edition (default 60fps if present)
        $requireAll = $true
        $targetEditionDir = if ($RequestedFps -eq '30') {
            $themes30Dir
        } elseif ($RequestedFps -eq '60') {
            $themes60Dir
        } elseif (Test-Path -LiteralPath $themes60Dir -PathType Container) {
            $themes60Dir
        } else {
            $themes30Dir
        }
        if (-not (Test-Path -LiteralPath $targetEditionDir -PathType Container)) {
            throw "Requested framerate edition folder not found: $targetEditionDir"
        }
        foreach ($candidate in $allThemes) {
            $candidateDir = Join-Path $targetEditionDir $candidate
            if (Test-Path -LiteralPath (Join-Path $candidateDir 'Scheme.json') -PathType Leaf) {
                $discovered[$candidate] = $candidateDir
            }
        }
        if ([string]::IsNullOrWhiteSpace($selectedTheme)) {
            $selectedTheme = 'Soft-Companion-Light'
        }
    } else {
        # Edition collection directory (themes/60fps, themes/30fps, or extracted All-Themes zip)
        $directFound = 0
        foreach ($candidate in $allThemes) {
            $candidateDir = Join-Path $BaseRoot $candidate
            if (Test-Path -LiteralPath (Join-Path $candidateDir 'Scheme.json') -PathType Leaf) {
                $discovered[$candidate] = $candidateDir
                $directFound++
            }
        }
        if ($directFound -gt 0) {
            $requireAll = $true
        } elseif (Test-Path -LiteralPath $themesSubdir -PathType Container) {
            $requireAll = $true
            foreach ($candidate in $allThemes) {
                $candidateDir = Join-Path $themesSubdir $candidate
                if (Test-Path -LiteralPath (Join-Path $candidateDir 'Scheme.json') -PathType Leaf) {
                    $discovered[$candidate] = $candidateDir
                }
            }
        }
        if ([string]::IsNullOrWhiteSpace($selectedTheme)) {
            $selectedTheme = 'Soft-Companion-Light'
        }
    }

    if ($requireAll) {
        foreach ($required in $allThemes) {
            if (-not $discovered.Contains($required)) {
                throw "Collection mode requires all 4 themes; missing '$required' under $BaseRoot"
            }
        }
    }

    if ($discovered.Count -eq 0) {
        throw "No valid Stardust-Neko-Pointers theme found under $BaseRoot"
    }

    if (-not $discovered.Contains($selectedTheme)) {
        throw "Requested theme '$selectedTheme' is not available under $BaseRoot"
    }

    $validated = [ordered]@{}
    $editionFps = $null
    foreach ($tName in $allThemes) {
        if ($discovered.Contains($tName)) {
            $tDir = $discovered[$tName]
            $pkgCheck = Test-ThemePackage -ExpectedTheme $tName -ThemeDir $tDir
            if ($null -eq $editionFps) {
                $editionFps = [int]$pkgCheck.Fps
            } elseif ($editionFps -ne [int]$pkgCheck.Fps) {
                throw "Mixed framerate editions detected under ${BaseRoot}: '$tName' is $($pkgCheck.Fps) FPS while edition is $editionFps FPS."
            }
            $validated[$tName] = [pscustomobject]@{
                Name     = $tName
                Source   = $tDir
                Fps      = [int]$pkgCheck.Fps
                Manifest = $pkgCheck.Manifest
            }
        }
    }

    if (-not [string]::IsNullOrWhiteSpace($RequestedFps) -and ([int]$RequestedFps -ne [int]$editionFps)) {
        throw "Framerate mismatch: requested $RequestedFps FPS, but $BaseRoot contains the $editionFps FPS edition."
    }

    return [pscustomobject]@{
        SelectedTheme = $selectedTheme
        EditionFps    = [int]$editionFps
        IsStandalone  = $isStandalone
        Packages      = $validated
    }
}

function Save-Values($Key, [string[]]$Names, [string]$Scope = 'Cursors') {
    $present = @($Key.GetValueNames())
    foreach ($name in $Names) {
        if ($present -contains $name) {
            [pscustomobject]@{
                Scope   = $Scope
                Name    = $name
                Present = $true
                Kind    = $Key.GetValueKind($name).ToString()
                Data    = $Key.GetValue($name, $null, [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
            }
        } else {
            [pscustomobject]@{
                Scope   = $Scope
                Name    = $name
                Present = $false
            }
        }
    }
}

function Restore-Values($Key, $Entries) {
    foreach ($entry in $Entries) {
        $name = [string]$entry.Name
        if ($entry.Present) {
            $Key.SetValue($name, $entry.Data, [Microsoft.Win32.RegistryValueKind]$entry.Kind)
        } else {
            $Key.DeleteValue($name, $false)
        }
    }
}

function Test-SnapshotEntries($Entries) {
    $items = @($Entries)
    if ($items.Count -eq 0) {
        return $false
    }

    $cursorSeen = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::Ordinal)
    $accCount = 0

    foreach ($entry in $items) {
        if ($null -eq $entry) {
            return $false
        }
        $nameProp = $entry.PSObject.Properties['Name']
        $presentProp = $entry.PSObject.Properties['Present']
        if (-not $nameProp -or -not $presentProp) {
            return $false
        }
        if ($null -eq $nameProp.Value -or -not ($nameProp.Value -is [string])) {
            return $false
        }
        if (-not ($presentProp.Value -is [bool])) {
            return $false
        }

        $scopeProp = $entry.PSObject.Properties['Scope']
        $scopeVal = if ($scopeProp -and -not [string]::IsNullOrEmpty([string]$scopeProp.Value)) {
            [string]$scopeProp.Value
        } else {
            'Cursors'
        }

        $entryName = [string]$nameProp.Value
        if ($scopeVal -ceq 'Cursors') {
            if ($entryName -cnotin $tracked) {
                return $false
            }
            if (-not $cursorSeen.Add($entryName)) {
                return $false
            }
        } elseif ($scopeVal -ceq 'Accessibility') {
            if ($entryName -cne 'CursorSize' -or $accCount -ge 1) {
                return $false
            }
            $accCount++
        } else {
            return $false
        }
    }

    foreach ($reqName in $coreTracked) {
        if (-not $cursorSeen.Contains($reqName)) {
            return $false
        }
    }
    return $true
}

function Ensure-NativeType {
    if (-not ('StardustNekoPointers.Native' -as [type])) {
        Add-Type -Namespace StardustNekoPointers -Name Native -MemberDefinition @'
[System.Runtime.InteropServices.DllImport("user32.dll", SetLastError = true)]
[return: System.Runtime.InteropServices.MarshalAs(System.Runtime.InteropServices.UnmanagedType.Bool)]
public static extern bool SystemParametersInfo(uint action, uint param, System.IntPtr data, uint flags);
'@
    }
}

function Invoke-ApplyCursorSize([int]$BaseSize) {
    if ($SkipReload) {
        return
    }
    Ensure-NativeType
    if (-not [StardustNekoPointers.Native]::SystemParametersInfo(0x2029, 0, [IntPtr]$BaseSize, 0x03)) {
        throw "Windows could not apply live cursor size ${BaseSize}px via SystemParametersInfo(0x2029)."
    }
}

function Invoke-ReloadPointers {
    if ($SkipReload) {
        return
    }
    Ensure-NativeType
    if (-not [StardustNekoPointers.Native]::SystemParametersInfo(0x57, 0, [IntPtr]::Zero, 0)) {
        throw 'Windows could not reload the cursor settings via SystemParametersInfo(0x57).'
    }
}

function Copy-ThemeAssets($Package, [string]$DestThemeDir) {
    [void][IO.Directory]::CreateDirectory($DestThemeDir)
    foreach ($rootFile in @('Normal-Still.cur', 'Scheme.json')) {
        $srcFile = Join-Path $Package.Source $rootFile
        if (Test-Path -LiteralPath $srcFile -PathType Leaf) {
            Copy-Item -LiteralPath $srcFile -Destination $DestThemeDir -Force
        }
    }
    foreach ($subDir in @('Motions', 'Shapes', 'Extended')) {
        $srcSub = Join-Path $Package.Source $subDir
        if (Test-Path -LiteralPath $srcSub -PathType Container) {
            $dstSub = Join-Path $DestThemeDir $subDir
            [void][IO.Directory]::CreateDirectory($dstSub)
            Get-ChildItem -LiteralPath $srcSub -File | Copy-Item -Destination $dstSub -Force
        }
    }
}

function Build-SchemeEntry([string]$ThemeName, [int]$FpsValue, $Manifest, [string]$DestThemeDir) {
    $rolePaths = [ordered]@{}
    foreach ($role in $roles) {
        $relWin = ([string]$Manifest.Roles.$role) -replace '/', '\'
        $targetPath = Join-Path $DestThemeDir $relWin
        if ($targetPath.Contains(',')) {
            throw "Windows cursor scheme path cannot contain a comma: $targetPath"
        }
        $rolePaths[$role] = $targetPath
    }
    return [pscustomobject]@{
        Theme      = $ThemeName
        Fps        = $FpsValue
        SchemeName = Get-SchemeDisplayName -ThemeName $ThemeName -FpsValue $FpsValue
        DestDir    = $DestThemeDir
        RolePaths  = $rolePaths
        SchemeList = ((@($rolePaths.Values)) -join ',')
    }
}

function Invoke-CursorInstall([string]$SelectedTheme, [string]$RequestedFps = '', [string]$RequestedSize = '') {
    $resolved = Resolve-ThemePackages -BaseRoot $RootDir -RequestedTheme $SelectedTheme -RequestedFps $RequestedFps
    $fpsValue = [int]$resolved.EditionFps
    $sizeSpec = Resolve-SizeSpec $RequestedSize
    $assetsRoot = Get-AssetsRoot -FpsValue $fpsValue
    if ($assetsRoot.Contains(',')) {
        throw "Windows cursor scheme paths cannot contain a comma: $assetsRoot"
    }

    $schemeEntries = [ordered]@{}
    $destDirs = @{}
    foreach ($tName in $resolved.Packages.Keys) {
        $pkg = $resolved.Packages[$tName]
        $destThemeDir = Join-Path $assetsRoot $tName
        if ($destThemeDir.Contains(',')) {
            throw "Windows cursor scheme paths cannot contain a comma: $destThemeDir"
        }
        $destDirs[$tName] = $destThemeDir
        $schemeEntries[$tName] = Build-SchemeEntry -ThemeName $tName -FpsValue $fpsValue -Manifest $pkg.Manifest -DestThemeDir $destThemeDir
    }

    $activeEntry = $schemeEntries[$resolved.SelectedTheme]

    $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey($RegistryPath, $true)
    if (-not $key) {
        throw "Could not open registry key HKCU\$RegistryPath."
    }

    $beforeCursor = @(Save-Values $key $tracked 'Cursors')
    $beforeBaseSize = Get-CurrentCursorBaseSize $RegistryPath
    $accKey = $null
    $beforeAcc = @()
    $before = @($beforeCursor)
    $schemes = $null
    $schemesExisted = $false
    $oldSchemes = $null
    $newSnapshot = $false
    $appliedLiveSize = $false

    try {
        if (-not [string]::IsNullOrWhiteSpace($effectiveAccPath)) {
            $accKey = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey($effectiveAccPath)
            $beforeAcc = @(Save-Values $accKey @('CursorSize') 'Accessibility')
            $before = @($beforeCursor + $beforeAcc)
        }

        if (Test-Path -LiteralPath $snapshotPath -PathType Leaf) {
            $existingBackup = @(Import-Clixml -LiteralPath $snapshotPath)
            if (-not (Test-SnapshotEntries $existingBackup)) {
                throw 'Existing backup snapshot is invalid.'
            }
        }

        [void][IO.Directory]::CreateDirectory($installRoot)
        if (-not (Test-Path -LiteralPath $snapshotPath -PathType Leaf)) {
            $tmpSnapshot = "$snapshotPath.tmp"
            $before | Export-Clixml -LiteralPath $tmpSnapshot
            Move-Item -LiteralPath $tmpSnapshot -Destination $snapshotPath -Force
            $newSnapshot = $true
        }

        foreach ($tName in $resolved.Packages.Keys) {
            Copy-ThemeAssets -Package $resolved.Packages[$tName] -DestThemeDir $destDirs[$tName]
        }

        $probeSchemes = $key.OpenSubKey('Schemes', $false)
        if ($probeSchemes) {
            $schemesExisted = $true
            $probeSchemes.Dispose()
        }
        $schemes = $key.CreateSubKey('Schemes')
        $schemeNamesToWrite = @($schemeEntries.Values | ForEach-Object { $_.SchemeName })
        $oldSchemes = @(Save-Values $schemes $schemeNamesToWrite 'Schemes')

        foreach ($tName in $schemeEntries.Keys) {
            $entry = $schemeEntries[$tName]
            $schemes.SetValue($entry.SchemeName, $entry.SchemeList, [Microsoft.Win32.RegistryValueKind]::String)
        }

        foreach ($role in $roles) {
            $key.SetValue($role, $activeEntry.RolePaths[$role], [Microsoft.Win32.RegistryValueKind]::String)
        }
        $key.SetValue('', $activeEntry.SchemeName, [Microsoft.Win32.RegistryValueKind]::String)
        $key.SetValue('Scheme Source', 1, [Microsoft.Win32.RegistryValueKind]::DWord)

        if ($null -ne $sizeSpec) {
            $key.SetValue('CursorBaseSize', [int]$sizeSpec.BaseSize, [Microsoft.Win32.RegistryValueKind]::DWord)
            if ($accKey) {
                $accKey.SetValue('CursorSize', [int]$sizeSpec.AccSize, [Microsoft.Win32.RegistryValueKind]::DWord)
            }
            Invoke-ApplyCursorSize -BaseSize ([int]$sizeSpec.BaseSize)
            $appliedLiveSize = $true
        }

        Invoke-ReloadPointers

        $pkgVer = Get-ManifestVersion $resolved.Packages[$resolved.SelectedTheme].Manifest
        $verFile = Join-Path $installRoot 'installed-version.txt'
        [IO.File]::WriteAllText($verFile, "$($pkgVer.Major).$($pkgVer.Minor).$($pkgVer.Build)", (New-Object System.Text.UTF8Encoding($false)))

        $registeredText = $schemeNamesToWrite -join ', '
        $appliedSizeText = if ($null -ne $sizeSpec) { $sizeSpec.Label } else { '保持原大小' }
        return [pscustomobject]@{
            ActiveScheme = $activeEntry.SchemeName
            ActiveTheme  = $activeEntry.Theme
            DestDir      = $activeEntry.DestDir
            AppliedFps   = "${fpsValue} FPS"
            Registered   = $registeredText
            AppliedSize  = $appliedSizeText
        }
    } catch {
        $failure = $_
        try {
            if ($schemes -and $oldSchemes) {
                Restore-Values $schemes $oldSchemes
                if (-not $schemesExisted -and $schemes.ValueCount -eq 0 -and $schemes.SubKeyCount -eq 0) {
                    $schemes.Dispose()
                    $schemes = $null
                    $key.DeleteSubKey('Schemes', $false)
                }
            }
            Restore-Values $key $beforeCursor
            if ($accKey -and $beforeAcc.Count -gt 0) {
                Restore-Values $accKey $beforeAcc
            }
            if ($appliedLiveSize) {
                Invoke-ApplyCursorSize -BaseSize $beforeBaseSize
            }
            Invoke-ReloadPointers
            if ($newSnapshot -and (Test-Path -LiteralPath $snapshotPath -PathType Leaf)) {
                Remove-Item -LiteralPath $snapshotPath -Force
            }
        } catch {
            Write-Warning "Automatic rollback could not finish: $($_.Exception.Message)"
        }
        throw $failure
    } finally {
        if ($schemes) { $schemes.Dispose() }
        if ($accKey) { $accKey.Dispose() }
        $key.Dispose()
    }
}

function Invoke-CursorRestore {
    if (-not (Test-Path -LiteralPath $snapshotPath -PathType Leaf)) {
        return $false
    }

    $previous = @(Import-Clixml -LiteralPath $snapshotPath)
    if (-not (Test-SnapshotEntries $previous)) {
        throw 'Invalid backup snapshot.'
    }

    $cursorEntries = @($previous | Where-Object {
        $sp = $_.PSObject.Properties['Scope']
        (-not $sp) -or [string]::IsNullOrEmpty([string]$sp.Value) -or ([string]$sp.Value -ceq 'Cursors')
    })
    $accEntries = @($previous | Where-Object {
        $sp = $_.PSObject.Properties['Scope']
        $sp -and ([string]$sp.Value -ceq 'Accessibility')
    })
    $baseSizeEntry = $cursorEntries | Where-Object { [string]$_.Name -ceq 'CursorBaseSize' } | Select-Object -First 1

    $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey($RegistryPath, $true)
    if (-not $key) {
        throw "Could not open registry key HKCU\$RegistryPath."
    }

    $beforeCursor = @(Save-Values $key $tracked 'Cursors')
    $beforeBaseSize = Get-CurrentCursorBaseSize $RegistryPath
    $accKey = $null
    $beforeAcc = @()
    $appliedLiveSize = $false

    try {
        Restore-Values $key $cursorEntries

        if ($accEntries.Count -gt 0 -and -not [string]::IsNullOrWhiteSpace($effectiveAccPath)) {
            $accKey = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey($effectiveAccPath)
            $beforeAcc = @(Save-Values $accKey @('CursorSize') 'Accessibility')
            Restore-Values $accKey $accEntries
        }

        if ($null -ne $baseSizeEntry) {
            $restoredBaseSize = if ($baseSizeEntry.Present) { [int]$baseSizeEntry.Data } else { 32 }
            Invoke-ApplyCursorSize -BaseSize $restoredBaseSize
            $appliedLiveSize = $true
        }

        Invoke-ReloadPointers
        Remove-Item -LiteralPath $snapshotPath -Force
        $verFile = Join-Path $installRoot 'installed-version.txt'
        if (Test-Path -LiteralPath $verFile -PathType Leaf) {
            Remove-Item -LiteralPath $verFile -Force -ErrorAction SilentlyContinue
        }
        return $true
    } catch {
        $failure = $_
        try {
            Restore-Values $key $beforeCursor
            if ($accKey -and $beforeAcc.Count -gt 0) {
                Restore-Values $accKey $beforeAcc
            }
            if ($appliedLiveSize) {
                Invoke-ApplyCursorSize -BaseSize $beforeBaseSize
            }
            Invoke-ReloadPointers
        } catch {
            Write-Warning "Automatic rollback could not finish: $($_.Exception.Message)"
        }
        throw $failure
    } finally {
        if ($accKey) { $accKey.Dispose() }
        $key.Dispose()
    }
}

function Find-WindhawkScript {
    foreach ($candidate in @(
        (Join-Path $RootDir 'windhawk\Install-WindhawkMod.ps1'),
        (Join-Path (Split-Path $RootDir -Parent) 'windhawk\Install-WindhawkMod.ps1')
    )) {
        if ($candidate -and (Test-Path -LiteralPath $candidate -PathType Leaf)) {
            return $candidate
        }
    }
    return $null
}

function Read-MenuCoverageChoice {
    Write-Host '  请选择覆盖范围：' -ForegroundColor White
    Write-Host '  [1] 完整 32 件套（17 系统 + 15 浏览器/Electron 扩展 · 自动配置 Windhawk）' -ForegroundColor Cyan
    Write-Host '  [2] 仅基础 17 件套（免管理员权限、零第三方依赖）' -ForegroundColor Green
    Write-Host ''
    $cov = (Read-Host '  请输入编号 [1-2，回车默认 2]').Trim()
    Write-Host ''
    if ($cov -eq '1') { return 'Full32' }
    return 'Basic17'
}

function Invoke-OptionalWindhawkSetup([string]$DestThemeDir) {
    $extDir = Join-Path $DestThemeDir 'Extended'
    if (-not (Test-Path -LiteralPath $extDir -PathType Container)) {
        Write-Warning "未找到 Extended 目录：$extDir，已跳过扩展 15 枚安装。"
        return
    }
    $whScript = Find-WindhawkScript
    if (-not $whScript) {
        Write-Warning '未找到 windhawk\Install-WindhawkMod.ps1，已跳过 Windhawk 配置。'
        return
    }
    & $whScript -Action Install -ExtendedDir $extDir -InstallWindhawkIfMissing
}

function Read-MenuSizeChoice([string]$ThemeDisplayLabel) {
    $curSize = Get-CurrentCursorBaseSize $RegistryPath
    Write-Host "  已选方案：$ThemeDisplayLabel" -ForegroundColor Cyan
    Write-Host "  当前系统指针大小：${curSize}px" -ForegroundColor DarkGray
    Write-Host ''
    Write-Host '  请选择指针大小：' -ForegroundColor White
    Write-Host '  [1] 标准 / 小号（32px · Windows 1 档，经典清爽）' -ForegroundColor Green
    Write-Host '  [2] 适中 / 中号（48px · Windows 2 档，推荐）' -ForegroundColor Cyan
    Write-Host '  [3] 大号 / 醒目（64px · Windows 3 档，2K/4K 大屏推荐）' -ForegroundColor Magenta
    Write-Host '  [4] 保持当前系统大小不变（直接回车默认）' -ForegroundColor Gray
    Write-Host '  [0] 取消（不做任何修改）' -ForegroundColor DarkGray
    Write-Host ''
    $sizeChoice = (Read-Host '  请输入大小编号 [1-4，0 取消，回车默认 4]').Trim()
    Write-Host ''
    switch ($sizeChoice) {
        '1' { return [pscustomobject]@{ Cancelled = $false; SizeArg = 'Small' } }
        '2' { return [pscustomobject]@{ Cancelled = $false; SizeArg = 'Medium' } }
        '3' { return [pscustomobject]@{ Cancelled = $false; SizeArg = 'Large' } }
        '4' { return [pscustomobject]@{ Cancelled = $false; SizeArg = '' } }
        ''  { return [pscustomobject]@{ Cancelled = $false; SizeArg = '' } }
        '0' {
            Write-Host '  已取消，未做任何修改。' -ForegroundColor Gray
            return [pscustomobject]@{ Cancelled = $true; SizeArg = '' }
        }
        default {
            Write-Host '  大小编号无效，未做任何修改。请重新双击运行后输入 1-4 或 0。' -ForegroundColor Yellow
            return [pscustomobject]@{ Cancelled = $true; SizeArg = '' }
        }
    }
}

if ($Action -eq 'CheckUpdate') {
    try {
        [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
        $OutputEncoding = [System.Text.Encoding]::UTF8
    } catch {
    }
    $probe = $null
    try {
        $probe = Resolve-ThemePackages -BaseRoot $RootDir -RequestedTheme $Theme -RequestedFps $Fps
    } catch {
    }
    try {
        Invoke-CheckAndUpdate -Probe $probe
    } catch {
        Write-Host "  检查更新失败：$($_.Exception.Message)" -ForegroundColor Red
        Write-Host "  可手动下载：$UpdateReleasesPageUrl" -ForegroundColor Yellow
        Write-Host "  夸克网盘：$QuarkPanUrl" -ForegroundColor Yellow
        exit 1
    }
    return
}

if ($Action -eq 'Menu') {
    try {
        [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
        $OutputEncoding = [System.Text.Encoding]::UTF8
    } catch {
    }

    $probe = $null
    try {
        $probe = Resolve-ThemePackages -BaseRoot $RootDir -RequestedTheme $Theme -RequestedFps $Fps
    } catch {
        Write-Host "  初始化失败：$($_.Exception.Message)" -ForegroundColor Red
        [void](Read-Host '  按回车键关闭窗口')
        return
    }

    $editionFps = [int]$probe.EditionFps
    $editionLabel = Get-EditionLabel -FpsValue $editionFps
    $currentPkgLabel = Format-VersionLabel (Get-ManifestVersion $probe.Packages[$probe.SelectedTheme].Manifest)

    Write-Host ''
    Write-Host '  ===================================================================' -ForegroundColor Magenta
    Write-Host "   Stardust Neko $currentPkgLabel（${editionLabel}）32 枚全动态 Fluent 高清鼠标指针" -ForegroundColor Cyan
    Write-Host '   17 系统原生 + 15 浏览器/Electron 扩展 · 一键安装与无损还原' -ForegroundColor White
    Write-Host '  ===================================================================' -ForegroundColor Magenta
    Write-Host ''
    Write-Host '  说明：基础 17 件套无需管理员权限；完整 32 件套会通过开源 Windhawk' -ForegroundColor Gray
    Write-Host '        接管浏览器 / 桌面软件的抓手、缩放、中键滚动与资源管理器文件拖拽/分栏光标。' -ForegroundColor Gray
    Write-Host "  备份位置：$snapshotPath" -ForegroundColor DarkGray
    Write-Host ''

    try {
        if ($probe.IsStandalone) {
            $themeLabel = Get-SchemeDisplayName -ThemeName $probe.SelectedTheme -FpsValue $editionFps
            Write-Host "  [1] 应用当前这套指针（$themeLabel）" -ForegroundColor Green
            Write-Host '  [2] 一键还原安装前的系统鼠标指针（含原指针大小）' -ForegroundColor Yellow
            Write-Host '  [3] 检查更新' -ForegroundColor Cyan
            Write-Host '  [4] 退出（不做任何修改）' -ForegroundColor Gray
            Write-Host ''
            $choice = (Read-Host '  请输入编号 [1-4] 并按回车').Trim()
            Write-Host ''
            switch ($choice) {
                '1' {
                    $sizePick = Read-MenuSizeChoice -ThemeDisplayLabel $themeLabel
                    if (-not $sizePick.Cancelled) {
                        $covMode = Read-MenuCoverageChoice
                        $result = Invoke-CursorInstall -SelectedTheme '' -RequestedFps "$editionFps" -RequestedSize $sizePick.SizeArg
                        if ($covMode -eq 'Full32') {
                            Invoke-OptionalWindhawkSetup -DestThemeDir $result.DestDir
                        }
                        Write-Host "  已成功应用：$($result.ActiveScheme)" -ForegroundColor Green
                        Write-Host "  动画帧率：$($result.AppliedFps)  |  指针大小：$($result.AppliedSize)  |  模式：$covMode" -ForegroundColor Cyan
                        Write-Host "  已注册方案：$($result.Registered)" -ForegroundColor Gray
                        Write-Host '  提示：以后想换回原指针和原大小，再次双击 Install.cmd 选择 [2] 即可还原。' -ForegroundColor Gray
                    }
                }
                '2' {
                    if (Invoke-CursorRestore) {
                        Write-Host '  已成功还原安装前的系统鼠标指针与原大小！' -ForegroundColor Green
                    } else {
                        Write-Host '  未找到备份记录，当前无需还原。' -ForegroundColor Yellow
                    }
                }
                '3' {
                    try {
                        Invoke-CheckAndUpdate -Probe $probe
                    } catch {
                        Write-Host "  检查更新失败：$($_.Exception.Message)" -ForegroundColor Red
                        Write-Host "  可手动下载：$UpdateReleasesPageUrl" -ForegroundColor Yellow
                        Write-Host "  夸克网盘：$QuarkPanUrl" -ForegroundColor Yellow
                    }
                }
                '4' {
                    Write-Host '  已退出，未做任何修改。' -ForegroundColor Gray
                }
                default {
                    Write-Host '  输入无效，未做任何修改。请重新双击运行后输入 1-4。' -ForegroundColor Yellow
                }
            }
        } else {
            Write-Host "  [1] 安装 Soft-Companion 浅色版（浅色 + 双子星猫娘 · ${editionFps} FPS）" -ForegroundColor Green
            Write-Host "  [2] 安装 Soft-Companion 深色版（深色 + 双子星猫娘 · ${editionFps} FPS）" -ForegroundColor DarkCyan
            Write-Host "  [3] 安装 Pure-Sparkle 浅色版  （浅色 + 弧边四芒星 · ${editionFps} FPS）" -ForegroundColor Cyan
            Write-Host "  [4] 安装 Pure-Sparkle 深色版  （深色 + 弧边四芒星 · ${editionFps} FPS）" -ForegroundColor Magenta
            Write-Host '  [5] 一键还原安装前的系统鼠标指针（含原指针大小）' -ForegroundColor Yellow
            Write-Host '  [6] 检查更新' -ForegroundColor Cyan
            Write-Host '  [7] 退出（不做任何修改）' -ForegroundColor Gray
            Write-Host ''
            $choice = (Read-Host '  请输入编号 [1-7] 并按回车').Trim()
            Write-Host ''
            $pickMap = @{
                '1' = 'Soft-Companion-Light'
                '2' = 'Soft-Companion-Dark'
                '3' = 'Pure-Sparkle-Light'
                '4' = 'Pure-Sparkle-Dark'
            }
            if ($pickMap.ContainsKey($choice)) {
                $targetTheme = $pickMap[$choice]
                $displayLabel = Get-SchemeDisplayName -ThemeName $targetTheme -FpsValue $editionFps
                $sizePick = Read-MenuSizeChoice -ThemeDisplayLabel $displayLabel
                if (-not $sizePick.Cancelled) {
                    $covMode = Read-MenuCoverageChoice
                    $result = Invoke-CursorInstall -SelectedTheme $targetTheme -RequestedFps "$editionFps" -RequestedSize $sizePick.SizeArg
                    if ($covMode -eq 'Full32') {
                        Invoke-OptionalWindhawkSetup -DestThemeDir $result.DestDir
                    }
                    Write-Host "  已成功应用：$($result.ActiveScheme)" -ForegroundColor Green
                    Write-Host "  动画帧率：$($result.AppliedFps)  |  指针大小：$($result.AppliedSize)  |  模式：$covMode" -ForegroundColor Cyan
                    Write-Host "  已同时注册本帧率全部 4 套方案：$($result.Registered)" -ForegroundColor Gray
                    Write-Host '  提示：以后想换回原指针和原大小，重新运行选择 [5] 即可无损还原。' -ForegroundColor Gray
                }
            } elseif ($choice -eq '5') {
                if (Invoke-CursorRestore) {
                    Write-Host '  已成功还原安装前的系统鼠标指针与原大小！' -ForegroundColor Green
                } else {
                    Write-Host '  未找到备份记录，当前无需还原。' -ForegroundColor Yellow
                }
            } elseif ($choice -eq '6') {
                try {
                    Invoke-CheckAndUpdate -Probe $probe
                } catch {
                    Write-Host "  检查更新失败：$($_.Exception.Message)" -ForegroundColor Red
                    Write-Host "  可手动下载：$UpdateReleasesPageUrl" -ForegroundColor Yellow
                    Write-Host "  夸克网盘：$QuarkPanUrl" -ForegroundColor Yellow
                }
            } elseif ($choice -eq '7') {
                Write-Host '  已退出，未做任何修改。' -ForegroundColor Gray
            } else {
                Write-Host '  输入无效，未做任何修改。请重新双击运行后输入 1-7。' -ForegroundColor Yellow
            }
        }
    } catch {
        Write-Host "  操作失败：$($_.Exception.Message)" -ForegroundColor Red
    }

    Write-Host ''
    [void](Read-Host '  按回车键关闭窗口')
    return
}

if ($Action -eq 'Validate') {
    $t30 = Join-Path (Join-Path $RootDir 'themes') '30fps'
    $t60 = Join-Path (Join-Path $RootDir 'themes') '60fps'
    if ([string]::IsNullOrWhiteSpace($Fps) -and (Test-Path -LiteralPath $t30 -PathType Container) -and (Test-Path -LiteralPath $t60 -PathType Container)) {
        $r30 = Resolve-ThemePackages -BaseRoot $t30 -RequestedTheme $Theme -RequestedFps '30'
        $r60 = Resolve-ThemePackages -BaseRoot $t60 -RequestedTheme $Theme -RequestedFps '60'
        Write-Host "Validated separated editions: 30fps ($($r30.Packages.Count) themes) & 60fps ($($r60.Packages.Count) themes)."
        return
    }
    $resolved = Resolve-ThemePackages -BaseRoot $RootDir -RequestedTheme $Theme -RequestedFps $Fps
    $names = @($resolved.Packages.Keys) -join ', '
    Write-Host "Validated $($resolved.Packages.Count) theme(s) ($names) @ $($resolved.EditionFps) FPS; default selection: $($resolved.SelectedTheme)."
    return
}

if ($Action -eq 'Restore') {
    if (Invoke-CursorRestore) {
        Write-Host 'Restored the previous Windows pointer configuration.'
    } else {
        Write-Host 'There are no saved pointer settings to restore.'
    }
    return
}

# Install action
$result = Invoke-CursorInstall -SelectedTheme $Theme -RequestedFps $Fps -RequestedSize $Size
if ($Mode -eq 'Full32') {
    Invoke-OptionalWindhawkSetup -DestThemeDir $result.DestDir
}
$sizeNote = if (-not [string]::IsNullOrWhiteSpace($Size)) { " Size: $($result.AppliedSize)." } else { '' }
Write-Host "Applied $($result.ActiveScheme) ($($result.AppliedFps), $Mode).$sizeNote Registered scheme(s): $($result.Registered)."
Write-Host 'Run Install.cmd (Restore) or Install-Cursors.ps1 -Action Restore to revert to your previous pointers.'
