#Requires -Version 5.1
# Read-only preflight. Do not acquire a radio, send a beacon, or start any services.
param([ValidateSet('Menu','Check','Install','Uninstall','Update')][string]$View = 'Check')
$ErrorActionPreference = 'Stop'
if ($View -eq 'Menu') {
    Write-Host ''
    Write-Host 'Apple Cast  |  隔空投送 / AirDrop' -ForegroundColor Cyan
    Write-Host '首次使用请先按 3 检查。只想投屏，按 0 退出即可。'
    Write-Host ''
    Write-Host '1  安装 / Install'
    Write-Host '2  卸载 / Uninstall'
    Write-Host '3  检查 / Check'
    Write-Host '4  更新 / Update'
    Write-Host '0  退出 / Exit'
    return
}
if ($View -in @('Install','Uninstall','Update')) {
    Write-Host '请保留此窗口，先退出 Apple Cast 和 NekoDrop。' -ForegroundColor Yellow
    if ($View -eq 'Update') {
        Write-Host '使用本包更新隔空投送引擎、AWDL、无线组件、固件和驱动，保留设置和接收文件。'
        Write-Host '先退出主程序并断开 Wi-Fi。部分固件需联网。更新会停止服务，改为由当前用户按需启停并重新签名、替换驱动和本机信任证书。'
        Write-Host '按 Y 确认更新，按 N 返回。'
    } elseif ($View -eq 'Install') {
        Write-Host '安装需要 Windows x64、有线网络和空闲的兼容无线网卡。'
        Write-Host '首次安装可能需要联网获取对应型号的固件，校验失败会停止。'
        Write-Host '安装会向本机根证书和受信任发布者证书库添加签名证书，签名后删除私钥，'
        Write-Host '并预装网卡代理驱动、创建当前用户可启停的手动服务和 IPv6 本地链路防火墙规则。'
        Write-Host '隔空投送运行期间会独占空闲的兼容无线网卡。'
        Write-Host '信任此安装包并获准管理此电脑时，按 Y 安装，否则按 N 返回。'
    } else {
        Write-Host '即将归还无线网卡，并移除此工具安装的服务、驱动、证书、防火墙规则和服务数据。'
        Write-Host '保留 Apple Cast、账户和已接收的文件。按 Y 确认卸载，按 N 返回。'
    }
    return
}
Write-Host '正在检查本机条件，不会更改系统设置。'
$systemReady = [Environment]::Is64BitProcess -and $env:PROCESSOR_ARCHITECTURE -eq 'AMD64' -and [Environment]::OSVersion.Version.Build -ge 19041
$networkReady = $false
$serviceState = 'unknown'
$bluetoothReady = $false
function Show-Check([string]$label, [bool]$ready, [string]$suggestion) {
    if ($ready) { Write-Host "[OK] $label" -ForegroundColor Green }
    else { Write-Host "[--] $label  $suggestion" -ForegroundColor Yellow }
}
Show-Check "Windows x64 19041+" $systemReady '需要 x64 版 Windows 10 2004 或更高版本。'
$awdlActive = $false
$versionMatch = $false
try {
    $svc = Get-CimInstance Win32_Service -Filter "Name='NekoDropService'" -OperationTimeoutSec 5
    $installedDir = Join-Path $env:ProgramFiles 'Apple Cast AirDrop'
    $engine = Join-Path $installedDir 'nekodrop-engine.exe'
    $expected = '"' + $engine + '" service'
    $manifest = Join-Path $installedDir 'apple-cast-install.json'
    if (!$svc -and (Test-Path -LiteralPath $installedDir)) {
        $serviceState = 'incomplete'
    } elseif (!$svc) {
        $serviceState = 'absent'
        Write-Host '[--] 此电脑尚未安装隔空投送服务。'
    }
    elseif ($svc.PathName -ne $expected) {
        $serviceState = 'other'
        Write-Host '[!] 已有不同来源的 NekoDrop 服务，请勿覆盖。'
    }
    else {
        $serviceState = 'incomplete'
        $receipt = Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json
        if ($receipt.ready -and $receipt.image -eq $expected) {
            $installedHash = (Get-FileHash -LiteralPath $engine).Hash
            $packagedHash = (Get-FileHash -LiteralPath "$PSScriptRoot\..\runtime\airdrop\nekodrop-engine.exe").Hash
            $versionMatch = $installedHash -and $installedHash -eq $packagedHash
            $serviceState = $svc.State
            Show-Check '隔空投送引擎版本' $versionMatch '已安装的引擎与当前包不同。'
        }
        Show-Check 'NekoDropService' ($serviceState -in 'Running','Stopped' -and $svc.StartMode -eq 'Manual') '请查看下方检查结果。'
    }
} catch { Write-Host '[?] 无法核对服务状态、安装记录或引擎文件。' }
try {
    $ethernet = $false
    . "$PSScriptRoot\cards-airdrop.ps1"
    $idle = $false
    $associated = $false
    foreach ($nic in [Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces()) {
        if ($serviceState -eq 'Running' -and $nic.Name -eq 'awdl0' -and $nic.OperationalStatus -eq 'Up') {
            $awdlActive = $true
            continue
        }
        if ($nic.NetworkInterfaceType -notin @('Ethernet','Wireless80211')) { continue }
        $key = 'HKLM:\SYSTEM\CurrentControlSet\Control\Network\{4D36E972-E325-11CE-BFC1-08002BE10318}\' + $nic.Id + '\Connection'
        $device = (Get-ItemProperty -LiteralPath $key -ErrorAction SilentlyContinue).PnpInstanceID
        if ($nic.NetworkInterfaceType -eq 'Wireless80211') {
            if ($nic.OperationalStatus -eq 'Up') { $associated = $true }
            if ($nic.OperationalStatus -ne 'Down') { continue }
            $card = Get-AirCard $device $nic.Description
            if (!$card) { continue }
            if ($serviceState -in 'Running','Stopped') {
                $installedCard = if ($receipt.card) { $receipt.card } else { 'PCI\VEN_14C3&DEV_7961' }
                if ($card -ne $installedCard -or ($receipt.instance -and $device -ne $receipt.instance)) { continue }
            }
            $idle = $true
        } elseif ($nic.OperationalStatus -eq 'Up' -and $device -like 'PCI\*') {
            $ip = $nic.GetIPProperties()
            if (($ip.GatewayAddresses | Where-Object { $_.Address.AddressFamily -eq 'InterNetwork' }) -and
                ($ip.UnicastAddresses | Where-Object { $_.Address.AddressFamily -eq 'InterNetwork' -and $_.Address.IPAddressToString -notlike '169.254.*' })) { $ethernet = $true }
        }
    }
    $networkReady = $ethernet -and ($awdlActive -or ($idle -and !$associated))
    Show-Check 'PCI Ethernet + IPv4' $ethernet '请接好有线网络并检查 IPv4 地址和默认网关。'
    if ($awdlActive) {
        Show-Check '隔空投送接口 awdl0 已启用' $true ''
    } else {
        Show-Check '兼容 WLAN (PCIe / USB)' $idle '请核对无线网卡和驱动。已安装时须使用安装时选定的网卡。'
        Show-Check 'Wi-Fi 空闲' (!$associated) '请断开所有 Wi-Fi 连接，保持网卡启用。'
    }
} catch { Write-Host '[?] 无法读取本机网卡状态。' }
try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $type = [Windows.Devices.Bluetooth.BluetoothAdapter, Windows.Devices.Bluetooth, ContentType=WindowsRuntime]
    $asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    } | Select-Object -First 1
    function Read-Result($operation, [Type]$resultType) {
        $task = $asTask.MakeGenericMethod($resultType).Invoke($null, @($operation))
        if (!$task.Wait(3000)) { throw 'Timeout' }
        $task.Result
    }
    $bt = Read-Result ($type::GetDefaultAsync()) $type
    if (!$bt) { Write-Host '[--] Windows 未找到默认蓝牙适配器，请检查蓝牙和驱动。' }
    else {
        $radioType = [Windows.Devices.Radios.Radio, Windows.Devices.Radios, ContentType=WindowsRuntime]
        $radio = Read-Result ($bt.GetRadioAsync()) $radioType
        $bluetoothReady = $radio.State -eq 'On' -and $bt.IsLowEnergySupported -and $bt.IsPeripheralRoleSupported
        Show-Check 'Bluetooth' ($radio.State -eq 'On') '请在 Windows 设置中打开蓝牙。'
        Show-Check 'BLE 外围设备角色' ($bt.IsLowEnergySupported -and $bt.IsPeripheralRoleSupported) '主动寻找 iPhone 可能受限。'
    }
} catch { Write-Host '[?] 未能确定蓝牙状态，请在 Windows 设置中检查。' }
Write-Host '蓝牙能力检查不会发出广播。实际发现仍取决于驱动和 iPhone 可见性。'

