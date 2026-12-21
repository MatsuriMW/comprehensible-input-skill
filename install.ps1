<#
.SYNOPSIS
Install the comprehensible-input skill on Windows.
.EXAMPLES
  .\install.ps1                  # Claude Code (~/.claude/skills)
  .\install.ps1 -Codex           # Codex (~/.codex/skills)
  .\install.ps1 -Antigravity     # Google Antigravity (~/.gemini/config/skills)
  .\install.ps1 -ProjectDir C:\path\to\proj
#>
param(
    [switch]$Codex,
    [switch]$Antigravity,
    [string]$ProjectDir = ""
)

$ErrorActionPreference = "Stop"
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$Src = Join-Path $Here "comprehensible-input"

if ($Codex) {
    $CodexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
    $Dest = Join-Path $CodexHome "skills"
} elseif ($Antigravity) {
    $Dest = Join-Path $HOME ".gemini\config\skills"
} elseif ($ProjectDir) {
    $Dest = Join-Path $ProjectDir ".claude\skills"
} else {
    $Dest = Join-Path $HOME ".claude\skills"
}

New-Item -ItemType Directory -Force -Path $Dest | Out-Null
$Target = Join-Path $Dest "comprehensible-input"

if (Test-Path $Target) {
    $ParentDir = Split-Path -Parent $Dest
    $Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    $Backup = Join-Path $ParentDir "comprehensible-input.bak-$Stamp"
    Move-Item -Path $Target -Destination $Backup
    Write-Host "Backed up existing version to: $Backup"
}

Copy-Item -Path $Src -Destination $Target -Recurse
Write-Host "Installed: $Target"
Write-Host "Tip: Use 'python' or 'py -3' on Windows when running scripts manually."
