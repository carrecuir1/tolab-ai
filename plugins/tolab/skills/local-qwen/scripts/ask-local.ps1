#requires -Version 5.1
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Task,
    [string]$Files
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
if ([Console]::IsOutputRedirected) {
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
}
$Base = 'http://127.0.0.1:8080'
$Utf8 = [Text.UTF8Encoding]::new($false, $true)
$Headers = @{}
if ($env:LOCAL_LLM_KEY) {
    $Headers.Authorization = "Bearer $env:LOCAL_LLM_KEY"
}

# Serialize requests across local agent sessions.
$Gate = [Threading.Mutex]::new($false, 'Global\tolab-local-qwen')
$Held = $false
try {
    try { $Held = $Gate.WaitOne(0) }
    catch [Threading.AbandonedMutexException] { $Held = $true }
    if (-not $Held) { Write-Output 'LOCAL_QWEN_UNAVAILABLE'; exit 2 }

    try {
        $Health = Invoke-WebRequest -UseBasicParsing -Uri "$Base/health" -Method Get -Headers $Headers -TimeoutSec 5 -MaximumRedirection 0
        if ($Health.StatusCode -ne 200) { throw 'Not ready.' }
    } catch {
        Write-Output 'LOCAL_QWEN_UNAVAILABLE'
        exit 2
    }

    if ($Task.Length -gt 70000) { Write-Output 'TOO_LARGE'; exit 3 }
    $Prompt = [Text.StringBuilder]::new($Task)
    if ($Files) {
        foreach ($Name in $Files.Split(',')) {
            $File = Get-Item -LiteralPath $Name -Force
            if ($File -isnot [IO.FileInfo]) { throw 'Expected a regular file.' }
            [void]$Prompt.Append("`n`n--- File: $($File.FullName) ---`n")
            # UTF-8 needs at most three bytes per UTF-16 code unit, plus a BOM.
            $Reader = [IO.BinaryReader]::new([IO.File]::OpenRead($File.FullName))
            try {
                $Length = $Reader.BaseStream.Length
                if ($Length -gt (70000 - $Prompt.Length) * 3 + 3) { Write-Output 'TOO_LARGE'; exit 3 }
                $Text = $Utf8.GetString($Reader.ReadBytes([int]$Length))
                if ($Text.Length -and $Text[0] -eq [char]0xFEFF) { $Text = $Text.Substring(1) }
            } finally {
                $Reader.Dispose()
            }
            [void]$Prompt.Append($Text)
            if ($Prompt.Length -gt 70000) { break }
        }
    }
    if ($Prompt.Length -gt 70000) { Write-Output 'TOO_LARGE'; exit 3 }

    $Json = @{
        model = 'qwen4'
        messages = @(@{ role = 'user'; content = $Prompt.ToString() })
        max_tokens = 6000
        stream = $false
    } | ConvertTo-Json -Depth 5 -Compress
    try {
        $Response = Invoke-WebRequest -UseBasicParsing -Method Post -Uri "$Base/v1/chat/completions" `
            -Headers $Headers -ContentType 'application/json; charset=utf-8' -Body $Utf8.GetBytes($Json) `
            -TimeoutSec 600 -MaximumRedirection 0
    } catch {
        if ($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -in 401,403) {
            throw 'Local authentication failed. Check LOCAL_LLM_KEY.'
        }
        if (-not $_.Exception.Response -or [int]$_.Exception.Response.StatusCode -in 429,502,503,504) {
            Write-Output 'LOCAL_QWEN_UNAVAILABLE'
            exit 2
        }
        throw 'Local completion failed. Check llama-server and its context limit.'
    }
    $Reply = $Utf8.GetString($Response.RawContentStream.ToArray()) | ConvertFrom-Json
    $Choice = $Reply.choices[0]
    if ($Choice.finish_reason -eq 'length') {
        [Console]::Error.WriteLine('WARNING: Qwen reached its output limit. The answer may be incomplete.')
    }
    if ([string]::IsNullOrWhiteSpace($Choice.message.content)) { throw 'No draft returned.' }
    Write-Output $Choice.message.content
} finally {
    if ($Held) { $Gate.ReleaseMutex() }
    $Gate.Dispose()
}
