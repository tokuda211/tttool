# Cai thanh phan cho Tiktok Tool (ban goi): Python nhung + numpy/torch/transformers + Whisper turbo.
# Chay tu tab CAI DAT (nut CAI THANH PHAN). Chay lai duoc: phan da co se bo qua, file tai do se tai tiep.
$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$G = Split-Path -Parent $MyInvocation.MyCommand.Path
$PYV = "3.12.10"; $PD = Join-Path $G "python"; $PY = Join-Path $PD "python.exe"; $WD = Join-Path $G "whisper"; $TMP = Join-Path $G "_tai"
function Buoc($s) { Write-Output ""; Write-Output "==> $s" }
function Tai($url, $ra) {
    & curl.exe -L -f --retry 5 --retry-delay 3 -C - -sS -o $ra $url
    if ($LASTEXITCODE -ne 0) { throw "Tải không được: $url (mã $LASTEXITCODE)" }
}
New-Item -ItemType Directory -Force $TMP | Out-Null
try {
    # 1. Python nhung (khong cai vao Windows)
    if (-not (Test-Path $PY)) {
        Buoc "Tải Python $PYV (bản nhúng, ~11 MB) từ python.org"
        $z = Join-Path $TMP "python.zip"; Tai "https://www.python.org/ftp/python/$PYV/python-$PYV-embed-amd64.zip" $z
        Expand-Archive -Force $z $PD -ErrorAction Stop
        $pth = Get-ChildItem $PD -Filter "python*._pth" | Select-Object -First 1
        $ten = [IO.Path]::GetFileNameWithoutExtension($pth.Name)
        [IO.File]::WriteAllText($pth.FullName, "$ten.zip`r`n.`r`nLib\site-packages`r`n..\tools`r`nimport site`r`n")
        Write-Output "Python: xong"
    } else { Write-Output "Python: đã có" }
    # 2. pip
    & $PY -m pip --version *> $null
    if ($LASTEXITCODE -ne 0) {
        Buoc "Cài pip"
        $gp = Join-Path $TMP "get-pip.py"; Tai "https://bootstrap.pypa.io/get-pip.py" $gp
        & $PY $gp --no-warn-script-location; if ($LASTEXITCODE -ne 0) { throw "Cài pip lỗi" }
    }
    # 3. thu vien
    $co = & $PY -c "import torch, transformers, numpy; print('ok')" 2>$null
    if ($co -ne "ok") {
        $nv = Get-Command nvidia-smi.exe -ErrorAction SilentlyContinue
        if ($nv) { $idx = "https://download.pytorch.org/whl/cu128"; Buoc "Cài torch bản card NVIDIA (~3 GB, lâu nhất)" } else { $idx = "https://download.pytorch.org/whl/cpu"; Buoc "Không thấy card NVIDIA: cài torch bản CPU (~200 MB, nghe lời sẽ chậm)" }
        & $PY -m pip install --no-warn-script-location --progress-bar off torch --index-url $idx; if ($LASTEXITCODE -ne 0) { throw "Cài torch lỗi" }
        Buoc "Cài numpy, transformers"
        & $PY -m pip install --no-warn-script-location --progress-bar off numpy "transformers>=5" safetensors; if ($LASTEXITCODE -ne 0) { throw "Cài thư viện lỗi" }
    } else { Write-Output "Thư viện: đã có" }
    # 4. Whisper turbo (OpenAI, giay phep MIT) tu Hugging Face
    $F = "config.json", "generation_config.json", "preprocessor_config.json", "tokenizer.json", "tokenizer_config.json", "vocab.json", "merges.txt", "normalizer.json", "added_tokens.json", "special_tokens_map.json", "model.safetensors"
    New-Item -ItemType Directory -Force $WD | Out-Null
    if (-not (Test-Path (Join-Path $WD "model.safetensors"))) { Buoc "Tải Whisper turbo (~1,6 GB) từ huggingface.co" }
    foreach ($f in $F) {
        $ra = Join-Path $WD $f; if (Test-Path $ra) { continue }
        $tam = Join-Path $TMP $f; Tai "https://huggingface.co/openai/whisper-large-v3-turbo/resolve/main/$f" $tam; Move-Item -Force $tam $ra -ErrorAction Stop
        Write-Output "  $f"
    }
    # 5. kiem tra
    Buoc "Kiểm tra"
    & $PY -c "import torch, transformers, numpy; print('torch', torch.__version__, '| card:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'KHONG (chay CPU)'); print('transformers', transformers.__version__)"
    if ($LASTEXITCODE -ne 0) { throw "Kiểm tra lỗi" }
    [IO.File]::WriteAllText((Join-Path $PD "da-cai.txt"), (Get-Date).ToString("s"))
    Remove-Item -Recurse -Force $TMP -ErrorAction SilentlyContinue
    Write-Output "XONG. Các tab Lọc đoạn hay, Phân tích kênh, Tách cảnh đã dùng được."
    exit 0
}
catch { Write-Output ""; Write-Output "LỖI: $($_.Exception.Message)"; exit 1 }
