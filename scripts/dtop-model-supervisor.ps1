param(
    [switch]$TestProbe,
    [switch]$SimulateFailure
)

$ErrorActionPreference = 'Stop'

$ConfigPath   = 'C:\ai\metrics\config\active-model.json'
$StatePath    = 'C:\ai\metrics\state\model-supervisor-state.json'
$SimStatePath = 'C:\ai\metrics\state\model-supervisor-sim-state.json'
$LogPath      = 'C:\ai\metrics\logs\dtop-model-supervisor.log'
$SyncLogPath  = 'C:\ai\metrics\logs\prism-catalog-sync.log'
$CatalogHashPath = 'C:\ai\metrics\state\prism-catalog-serve-hash.txt'
$PrismSyncScript = 'C:\ai\hermes\scripts\sync-prism-catalog-from-serve.py'

function Ensure-ParentDir {
    param([string]$FilePath)
    $parentDir = Split-Path -Path $FilePath -Parent
    if ($parentDir -and -not (Test-Path -Path $parentDir)) {
        New-Item -ItemType Directory -Path $parentDir -Force | Out-Null
    }
}

function Write-SupervisorLog {
    param([string]$Entry)
    Ensure-ParentDir -FilePath $LogPath
    if ((Test-Path -LiteralPath $LogPath) -and ((Get-Item -LiteralPath $LogPath).Length -gt 5MB)) {
        Move-Item -LiteralPath $LogPath -Destination ($LogPath + '.1') -Force
    }
    Add-Content -Path $LogPath -Value $Entry -Encoding Ascii
}

function Write-PrismSyncLog {
    param([string]$Entry)
    Ensure-ParentDir -FilePath $SyncLogPath
    Add-Content -Path $SyncLogPath -Value $Entry -Encoding Ascii
}

function Get-ServeCatalogHashFromScript {
    param([string]$ModelsUrl)
    if (-not (Test-Path -LiteralPath $PrismSyncScript)) {
        return ''
    }
    try {
        $hashOut = & python $PrismSyncScript --hash-only --models-url $ModelsUrl 2>&1 | Out-String
        $hashJson = $hashOut.Trim() | ConvertFrom-Json
        return [string](Get-PropValue -Obj $hashJson -PropName 'serve_id_hash' -DefaultVal '')
    } catch {
        return ''
    }
}

function Invoke-PrismCatalogSyncIfNeeded {
    param(
        [string]$ModelsUrl,
        [string]$ServeHash,
        [string]$CheckIso
    )
    if (-not $ServeHash) {
        return
    }
    if (-not (Test-Path -LiteralPath $PrismSyncScript)) {
        Write-PrismSyncLog -Entry "$CheckIso SYNC_SKIP script_missing path=$PrismSyncScript"
        return
    }
    $prevHash = ''
    if (Test-Path -LiteralPath $CatalogHashPath) {
        $prevHash = (Get-Content -LiteralPath $CatalogHashPath -Raw -ErrorAction SilentlyContinue).Trim()
    }
    if ($prevHash -and $prevHash -eq $ServeHash) {
        return
    }
    try {
        $syncOut = & python $PrismSyncScript --apply 2>&1 | Out-String
        $syncOutTrim = $syncOut.Trim()
        Write-PrismSyncLog -Entry "$CheckIso SYNC_RUN prev=$prevHash new=$ServeHash exit=0 output=$syncOutTrim"
        Ensure-ParentDir -FilePath $CatalogHashPath
        Set-Content -Path $CatalogHashPath -Value $ServeHash -Encoding Ascii -NoNewline
    } catch {
        Write-PrismSyncLog -Entry "$CheckIso SYNC_FAIL prev=$prevHash new=$ServeHash error=$($_.Exception.Message)"
    }
}

function Read-JsonFileSafe {
    param([string]$FilePath)
    if (-not (Test-Path -Path $FilePath)) {
        return $null
    }
    try {
        $rawText = Get-Content -Path $FilePath -Raw -Encoding UTF8
        if (-not $rawText) {
            return $null
        }
        return ($rawText | ConvertFrom-Json)
    } catch {
        return $null
    }
}

function Get-PropValue {
    param(
        $Obj,
        [string]$PropName,
        $DefaultVal = $null
    )
    if ($null -eq $Obj) {
        return $DefaultVal
    }
    $prop = $Obj.PSObject.Properties[$PropName]
    if ($null -ne $prop) {
        return $prop.Value
    }
    return $DefaultVal
}