Write-Host ''
if ($serviceState -eq 'other' -or $serviceState -eq 'unknown') {
    Write-Host '建议按 0 退出。请先确认服务来源和状态，不要重复安装。' -ForegroundColor Yellow
} elseif ($serviceState -eq 'incomplete') {
    Write-Host '无法确认安装完整性。请检查服务、安装记录和引擎文件，勿重复安装。' -ForegroundColor Yellow
} elseif ($serviceState -notin 'Running','Stopped','absent') {
    Write-Host '服务正在切换状态。请按 0 退出，稍后再检查。' -ForegroundColor Yellow
} elseif ($serviceState -ne 'absent' -and (!$versionMatch -or $svc.StartMode -ne 'Manual')) {
    Write-Host '请退出主程序，按 4 更新隔空投送组件并设为按需启动。' -ForegroundColor Yellow
} elseif (!$systemReady -or !$networkReady) {
    Write-Host '建议按 0 退出。请先满足上面的系统和网卡条件。其他配置可单独投屏。' -ForegroundColor Yellow
} elseif ($serviceState -eq 'Stopped') {
    Write-Host '服务已就绪。勾选隔空投送，点击「开始接收」时启动，停止接收时退出。' -ForegroundColor Green
} elseif ($serviceState -eq 'Running') {
    if ($awdlActive) {
        Write-Host '服务正在运行，awdl0 已启用。可在 Apple Cast 的隔空投送面板查看附近设备。' -ForegroundColor Green
    } else {
        Write-Host '服务已运行，awdl0 尚未启用。请确认已勾选隔空投送并点击「开始接收」。'
    }
} else {
    Write-Host '首次使用隔空投送：保留此窗口，退出 Apple Cast 和 NekoDrop，再按 1 安装。' -ForegroundColor Cyan
    Write-Host '确认管理员提示，安装成功后重新打开 Apple Cast，勾选「启用隔空投送」并开始接收。'
}
if (!$bluetoothReady) {
    Write-Host '主动查找 iPhone 还需可用的蓝牙和 BLE 广播能力。' -ForegroundColor Yellow
}
Write-Host ''
