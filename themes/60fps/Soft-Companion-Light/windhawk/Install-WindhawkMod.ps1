param(
    [ValidateSet('Install', 'UpdateSettings', 'Disable')]
    [string]$Action = 'Install',

    [string]$ExtendedDir = '',

    [switch]$InstallWindhawkIfMissing,

    [switch]$ForceRecompile
)

$ErrorActionPreference = 'Stop'

$ModId = 'local@stardust-neko-extra-cursors'
$CompilerDir = 'C:\Program Files\Windhawk\Compiler'
$Clang = Join-Path $CompilerDir 'bin\clang++.exe'
$EngineBase = 'C:\Program Files\Windhawk\Engine'
$SrcLocal = Join-Path $PSScriptRoot 'stardust-neko-extra-cursors.wh.cpp'
$LogPath = Join-Path $env:TEMP 'stardust-neko-windhawk.log'

$SettingMap = [ordered]@{
    'PanCenter'    = 'ext-pan-center.ani'
    'PanUp'        = 'ext-pan-up.ani'
    'PanDown'      = 'ext-pan-down.ani'
    'PanLeft'      = 'ext-pan-left.ani'
    'PanRight'     = 'ext-pan-right.ani'
    'Grab'         = 'ext-grab.ani'
    'Grabbing'     = 'ext-grabbing.ani'
    'ZoomIn'       = 'ext-zoom-in.ani'
    'ZoomOut'      = 'ext-zoom-out.ani'
    'Cell'         = 'ext-cell.ani'
    'VerticalText' = 'ext-vertical-text.ani'
    'Alias'        = 'ext-alias.ani'
    'Copy'         = 'ext-copy.ani'
    'ColResize'    = 'ext-col-resize.ani'
    'RowResize'    = 'ext-row-resize.ani'
}

function Write-WhLog([string]$Message) {
    $line = "[{0:yyyy-MM-dd HH:mm:ss}] {1}" -f (Get-Date), $Message
    try {
        [IO.File]::AppendAllText($LogPath, $line + "`r`n", (New-Object System.Text.UTF8Encoding($false)))
    } catch {
    }
}

function Test-IsAdmin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    $p = New-Object Security.Principal.WindowsPrincipal($id)
    return $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Ensure-WindhawkServiceRunning {
    try {
        $svc = Get-Service -Name 'Windhawk' -ErrorAction SilentlyContinue
        if ($svc -and $svc.Status -ne 'Running') {
            Write-WhLog "Starting Windhawk service (current=$($svc.Status))"
            Start-Service -Name 'Windhawk' -ErrorAction SilentlyContinue
        }
    } catch {
        Write-WhLog "Service check warning: $($_.Exception.Message)"
    }
}

function Copy-WindhawkCompilerLibs {
    $libTargets = @(
        @{ Sub = '64'; Triple = 'x86_64-w64-mingw32' },
        @{ Sub = '32'; Triple = 'i686-w64-mingw32' }
    )
    $pairs = @(
        @('libc++.dll', 'libc++.whl'),
        @('libunwind.dll', 'libunwind.whl'),
        @('windhawk-mod-shim.dll', 'windhawk-mod-shim.dll')
    )
    foreach ($tgt in $libTargets) {
        $srcBin = Join-Path $CompilerDir "$($tgt.Triple)\bin"
        $dstDir = "C:\ProgramData\Windhawk\Engine\Mods\$($tgt.Sub)"
        New-Item -ItemType Directory -Force -Path $dstDir | Out-Null
        foreach ($pair in $pairs) {
            $srcFile = Join-Path $srcBin $pair[0]
            $dstFile = Join-Path $dstDir $pair[1]
            if (-not (Test-Path -LiteralPath $srcFile -PathType Leaf)) {
                Write-WhLog "Missing compiler runtime: $srcFile"
                continue
            }
            $needCopy = $true
            if (Test-Path -LiteralPath $dstFile -PathType Leaf) {
                $sInfo = Get-Item -LiteralPath $srcFile
                $dInfo = Get-Item -LiteralPath $dstFile
                if ($sInfo.Length -eq $dInfo.Length -and $sInfo.LastWriteTimeUtc -eq $dInfo.LastWriteTimeUtc) {
                    $needCopy = $false
                }
            }
            if ($needCopy) {
                try {
                    Copy-Item -LiteralPath $srcFile -Destination $dstFile -Force -ErrorAction Stop
                    Write-WhLog "Copied runtime $($tgt.Sub): $($pair[0]) -> $($pair[1])"
                } catch {
                    if (Test-Path -LiteralPath $dstFile -PathType Leaf) {
                        Write-WhLog "Runtime in use, keeping existing $($dstFile): $($_.Exception.Message)"
                    } else {
                        throw "Failed to copy Windhawk runtime $srcFile -> $dstFile : $($_.Exception.Message)"
                    }
                }
            }
        }
    }
}

