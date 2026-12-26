[CmdletBinding()]
param(
    [string]$DestinationRoot = (Join-Path $env:LOCALAPPDATA "Programs"),
    [switch]$NoShortcut
)
$ErrorActionPreference = "Stop"
$source = $PSScriptRoot
if (-not (Test-Path -LiteralPath (Join-Path $source "ARGUS-Assistant.exe") -PathType Leaf)) {
    throw "Run this script from the extracted ARGUS Assistant build folder."
}
$destination = Join-Path ([System.IO.Path]::GetFullPath($DestinationRoot)) "ARGUS-Assistant"
if (Test-Path -LiteralPath $destination) {
    throw "An installation already exists at $destination. Back up user data and uninstall the previous application before installing."
}
New-Item -ItemType Directory -Path $DestinationRoot -Force | Out-Null
Copy-Item -LiteralPath $source -Destination $destination -Recurse
Set-Content -LiteralPath (Join-Path $destination ".argus-install") -Value "ARGUS Assistant install v1" -Encoding ASCII
if (-not $NoShortcut) {
    $shortcutPath = Join-Path ([Environment]::GetFolderPath("Programs")) "ARGUS Assistant.lnk"
    if (-not (Test-Path -LiteralPath $shortcutPath)) {
        $shell = New-Object -ComObject WScript.Shell
        $shortcut = $shell.CreateShortcut($shortcutPath)
        $shortcut.TargetPath = Join-Path $destination "ARGUS-Assistant.exe"
        $shortcut.WorkingDirectory = $destination
        $shortcut.Save()
    }
}
Write-Host "Installed ARGUS Assistant at $destination. Personal data is kept separately."
