[CmdletBinding()]
param(
    [string]$SourceDirectory = (Join-Path (Get-Location) "upstream\WebKit")
)

$ErrorActionPreference = "Stop"

Write-Host "Safari for Windows — WebKit workspace setup" -ForegroundColor Cyan
Write-Host "This downloads the upstream WebKit source. It does not download Apple's proprietary Safari app."

# These are command names from the current upstream Windows setup guidance.
$required = @("git", "cmake", "ninja", "python", "ruby", "perl", "clang-cl", "gperf")
$missing = @()
foreach ($tool in $required) {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
        $missing += $tool
    }
}

if ($missing.Count -gt 0) {
    Write-Warning ("Missing commands: " + ($missing -join ", "))
    Write-Warning "Install the toolchain listed in https://docs.webkit.org/Ports/WindowsPort.html"
    Write-Warning "Use Python 3.11 as specified by the current WebKit Windows instructions."
    exit 1
}

$pythonVersion = & python --version 2>&1
Write-Host "Python: $pythonVersion"
if ($pythonVersion -notmatch "3\.11\.") {
    Write-Warning "The upstream Windows instructions currently recommend Python 3.11. Your version may not be supported."
}

$parent = Split-Path -Parent $SourceDirectory
if (-not (Test-Path $parent)) {
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
}

if (Test-Path (Join-Path $SourceDirectory ".git")) {
    Write-Host "Updating existing WebKit checkout..."
    git -C $SourceDirectory pull --ff-only
} elseif (Test-Path $SourceDirectory) {
    throw "The target folder exists but is not a Git checkout: $SourceDirectory"
} else {
    Write-Host "Cloning upstream WebKit. This is a large repository..."
    git clone https://github.com/WebKit/WebKit.git $SourceDirectory
}

Write-Host ""
Write-Host "Source ready at: $SourceDirectory" -ForegroundColor Green
Write-Host "Next: follow the exact Windows build steps in https://docs.webkit.org/Ports/WindowsPort.html"
Write-Host "Do not assume a successful source checkout means WebKit has been built."
