<#
.SYNOPSIS
  One-time machine setup for tolab-ai. Safe to re-run.
.DESCRIPTION
  Installs Claude Code (if missing), Desloppify, Ponytail, Skill Creator, Playwright MCP,
  Archify, Cloudflare's security-audit skill, the be-delusional skill, Agent-Reach, Trail of Bits' devcontainer-setup, this repo's tolab plugin, and links the global CLAUDE.md. Pocock's skills are
  installed per repo by scripts\init-repo.ps1, not here. PyMuPDF and MarkItDown are
  per-project Python libraries, installed by hand (see third-party\README.md).
.PARAMETER Codex
  Install only the local-qwen skill for this user's Codex sessions.
#>
param([switch]$Codex)

$ErrorActionPreference = 'Stop'
$Repo = $PSScriptRoot

function Test-Cmd($name) { [bool](Get-Command $name -ErrorAction SilentlyContinue) }
function Step($msg) { Write-Host "`n== $msg" -ForegroundColor Cyan }

if ($Codex) {
    $Source = Join-Path $Repo 'plugins/tolab/skills/local-qwen'
    $Target = Join-Path $HOME '.agents/skills/local-qwen'
    function Assert-LocalSkill($Directory) {
        foreach ($File in 'SKILL.md', 'scripts/ask-local.ps1') {
            if (-not (Test-Path -LiteralPath (Join-Path $Directory $File) -PathType Leaf)) {
                throw "Incomplete local-qwen installation at $Directory. Missing $File."
            }
        }
    }
    if (Test-Path -LiteralPath $Target) {
        Assert-LocalSkill $Target
        Write-Host "Keeping existing skill at $Target. Compare it with $Source before updating."
        return
    }
    New-Item -ItemType Directory -Force (Split-Path $Target) | Out-Null
    $Staging = New-Item -ItemType Directory -Path (Join-Path $HOME '.agents') -Name ([IO.Path]::GetRandomFileName())
    try {
        $Copy = Join-Path $Staging.FullName 'local-qwen'
        Copy-Item -LiteralPath $Source -Destination $Copy -Recurse
        Assert-LocalSkill $Copy
        [IO.Directory]::Move($Copy, $Target)
    } finally {
        Remove-Item -LiteralPath $Staging.FullName -Recurse -Force
    }
    Write-Host "Installed local-qwen at $Target. Start a fresh Codex session."
    return
}

Step 'Checking requirements'
if (-not (Test-Cmd git))  { throw 'git not found. Install Git for Windows.' }
if (-not (Test-Cmd node)) { throw 'node not found. Install Node.js LTS.' }
if (-not (Test-Cmd gh))   { throw 'gh not found. Install GitHub CLI (winget install GitHub.cli), then run gh auth login.' }
$Py = if (Test-Cmd py) { 'py' } elseif (Test-Cmd python) { 'python' } else { throw 'Python not found. Install Python 3.11+.' }
if ((& $Py -c 'import sys; print(sys.version_info >= (3, 11))') -ne 'True') { throw 'Python 3.11+ required.' }

if (-not (Test-Cmd claude)) {
    Step 'Installing Claude Code'
    npm install -g @anthropic-ai/claude-code
}

Step 'Desloppify'
& $Py -m pip install --upgrade 'desloppify[full]'

Step 'Ponytail (official source only: DietrichGebert/ponytail)'
claude plugin marketplace add DietrichGebert/ponytail
claude plugin install ponytail@ponytail
$PtCfg = Join-Path $env:APPDATA 'ponytail\config.json'
$Pt = if (Test-Path $PtCfg) { Get-Content $PtCfg -Raw | ConvertFrom-Json } else { [pscustomobject]@{} }
$Pt | Add-Member -NotePropertyName defaultMode -NotePropertyValue 'off' -Force
New-Item -ItemType Directory -Force (Split-Path $PtCfg) | Out-Null
[IO.File]::WriteAllText($PtCfg, ($Pt | ConvertTo-Json -Depth 10))

Step 'Anthropic official plugins: Skill Creator, Playwright MCP'
claude plugin marketplace add anthropics/claude-plugins-official
claude plugin install skill-creator@claude-plugins-official
claude plugin install playwright@claude-plugins-official

Step 'Archify (diagrams skill, official source: tt-a1i/archify)'
npx -y skills@latest add https://archify.si --skill archify --skill archify-pr --agent claude-code --global --copy --yes

Step 'Devcontainer setup (official source: trailofbits/skills)'
claude plugin marketplace add trailofbits/skills
claude plugin install devcontainer-setup@trailofbits

