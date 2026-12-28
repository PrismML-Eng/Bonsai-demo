# Bonsai Demo - Setup for Windows (PowerShell)
# Usage:  .\setup.ps1
#   or:   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass; .\setup.ps1
$ErrorActionPreference = "Stop"

$PythonVersion = "3.11"
$VenvDir = Join-Path $PSScriptRoot ".venv"
$VenvPy  = Join-Path $VenvDir "Scripts\python.exe"

# v7 binaries read the official group-64 Q2_0 files and PQ2_0; they do NOT read
# the legacy *-Q2_0.gguf files that pre-v7 releases used.
$ReleaseTag = "prism-b12397-30256a2"
$BaseUrl = "https://github.com/PrismML-Eng/llama.cpp/releases/download/$ReleaseTag"

$BonsaiModel  = if ($env:BONSAI_MODEL)  { $env:BONSAI_MODEL }  else { "27B" }
# Bonsai 2.5 is 27B; with no family set, other sizes keep resolving to Bonsai 2.
$BonsaiFamily = if ($env:BONSAI_FAMILY) { $env:BONSAI_FAMILY } elseif ($BonsaiModel.ToUpperInvariant() -eq "27B") { "bonsai25" } else { "bonsai2" }

$BonsaiModel = if ($BonsaiModel.ToLowerInvariant() -eq "all") { "all" } else { $BonsaiModel.ToUpperInvariant() }
$BonsaiFamily = $BonsaiFamily.ToLowerInvariant()

if ($BonsaiModel -notin @("27B", "9B", "8B", "4B", "2B", "1.7B", "all")) {
    Write-Host "[ERR] Unknown BONSAI_MODEL='$BonsaiModel'. Valid values: 27B, 9B, 8B, 4B, 2B, 1.7B, all" -ForegroundColor Red
    exit 1
}
if ($BonsaiFamily -notin @("bonsai25", "bonsai2", "bonsai", "ternary", "all")) {
    Write-Host "[ERR] Unknown BONSAI_FAMILY='$BonsaiFamily'. Valid values: bonsai25, bonsai2, ternary, bonsai, all" -ForegroundColor Red
    exit 1
}
if ($BonsaiFamily -in @("bonsai", "ternary") -and $BonsaiModel -in @("9B", "2B")) {
    Write-Error "${BonsaiModel} requires BONSAI_FAMILY=bonsai2"
    exit 1
}
# Validate Bonsai 2 sizes. Another concrete size would otherwise download nothing and
# still report success, leaving no runnable model. "all" stays valid and fans
# out to whatever each family has. Mirrors BONSAI2_SIZES in scripts/common.sh.
$Bonsai2Sizes = if ($env:BONSAI2_SIZES) { $env:BONSAI2_SIZES -split '\s+' } else { @("27B", "9B", "4B", "2B") }
$Bonsai25Sizes = if ($env:BONSAI25_SIZES) { $env:BONSAI25_SIZES -split '\s+' } else { @("27B") }
if ($BonsaiFamily -eq "bonsai25" -and $BonsaiModel -ne "all" -and $BonsaiModel -notin $Bonsai25Sizes) {
    Write-Host "[ERR] Bonsai 2.5 is 27B." -ForegroundColor Red
    Write-Host "      Bonsai 2.5:   `$env:BONSAI_MODEL='27B'; .\setup.ps1" -ForegroundColor Yellow
    Write-Host "      Other sizes:  `$env:BONSAI_FAMILY='bonsai2'; .\setup.ps1" -ForegroundColor Yellow
    exit 1
}
if ($BonsaiFamily -eq "bonsai2" -and $BonsaiModel -ne "all" -and $BonsaiModel -notin $Bonsai2Sizes) {
    Write-Host "[ERR] Bonsai 2 sizes: $Bonsai2Sizes." -ForegroundColor Red
    Write-Host "      Bonsai 2:     `$env:BONSAI_MODEL='27B'; .\setup.ps1" -ForegroundColor Yellow
    Write-Host "      Other sizes:  `$env:BONSAI_FAMILY='ternary'; .\setup.ps1" -ForegroundColor Yellow
    exit 1
}