function Hide-WindhawkTrayIcon {
    try {
        $k = [Microsoft.Win32.Registry]::LocalMachine.CreateSubKey('SOFTWARE\Windhawk\Settings')
        try {
            $k.SetValue('HideTrayIcon', 1, [Microsoft.Win32.RegistryValueKind]::DWord)
            Write-WhLog 'Set HKLM\SOFTWARE\Windhawk\Settings\HideTrayIcon = 1'
        } finally {
            $k.Dispose()
        }
        $whExe = 'C:\Program Files\Windhawk\windhawk.exe'
        if (Test-Path -LiteralPath $whExe -PathType Leaf) {
            Start-Process -FilePath $whExe -ArgumentList '-app-settings-changed' -WindowStyle Hidden -Wait:$false -ErrorAction SilentlyContinue | Out-Null
            Write-WhLog 'Notified windhawk.exe -app-settings-changed'
        }
    } catch {
        Write-WhLog "HideTrayIcon warning: $($_.Exception.Message)"
    }
}

function Remove-WindhawkDesktopShortcut {
    $candidates = @()
    foreach ($dir in @(
        (Join-Path $env:PUBLIC 'Desktop'),
        (Join-Path $env:USERPROFILE 'Desktop'),
        ([Environment]::GetFolderPath('CommonDesktopDirectory')),
        ([Environment]::GetFolderPath('DesktopDirectory'))
    )) {
        if (-not [string]::IsNullOrWhiteSpace($dir)) {
            $lnk = Join-Path $dir 'Windhawk.lnk'
            if ($candidates -notcontains $lnk) {
                $candidates += $lnk
            }
        }
    }
    foreach ($lnk in $candidates) {
        if (Test-Path -LiteralPath $lnk -PathType Leaf) {
            try {
                Remove-Item -LiteralPath $lnk -Force -ErrorAction Stop
                Write-WhLog "Removed desktop shortcut: $lnk"
            } catch {
                Write-WhLog "Remove shortcut warning ($lnk): $($_.Exception.Message)"
            }
        }
    }
}

function Ensure-WindhawkInstalled {
    if (Test-Path -LiteralPath $Clang -PathType Leaf) {
        return $true
    }
    if (-not $InstallWindhawkIfMissing) {
        Write-Host '  未检测到 Windhawk（C:\Program Files\Windhawk）。' -ForegroundColor Yellow
        Write-Host '  如需启用全部 15 个浏览器/Electron 扩展光标，请安装 Windhawk：' -ForegroundColor Gray
        Write-Host '    winget install --id RamenSoftware.Windhawk --exact' -ForegroundColor Cyan
        return $false
    }
    Write-Host '  正在通过 winget 安装开源工具 Windhawk（RamenSoftware.Windhawk）...' -ForegroundColor Cyan
    & winget install --id RamenSoftware.Windhawk --exact --accept-package-agreements --accept-source-agreements
    Start-Sleep -Seconds 3
    if (Test-Path -LiteralPath $Clang -PathType Leaf) {
        return $true
    }
    Write-Warning 'Windhawk 安装完成但暂未找到 Compiler\bin\clang++.exe，请先打开一次 Windhawk 再重试。'
    return $false
}