function Get-FreeRamGb {
    try {
        $os = Get-CimInstance Win32_OperatingSystem -ErrorAction Stop
        return [math]::Round($os.FreePhysicalMemory / 1MB, 2)
    } catch {
        return -1
    }
}

$nowIso = (Get-Date).ToString('yyyy-MM-ddTHH:mm:ssK')

if (-not (Test-Path -Path $ConfigPath)) {
    Write-SupervisorLog -Entry "$nowIso ERROR missing config=$ConfigPath"
    Write-Error "Config not found: $ConfigPath"
    exit 1
}

$cfg = Read-JsonFileSafe -FilePath $ConfigPath
if ($null -eq $cfg) {
    Write-SupervisorLog -Entry "$nowIso ERROR invalid config=$ConfigPath"
    Write-Error "Failed to parse config: $ConfigPath"
    exit 1
}

$laneName = [string](Get-PropValue -Obj $cfg -PropName 'active_lane' -DefaultVal '')
if (-not $laneName) {
    Write-SupervisorLog -Entry "$nowIso ERROR active_lane missing in config"
    Write-Error "active_lane missing in config"
    exit 1
}

$lanesObj = Get-PropValue -Obj $cfg -PropName 'lanes' -DefaultVal $null
$laneCfg  = Get-PropValue -Obj $lanesObj -PropName $laneName -DefaultVal $null
if ($null -eq $laneCfg) {
    Write-SupervisorLog -Entry "$nowIso ERROR lane=$laneName not defined in config"
    Write-Error "Lane not found in config: $laneName"
    exit 1
}

$port        = [int](Get-PropValue -Obj $laneCfg -PropName 'port' -DefaultVal 0)
$healthUrl   = [string](Get-PropValue -Obj $laneCfg -PropName 'health_url' -DefaultVal '')
$modelsUrl   = [string](Get-PropValue -Obj $laneCfg -PropName 'models_url' -DefaultVal '')
$startScript = [string](Get-PropValue -Obj $laneCfg -PropName 'start_script' -DefaultVal '')
$threshold   = [int](Get-PropValue -Obj $cfg -PropName 'failure_threshold' -DefaultVal 2)
$loadingGraceMin = [int](Get-PropValue -Obj $cfg -PropName 'loading_grace_minutes' -DefaultVal 15)
if ($threshold -lt 1) {
    $threshold = 2
}
if ($loadingGraceMin -lt 1) {
    $loadingGraceMin = 15
}

function Test-LaneModelProcess {
    param([int]$LanePort)
    if ($LanePort -eq 8080) {
        return $null -ne (Get-Process -Name 'llama-server', 'ninfer-serve' -ErrorAction SilentlyContinue)
    }
    if ($LanePort -eq 8888) {
        return $null -ne (Get-Process -Name 'llama-server' -ErrorAction SilentlyContinue)
    }
    return $false
}

function Invoke-HealthProbe {
    param(
        [string]$TargetHealthUrl,
        [int]$TimeoutSec = 5
    )
    $probeStatus = 0
    $probeOk = $false
    $probeLoading = $false
    $bodySnippet = ''
    try {
        $healthResp = Invoke-WebRequest -Uri $TargetHealthUrl -UseBasicParsing -TimeoutSec $TimeoutSec -ErrorAction Stop
        $probeStatus = [int]$healthResp.StatusCode
        if ($healthResp.Content) {
            $bodySnippet = $healthResp.Content.Substring(0, [Math]::Min(200, $healthResp.Content.Length))
        }
        if ($probeStatus -eq 200) {
            $probeOk = $true
        } elseif ($probeStatus -eq 503 -and $bodySnippet -match 'Loading') {
            $probeLoading = $true
        }
    } catch {
        $errResp = $_.Exception.Response
        if ($null -ne $errResp) {
            try {
                $probeStatus = [int]$errResp.StatusCode
                $reader = New-Object System.IO.StreamReader($errResp.GetResponseStream())
                $errBody = $reader.ReadToEnd()
                if ($errBody) {
                    $bodySnippet = $errBody.Substring(0, [Math]::Min(200, $errBody.Length))
                }
                if ($probeStatus -eq 503 -and $bodySnippet -match 'Loading') {
                    $probeLoading = $true
                }
            } catch {
                $probeStatus = 0
            }
        }
    }
    return [pscustomobject]@{
        IsHealthy  = $probeOk
        HttpStatus = $probeStatus
        IsLoading  = $probeLoading
        BodySnippet = $bodySnippet
    }
}