# ── Helpers ──

function Refresh-SessionPath {
    $machine = [System.Environment]::GetEnvironmentVariable("Path", "Machine")
    $user    = [System.Environment]::GetEnvironmentVariable("Path", "User")
    $merged  = "$machine;$user;$env:Path"
    $seen = @{}; $unique = @()
    foreach ($p in $merged -split ";") {
        $key = $p.TrimEnd("\").ToLowerInvariant()
        if ($key -and -not $seen.ContainsKey($key)) {
            $seen[$key] = $true
            $unique += $p
        }
    }
    $env:Path = $unique -join ";"
}

function Find-CompatiblePython {
    $pyLauncher = Get-Command py -CommandType Application -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        foreach ($minor in @("3.13", "3.12", "3.11")) {
            try {
                $out = & $pyLauncher.Source "-$minor" --version 2>&1 | Out-String
                if ($out -match "Python (3\.1[1-3])\.\d+") {
                    $resolvedExe = (& $pyLauncher.Source "-$minor" -c "import sys; print(sys.executable)" 2>$null | Out-String).Trim()
                    if ($resolvedExe -and (Test-Path $resolvedExe)) {
                        return @{ Version = $Matches[1]; Path = $resolvedExe }
                    }
                }
            } catch {}
        }
    }
    foreach ($name in @("python3", "python")) {
        foreach ($cmd in @(Get-Command $name -All -ErrorAction SilentlyContinue)) {
            if (-not $cmd.Source -or $cmd.Source -like "*\WindowsApps\*") { continue }
            try {
                $out = & $cmd.Source --version 2>&1 | Out-String
                if ($out -match "Python (3\.1[1-3])\.\d+") {
                    return @{ Version = $Matches[1]; Path = $cmd.Source }
                }
            } catch {}
        }
    }
    return $null
}

Write-Host ""
Write-Host "========================================="
Write-Host "   Bonsai Demo Setup (Windows)"
Write-Host "   Family: $BonsaiFamily"
Write-Host "   Model:  $BonsaiModel"
Write-Host "========================================="
Write-Host ""

# ── 1. Check winget ──
$WingetCmd = Get-Command winget -ErrorAction SilentlyContinue
if (-not $WingetCmd) {
    Write-Host "[WARN] winget is not available." -ForegroundColor Yellow
    Write-Host "      Continuing with existing toolchain; installs may require manual fallback." -ForegroundColor Yellow
}

# ── 2. Python ──
Write-Host "==> Checking Python ..." -ForegroundColor Cyan
$DetectedPython = Find-CompatiblePython
if ($DetectedPython) {
    Write-Host "[OK] Python $($DetectedPython.Version) found." -ForegroundColor Green
} else {
    Write-Host "==> Installing Python $PythonVersion ..." -ForegroundColor Cyan
    if ($WingetCmd) {
        $prevEAP = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        try { winget install -e --id "Python.Python.$PythonVersion" --accept-package-agreements --accept-source-agreements } catch {}
        $ErrorActionPreference = $prevEAP
        Refresh-SessionPath
    }
    $DetectedPython = Find-CompatiblePython
    if (-not $DetectedPython) {
        Write-Host "[ERR] Python installation failed." -ForegroundColor Red
        if (-not $WingetCmd) {
            Write-Host "      Manual installation required: winget is unavailable. Install Python $PythonVersion from https://www.python.org/downloads/" -ForegroundColor Yellow
        } else {
            Write-Host "      Install Python $PythonVersion from https://www.python.org/downloads/" -ForegroundColor Yellow
        }
        exit 1
    }
}

# ── 3. uv ──
Write-Host "==> Checking uv ..." -ForegroundColor Cyan
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "==> Installing uv ..." -ForegroundColor Cyan
    if ($WingetCmd) {
        $prevEAP = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        try { winget install --id=astral-sh.uv -e --accept-package-agreements --accept-source-agreements } catch {}
        $ErrorActionPreference = $prevEAP
        Refresh-SessionPath
    }
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
        Write-Host "    Trying alternative installer ..." -ForegroundColor Yellow
        powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
        Refresh-SessionPath
    }
}
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "[ERR] uv could not be installed." -ForegroundColor Red
    Write-Host "      Install from https://docs.astral.sh/uv/" -ForegroundColor Yellow
    exit 1
}
Write-Host "[OK] uv found." -ForegroundColor Green