function Get-ModMetadata([string]$Path) {
    $head = [IO.File]::ReadAllText($Path, [Text.Encoding]::UTF8)
    $mVer = [regex]::Match($head, '(?m)^//\s*@version\s+(\S+)')
    if (-not $mVer.Success) {
        throw "Missing // @version in $Path"
    }
    return $mVer.Groups[1].Value
}

function Invoke-ApplyModSettings([string]$ExtDir, [string]$ModVersion, [string]$DllName) {
    $regBase = "SOFTWARE\Windhawk\Engine\Mods\$ModId"
    $k = [Microsoft.Win32.Registry]::LocalMachine.CreateSubKey($regBase)
    try {
        if ($DllName) {
            $k.SetValue('LibraryFileName', $DllName, [Microsoft.Win32.RegistryValueKind]::String)
        }
        $k.SetValue('Disabled', 0, [Microsoft.Win32.RegistryValueKind]::DWord)
        $k.SetValue('Include', '*', [Microsoft.Win32.RegistryValueKind]::String)
        $k.SetValue('Exclude', '', [Microsoft.Win32.RegistryValueKind]::String)
        $k.SetValue('Architecture', '', [Microsoft.Win32.RegistryValueKind]::String)
        if ($ModVersion) {
            $k.SetValue('Version', $ModVersion, [Microsoft.Win32.RegistryValueKind]::String)
        }
        $ts = [int]([DateTimeOffset]::UtcNow.ToUnixTimeSeconds())
        $k.SetValue('SettingsChangeTime', $ts, [Microsoft.Win32.RegistryValueKind]::DWord)
    } finally {
        $k.Dispose()
    }

    $ks = [Microsoft.Win32.Registry]::LocalMachine.CreateSubKey("$regBase\Settings")
    try {
        $ks.SetValue('CursorSizeOverride', 0, [Microsoft.Win32.RegistryValueKind]::DWord)
        foreach ($entry in $SettingMap.GetEnumerator()) {
            $fpath = Join-Path $ExtDir $entry.Value
            if (-not (Test-Path -LiteralPath $fpath -PathType Leaf)) {
                throw "Missing extended cursor file: $fpath"
            }
            $ks.SetValue("$($entry.Key).curFile", $fpath, [Microsoft.Win32.RegistryValueKind]::String)
            $ks.SetValue("$($entry.Key).keepOriginal", 0, [Microsoft.Win32.RegistryValueKind]::DWord)
        }
    } finally {
        $ks.Dispose()
    }
}

if ($Action -eq 'Disable') {
    if (-not (Test-IsAdmin)) {
        Write-Warning '禁用 Windhawk Mod 需要管理员权限，已跳过。你可以在 Windhawk 中手动关闭 stardust-neko-extra-cursors。'
        return
    }
    $regBase = "SOFTWARE\Windhawk\Engine\Mods\$ModId"
    $k = [Microsoft.Win32.Registry]::LocalMachine.OpenSubKey($regBase, $true)
    if ($k) {
        try {
            $k.SetValue('Disabled', 1, [Microsoft.Win32.RegistryValueKind]::DWord)
            $ts = [int]([DateTimeOffset]::UtcNow.ToUnixTimeSeconds())
            $k.SetValue('SettingsChangeTime', $ts, [Microsoft.Win32.RegistryValueKind]::DWord)
            Write-Host '  已禁用 Windhawk 扩展光标 Mod。' -ForegroundColor Green
        } finally {
            $k.Dispose()
        }
    }
    return
}

if ([string]::IsNullOrWhiteSpace($ExtendedDir)) {
    $ExtendedDir = Join-Path $env:LOCALAPPDATA 'Stardust-Neko-Pointers\v3.0-60fps\Soft-Companion-Light\Extended'
}
if (-not (Test-Path -LiteralPath $ExtendedDir -PathType Container)) {
    throw "Extended cursor directory not found: $ExtendedDir"
}

