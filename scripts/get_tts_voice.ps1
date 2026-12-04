# Downloads the text-to-speech voice that reads listening questions aloud (once, about 63 MB).
# Source: Hugging Face rhasspy/piper-voices, voice en_US-lessac-medium. Saved in backend\models\piper.
$ErrorActionPreference = 'Stop'
$backend = Join-Path (Split-Path $PSScriptRoot -Parent) 'backend'
$python = Join-Path $backend '.venv\Scripts\python.exe'
$target = Join-Path $backend 'models\piper'
if (Test-Path (Join-Path $target 'en_US-lessac-medium.onnx')) { Write-Host 'Voice already downloaded.'; exit 0 }
New-Item -ItemType Directory -Force $target | Out-Null
& $python -m piper_tts.download_voices --download-dir $target en_US-lessac-medium