# ── 4. Create venv ──
Write-Host "==> Setting up Python environment ..." -ForegroundColor Cyan
if (Test-Path $VenvPy) {
    Write-Host "[OK] Existing venv found." -ForegroundColor Green
} else {
    uv venv $VenvDir --python "$($DetectedPython.Path)"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[ERR] Failed to create venv." -ForegroundColor Red
        exit 1
    }
    Write-Host "[OK] Created venv." -ForegroundColor Green
}

# ── 5. Install Python deps ──
Write-Host "==> Installing Python dependencies ..." -ForegroundColor Cyan
uv pip install --python $VenvPy huggingface-hub "certifi>=2026.10.23"
if ($LASTEXITCODE -ne 0) { throw "Failed to install Python dependencies." }
Write-Host "[OK] Dependencies installed." -ForegroundColor Green

# ── 6. Detect GPU: NVIDIA (CUDA) or AMD (HIP) ──
$GpuType = $null
$CudaTag = "12.4"
foreach ($p in @(
    (Get-Command nvidia-smi -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -ErrorAction SilentlyContinue),
    "$env:ProgramFiles\NVIDIA Corporation\NVSMI\nvidia-smi.exe",
    "$env:SystemRoot\System32\nvidia-smi.exe"
)) {
    if ($p -and (Test-Path $p)) {
        try {
            $out = & $p 2>&1 | Out-String
            if ($out -match 'CUDA(?:\s+UMD)?\s+Version:\s+(\d+)\.(\d+)') {
                $major = [int]$Matches[1]; $minor = [int]$Matches[2]
                if ($major -gt 13 -or ($major -eq 13 -and $minor -ge 3)) {
                    $CudaTag = "13.3"
                    $GpuType = "cuda"
                } elseif ($major -gt 12 -or ($major -eq 12 -and $minor -ge 4)) {
                    $CudaTag = "12.4"
                    $GpuType = "cuda"
                } else {
                    Write-Host "[WARN] Detected CUDA $major.$minor - older than 12.4, falling back to CPU." -ForegroundColor Yellow
                    $GpuType = "cpu"
                }
                break
            }
        } catch {}
    }
}
if ($GpuType -eq "cuda") {
    Write-Host "[OK] NVIDIA GPU detected (CUDA $CudaTag)" -ForegroundColor Green
} else {
    # Check for AMD HIP SDK
    $HipPath = $null
    if ($env:HIP_PATH -and (Test-Path $env:HIP_PATH)) {
        $HipPath = $env:HIP_PATH
    }
    if (-not $HipPath) {
        # Check common install locations
        foreach ($candidate in @(
            "$env:ProgramFiles\AMD\ROCm\*\bin\hipcc.exe",
            "$env:ProgramFiles\AMD\ROCm\bin\hipcc.exe"
        )) {
            $found = Get-Item $candidate -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($found) { $HipPath = $found.DirectoryName; break }
        }
    }
    if (-not $HipPath) {
        $hipCmd = Get-Command hipcc -ErrorAction SilentlyContinue
        if ($hipCmd) { $HipPath = Split-Path $hipCmd.Source }
    }
    if ($HipPath) {
        $GpuType = "hip"
        Write-Host "[OK] AMD HIP/ROCm toolchain found at $HipPath" -ForegroundColor Green
    } elseif (Get-Command vulkaninfo -ErrorAction SilentlyContinue) {
        $GpuType = "vulkan"
        Write-Host "[OK] Vulkan SDK detected." -ForegroundColor Green
    } else {
        $GpuType = "cpu"
        Write-Host "[INFO] No GPU toolchain detected. Will use CPU build." -ForegroundColor Yellow
    }
}