if (-not (Test-IsAdmin)) {
    if (Test-Path -LiteralPath $LogPath -PathType Leaf) {
        Remove-Item -LiteralPath $LogPath -Force -ErrorAction SilentlyContinue
    }
    Write-Host '  安装/更新 Windhawk 扩展光标需要一次管理员授权，正在请求 UAC...' -ForegroundColor Cyan
    $argList = @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass',
        '-File', "`"$PSCommandPath`"",
        '-Action', $Action,
        '-ExtendedDir', "`"$ExtendedDir`""
    )
    if ($InstallWindhawkIfMissing) { $argList += '-InstallWindhawkIfMissing' }
    if ($ForceRecompile) { $argList += '-ForceRecompile' }
    $proc = Start-Process -FilePath 'powershell.exe' -ArgumentList $argList -Verb RunAs -Wait -PassThru
    if ($proc.ExitCode -ne 0) {
        Write-Host "  Windhawk 扩展安装失败（退出码 $($proc.ExitCode)）。日志如下：" -ForegroundColor Red
        if (Test-Path -LiteralPath $LogPath -PathType Leaf) {
            Get-Content -LiteralPath $LogPath -Encoding UTF8 | ForEach-Object { Write-Host "    $_" -ForegroundColor DarkYellow }
        }
        throw "Elevated Windhawk mod setup exited with code $($proc.ExitCode)"
    }
    Write-Host '  Windhawk 扩展 15 枚光标已激活！文件资源管理器拖拽/分栏光标实时生效，此前已打开的浏览器 / 桌面软件完全关闭后重开一次即可生效。' -ForegroundColor Green
    return
}

