$env:WEBUI_AUTH = "False"
$env:OLLAMA_BASE_URL = "http://127.0.0.1:11434"
$env:DATA_DIR = "$env:TEMP\open-webui-data"
$env:OFFLINE_MODE = "False"
$env:HF_HUB_OFFLINE = "0"
$env:WHISPER_LANGUAGE = "en"

if (-not $env:OLLAMA_CONTEXT_LENGTH) {
    $userCtx = [Environment]::GetEnvironmentVariable("OLLAMA_CONTEXT_LENGTH", "User")
    $env:OLLAMA_CONTEXT_LENGTH = if ($userCtx) { $userCtx } else { "16384" }
}

if (-not (Test-Path $env:DATA_DIR)) {
    New-Item -ItemType Directory -Path $env:DATA_DIR -Force | Out-Null
}

function Test-OllamaReady {
    try {
        $null = Invoke-WebRequest -Uri "$env:OLLAMA_BASE_URL/" -UseBasicParsing -TimeoutSec 2
        return $true
    } catch {
        return $false
    }
}

function Stop-AllLocalServers {
    [Console]::WriteLine("")
    [Console]::WriteLine("Barcha serverlar (Open WebUI, Ollama, llama-server) to'xtatilmoqda...")
    foreach ($procName in @("llama-server", "ollama app", "ollama")) {
        foreach ($proc in [System.Diagnostics.Process]::GetProcessesByName($procName)) {
            try {
                if (-not $proc.HasExited) {
                    $proc.Kill()
                }
            } catch {}
        }
    }
    [Console]::WriteLine("Serverlar to'xtatildi.")
}

if (-not (Test-OllamaReady)) {
    $ollamaExe = (Get-Command ollama -ErrorAction SilentlyContinue).Source
    if (-not $ollamaExe) {
        $ollamaExe = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
    }
    if (Test-Path $ollamaExe) {
        Write-Host "Ollama serveri ishga tushirilmoqda..."
        Start-Process -FilePath $ollamaExe -ArgumentList "serve" -WindowStyle Hidden
        for ($i = 0; $i -lt 20; $i++) {
            Start-Sleep -Milliseconds 500
            if (Test-OllamaReady) {
                Write-Host "Ollama serveri tayyor."
                break
            }
        }
    } else {
        Write-Warning "ollama.exe topilmadi: $ollamaExe"
    }
}

try {
    & "$PSScriptRoot\webui_env\Scripts\open-webui.exe" serve --host 127.0.0.1 --port 8080
} finally {
    Stop-AllLocalServers
}
