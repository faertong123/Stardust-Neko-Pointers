param(
    [ValidateSet('Install', 'Restore', 'Validate', 'Menu')]
    [string]$Action = 'Validate',

    [ValidateSet('', 'Soft-Companion-Light', 'Soft-Companion-Dark', 'Pure-Sparkle-Light', 'Pure-Sparkle-Dark')]
    [string]$Theme = '',

    [ValidateSet('', '30', '60')]
    [string]$Fps = '',

    [ValidateSet('', 'Small', 'Medium', 'Large', '1', '2', '3', '32', '48', '64')]
    [string]$Size = '',

    [string]$RootDir = $PSScriptRoot,

    [string]$RegistryPath = 'Control Panel\Cursors',

    [string]$AccessibilityRegistryPath = '',

    [switch]$SkipReload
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
$relPathPattern = '^(Normal-Still\.cur|(Motions|Motions-60fps|Shapes)/[a-z0-9-]+\.(ani|cur))$'

$localAppData = $env:LOCALAPPDATA
if ([string]::IsNullOrWhiteSpace($localAppData)) {
    throw 'LOCALAPPDATA environment variable is not set.'
}
$installRoot = Join-Path $localAppData 'Stardust-Neko-Pointers'
$assetsRoot = Join-Path $installRoot 'v2.1'
$snapshotPath = Join-Path $installRoot 'previous-pointers.clixml'

function Get-SchemeDisplayName([string]$ThemeName, [int]$FpsValue) {
    if ($FpsValue -eq 60) {
        return [string]$schemeDisplayNames60[$ThemeName]
    }
    return [string]$schemeDisplayNames30[$ThemeName]
}

function Resolve-FpsValue([string]$FpsInput) {
    if ([string]::IsNullOrWhiteSpace($FpsInput)) {
        return 30
    }
    switch ($FpsInput.Trim()) {
        '30' { return 30 }
        '60' { return 60 }
        default { throw "Invalid framerate option: '$FpsInput' (expected 30 or 60)" }
    }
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

function Read-SchemeManifest([string]$ThemeDir, [string]$FileName = 'Scheme.json') {
    $schemeFile = Join-Path $ThemeDir $FileName
    if (-not (Test-Path -LiteralPath $schemeFile -PathType Leaf)) {
        return $null
    }
    $raw = Get-Content -Raw -Encoding UTF8 -LiteralPath $schemeFile
    return ($raw | ConvertFrom-Json)
}

function Test-ManifestObject($Manifest, [string]$ExpectedTheme, [string]$ThemeDir, [string]$ManifestLabel) {
    if (-not $Manifest) {
        throw "Missing $ManifestLabel in $ThemeDir"
    }
    $manifestTheme = [string]$Manifest.Theme
    if ($manifestTheme -cne $ExpectedTheme) {
        throw "Theme mismatch in ${ThemeDir}\${ManifestLabel}: expected '$ExpectedTheme', found '$manifestTheme'."
    }
    if (-not $Manifest.Roles) {
        throw "Missing Roles object in $ThemeDir\$ManifestLabel"
    }

    $provided = @($Manifest.Roles.PSObject.Properties.Name)
    if ($provided.Count -ne $roles.Count -or (Compare-Object $roles $provided -CaseSensitive)) {
        throw "Invalid role list in $ThemeDir\$ManifestLabel"
    }

    foreach ($role in $roles) {
        $relPath = [string]$Manifest.Roles.$role
        if ($relPath -cnotmatch $relPathPattern) {
            throw "Invalid cursor path for '$role' in ${ThemeDir}\${ManifestLabel}: $relPath"
        }
        $diskPath = Join-Path $ThemeDir ($relPath -replace '/', '\')
        if (-not (Test-Path -LiteralPath $diskPath -PathType Leaf)) {
            throw "Missing cursor file for '$role' ($ManifestLabel): $diskPath"
        }
    }

    return $Manifest
}

function Test-ThemePackage([string]$ExpectedTheme, [string]$ThemeDir) {
    $m30 = Read-SchemeManifest $ThemeDir 'Scheme.json'
    [void](Test-ManifestObject -Manifest $m30 -ExpectedTheme $ExpectedTheme -ThemeDir $ThemeDir -ManifestLabel 'Scheme.json')

    $m60 = Read-SchemeManifest $ThemeDir 'Scheme-60fps.json'
    if ($m60) {
        [void](Test-ManifestObject -Manifest $m60 -ExpectedTheme $ExpectedTheme -ThemeDir $ThemeDir -ManifestLabel 'Scheme-60fps.json')
    }

    return [pscustomobject]@{
        Manifest30 = $m30
        Manifest60 = $m60
    }
}

function Resolve-ThemePackages([string]$BaseRoot, [string]$RequestedTheme) {
    if (-not (Test-Path -LiteralPath $BaseRoot -PathType Container)) {
        throw "Root directory does not exist: $BaseRoot"
    }

    $discovered = [ordered]@{}
    $requireAll = $false
    $selectedTheme = $RequestedTheme

    $themesSubdir = Join-Path $BaseRoot 'themes'
    $localSchemePath = Join-Path $BaseRoot 'Scheme.json'

    if (Test-Path -LiteralPath $themesSubdir -PathType Container) {
        $requireAll = $true
        foreach ($candidate in $allThemes) {
            $candidateDir = Join-Path $themesSubdir $candidate
            if (Test-Path -LiteralPath (Join-Path $candidateDir 'Scheme.json') -PathType Leaf) {
                $discovered[$candidate] = $candidateDir
            }
        }
        if ([string]::IsNullOrWhiteSpace($selectedTheme)) {
            $selectedTheme = 'Soft-Companion-Light'
        }
    } elseif (Test-Path -LiteralPath $localSchemePath -PathType Leaf) {
        $localManifest = Read-SchemeManifest $BaseRoot 'Scheme.json'
        $localThemeName = [string]$localManifest.Theme
        if ($localThemeName -notin $allThemes) {
            throw "Unknown theme '$localThemeName' in $localSchemePath"
        }
        $discovered[$localThemeName] = $BaseRoot
        if ([string]::IsNullOrWhiteSpace($selectedTheme)) {
            $selectedTheme = $localThemeName
        }

        $parentDir = Split-Path $BaseRoot -Parent
        if ($parentDir -and (Test-Path -LiteralPath $parentDir -PathType Container)) {
            foreach ($candidate in $allThemes) {
                if (-not $discovered.Contains($candidate)) {
                    $siblingDir = Join-Path $parentDir $candidate
                    $siblingManifest = Read-SchemeManifest $siblingDir 'Scheme.json'
                    if ($siblingManifest -and ([string]$siblingManifest.Theme -ceq $candidate)) {
                        $discovered[$candidate] = $siblingDir
                    }
                }
            }
        }
    } else {
        $probeRoots = @($BaseRoot)
        $parentDir = Split-Path $BaseRoot -Parent
        if ($parentDir) {
            $probeRoots += $parentDir
        }
        foreach ($probeRoot in $probeRoots) {
            if (-not (Test-Path -LiteralPath $probeRoot -PathType Container)) {
                continue
            }
            foreach ($candidate in $allThemes) {
                if (-not $discovered.Contains($candidate)) {
                    $candidateDir = Join-Path $probeRoot $candidate
                    $candidateManifest = Read-SchemeManifest $candidateDir 'Scheme.json'
                    if ($candidateManifest -and ([string]$candidateManifest.Theme -ceq $candidate)) {
                        $discovered[$candidate] = $candidateDir
                    }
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
                throw "Repository root mode requires all 4 themes; missing '$required' under $themesSubdir"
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
    foreach ($tName in $allThemes) {
        if ($discovered.Contains($tName)) {
            $tDir = $discovered[$tName]
            $manifests = Test-ThemePackage -ExpectedTheme $tName -ThemeDir $tDir
            $validated[$tName] = [pscustomobject]@{
                Name       = $tName
                Source     = $tDir
                Manifest30 = $manifests.Manifest30
                Manifest60 = $manifests.Manifest60
                Has60Fps   = ($null -ne $manifests.Manifest60)
            }
        }
    }

    return [pscustomobject]@{
        SelectedTheme = $selectedTheme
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
    foreach ($rootFile in @('Normal-Still.cur', 'Scheme.json', 'Scheme-60fps.json')) {
        $srcFile = Join-Path $Package.Source $rootFile
        if (Test-Path -LiteralPath $srcFile -PathType Leaf) {
            Copy-Item -LiteralPath $srcFile -Destination $DestThemeDir -Force
        }
    }
    foreach ($subDir in @('Motions', 'Motions-60fps', 'Shapes')) {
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
    $resolved = Resolve-ThemePackages -BaseRoot $RootDir -RequestedTheme $SelectedTheme
    $fpsValue = Resolve-FpsValue $RequestedFps
    $sizeSpec = Resolve-SizeSpec $RequestedSize
    if ($assetsRoot.Contains(',')) {
        throw "Windows cursor scheme paths cannot contain a comma: $assetsRoot"
    }

    $selectedPkg = $resolved.Packages[$resolved.SelectedTheme]
    if ($fpsValue -eq 60 -and -not $selectedPkg.Has60Fps) {
        throw "60 FPS edition (Scheme-60fps.json) is not available for theme '$($resolved.SelectedTheme)'."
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

        $entry30 = Build-SchemeEntry -ThemeName $tName -FpsValue 30 -Manifest $pkg.Manifest30 -DestThemeDir $destThemeDir
        $schemeEntries["${tName}@30"] = $entry30

        if ($pkg.Has60Fps) {
            $entry60 = Build-SchemeEntry -ThemeName $tName -FpsValue 60 -Manifest $pkg.Manifest60 -DestThemeDir $destThemeDir
            $schemeEntries["${tName}@60"] = $entry60
        }
    }

    $activeKey = "$($resolved.SelectedTheme)@$fpsValue"
    $activeEntry = $schemeEntries[$activeKey]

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

        foreach ($entryKey in $schemeEntries.Keys) {
            $entry = $schemeEntries[$entryKey]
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

        $registeredText = $schemeNamesToWrite -join ', '
        $appliedSizeText = if ($null -ne $sizeSpec) { $sizeSpec.Label } else { '保持原大小' }
        return [pscustomobject]@{
            ActiveScheme = $activeEntry.SchemeName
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

function Read-MenuFpsChoice([string]$ThemeDisplayLabel) {
    Write-Host "  已选主题：$ThemeDisplayLabel" -ForegroundColor Cyan
    Write-Host ''
    Write-Host '  请选择动画帧率版本：' -ForegroundColor White
    Write-Host '  [1] 60 FPS 丝滑高刷版（推荐 · 原生 60Hz 动画更流畅，直接回车默认）' -ForegroundColor Green
    Write-Host '  [2] 30 FPS 经典兼容版（保留原版节奏 · 占用更轻）' -ForegroundColor Cyan
    Write-Host '  [0] 取消（不做任何修改）' -ForegroundColor DarkGray
    Write-Host ''
    $fpsChoice = (Read-Host '  请输入帧率编号 [1-2，0 取消，回车默认 1]').Trim()
    Write-Host ''
    switch ($fpsChoice) {
        '1' { return [pscustomobject]@{ Cancelled = $false; FpsArg = '60' } }
        ''  { return [pscustomobject]@{ Cancelled = $false; FpsArg = '60' } }
        '2' { return [pscustomobject]@{ Cancelled = $false; FpsArg = '30' } }
        '0' {
            Write-Host '  已取消，未做任何修改。' -ForegroundColor Gray
            return [pscustomobject]@{ Cancelled = $true; FpsArg = '' }
        }
        default {
            Write-Host '  帧率编号无效，未做任何修改。请重新双击运行后输入 1-2 或 0。' -ForegroundColor Yellow
            return [pscustomobject]@{ Cancelled = $true; FpsArg = '' }
        }
    }
}

function Read-MenuSizeChoice([string]$ThemeDisplayLabel, [string]$FpsLabel) {
    $curSize = Get-CurrentCursorBaseSize $RegistryPath
    Write-Host "  已选方案：$ThemeDisplayLabel · ${FpsLabel} FPS" -ForegroundColor Cyan
    Write-Host "  当前系统指针大小：${curSize}px" -ForegroundColor DarkGray
    Write-Host ''
    Write-Host '  请选择指针大小：' -ForegroundColor White
    Write-Host '  [1] 标准 / 小号（32px · Windows 1 档，经典清爽）' -ForegroundColor Green
    Write-Host '  [2] 适中 / 中号（48px · Windows 2 档，看清小Gem头像推荐）' -ForegroundColor Cyan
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

if ($Action -eq 'Menu') {
    try {
        [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
        $OutputEncoding = [System.Text.Encoding]::UTF8
    } catch {
    }

    $localSchemeFile = Join-Path $RootDir 'Scheme.json'
    $isStandalone = Test-Path -LiteralPath $localSchemeFile -PathType Leaf

    Write-Host ''
    Write-Host '  ===================================================================' -ForegroundColor Magenta
    Write-Host '   Stardust Neko v2（星尘猫灵 / 哈基米）现代 Fluent 高清鼠标指针' -ForegroundColor Cyan
    Write-Host '   免管理员一键安装与还原（4套主题 · 30/60 FPS 双帧率 · 3档大小）' -ForegroundColor White
    Write-Host '  ===================================================================' -ForegroundColor Magenta
    Write-Host ''
    Write-Host '  说明：无需管理员权限；首次安装会自动备份你原来的鼠标指针与大小，' -ForegroundColor Gray
    Write-Host '        并将素材复制到当前用户目录后立即生效，随时可一键无损还原。' -ForegroundColor Gray
    Write-Host "  备份位置：$snapshotPath" -ForegroundColor DarkGray
    Write-Host ''

    try {
        if ($isStandalone) {
            $manifest = Read-SchemeManifest $RootDir 'Scheme.json'
            $themeLabel = if ($manifest -and $manifest.Theme) { [string]$manifest.Theme } else { '当前主题' }
            $has60Local = Test-Path -LiteralPath (Join-Path $RootDir 'Scheme-60fps.json') -PathType Leaf
            Write-Host "  [1] 应用当前这套指针（$themeLabel）" -ForegroundColor Green
            Write-Host '  [2] 一键还原安装前的系统鼠标指针（含原指针大小）' -ForegroundColor Yellow
            Write-Host '  [3] 退出（不做任何修改）' -ForegroundColor Gray
            Write-Host ''
            $choice = (Read-Host '  请输入编号 [1-3] 并按回车').Trim()
            Write-Host ''
            switch ($choice) {
                '1' {
                    $fpsPick = if ($has60Local) {
                        Read-MenuFpsChoice -ThemeDisplayLabel $themeLabel
                    } else {
                        [pscustomobject]@{ Cancelled = $false; FpsArg = '30' }
                    }
                    if (-not $fpsPick.Cancelled) {
                        $sizePick = Read-MenuSizeChoice -ThemeDisplayLabel $themeLabel -FpsLabel $fpsPick.FpsArg
                        if (-not $sizePick.Cancelled) {
                            $result = Invoke-CursorInstall -SelectedTheme '' -RequestedFps $fpsPick.FpsArg -RequestedSize $sizePick.SizeArg
                            Write-Host "  已成功应用：$($result.ActiveScheme)" -ForegroundColor Green
                            Write-Host "  动画帧率：$($result.AppliedFps)  |  指针大小：$($result.AppliedSize)" -ForegroundColor Cyan
                            Write-Host "  已注册方案：$($result.Registered)" -ForegroundColor Gray
                            Write-Host '  提示：以后想换回原指针和原大小，再次双击 Install.cmd 选择 [2] 即可还原。' -ForegroundColor Gray
                        }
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
                    Write-Host '  已退出，未做任何修改。' -ForegroundColor Gray
                }
                default {
                    Write-Host '  输入无效，未做任何修改。请重新双击运行后输入 1-3。' -ForegroundColor Yellow
                }
            }
        } else {
            Write-Host '  [1] 安装 Soft-Companion 浅色版（Fluent 瓷白指针 + 无白边小Gem动态伴侣）' -ForegroundColor Green
            Write-Host '  [2] 安装 Soft-Companion 深色版（Fluent 深空紫黑 + 无白边小Gem动态伴侣）' -ForegroundColor DarkCyan
            Write-Host '  [3] 安装 Pure-Sparkle 浅色版  （Fluent 瓷白指针 + 弧边 Gemini 四芒星）' -ForegroundColor Cyan
            Write-Host '  [4] 安装 Pure-Sparkle 深色版  （Fluent 深空紫黑 + 弧边 Gemini 四芒星）' -ForegroundColor Magenta
            Write-Host '  [5] 一键还原安装前的系统鼠标指针（含原指针大小）' -ForegroundColor Yellow
            Write-Host '  [6] 退出（不做任何修改）' -ForegroundColor Gray
            Write-Host ''
            $choice = (Read-Host '  请输入编号 [1-6] 并按回车').Trim()
            Write-Host ''
            $pickMap = @{
                '1' = 'Soft-Companion-Light'
                '2' = 'Soft-Companion-Dark'
                '3' = 'Pure-Sparkle-Light'
                '4' = 'Pure-Sparkle-Dark'
            }
            if ($pickMap.ContainsKey($choice)) {
                $targetTheme = $pickMap[$choice]
                $targetDir = Join-Path (Join-Path $RootDir 'themes') $targetTheme
                $has60Target = Test-Path -LiteralPath (Join-Path $targetDir 'Scheme-60fps.json') -PathType Leaf
                $fpsPick = if ($has60Target) {
                    Read-MenuFpsChoice -ThemeDisplayLabel $schemeDisplayNames30[$targetTheme]
                } else {
                    [pscustomobject]@{ Cancelled = $false; FpsArg = '30' }
                }
                if (-not $fpsPick.Cancelled) {
                    $sizePick = Read-MenuSizeChoice -ThemeDisplayLabel $schemeDisplayNames30[$targetTheme] -FpsLabel $fpsPick.FpsArg
                    if (-not $sizePick.Cancelled) {
                        $result = Invoke-CursorInstall -SelectedTheme $targetTheme -RequestedFps $fpsPick.FpsArg -RequestedSize $sizePick.SizeArg
                        Write-Host "  已成功应用：$($result.ActiveScheme)" -ForegroundColor Green
                        Write-Host "  动画帧率：$($result.AppliedFps)  |  指针大小：$($result.AppliedSize)" -ForegroundColor Cyan
                        Write-Host "  已同时注册全部方案：$($result.Registered)" -ForegroundColor Gray
                        Write-Host '  提示：可在「鼠标属性 → 指针」里随时切换 30fps/60fps 方案，或重新运行选 [5] 无损还原。' -ForegroundColor Gray
                    }
                }
            } elseif ($choice -eq '5') {
                if (Invoke-CursorRestore) {
                    Write-Host '  已成功还原安装前的系统鼠标指针与原大小！' -ForegroundColor Green
                } else {
                    Write-Host '  未找到备份记录，当前无需还原。' -ForegroundColor Yellow
                }
            } elseif ($choice -eq '6') {
                Write-Host '  已退出，未做任何修改。' -ForegroundColor Gray
            } else {
                Write-Host '  输入无效，未做任何修改。请重新双击运行后输入 1-6。' -ForegroundColor Yellow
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
    $resolved = Resolve-ThemePackages -BaseRoot $RootDir -RequestedTheme $Theme
    $names = @($resolved.Packages.Keys) -join ', '
    $has60Count = @($resolved.Packages.Values | Where-Object { $_.Has60Fps }).Count
    Write-Host "Validated $($resolved.Packages.Count) theme(s) ($names); 60fps ready: $has60Count; default selection: $($resolved.SelectedTheme)."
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
$sizeNote = if (-not [string]::IsNullOrWhiteSpace($Size)) { " Size: $($result.AppliedSize)." } else { '' }
Write-Host "Applied $($result.ActiveScheme) ($($result.AppliedFps)).$sizeNote Registered scheme(s): $($result.Registered)."
Write-Host 'Run Install.cmd (Restore) or Install-Cursors.ps1 -Action Restore to revert to your previous pointers.'
