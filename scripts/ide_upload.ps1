param(
    [ValidateSet("compile", "upload", "monitor")]
    [string]$Action = "upload",
    [string]$Port = ""
)

$ErrorActionPreference = "Stop"
$SketchDir = (Resolve-Path (Join-Path $PSScriptRoot "..\ultrasonic_ranging")).Path
$Fqbn = "arduino:avr:uno"

function Find-CH340Port {
    $dev = Get-PnpDevice -Class Ports -Status OK -ErrorAction SilentlyContinue |
        Where-Object { $_.FriendlyName -match "CH340|Arduino|USB-SERIAL" } |
        Select-Object -First 1
    if ($dev -and ($dev.FriendlyName -match "\((COM\d+)\)")) {
        return $Matches[1]
    }
    return $null
}

if ($Action -eq "compile") {
    Write-Output "[1/1] 正在编译固件 ($Fqbn)..."
    arduino-cli compile --fqbn $Fqbn "$SketchDir"
    exit $LASTEXITCODE
}

if (-not $Port) {
    $Port = Find-CH340Port
    if (-not $Port) {
        Write-Error "[错误] 未检测到 CH340 / Arduino 串口，请检查 USB 数据线是否插紧。"
        exit 1
    }
}

if ($Action -eq "upload") {
    Write-Output "[1/2] 正在编译固件 ($Fqbn)..."
    arduino-cli compile --fqbn $Fqbn "$SketchDir"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Output "[2/2] 正在烧录至 $Port ..."
    arduino-cli upload -p $Port --fqbn $Fqbn "$SketchDir"
    if ($LASTEXITCODE -eq 0) {
        Write-Output "[完成] 固件已成功烧录到 LY-F2 ($Port)！"
    }
    exit $LASTEXITCODE
}

if ($Action -eq "monitor") {
    Write-Output "正在打开串口监视器 ($Port @ 115200 bps)，按 Ctrl+C 退出..."
    arduino-cli monitor -p $Port -c baudrate=115200
}
