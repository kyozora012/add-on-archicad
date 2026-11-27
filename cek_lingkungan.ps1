# Cek lingkungan pengembangan (Windows). HANYA MEMBACA, tidak memasang apa pun.
# Jalankan dari folder proyek:
#   powershell -ExecutionPolicy Bypass -File tools\cek_lingkungan.ps1
# Tempel keluarannya (tabel Markdown) ke Claude Code.

$ErrorActionPreference = 'SilentlyContinue'
$rows = New-Object System.Collections.Generic.List[object]
function Add-Row($item, $status, $detail) { $rows.Add([pscustomobject]@{Item=$item; Status=$status; Detail=$detail}) }

# --- ArchiCAD -------------------------------------------------------------
$acDirs = @()
foreach ($base in @("$env:ProgramFiles\Graphisoft", "${env:ProgramFiles(x86)}\Graphisoft")) {
    if (Test-Path $base) { $acDirs += Get-ChildItem $base -Directory | Where-Object { $_.Name -match 'Archicad' } }
}
$acReg = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*' |
         Where-Object { $_.DisplayName -match 'Archicad' } | Select-Object DisplayName, DisplayVersion, InstallLocation
if ($acDirs -or $acReg) {
    $d = (@($acReg | ForEach-Object { "$($_.DisplayName) $($_.DisplayVersion) [$($_.InstallLocation)]" }) +
          @($acDirs | ForEach-Object { $_.FullName })) | Select-Object -Unique
    Add-Row 'ArchiCAD' 'ADA' ($d -join '; ')
} else { Add-Row 'ArchiCAD' 'TIDAK DITEMUKAN' 'Periksa lokasi instalasi manual' }
$acRun = Get-Process | Where-Object { $_.ProcessName -match 'Archicad' }
Add-Row 'ArchiCAD berjalan' $(if ($acRun) { "YA ($(@($acRun).Count) instans)" } else { 'TIDAK' }) ''

# --- API DevKit -----------------------------------------------------------
$devkitHits = @()
$searchRoots = @("$env:ProgramFiles\Graphisoft", "${env:ProgramFiles(x86)}\Graphisoft", "C:\", "$env:USERPROFILE\Documents", "$env:USERPROFILE\Downloads", "$env:USERPROFILE\source")
foreach ($r in $searchRoots) {
    if (Test-Path $r) {
        $devkitHits += Get-ChildItem $r -Directory -Depth 2 | Where-Object { $_.Name -match 'API Development Kit|DevKit|archicad-api-devkit' }
    }
}
if ($devkitHits) { Add-Row 'API DevKit' 'ADA' (($devkitHits | Select-Object -ExpandProperty FullName -Unique) -join '; ') }
else { Add-Row 'API DevKit' 'TIDAK DITEMUKAN' 'Unduh DevKit versi yang SAMA dengan ArchiCAD dari GitHub/Graphisoft; catat lokasinya' }

# --- Visual Studio --------------------------------------------------------
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
if (Test-Path $vswhere) {
    $all = & $vswhere -all -prerelease -format json | ConvertFrom-Json
    if ($all) {
        foreach ($vs in $all) {
            $cpp = & $vswhere -all -prerelease -path $vs.installationPath -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
            Add-Row "Visual Studio" 'ADA' "$($vs.displayName) $($vs.installationVersion); C++ (MSVC x64): $(if ($cpp) {'ADA'} else {'TIDAK ADA'})"
        }
    } else { Add-Row 'Visual Studio' 'TIDAK DITEMUKAN' '' }
} else { Add-Row 'Visual Studio' 'TIDAK DITEMUKAN' 'vswhere.exe tidak ada' }

# --- Alat baris perintah --------------------------------------------------
function Check-Cmd($name, $cmd, $cmdArgs) {
    $c = Get-Command $cmd
    if ($c) { $v = (& $cmd @cmdArgs 2>&1 | Select-Object -First 1); Add-Row $name 'ADA' "$v [$($c.Source)]" }
    else { Add-Row $name 'TIDAK DITEMUKAN' '' }
}
Check-Cmd 'CMake' 'cmake' @('--version')
Check-Cmd 'Python' 'python' @('--version')
Check-Cmd 'Python launcher (py)' 'py' @('--version')
Check-Cmd 'git' 'git' @('--version')

# --- Paket Python ---------------------------------------------------------
if (Get-Command python) {
    foreach ($pkg in @('archicad', 'jsonschema', 'pyyaml', 'pytest', 'numpy', 'PyNiteFEA', 'concreteproperties', 'openpyxl')) {
        $v = (python -m pip show $pkg 2>$null | Select-String '^Version:').ToString() -replace 'Version:\s*', ''
        Add-Row "pip: $pkg" $(if ($v) { 'ADA' } else { 'TIDAK ADA' }) $v
    }
}

# --- Tapir ----------------------------------------------------------------
$tapir = @()
foreach ($d in $acDirs) { $tapir += Get-ChildItem $d.FullName -Recurse -Depth 3 -Filter '*Tapir*' }
Add-Row 'Add-on Tapir' $(if ($tapir) { 'ADA' } else { 'TIDAK DITEMUKAN di folder ArchiCAD' }) (($tapir | Select-Object -ExpandProperty FullName -First 3) -join '; ')

# --- Keluaran Markdown ----------------------------------------------------
"| Item | Status | Detail |"
"|---|---|---|"
foreach ($r in $rows) { "| $($r.Item) | $($r.Status) | $($r.Detail -replace '\|','/') |" }
"`nOS: $((Get-CimInstance Win32_OperatingSystem).Caption) $((Get-CimInstance Win32_OperatingSystem).Version)"