function Step-SupervisorState {
    param(
        [string]$TargetStatePath,
        [string]$LaneName,
        [int]$Port,
        [int]$Threshold,
        [bool]$IsHealthy,
        [int]$HealthStatus,
        [string]$ModelId,
        [string]$StartScript,
        [string]$CheckIso,
        [string]$LoadingSince = '',
        [switch]$InLoadingGrace,
        [switch]$SimulationMode
    )

    $prevState = Read-JsonFileSafe -FilePath $TargetStatePath
    $prevFailures = 0
    $lastRecoverAt = [string](Get-PropValue -Obj $prevState -PropName 'last_recover_at' -DefaultVal '')
    $prevLane = [string](Get-PropValue -Obj $prevState -PropName 'active_lane' -DefaultVal '')
    if ($prevLane -eq $LaneName) {
        $prevFailures = [int](Get-PropValue -Obj $prevState -PropName 'consecutive_failures' -DefaultVal 0)
    }

    if ($InLoadingGrace) {
        $loadingState = [ordered]@{
            active_lane          = $LaneName
            port                 = $Port
            consecutive_failures = $prevFailures
            last_status          = 'LOADING'
            last_http_status     = $HealthStatus
            last_model_id        = $ModelId
            last_check_at        = $CheckIso
            last_recover_at      = $lastRecoverAt
            loading_since        = $LoadingSince
        }
        Ensure-ParentDir -FilePath $TargetStatePath
        $loadingState | ConvertTo-Json -Depth 4 | Set-Content -Path $TargetStatePath -Encoding Ascii
        if (-not $SimulationMode) {
            Write-SupervisorLog -Entry "$CheckIso LOADING lane=$LaneName port=$Port http=$HealthStatus grace_min=$loadingGraceMin since=$LoadingSince"
        }
        return [pscustomobject]@{
            Action               = 'LOADING'
            ConsecutiveFailures  = $prevFailures
        }
    }

    if ($IsHealthy) {
        $okState = [ordered]@{
            active_lane          = $LaneName
            port                 = $Port
            consecutive_failures = 0
            last_status          = 'OK'
            last_http_status     = $HealthStatus
            last_model_id        = $ModelId
            last_check_at        = $CheckIso
            last_recover_at      = $lastRecoverAt
            loading_since        = ''
        }
        Ensure-ParentDir -FilePath $TargetStatePath
        $okState | ConvertTo-Json -Depth 4 | Set-Content -Path $TargetStatePath -Encoding Ascii
        if (-not $SimulationMode) {
            Write-SupervisorLog -Entry "$CheckIso OK lane=$LaneName port=$Port model=$ModelId"
        }
        return [pscustomobject]@{
            Action               = 'OK'
            ConsecutiveFailures  = 0
        }
    }

    $nextFailures = $prevFailures + 1
    if ($nextFailures -ge $Threshold) {
        if ($SimulationMode) {
            Write-SupervisorLog -Entry "$CheckIso SIM_RECOVER lane=$LaneName strikes=$nextFailures would_launch=$StartScript"
            $simRecoverState = [ordered]@{
                active_lane          = $LaneName
                port                 = $Port
                consecutive_failures = 0
                last_status          = 'SIM_RECOVER'
                last_http_status     = $HealthStatus
                last_model_id        = $ModelId
                last_check_at        = $CheckIso
                last_recover_at      = $CheckIso
            }
            Ensure-ParentDir -FilePath $TargetStatePath
            $simRecoverState | ConvertTo-Json -Depth 4 | Set-Content -Path $TargetStatePath -Encoding Ascii
            return [pscustomobject]@{
                Action               = 'SIM_RECOVER'
                ConsecutiveFailures  = 0
            }
        }

        $freeGb = Get-FreeRamGb
        Write-SupervisorLog -Entry "$CheckIso RECOVER lane=$LaneName port=$Port http=$HealthStatus failures=$nextFailures threshold=$Threshold free_gb=$freeGb script=$StartScript"
        if ($StartScript -and (Test-Path -Path $StartScript)) {
            $shellExe = 'powershell.exe'
            $pwshCmd = $null
            try {
                $pwshCmd = Get-Command 'pwsh' -ErrorAction SilentlyContinue
            } catch {
                $pwshCmd = $null
            }
            if ($null -ne $pwshCmd -and $pwshCmd.Source) {
                $shellExe = $pwshCmd.Source
            }
            $procArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $StartScript)
            $hiddenLauncher = 'C:\ai\hermes-commons\scripts\windows\Invoke-HiddenPowerShell.ps1'
            if (Test-Path -LiteralPath $hiddenLauncher) {
                & $hiddenLauncher -FilePath $shellExe -ArgumentList $procArgs -UseCreateNoWindow | Out-Null
            } else {
                Start-Process -FilePath $shellExe -WindowStyle Hidden -ArgumentList $procArgs | Out-Null
            }
        } else {
            Write-SupervisorLog -Entry "$CheckIso ERROR start_script missing path=$StartScript"
        }
        $recoverState = [ordered]@{
            active_lane          = $LaneName
            port                 = $Port
            consecutive_failures = 0
            last_status          = 'RECOVER'
            last_http_status     = $HealthStatus
            last_model_id        = $ModelId
            last_check_at        = $CheckIso
            last_recover_at      = $CheckIso
            loading_since        = $CheckIso
        }
        Ensure-ParentDir -FilePath $TargetStatePath
        $recoverState | ConvertTo-Json -Depth 4 | Set-Content -Path $TargetStatePath -Encoding Ascii
        return [pscustomobject]@{
            Action               = 'RECOVER'
            ConsecutiveFailures  = 0
        }
    }

    if (-not $SimulationMode) {
        $freeGb = Get-FreeRamGb
        Write-SupervisorLog -Entry "$CheckIso FAIL lane=$LaneName port=$Port http=$HealthStatus failures=$nextFailures threshold=$Threshold free_gb=$freeGb"
    }
    $failState = [ordered]@{
        active_lane          = $LaneName
        port                 = $Port
        consecutive_failures = $nextFailures
        last_status          = 'FAIL'
        last_http_status     = $HealthStatus
        last_model_id        = $ModelId
        last_check_at        = $CheckIso
        last_recover_at      = $lastRecoverAt
        loading_since        = $LoadingSince
    }
    Ensure-ParentDir -FilePath $TargetStatePath
    $failState | ConvertTo-Json -Depth 4 | Set-Content -Path $TargetStatePath -Encoding Ascii
    return [pscustomobject]@{
        Action               = 'FAIL'
        ConsecutiveFailures  = $nextFailures
    }
}