try {
    Write-WhLog "=== Start elevated setup Action=$Action ExtendedDir=$ExtendedDir ==="
    if (-not (Ensure-WindhawkInstalled)) {
        throw 'Windhawk is not installed.'
    }
    Remove-WindhawkDesktopShortcut
    Ensure-WindhawkServiceRunning

    if ($Action -eq 'UpdateSettings') {
        Invoke-ApplyModSettings -ExtDir $ExtendedDir -ModVersion '' -DllName ''
        Write-WhLog 'Updated settings successfully.'
        Write-Host '  已热更新 Windhawk 扩展 15 枚光标路径！' -ForegroundColor Green
        exit 0
    }

    if (-not (Test-Path -LiteralPath $SrcLocal -PathType Leaf)) {
        throw "Missing Windhawk mod source: $SrcLocal"
    }

    $modVer = Get-ModMetadata $SrcLocal
    $srcWh = "C:\ProgramData\Windhawk\ModsSource\$ModId.wh.cpp"
    New-Item -ItemType Directory -Force -Path (Split-Path $srcWh -Parent) | Out-Null
    Copy-Item -LiteralPath $SrcLocal -Destination $srcWh -Force

    $versions = @(Get-ChildItem -LiteralPath $EngineBase -Directory | Sort-Object Name)
    if ($versions.Count -eq 0) {
        throw "No Windhawk Engine version found under $EngineBase"
    }
    $engineDir = $versions[-1].FullName

    # Always ensure Windhawk C++ runtime libs (.whl + mod-shim) exist in Engine\Mods\<64|32>
    Copy-WindhawkCompilerLibs

    $existing64 = @(Get-ChildItem -LiteralPath 'C:\ProgramData\Windhawk\Engine\Mods\64' -Filter "${ModId}_${modVer}_*.dll" -ErrorAction SilentlyContinue)
    $existing32 = @(Get-ChildItem -LiteralPath 'C:\ProgramData\Windhawk\Engine\Mods\32' -Filter "${ModId}_${modVer}_*.dll" -ErrorAction SilentlyContinue)

    $dllName = ''
    if (-not $ForceRecompile -and $existing64.Count -gt 0 -and $existing32.Count -gt 0) {
        $dllName = $existing64[0].Name
        Write-WhLog "Reusing existing DLL: $dllName"
        Write-Host "  复用已编译 Mod DLL：$dllName" -ForegroundColor Gray
    } else {
        $buildSeq = [int]([DateTimeOffset]::UtcNow.ToUnixTimeSeconds() % 1000000)
        $dllName = "${ModId}_${modVer}_${buildSeq}.dll"

        $targets = @(
            @{ Sub = '64'; Triple = 'x86_64-w64-mingw32' },
            @{ Sub = '32'; Triple = 'i686-w64-mingw32' }
        )
        Push-Location $CompilerDir
        try {
            foreach ($tgt in $targets) {
                $whLib = Join-Path $engineDir "$($tgt.Sub)\windhawk.lib"
                $outDir = "C:\ProgramData\Windhawk\Engine\Mods\$($tgt.Sub)"
                New-Item -ItemType Directory -Force -Path $outDir | Out-Null
                $outDll = Join-Path $outDir $dllName
                Write-Host "  正在编译 Windhawk Mod ($($tgt.Sub)-bit)..." -ForegroundColor Cyan

                # Use UTF-8 no-BOM @rsp response file so PowerShell 5.1 never strips inner quotes from WH_MOD_ID!
                $rspPath = Join-Path $env:TEMP "stardust_neko_wh_$($tgt.Sub).rsp"
                $rspLines = @(
                    '-std=c++23', '-O2', '-shared',
                    '-DUNICODE', '-D_UNICODE',
                    '-DWINVER=0x0A00', '-D_WIN32_WINNT=0x0A00',
                    '-D_WIN32_IE=0x0A00', '-DNTDDI_VERSION=0x0A000008',
                    '-D__USE_MINGW_ANSI_STDIO=0',
                    '-DWH_MOD',
                    "-DWH_MOD_ID=L\`"$ModId\`"",
                    "-DWH_MOD_VERSION=L\`"$modVer\`"",
                    "`"$($whLib -replace '\\', '/')`"",
                    '-x', 'c++',
                    "`"$($srcWh -replace '\\', '/')`"",
                    '-include', 'windhawk_api.h',
                    '-target', $tgt.Triple,
                    '-Wl,--export-all-symbols',
                    '-o', "`"$($outDll -replace '\\', '/')`"",
                    '-lgdi32', '-luser32', '-ladvapi32'
                )
                [IO.File]::WriteAllText($rspPath, ($rspLines -join "`r`n"), (New-Object System.Text.UTF8Encoding($false)))
                $compileOut = (& $Clang "@$rspPath" 2>&1 | Out-String)
                $rc = $LASTEXITCODE
                if (Test-Path -LiteralPath $rspPath -PathType Leaf) {
                    Remove-Item -LiteralPath $rspPath -Force -ErrorAction SilentlyContinue
                }
                Write-WhLog "Compile $($tgt.Sub)-bit rc=$rc`r`n$compileOut"
                if ($rc -ne 0) {
                    throw "clang++ failed for $($tgt.Sub)-bit (exit $rc): $compileOut"
                }
            }
        } finally {
            Pop-Location
        }
    }

    Invoke-ApplyModSettings -ExtDir $ExtendedDir -ModVersion $modVer -DllName $dllName
    Hide-WindhawkTrayIcon
    Remove-WindhawkDesktopShortcut
    Write-WhLog "SUCCESS: $ModId@$modVer ($dllName) active (smooth hot-reload, HideTrayIcon=1)."
    Write-Host "  Windhawk 扩展光标 Mod 已激活（平滑热重载 + 已隐藏托盘图标 · 资源管理器拖拽/分栏实时生效）：$ModId@$modVer" -ForegroundColor Green
    exit 0
} catch {
    Write-WhLog "ERROR: $($_.Exception.ToString())"
    Write-Host "  错误：$($_.Exception.Message)" -ForegroundColor Red
    exit 1
}