function Download-GgufModel($Family, $Size) {
    # Each GGUF repo ships multiple quants (e.g. F16 + Q2_0); only fetch the
    # quant the demo is built around so the directory deterministically holds
    # one .gguf and we skip multi-GB reference weights we don't need.
    if ($Family -eq "bonsai25") {
        if ($Size -ne "27B") {
            Write-Host "[INFO] Bonsai 2.5 is 27B; skipping $Size." -ForegroundColor Yellow
            return
        }
        $repo = "prism-ml/Ternary-Bonsai-2.5-${Size}-GGUF"
        $dir = Join-Path $PSScriptRoot "models\bonsai25-gguf\$Size"
        $display = "Bonsai-2.5-$Size"
        # Every Bonsai 2.5 band needs the fork's kernels. Fetch the band the
        # installed backend runs fastest, in its -mtp build (built-in draft
        # head, +0.2 GiB, inert unless drafting is enabled). Mirrors
        # select_model_gguf in scripts/common.sh.
        $cudaLike = (Test-Path (Join-Path $PSScriptRoot "bin\cuda")) -or (Test-Path (Join-Path $PSScriptRoot "bin\hip"))
        $otherBin = (Test-Path (Join-Path $PSScriptRoot "bin\vulkan")) -or (Test-Path (Join-Path $PSScriptRoot "bin\cpu"))
        $patterns = if ($cudaLike) { @("*-PTQ1_0-mtp.gguf") }
                    elseif ($otherBin) { @("*-PQ2_0-mtp.gguf") }
                    else { @("*-PQ2_0-mtp.gguf", "*-PTQ1_0-mtp.gguf") }
    } elseif ($Family -eq "bonsai2") {
        if ($Size -notin $Bonsai2Sizes) {
            Write-Host "[INFO] No Bonsai 2 $Size; skipping." -ForegroundColor Yellow
            return
        }
        $repo = "prism-ml/Ternary-Bonsai-2-${Size}-gguf"
        $dir = Join-Path $PSScriptRoot "models\bonsai2-gguf\$Size"
        $display = "Bonsai-2-$Size"
        # Every Bonsai 2 band needs the fork's kernels, so there is no group-64 option.
        # Quant-only, so an orphaned projector can never stand in for the weights.
        $patterns = @("*-PQ2_0.gguf")
    } elseif ($Family -eq "ternary") {
        $repo = "prism-ml/Ternary-Bonsai-${Size}-gguf"
        $dir = Join-Path $PSScriptRoot "models\ternary-gguf\$Size"
        $display = "Ternary-Bonsai-$Size"
        # both ternary formats: PQ2_0 (fork group-128) and official group-64 Q2_0
        # (pre-v7 repos name it *_Q2_0_g64 / 27B *_Q2_g64); launcher picks per
        # backend at runtime. See MODEL-FORMATS.md. Must stay separate patterns:
        # Get-ChildItem -Filter and the HF CLI both treat a comma string as one literal.
        $patterns = @("*-PQ2_0.gguf", "*g64.gguf")
    } else {
        $repo = "prism-ml/Bonsai-${Size}-gguf"
        $dir = Join-Path $PSScriptRoot "models\gguf\$Size"
        $display = "Bonsai-$Size"
        $patterns = @("*-Q1_0.gguf")
    }

    # 27B extras: the mmproj (multimodal projector) for image input, and the
    # paired dspark drafter for optional speculative decoding (BONSAI_SPECULATIVE=1).
    # bf16 drafter = conversion input for speculative decoding (see SPECULATIVE.md);
    # the legacy Q4_1 sidecar cannot load on v7 builds. Bonsai 2 has no dspark
    # drafter, so requiring one would keep every complete install off the fast path.
    # Mirrors scripts/download_models.sh.
    if ($Family -in @("bonsai25", "bonsai2")) {
        $mmprojPattern = "*mmproj-Q8_0.gguf"
        $drafterPattern = $null
    } else {
        $mmprojPattern = if ($Size -eq "27B") { "*mmproj*.gguf" } else { $null }
        $drafterPattern = if ($Size -eq "27B") { "*dspark-bf16*.gguf" } else { $null }
    }

    # Fast-path and post-download checks both filter on the target quant
    # pattern (not just any *.gguf) so a leftover F16 or other quant from an
    # earlier download doesn't get picked up at runtime. For 27B the fast-path
    # also requires the mmproj + drafter so a re-run backfills vision + speculative.
    $quantPresent = $null
    foreach ($p in $patterns) {
        $quantPresent = Get-ChildItem -Path $dir -Filter $p -File -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($quantPresent) { break }
    }
    $mmprojPresent = if ($mmprojPattern) { Get-ChildItem -Path $dir -Filter $mmprojPattern -File -ErrorAction SilentlyContinue | Select-Object -First 1 } else { $true }
    $drafterPresent = if ($drafterPattern) { Get-ChildItem -Path $dir -Filter $drafterPattern -File -ErrorAction SilentlyContinue | Select-Object -First 1 } else { $true }
    if ($quantPresent -and $mmprojPresent -and $drafterPresent) {
        Write-Host "[OK] GGUF $display ($($patterns -join ', ')) already present." -ForegroundColor Green
        return
    }

    # HuggingFace auth: use BONSAI_TOKEN (env or .bonsai_token file) for
    # authenticated downloads. Never required; public repos download
    # anonymously and hf surfaces a clear 401 if auth is genuinely needed.
    if ($Size -eq "27B") {
        $TokenFile = Join-Path $PSScriptRoot ".bonsai_token"
        if (-not $env:BONSAI_TOKEN -and (Test-Path $TokenFile)) {
            $env:BONSAI_TOKEN = (Get-Content -Raw $TokenFile).Trim()
        }
        if (-not $env:BONSAI_TOKEN) {
            # Prompt only when a console can answer: Read-Host throws under
            # -NonInteractive and can hang other headless hosts.
            if ([Environment]::UserInteractive -and -not [Console]::IsInputRedirected) {
                try {
                    $entered = Read-Host "  Optional HuggingFace token (press Enter to skip)"
                    if ($entered) { $env:BONSAI_TOKEN = $entered }
                } catch {}
            } else {
                Write-Host "[WARN] No interactive console for the optional token prompt; continuing without BONSAI_TOKEN." -ForegroundColor Yellow
            }
        }
        if ($env:BONSAI_TOKEN) {
            if (-not (Test-Path $TokenFile) -or ((Get-Content -Raw $TokenFile).Trim() -ne $env:BONSAI_TOKEN)) {
                Set-Content -Path $TokenFile -Value $env:BONSAI_TOKEN -NoNewline
            }
            # Enforce current-user-only access every run, even for a
            # pre-existing file with inherited broad permissions.
            icacls $TokenFile /inheritance:r /grant:r "$($env:USERNAME):(R,W)" | Out-Null
        }
    }

    $HfCli = Join-Path $VenvDir "Scripts\hf.exe"
    if (-not (Test-Path $HfCli)) {
        $HfCli = Join-Path $VenvDir "Scripts\huggingface-cli.exe"
    }
    if (-not (Test-Path $HfCli)) {
        Write-Host "[ERR] Hugging Face CLI not found in .venv (expected hf.exe or huggingface-cli.exe)." -ForegroundColor Red
        exit 1
    }
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
    $HfArgs = @("download", $repo, "--local-dir", $dir)
    foreach ($p in $patterns) { $HfArgs += @("--include", $p) }
    if ($mmprojPattern) { $HfArgs += @("--include", $mmprojPattern) }
    if ($drafterPattern) { $HfArgs += @("--include", $drafterPattern) }
    if ($env:BONSAI_TOKEN) { $env:HF_TOKEN = $env:BONSAI_TOKEN }  # pass via env (hf reads HF_TOKEN), not a CLI arg visible in the process list
    & $HfCli @HfArgs
    $DownloadExitCode = $LASTEXITCODE
    $DownloadedGguf = $null
    foreach ($p in $patterns) {
        $DownloadedGguf = Get-ChildItem -Path $dir -Filter $p -File -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($DownloadedGguf) { break }
    }
    if (($DownloadExitCode -eq 0) -and (-not $DownloadedGguf) -and ($Family -eq "ternary")) {
        # newer repos ship the official group-64 file as plain *-Q2_0.gguf with no *g64 name
        Write-Host "==>    No PQ2_0/g64 file in $repo; falling back to *-Q2_0.gguf (official group-64 on current repos) ..."
        & $HfCli download $repo --local-dir $dir --include "*-Q2_0.gguf"
        $DownloadExitCode = $LASTEXITCODE
        $DownloadedGguf = Get-ChildItem -Path $dir -Filter "*-Q2_0.gguf" -File -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($DownloadedGguf) { New-Item -ItemType File -Path (Join-Path $dir ".official-q2_0") -Force | Out-Null }
    }
    if ($DownloadExitCode -ne 0 -or -not $DownloadedGguf) {
        Write-Host "[ERR] Failed to download GGUF $display matching $($patterns -join ', '). Try '$HfCli download $repo --local-dir $dir --include <pattern>' manually." -ForegroundColor Red
        exit 1
    }
    if ($mmprojPattern -and -not (Get-ChildItem -Path $dir -Filter $mmprojPattern -File -ErrorAction SilentlyContinue)) {
        Write-Host "[WARN] No $mmprojPattern file in $repo - image input will be disabled for $display." -ForegroundColor Yellow
    }
    Write-Host "[OK] GGUF $display downloaded." -ForegroundColor Green
}