Step 'Security audit skill (official source: cloudflare/security-audit-skill)'
$AuditRepo = Join-Path $HOME 'src\security-audit-skill'
if (Test-Path -LiteralPath (Join-Path $AuditRepo '.git')) { git -C $AuditRepo pull --ff-only }
else { git clone https://github.com/cloudflare/security-audit-skill.git $AuditRepo }
if ($LASTEXITCODE) { throw "Could not clone or update $AuditRepo." }
$AuditSkill = Join-Path $HOME '.claude\skills\security-audit'
New-Item -ItemType Directory -Force (Split-Path $AuditSkill) | Out-Null
if (Test-Path -LiteralPath $AuditSkill) { Remove-Item -LiteralPath $AuditSkill -Recurse -Force }
Copy-Item -LiteralPath (Join-Path $AuditRepo 'skills\security-audit') -Destination $AuditSkill -Recurse

Step 'Be delusional skill (official source: DannyMac180/skills, pinned to the vetted commit)'
$DelusionalCommit = 'a2d3ed4bec23a5ca2fb32507a192416cb799d20d'
$DelusionalRepo = Join-Path $HOME 'src\dannymac180-skills'
if (Test-Path -LiteralPath (Join-Path $DelusionalRepo '.git')) { git -C $DelusionalRepo fetch origin }
else { git clone https://github.com/DannyMac180/skills.git $DelusionalRepo }
if ($LASTEXITCODE) { throw "Could not clone or update $DelusionalRepo." }
git -C $DelusionalRepo checkout -q --detach $DelusionalCommit
if ($LASTEXITCODE) { throw "Could not check out $DelusionalCommit in $DelusionalRepo." }
$DelusionalSkill = Join-Path $HOME '.claude\skills\be-delusional'
New-Item -ItemType Directory -Force (Split-Path $DelusionalSkill) | Out-Null
if (Test-Path -LiteralPath $DelusionalSkill) { Remove-Item -LiteralPath $DelusionalSkill -Recurse -Force }
Copy-Item -LiteralPath (Join-Path $DelusionalRepo 'be-delusional') -Destination $DelusionalSkill -Recurse

Step 'Agent-Reach (official source: Panniantong/Agent-Reach, pinned to the vetted commit)'
$ReachCommit = 'aa2aaa64a20200087d14527c0c9c08c230847227'
$ReachRepo = Join-Path $HOME 'src\agent-reach'
if (Test-Path -LiteralPath (Join-Path $ReachRepo '.git')) { git -C $ReachRepo fetch origin }
else { git clone https://github.com/Panniantong/Agent-Reach.git $ReachRepo }
if ($LASTEXITCODE) { throw "Could not clone or update $ReachRepo." }
git -C $ReachRepo checkout -q --detach $ReachCommit
if ($LASTEXITCODE) { throw "Could not check out $ReachCommit in $ReachRepo." }
$Uv = 'uv'
if (-not (Test-Cmd uv)) {
    & $Py -m pip install --upgrade uv
    $Uv = & $Py -c 'import uv; print(uv.find_uv_bin())'
}
& $Uv tool install --force --reinstall --constraints (Join-Path $ReachRepo 'constraints.txt') $ReachRepo
if ($LASTEXITCODE) { throw 'Could not install the agent-reach command.' }
& $Uv tool update-shell
# Not `agent-reach setup`: it adds the skill to every AI on the machine, including ones without the tolab hook.
$ReachSource = Join-Path $ReachRepo 'agent_reach\skill'
$ReachSkill = Join-Path $HOME '.claude\skills\agent-reach'
if (Test-Path -LiteralPath $ReachSkill) { Remove-Item -LiteralPath $ReachSkill -Recurse -Force }
New-Item -ItemType Directory -Force $ReachSkill | Out-Null
Copy-Item -LiteralPath (Join-Path $ReachSource 'references') -Destination $ReachSkill -Recurse
$ReachText = [IO.File]::ReadAllText((Join-Path $ReachSource 'SKILL_en.md'))
$ReachText = $ReachText.Replace('{{VERSION}}', $ReachCommit).Replace('{{CHANNEL_TABLE}}', 'Run `agent-reach channels` for the list.')
[IO.File]::WriteAllText((Join-Path $ReachSkill 'SKILL.md'), $ReachText)

Step 'tolab skills (this repo as a local marketplace)'
claude plugin marketplace add $Repo
claude plugin install tolab@tolab-ai
claude plugin update tolab@tolab-ai

Step 'Global CLAUDE.md'
$Src  = Join-Path $Repo 'claude\CLAUDE.md'
$Dest = Join-Path $HOME '.claude\CLAUDE.md'
New-Item -ItemType Directory -Force (Split-Path $Dest) | Out-Null
$Item = Get-Item $Dest -ErrorAction SilentlyContinue
if ($Item -and -not $Item.LinkType) { Copy-Item $Dest "$Dest.bak" -Force; Write-Host "Backed up existing CLAUDE.md to $Dest.bak" }
try {
    New-Item -ItemType SymbolicLink -Path $Dest -Target $Src -Force | Out-Null
    Write-Host "Linked $Dest -> $Src"
} catch {
    Copy-Item $Src $Dest -Force
    Write-Warning 'Symlink needs Developer Mode or admin; copied instead. Re-run after editing claude\CLAUDE.md.'
}

Write-Host "`nDone. In each project: scripts\init-repo.ps1 -Stack <rust|typescript|godot-gdext>" -ForegroundColor Green