if ($SimulateFailure) {
    $simUrl = 'http://127.0.0.1:59999/health'
    $simPort = 59999
    if (Test-Path -Path $SimStatePath) {
        Remove-Item -Path $SimStatePath -Force
    }

    $simProbe1 = Invoke-HealthProbe -TargetHealthUrl $simUrl -TimeoutSec 2
    $strike1Iso = (Get-Date).ToString('yyyy-MM-ddTHH:mm:ssK')
    $null = Step-SupervisorState -TargetStatePath $SimStatePath -LaneName $laneName -Port $simPort -Threshold $threshold -IsHealthy $simProbe1.IsHealthy -HealthStatus $simProbe1.HttpStatus -ModelId 'none' -StartScript $startScript -CheckIso $strike1Iso -SimulationMode
    $simCheck1 = Read-JsonFileSafe -FilePath $SimStatePath
    $failCount1 = [int](Get-PropValue -Obj $simCheck1 -PropName 'consecutive_failures' -DefaultVal -1)
    if ($failCount1 -ne 1) {
        Write-Error "SimulateFailure expected consecutive_failures=1 after strike 1, got $failCount1"
        exit 1
    }

    $simProbe2 = Invoke-HealthProbe -TargetHealthUrl $simUrl -TimeoutSec 2
    $strike2Iso = (Get-Date).ToString('yyyy-MM-ddTHH:mm:ssK')
    $res2 = Step-SupervisorState -TargetStatePath $SimStatePath -LaneName $laneName -Port $simPort -Threshold $threshold -IsHealthy $simProbe2.IsHealthy -HealthStatus $simProbe2.HttpStatus -ModelId 'none' -StartScript $startScript -CheckIso $strike2Iso -SimulationMode
    $simCheck2 = Read-JsonFileSafe -FilePath $SimStatePath
    $failCount2 = [int](Get-PropValue -Obj $simCheck2 -PropName 'consecutive_failures' -DefaultVal -1)
    if ($res2.Action -ne 'SIM_RECOVER' -or $failCount2 -ne 0) {
        Write-Error "SimulateFailure expected SIM_RECOVER and consecutive_failures=0 after strike 2, got action=$($res2.Action) count=$failCount2"
        exit 1
    }

    Write-Output ("SIMULATE_FAILURE_OK strikes={0}->0" -f $threshold)
    exit 0
}

