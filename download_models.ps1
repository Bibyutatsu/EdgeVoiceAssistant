# download_models.ps1
# Script to download required model files for Indic Voice Assistant prototype

$ModelsDir = Join-Path $PSScriptRoot "models"
if (-not (Test-Path $ModelsDir)) {
    New-Item -ItemType Directory -Path $ModelsDir | Out-Null
    Write-Host "Created models directory: $ModelsDir" -ForegroundColor Green
}

$Models = @(
    @{
        Name = "sarvam-2b-v0.5.Q4_K_M.gguf"
        Url  = "https://huggingface.co/QuantFactory/sarvam-2b-v0.5-GGUF/resolve/main/sarvam-2b-v0.5.Q4_K_M.gguf"
    },
    @{
        Name = "gemma-2-2b-it-Q4_K_M.gguf"
        Url  = "https://huggingface.co/lmstudio-community/gemma-2-2b-it-GGUF/resolve/main/gemma-2-2b-it-Q4_K_M.gguf"
    },
    @{
        Name = "ggml-base.bin"
        Url  = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin"
    },
    @{
        Name = "ggml-medium.bin"
        Url  = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-medium.bin"
    },
    @{
        Name = "hi_IN-priyamvada-medium.onnx"
        Url  = "https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/priyamvada/medium/hi_IN-priyamvada-medium.onnx"
    },
    @{
        Name = "hi_IN-priyamvada-medium.onnx.json"
        Url  = "https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/priyamvada/medium/hi_IN-priyamvada-medium.onnx.json"
    }
)

foreach ($Model in $Models) {
    $DestPath = Join-Path $ModelsDir $Model.Name
    if (Test-Path $DestPath) {
        Write-Host "File already exists, skipping: $($Model.Name)" -ForegroundColor Yellow
    } else {
        Write-Host "Downloading $($Model.Name)..." -ForegroundColor Cyan
        Write-Host "From: $($Model.Url)" -ForegroundColor DarkGray
        # Use curl.exe directly as it handles redirecting and streams output nicely to stdout
        curl.exe -L -o $DestPath $Model.Url
        if ($LASTEXITCODE -eq 0 -and (Test-Path $DestPath)) {
            Write-Host "Successfully downloaded $($Model.Name)" -ForegroundColor Green
        } else {
            Write-Error "Failed to download $($Model.Name). Please run script again or download manually."
            exit 1
        }
    }
}

Write-Host "`nAll models verified and ready!" -ForegroundColor Green
