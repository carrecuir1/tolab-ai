<#
.SYNOPSIS
  Per-repo setup: Pocock skills, Desloppify skill, .gitignore, CLAUDE.md block.
.EXAMPLE
  ..\tolab-ai\scripts\init-repo.ps1 -Stack rust
#>
param(
    [Parameter(Mandatory)][ValidateSet('rust', 'typescript', 'godot-gdext')][string]$Stack,
    [string]$Path = (Get-Location).Path,
    [switch]$Codex
)
$ErrorActionPreference = 'Stop'
$Repo = Split-Path $PSScriptRoot -Parent
function Step($msg) { Write-Host "`n== $msg" -ForegroundColor Cyan }

Push-Location -LiteralPath $Path
try {
    if (-not (Test-Path .git)) { throw "$Path is not a git repo root." }

    $Entries = @('.gitignore')
    if ($Codex) {
        $Entries += @('AGENTS.md', '.agents', '.agents/skills', '.agents/skills/astra', '.agents/skills/io-contract', '.agents/skills/quiz-me')
    }
    foreach ($Entry in $Entries) {
        $Item = Get-Item -LiteralPath (Join-Path (Get-Location) $Entry) -Force -ErrorAction SilentlyContinue
        if ($Item -and ($Item.LinkType -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint))) {
            throw "Refusing linked setup path: $Entry"
        }
    }
    Step '.gitignore'
    $Tracked = git ls-files -- .desloppify
    if ($LASTEXITCODE -ne 0) { throw 'Cannot check tracked scanner files' }
    if ($Tracked) { throw 'Stop tracking .desloppify files before setup. Keep local copies.' }
    function Test-ScannerIgnore {
        foreach ($Probe in '.desloppify/', '.desloppify/state.json', '.desloppify/state-python.json') {
            $Rule = git check-ignore --verbose --no-index -- $Probe
            if ($LASTEXITCODE -gt 1) { throw 'Cannot inspect ignore rules' }
            if ($LASTEXITCODE -ne 0 -or $Rule -notmatch '^\.gitignore:\d+:[^!]') { return $false }
        }
        return $true
    }
    if (!(Test-ScannerIgnore)) {
        $Ignore = Join-Path (Get-Location) '.gitignore'
        $Utf8 = [System.Text.UTF8Encoding]::new($false)
        [System.IO.File]::AppendAllText($Ignore, "`n.desloppify/`n", $Utf8)
    }
    if (!(Test-ScannerIgnore)) { throw 'Cannot verify .desloppify/ ignore rule' }

    if ($Codex) {
        Step 'Codex project instructions and skills'
        $Skills = [ordered]@{
            '.agents/skills/astra' = @('SKILL.md', 'scripts/astra.py', 'scripts/astra_snapshot.py', 'scripts/astra_claude.py')
            'plugins/tolab/skills/io-contract' = @('SKILL.md', 'contract-template.md')
            'plugins/tolab/skills/quiz-me' = @('SKILL.md')
        }
        $Paths = @('AGENTS.md', '.gitignore')
        foreach ($Source in $Skills.Keys) {
            $Name = Split-Path $Source -Leaf
            foreach ($File in $Skills[$Source]) { $Paths += ".agents/skills/$Name/$File" }
        }
        $Ignored = git check-ignore -- $Paths
        if ($LASTEXITCODE -gt 1) { throw 'Cannot verify Git ignore rules' }
        if ($Ignored) { throw "Git ignores required files. Adjust ignore rules before setup: $Ignored" }
        $Utf8 = [System.Text.UTF8Encoding]::new($false)
        $Target = Join-Path (Get-Location) 'AGENTS.md'
        if (-not (Test-Path -LiteralPath $Target)) {
            $GlobalRules = Get-Content -LiteralPath (Join-Path $Repo 'claude/CLAUDE.md') -Raw -Encoding UTF8
            $StackRules = Get-Content -LiteralPath (Join-Path $Repo "templates/claude-md/$Stack.md") -Raw -Encoding UTF8
            $Rules = $GlobalRules.Replace('CLAUDE.md', 'AGENTS.md') + "`n" + $StackRules
            $Rules += "`nUse the astra skill for coding iterations. Use Archify for diagrams.`n"
            [System.IO.File]::WriteAllText($Target, $Rules, $Utf8)
        } else {
            Write-Host 'Keeping existing AGENTS.md. Check its feedback loops and use $astra for tickets.'
        }
        foreach ($Source in $Skills.Keys) {
            $Name = Split-Path $Source -Leaf
            $Dest = Join-Path (Get-Location) ".agents/skills/$Name"
            $Install = -not (Test-Path -LiteralPath $Dest)
            foreach ($File in $Skills[$Source]) {
                $OutputFile = Join-Path $Dest $File
                if ($Install) {
                    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($OutputFile)) | Out-Null
                    [IO.File]::Copy((Join-Path $Repo "$Source/$File"), $OutputFile)
                }
                if (-not [IO.File]::Exists($OutputFile)) {
                    throw "Incomplete skill installation. Missing $OutputFile. Existing files preserved."
                }
            }
        }
        Write-Host 'Review and commit setup separately before the first ticket. See docs/astra.md in tolab-ai.'
        return
    }

    Step "Pocock skills (select setup-matt-pocock-skills and the git guardrails skill when prompted)"
    npx skills@latest add mattpocock/skills

    Step 'Desloppify workflow skill'
    desloppify update-skill claude

    Step "CLAUDE.md ($Stack)"
    $Tpl = Get-Content -LiteralPath (Join-Path $Repo "templates\claude-md\$Stack.md") -Raw
    if (-not (Test-Path CLAUDE.md)) {
        Set-Content CLAUDE.md $Tpl
        Write-Host 'Created CLAUDE.md'
    } elseif (-not (Select-String -Path CLAUDE.md -SimpleMatch '## Feedback loops' -Quiet)) {
        Add-Content CLAUDE.md "`n$Tpl"
        Write-Host 'Appended block to CLAUDE.md'
    } else { Write-Host 'CLAUDE.md already has a Feedback loops block, left as is' }

    Write-Host @"

Next:
  1. claude
  2. /setup-matt-pocock-skills   (issue tracker: GitHub, keep the default triage labels)
  3. /git-guardrails-claude-code
  4. Check the commands in CLAUDE.md match this repo
  5. desloppify exclude <build-dir>   then   desloppify scan --path .
"@ -ForegroundColor Green
} finally { Pop-Location }