if (-not $TestProbe -and -not $SimulateFailure) {
    $bgCfgPath = 'C:\ai\metrics\state\dtop-background-services.json'
    if (Test-Path -LiteralPath $bgCfgPath) {
        try {
            $bgCfg = Get-Content -LiteralPath $bgCfgPath -Raw -ErrorAction Stop | ConvertFrom-Json
            $supervisorEnabled = $true
            if ($bgCfg.model_supervisor -and ($bgCfg.model_supervisor.PSObject.Properties.Name -contains 'enabled')) {
                $supervisorEnabled = [bool]$bgCfg.model_supervisor.enabled
            }
            if (-not $supervisorEnabled) {
                exit 0
            }
        } catch { }
    }
}

$probeResult = Invoke-HealthProbe -TargetHealthUrl $healthUrl -TimeoutSec 5
$healthStatus = $probeResult.HttpStatus
$isHealthy = $probeResult.IsHealthy
$modelProcessUp = Test-LaneModelProcess -LanePort $port
$prevSupervisorState = Read-JsonFileSafe -FilePath $StatePath
$loadingSince = [string](Get-PropValue -Obj $prevSupervisorState -PropName 'loading_since' -DefaultVal '')
$inLoadingGrace = $false
if (-not $isHealthy) {
    $likelyLoading = $probeResult.IsLoading -or ($modelProcessUp -and $healthStatus -ne 0)
    if ($likelyLoading) {
        if (-not $loadingSince) {
            $loadingSince = $nowIso
        }
        try {
            $sinceDt = [datetimeoffset]::Parse($loadingSince)
            $graceEnd = $sinceDt.AddMinutes($loadingGraceMin)
            if ([datetimeoffset]::Now -lt $graceEnd) {
                $inLoadingGrace = $true
            }
        } catch {
            $loadingSince = $nowIso
            $inLoadingGrace = $true
        }
    }
}

$modelId = 'none'
if ($isHealthy) {
    $modelId = 'unknown'
    if ($modelsUrl) {
        try {
            $modelsResp = Invoke-WebRequest -Uri $modelsUrl -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
            if ($modelsResp.Content) {
                $modelsJson = $modelsResp.Content | ConvertFrom-Json
                $dataArr = @(Get-PropValue -Obj $modelsJson -PropName 'data' -DefaultVal @())
                if ($dataArr.Count -gt 0) {
                    $firstId = [string](Get-PropValue -Obj $dataArr[0] -PropName 'id' -DefaultVal '')
                    if ($firstId) {
                        $modelId = $firstId
                    }
                }
                if ($modelId -eq 'unknown') {
                    $modelArr = @(Get-PropValue -Obj $modelsJson -PropName 'models' -DefaultVal @())
                    if ($modelArr.Count -gt 0) {
                        $firstName = [string](Get-PropValue -Obj $modelArr[0] -PropName 'name' -DefaultVal '')
                        if (-not $firstName) {
                            $firstName = [string](Get-PropValue -Obj $modelArr[0] -PropName 'model' -DefaultVal '')
                        }
                        if ($firstName) {
                            $modelId = $firstName
                        }
                    }
                }
            }
        } catch {
            $modelId = 'unknown'
        }
    }
}

if ($TestProbe) {
    Write-Output ("lane={0} port={1} http={2} model={3}" -f $laneName, $port, $healthStatus, $modelId)
    if ($isHealthy) {
        Write-SupervisorLog -Entry "$nowIso PROBE_OK lane=$laneName port=$port http=$healthStatus model=$modelId"
        exit 0
    } else {
        Write-SupervisorLog -Entry "$nowIso PROBE_FAIL lane=$laneName port=$port http=$healthStatus model=$modelId"
        exit 1
    }
}

if ($isHealthy -and $modelsUrl -and $port -eq 8080) {
    $serveCatalogHash = Get-ServeCatalogHashFromScript -ModelsUrl $modelsUrl
    Invoke-PrismCatalogSyncIfNeeded -ModelsUrl $modelsUrl -ServeHash $serveCatalogHash -CheckIso $nowIso
}

$null = Step-SupervisorState -TargetStatePath $StatePath -LaneName $laneName -Port $port -Threshold $threshold -IsHealthy $isHealthy -HealthStatus $healthStatus -ModelId $modelId -StartScript $startScript -CheckIso $nowIso -LoadingSince $loadingSince -InLoadingGrace:$inLoadingGrace
exit 0
