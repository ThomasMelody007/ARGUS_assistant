[CmdletBinding(SupportsShouldProcess=$true,ConfirmImpact="High")]
param(
    [string]$DestinationRoot = (Join-Path $env:LOCALAPPDATA "Programs"),
    [switch]$NoShortcut
)
$ErrorActionPreference = "Stop"
$destination = Join-Path ([System.IO.Path]::GetFullPath($DestinationRoot)) "ARGUS-Assistant"
$marker = Join-Path $destination ".argus-install"
if (-not (Test-Path -LiteralPath $marker -PathType Leaf) -or
    -not (Test-Path -LiteralPath (Join-Path $destination "ARGUS-Assistant.exe") -PathType Leaf)) {
    throw "No identifiable ARGUS Assistant installation at $destination."
}
if ((Get-Content -LiteralPath $marker -Raw).Trim() -ne "ARGUS Assistant install v1") {
    throw "Installation marker did not match."
}
if ((Get-Item -LiteralPath $destination).Attributes -band [IO.FileAttributes]::ReparsePoint) {
    throw "Refusing to uninstall a linked installation directory."
}
if ($PSCmdlet.ShouldProcess($destination,"Remove ARGUS Assistant program files only")) {
    if (-not $NoShortcut) {
        $shortcutPath = Join-Path ([Environment]::GetFolderPath("Programs")) "ARGUS Assistant.lnk"
        if (Test-Path -LiteralPath $shortcutPath) {
            $shell = New-Object -ComObject WScript.Shell
            $shortcut = $shell.CreateShortcut($shortcutPath)
            if ($shortcut.TargetPath -eq (Join-Path $destination "ARGUS-Assistant.exe")) {
                Remove-Item -LiteralPath $shortcutPath -Force
            }
        }
    }
    Remove-Item -LiteralPath $destination -Recurse -Force
    Write-Host "Program files removed. Personal data and Credential Manager keys were not deleted."
}