# ── 7. Download pre-built binaries ──
# Binaries come FIRST so Download-GgufModel sees the installed backend and
# fetches a single Bonsai 2.5 format instead of both. Same order as setup.sh.
Write-Host "==> Downloading llama.cpp binaries ..." -ForegroundColor Cyan

function Download-Binary($Asset, $BinDir, $RequiredFile = "llama-cli.exe") {
    if (Test-Path (Join-Path $BinDir $RequiredFile)) {
        Write-Host "[OK] Binaries already present in $BinDir." -ForegroundColor Green
        return
    }
    $Url = "$BaseUrl/$Asset"
    $TmpZip = [System.IO.Path]::GetTempFileName() + ".zip"

    Write-Host "    Downloading $Asset ..." -ForegroundColor Cyan
    Invoke-WebRequest -Uri $Url -OutFile $TmpZip -UseBasicParsing

    New-Item -ItemType Directory -Path $BinDir -Force | Out-Null
    Expand-Archive -Path $TmpZip -DestinationPath $BinDir -Force
    Remove-Item $TmpZip -Force

    Write-Host "[OK] Binaries installed to $BinDir" -ForegroundColor Green
}

# Detect Windows architecture
$WinArch = if ([System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture -eq [System.Runtime.InteropServices.Architecture]::Arm64) { "arm64" } else { "x64" }

# GPU backends only have x64 builds - fall back to CPU on ARM64
if ($WinArch -eq "arm64" -and $GpuType -ne "cpu") {
    Write-Host "[WARN] $GpuType detected but no ARM64 build available - falling back to CPU." -ForegroundColor Yellow
    $GpuType = "cpu"
}

# Refresh binaries when the pinned release changed (mirror of download_binaries.sh).
# Remove any bin dir whose recorded release tag differs so it re-downloads below.
foreach ($binRelDir in @("bin\hip", "bin\cuda", "bin\vulkan", "bin\cpu")) {
    $binDir = Join-Path $PSScriptRoot $binRelDir
    if (-not (Test-Path $binDir)) {
        continue
    }

    $stampFile = Join-Path $binDir ".llama_release"
    $installedTag = if (Test-Path $stampFile) { (Get-Content -Raw $stampFile).Trim() } else { "" }

    # The stamp includes the CUDA variant so a resolver change (e.g. 12.4 -> 13.3)
    # refreshes an existing install of the same release.
    $expectedStamp = if ($GpuType -eq "cuda") { "$ReleaseTag cuda-$CudaTag" } else { $ReleaseTag }
    if ($installedTag -ne $expectedStamp) {
        $was = if ($installedTag) { $installedTag } else { "an older/unknown release" }
        Write-Host "[WARN] Binaries in $binRelDir are $was; updating to $expectedStamp ..." -ForegroundColor Yellow
        Remove-Item -Recurse -Force $binDir
    }
}

if ($GpuType -eq "hip") {
    $BinDir = Join-Path $PSScriptRoot "bin\hip"
    Download-Binary "llama-${ReleaseTag}-bin-win-hip-radeon-x64.zip" $BinDir
} elseif ($GpuType -eq "cuda") {
    $BinDir = Join-Path $PSScriptRoot "bin\cuda"
    Download-Binary "llama-${ReleaseTag}-bin-win-cuda-${CudaTag}-x64.zip" $BinDir

    # Also download CUDA runtime DLLs
    $DllAsset = "cudart-llama-bin-win-cuda-${CudaTag}-x64.zip"
    $DllUrl = "$BaseUrl/$DllAsset"
    $DllZip = [System.IO.Path]::GetTempFileName() + ".zip"

    Write-Host "    Downloading CUDA runtime DLLs ..." -ForegroundColor Cyan
    try {
        Invoke-WebRequest -Uri $DllUrl -OutFile $DllZip -UseBasicParsing
        Expand-Archive -Path $DllZip -DestinationPath $BinDir -Force
        $CudaMajor = ($CudaTag -split '\.')[0]
        foreach ($Dll in @("cudart64_${CudaMajor}.dll", "cublas64_${CudaMajor}.dll", "cublasLt64_${CudaMajor}.dll")) {
            if (-not (Test-Path (Join-Path $BinDir $Dll) -PathType Leaf)) {
                throw "CUDA runtime archive is missing $Dll."
            }
        }
    } catch {
        throw "CUDA runtime installation failed ($DllAsset): $_ Re-run setup.ps1 before launching."
    } finally {
        Remove-Item $DllZip -Force -ErrorAction SilentlyContinue
    }
} elseif ($GpuType -eq "vulkan") {
    $BinDir = Join-Path $PSScriptRoot "bin\vulkan"
    Download-Binary "llama-${ReleaseTag}-bin-win-cpu-${WinArch}.zip" $BinDir "llama-cli.exe"
    Download-Binary "llama-${ReleaseTag}-bin-win-vulkan-x64.zip" $BinDir "ggml-vulkan.dll"
} else {
    # CPU fallback (arch-aware)
    $BinDir = Join-Path $PSScriptRoot "bin\cpu"
    Download-Binary "llama-${ReleaseTag}-bin-win-cpu-${WinArch}.zip" $BinDir
}

# Record the installed release so a future setup detects a version bump and
# refreshes the binaries instead of keeping the old ones.
if ($BinDir) { $finalStamp = if ($GpuType -eq "cuda") { "$ReleaseTag cuda-$CudaTag" } else { $ReleaseTag }; Set-Content -Path (Join-Path $BinDir ".llama_release") -Value $finalStamp -NoNewline -Encoding utf8 }

# ── 8. Download GGUF model ──
Write-Host "==> Downloading model (family=$BonsaiFamily size=$BonsaiModel) ..." -ForegroundColor Cyan

# Ensure Python-based HF CLI output is UTF-8-safe on hosted Windows runners.
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"

# Expand "all" for family and size into concrete lists, then iterate.
$families = if ($BonsaiFamily -eq "all") { @("bonsai25", "bonsai2", "bonsai", "ternary") } else { @($BonsaiFamily) }
$sizes    = if ($BonsaiModel  -eq "all") { @("27B", "9B", "8B", "4B", "2B", "1.7B") } else { @($BonsaiModel) }
foreach ($fam in $families) {
    foreach ($sz in $sizes) {
        if ($fam -ne "bonsai2" -and $sz -in @("9B", "2B")) { continue }
        Download-GgufModel $fam $sz
    }
}

# ── Done ──
Write-Host ""
Write-Host "========================================="
Write-Host "   Setup complete! (BONSAI_FAMILY=$BonsaiFamily BONSAI_MODEL=$BonsaiModel)"
Write-Host "========================================="
Write-Host ""
Write-Host "  See README.md for usage examples." -ForegroundColor Cyan
Write-Host ""
