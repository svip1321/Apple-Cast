#Requires -RunAsAdministrator
#Requires -Version 5.1
[CmdletBinding()]
param([ValidateSet('Install','Uninstall','Update','Demand')][string]$Action='Install', [switch]$Interactive)
$ErrorActionPreference='Stop'
trap {
    if ($Interactive) { Write-Host $_ -ForegroundColor Red; Read-Host 'Press Enter to close' }
    exit 1
}
function Show-Result {
    if ($Interactive) { Write-Host "$Action completed." -ForegroundColor Green; Read-Host 'Press Enter to close' }
}
if (![Environment]::Is64BitProcess) { throw 'Use 64-bit Windows PowerShell.' }
$root = Join-Path ([Environment]::GetFolderPath('ProgramFiles')) 'Apple Cast AirDrop'
$data = Join-Path ([Environment]::GetFolderPath('CommonApplicationData')) 'nekodrop'
$source = Join-Path (Split-Path -Parent $PSScriptRoot) 'runtime\airdrop'
$engine = Join-Path $root 'nekodrop-engine.exe'
$image = '"' + $engine + '" service'
$service = 'NekoDropService'
$manifest = Join-Path $root 'apple-cast-install.json'
$rules = 'AppleCast-AWDL-Receive','AppleCast-AWDL-Discovery'
$storeNames = 'Root','TrustedPublisher'
$card = 'PCI\VEN_14C3&DEV_7961'
$driverName = 'winawdl_regproxy'
$files = @{
    'awdl\awdld.exe' = '004DF24EB4A0B63E65F1F4603E8932C279FB392452A6D81740C0B27E7CEA81BC'
    'awdl\wintun.dll' = 'E5DA8447DC2C320EDC0FC52FA01885C103DE8C118481F683643CACC3220DAFCE'
    'driver\nekodrop_winusb.cat' = 'D0EECC543A8CAA4EEEFDECF14CE94C035C25DB1523D961EE5D8622A04A5FC3B5'
    'driver\nekodrop_winusb.inf' = '490BAB4E999843F5529B0DD94A8EDECF7E8F95A3724F4F990A4CE04FF4AECFBB'
    'driver\winawdl_regproxy.cat' = '90154498F2338EFF108C79C55BD5196319A54AD52544904D0FB201DCE6F218D4'
    'driver\winawdl_regproxy.dll' = 'D145E5434219A7C3AE5C3F742302FFAA2E3439DC58E74CB17CA604237D8ACD28'
    'driver\winawdl_regproxy.inf' = '4FBA52EF1000F82710E50EF379862BD7C250E22403EC531C875048EF99680C12'
    'nekodrop-engine.exe' = 'F78872C7CABDEB3329ADA76F0D2950D79D1F3ED247332B3E82F8E451C2419E17'
    'radio\firmware\WIFI_MT7961_patch_mcu_1_2_hdr.bin' = 'A276C06C2B772ADB50B86639D33C82824FF4C21D617FEB78CAEA74C040B873F6'
    'radio\firmware\WIFI_MT7961_patch_mcu_1a_2_hdr.bin' = 'A766C4E39815E554C80CE5B1596095FF283A60DB93356679FECD6494F71CEE23'
    'radio\firmware\WIFI_RAM_CODE_MT7961_1.bin' = 'B94217A951518A9C14095765F367BC5DD7698F2DC033941D6F18FC2EBD6A2AB9'
    'radio\firmware\WIFI_RAM_CODE_MT7961_1a.bin' = '3EDEC74FFE341B917E7FA4DDB2B68851411F2416555F10619A5900FA4B141E6C'
    'radio\nekodrop-radio-iwm.exe' = 'F46AF1603BAFB8FA84961172DBFEB785A631AAB01A846C39684345636DB0598E'
    'radio\nekodrop-radio-mt.exe' = 'C1D773DC99C2BAEBE21CD8E95E5201CADAF44C99D34476CA7034799ABF8E576D'
    'radio\nekodrop-radio-mtk.exe' = '2DB275D6A8055798B1CDF474BA95FD621C6669658A1EBD5B77019E321D0C0794'
    'radio\nekodrop-radio-qca.exe' = 'F3224D6A52E70779725FB6E2AB00DA557F66B814A1AB06FEB91CD224958F7D5D'
    'radio\nekodrop-radio-rtl.exe' = 'CC427519CED0DFCC75B7DA07FAD3D5B4437101AD5808A6F12291950A94BAA3BD'
    'radio\nekodrop-radio-rtw89.exe' = 'FE06481489640CB0B4D8639F6559030F7C93883A42A63B2B1165E3CB4FB7B101'
    'radio\nekodrop-radio.exe' = 'E567E0E263272A7AB9718305BB054ADB5F119394CC79CA7242B62FAEFC1408D1'
}
function Assert-PlainPath($path) {
    if ((Test-Path -LiteralPath $path) -and ((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw "Refusing reparse point: $path" }
}
function Get-ProxyInf {
    @(Get-ChildItem -LiteralPath "$env:SystemRoot\INF" -Filter 'oem*.inf' -File | Where-Object {
        $_.Name -match '^oem\d+\.inf$' -and (Select-String -LiteralPath $_.FullName -SimpleMatch 'winawdl_regproxy.cat','nekodrop_winusb.cat'  -Quiet)
    } | ForEach-Object { $_.Name })
}
function Save-Receipt {
    $receipt | ConvertTo-Json | Set-Content -LiteralPath $manifest -Encoding UTF8
}
function Restore-Wlan {
    $existing=Get-CimInstance Win32_Service -Filter "Name='NekoDropService'"
    if ($existing) {
        if ($existing.PathName -ne $image) { throw 'Another service owns the name.' }
        if ($existing.State -ne 'Stopped') { Stop-Service -Name $service -ErrorAction Stop }
    }
    $adapter = Get-PnpDevice -PresentOnly | Where-Object { if ($receipt.instance) { $_.InstanceId -eq $receipt.instance } else { $_.InstanceId -like "$card&*" } }
    if ($adapter.Class -ne 'Net' -or $adapter.Status -ne 'OK') {
        if ((Get-FileHash -LiteralPath $engine).Hash -ne $files['nekodrop-engine.exe']) { throw 'Unexpected recovery executable.' }
        & $engine service --recover-orphan
        Start-Sleep -Seconds 4
        $adapter = Get-PnpDevice -PresentOnly | Where-Object { if ($receipt.instance) { $_.InstanceId -eq $receipt.instance } else { $_.InstanceId -like "$card&*" } }
        if ($adapter.Class -ne 'Net' -or $adapter.Status -ne 'OK') { throw 'WLAN recovery needs attention. Driver and service retained.' }
    }
    if (@($adapter).Count -ne 1 -or ($receipt.instance -and $adapter.InstanceId -ne $receipt.instance)) { throw 'Cannot verify original WLAN adapter.' }
    $infNow=(Get-PnpDeviceProperty -InstanceId $adapter.InstanceId -KeyName 'DEVPKEY_Device_DriverInfPath').Data
    if (!$infNow -or $infNow -eq $receipt.inf -or ($receipt.vendorInf -and $infNow -ne $receipt.vendorInf)) {
        throw 'Original WLAN driver not confirmed. Recovery files retained.'
    }
}
function Undo-Deployment {
    if ($receipt.inf -and $receipt.inf -notmatch '^oem[0-9]+\.inf$') { throw 'Invalid driver receipt.' }
    if ($receipt.thumb -and $receipt.thumb -notmatch '^[0-9a-f]{40}$') { throw 'Invalid signing receipt.' }
    if ($receipt.service) {
        Restore-Wlan
        if (Test-Path -LiteralPath $data) {
            foreach ($dir in Get-ChildItem -LiteralPath $data -Directory -Filter 'handoff-*') {
                Assert-PlainPath $dir.FullName
                if (Test-Path -LiteralPath (Join-Path $dir.FullName 'owner.json')) { throw 'WLAN recovery pending. Installation retained.' }
            }
        }
        if (Get-Service -Name $service -ErrorAction SilentlyContinue) {
            & "$env:SystemRoot\System32\sc.exe" delete $service
            if ($LASTEXITCODE) { throw 'Could not remove service.' }
            for ($i=0; $i -lt 20; $i++) {
                if (!(Get-Service -Name $service -ErrorAction SilentlyContinue)) { break }
                Start-Sleep -Milliseconds 250
            }
            if (Get-Service -Name $service -ErrorAction SilentlyContinue) { throw 'Service removal pending. Restart and retry uninstall.' }
        }
    }
    foreach ($rule in $receipt.rules) {
        if (Get-NetFirewallRule -Name $rule -ErrorAction SilentlyContinue) { Remove-NetFirewallRule -Name $rule }
    }
    if ($receipt.inf) {
        if ($receipt.inf -notmatch '^oem\d+\.inf$') { throw 'Invalid INF name.' }
        $oem = Join-Path "$env:SystemRoot\INF" $receipt.inf
        if (Test-Path -LiteralPath $oem) {
            if ((Get-FileHash -LiteralPath $oem).Hash -ne $files["driver\$driverName.inf"]) { throw 'Driver identity changed.' }
            & "$env:SystemRoot\System32\pnputil.exe" /delete-driver $receipt.inf
            if ($LASTEXITCODE -or (Test-Path -LiteralPath $oem)) { throw 'Driver removal pending. Trust retained. Restart and retry uninstall.' }
        }
    }
    if ($receipt.thumb) {
        if ($receipt.thumb -notmatch '^[0-9a-f]{40}$') { throw 'Invalid signing receipt.' }
        foreach ($store in $storeNames) {
            $path="Cert:\LocalMachine\$store\$($receipt.thumb)"
            if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path }
        }
    }
    if ($receipt.config -and (Test-Path -LiteralPath $data)) {
        foreach ($name in @('service.json','service.log','service.log.1','radio-owner.lock','wlan-ipv4.tap')) {
            $item=Join-Path $data $name
            Assert-PlainPath $item
            if (Test-Path -LiteralPath $item -PathType Leaf) { Remove-Item -LiteralPath $item }
        }
        foreach ($dir in Get-ChildItem -LiteralPath $data -Directory -Force) {
            Assert-PlainPath $dir.FullName
            if ($dir.Name -match '^handoff-[a-f0-9]{64}$') {
                if (Test-Path -LiteralPath (Join-Path $dir.FullName 'owner.json')) { throw 'WLAN recovery pending. Backup retained.' }
                $pattern='^(advanced|wlan-ipv4)\.json$'
            } elseif ($dir.Name -eq 'wlan-backup') {
                $pattern='^([a-f0-9]+\.xml|index\.json|imported-interfaces\.txt)$'
            } elseif ($dir.Name -eq 'run') { $pattern='^sta\.conf$' }
            else { continue }
            $dirs = @($dir)
            if ($dir.Name -eq 'wlan-backup') {
                $dirs = @(Get-ChildItem -LiteralPath $dir.FullName -Directory -Force | Where-Object { $_.Name -match '^[a-f0-9]{64}$' }) + @($dir)
            }
            foreach ($folder in $dirs) {
                Assert-PlainPath $folder.FullName
                foreach ($item in Get-ChildItem -LiteralPath $folder.FullName -File -Force) {
                    Assert-PlainPath $item.FullName
                    if ($item.Name -match $pattern) { Remove-Item -LiteralPath $item.FullName }
                }
                if (!(Get-ChildItem -LiteralPath $folder.FullName -Force)) { Remove-Item -LiteralPath $folder.FullName }
            }
        }
        if (Get-ChildItem -LiteralPath $data -Force) { Write-Warning 'Unrecognized files retained in ProgramData\nekodrop.' }
        if (!(Get-ChildItem -LiteralPath $data -Force)) { Remove-Item -LiteralPath $data }
    }
    Remove-PackageFiles $root $receipt
}
function Remove-PackageFiles($root,$receipt) {
    foreach ($file in $receipt.firmware) {
        if ($file -match '^[A-Za-z0-9_-][A-Za-z0-9_.-]*$') {
            $entry=Join-Path "$root\radio\firmware" $file
            Assert-PlainPath $entry
            if (Test-Path -LiteralPath $entry -PathType Leaf) { Remove-Item -LiteralPath $entry }
        }
    }
    foreach ($name in @($files.Keys) + @('driver\apple-cast.cer','apple-cast-install.json')) {
        $item=Join-Path $root $name
        if (Test-Path -LiteralPath $item) { Remove-Item -LiteralPath $item }
    }
    foreach ($folder in @("$root\radio\firmware","$root\radio","$root\driver","$root\awdl",$root)) {
        if ((Test-Path -LiteralPath $folder) -and !(Get-ChildItem -LiteralPath $folder -Force)) { Remove-Item -LiteralPath $folder }
    }
}
function Prepare-Package($root,$files,$receipt) {
    $manifest=Join-Path $root 'apple-cast-install.json'
    $engine=Join-Path $root 'nekodrop-engine.exe'
    foreach ($rel in $files.Keys) {
        $to = Join-Path $root $rel
        [IO.Directory]::CreateDirectory((Split-Path -Parent $to)) | Out-Null
        [IO.File]::Copy((Join-Path $source $rel),$to,$false)
        if ((Get-FileHash -LiteralPath $to).Hash -ne $files[$rel]) { throw "Checksum mismatch: $rel" }
    }
    if ($card -ne 'PCI\VEN_14C3&DEV_7961') {
        $device=$card.Substring(8,4)+':'+$card.Substring(17,4)
        $fw="$root\radio\firmware"
        try {
            & $engine cli fetch-firmware --dest $fw --device $device
            if ($LASTEXITCODE) { throw 'Firmware verification failed. Check network.' }
        } finally {
            $receipt.firmware=@(Get-ChildItem -LiteralPath $fw -File | ForEach-Object { $_.Name })
            Save-Receipt
        }
    }
 }
function Sign-Package($root,$receipt) {
    $manifest=Join-Path $root 'apple-cast-install.json'
    $cert=New-SelfSignedCertificate -Subject 'CN=Apple Cast Local WLAN Driver' -Type CodeSigningCert -KeyExportPolicy NonExportable -CertStoreLocation Cert:\CurrentUser\My -HashAlgorithm SHA256 -NotAfter (Get-Date).AddYears(5)
    try {
        $receipt.thumb=$cert.Thumbprint
        Save-Receipt
        $cer="$root\driver\apple-cast.cer"
        Export-Certificate -Cert $cert -FilePath $cer | Out-Null
        foreach ($store in $storeNames) { Import-Certificate -FilePath $cer -CertStoreLocation "Cert:\LocalMachine\$store" | Out-Null }
        $suffixes=if ($driverName -eq 'nekodrop_winusb') { 'cat' } else { 'dll','cat' }
        foreach ($suffix in $suffixes) {
            $file="$root\driver\$driverName.$suffix"
            $null=Set-AuthenticodeSignature -FilePath $file -Certificate $cert -HashAlgorithm SHA256
            $check=Get-AuthenticodeSignature -LiteralPath $file
            if ($check.Status -ne 'Valid' -or $check.SignerCertificate.Thumbprint -ne $receipt.thumb) { throw "Signing failed: $suffix $($check.StatusMessage)" }
        }
    } finally { Remove-Item -LiteralPath "Cert:\CurrentUser\My\$($cert.Thumbprint)" -DeleteKey }
 }
function Register-Package($receipt) {
    & "$env:SystemRoot\System32\pnputil.exe" /add-driver "$root\driver\$driverName.inf"
    $status=$LASTEXITCODE
    $inf=@(Get-ProxyInf)
    if ($inf.Count -eq 1) { $receipt.inf=$inf[0]; Save-Receipt }
    if ($status -ne 0 -or !$receipt.inf) { throw "Driver store error $status" }
 }
function Set-ManualReceiver {
    # Add start/stop only for the installing Windows user. Preserve existing ACEs.
    $svcInfo = Get-CimInstance Win32_Service -Filter "Name='NekoDropService'"
    if ($svcInfo.PathName -ne $image -or (Get-FileHash -LiteralPath $engine).Hash -ne $bundle['nekodrop-engine.exe']) { throw 'Unexpected service or version. Use Update.' }
    $sc = "$env:SystemRoot\System32\sc.exe"
    $sddl = (& $sc sdshow $service | Where-Object { $_ -match '^D:' } | Select-Object -First 1)
    if ($LASTEXITCODE -or !$sddl) { throw 'Cannot read service permissions.' }
    $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User
    $desc = [Security.AccessControl.CommonSecurityDescriptor]::new($false,$false,$sddl)
    $desc.DiscretionaryAcl.AddAccess([Security.AccessControl.AccessControlType]::Allow,$sid,48,
        [Security.AccessControl.InheritanceFlags]::None,[Security.AccessControl.PropagationFlags]::None)
    $acl = $desc.GetSddlForm([Security.AccessControl.AccessControlSections]::Access)
    & $sc sdset $service $acl
    if ($LASTEXITCODE) { throw 'Cannot grant service start/stop.' }
    Set-Service -Name $service -StartupType Manual
    if ((Get-Service $service).StartType -ne 'Manual') { throw 'Cannot verify manual startup.' }
}
function Update-AirDrop {
    $installed = $receipt
    $svc = Get-CimInstance Win32_Service -Filter "Name='NekoDropService'"
    if (!$installed.ready -or !$installed.service -or $svc.PathName -ne $image -or $svc.State -notin 'Running','Stopped') { throw 'No complete Apple Cast service to update.' }
    if (Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" | Where-Object { $_.CommandLine -match 'main\.pyw\b' }) { throw 'Exit Apple Cast before updating.' }
    if (Get-CimInstance Win32_Process -Filter "Name='nekodrop-engine.exe'" | Where-Object { $_.ProcessId -ne $svc.ProcessId }) { throw 'Stop AirDrop transfers before updating.' }
    if ($installed.thumb -notmatch '^[A-F0-9]{40}$' -or $installed.inf -notmatch '^oem\d+\.inf$') { throw 'Invalid deployment receipt.' }
    if ((Get-FileHash $engine).Hash -ne $files['nekodrop-engine.exe']) { throw 'Unrecognized installed engine.' }
    $driverKey="driver\$driverName.inf"
    $oldInf=Join-Path "$env:SystemRoot\INF" $installed.inf
    $found=@(Get-ProxyInf)
    if ($found.Count -ne 1 -or $found[0] -ne $installed.inf -or (Get-FileHash $oldInf).Hash -ne $files[$driverKey]) { throw 'Unexpected driver store. No changes.' }
    foreach ($rule in $rules) {
        $filter=Get-NetFirewallRule -Name $rule | Get-NetFirewallApplicationFilter
        if ($filter.Program -ne $engine -or $rule -notin $installed.rules) { throw 'Firewall ownership mismatch.' }
    }
    . "$PSScriptRoot\cards-airdrop.ps1"
    $wifi=@(Get-PnpDevice -Class Net -PresentOnly | Where-Object {
        if ($installed.instance) { $_.InstanceId -eq $installed.instance } else { $_.InstanceId -like "$card&*" }
    })
    if ($wifi.Count -ne 1 -or $wifi[0].Status -ne 'OK') { throw 'Original WLAN adapter must be present and idle.' }
    $card=Get-AirCard $wifi[0].InstanceId $wifi[0].FriendlyName
    if (!$card -or ($installed.card -and $card -ne $installed.card)) { throw 'Unsupported or different adapter.' }
    $nic=Get-NetAdapter -Physical | Where-Object { $_.PnPDeviceID -eq $wifi[0].InstanceId }
    if ($nic.Status -ne 'Disconnected') { throw 'Disconnect WLAN first.' }
    $vendor=(Get-PnpDeviceProperty -InstanceId $wifi[0].InstanceId -KeyName DEVPKEY_Device_DriverInfPath).Data
    if (!$vendor -or ($installed.vendorInf -and $installed.vendorInf -ne $vendor)) { throw 'Check original driver.' }
    $stage="$root.update-$([guid]::NewGuid().ToString('N'))"
    $backup="$root.previous-$([guid]::NewGuid().ToString('N'))"
    $new=[ordered]@{driver=$driverName;card=$card;firmware=@();instance=$wifi[0].InstanceId;vendorInf=$vendor;image=$image;thumb='';inf='';service=$true;config=$true;rules=$rules;ready=$false}
    $stopped=$removed=$moved=$switched=$false
    try {
        New-Item -ItemType Directory -Path $stage | Out-Null
        Prepare-Package $stage $bundle $new
        Sign-Package $stage $new
        $stopped=$true
        Restore-Wlan
        & "$env:SystemRoot\System32\pnputil.exe" /delete-driver $installed.inf
        if ($LASTEXITCODE -or (Test-Path $oldInf)) { throw 'Cannot release old driver.' }
        $removed=$true
        Move-Item -LiteralPath $root -Destination $backup
        $moved=$true
        Move-Item -LiteralPath $stage -Destination $root
        $switched=$true
        Register-Package $new
        Set-ManualReceiver
        $new.ready=$true
        $new | ConvertTo-Json | Set-Content -LiteralPath $manifest -Encoding UTF8
    } catch {
        $problem=$_
        Write-Warning "Update interrupted. Recovery paths: $backup, $stage"
        if ($switched) {
            if ((Get-Service $service).Status -ne 'Stopped') { Stop-Service $service }
            if ($new.inf) {
                & "$env:SystemRoot\System32\pnputil.exe" /delete-driver $new.inf
                if ($LASTEXITCODE) { throw 'Driver rollback pending. Retain recovery files.' }
            }
            Move-Item -LiteralPath $root -Destination $stage
        }
        if ($moved) { Move-Item -LiteralPath $backup -Destination $root }
        if ($removed) { Register-Package $installed }
        if ($stopped -and $svc.State -eq 'Running' -and (Get-Service $service).Status -eq 'Stopped') { Start-Service $service }
        Clear-Package $stage $new
        throw $problem
    }
    Clear-Package $backup $installed
}
function Clear-Package($root,$receipt) {
    if ($receipt.thumb) {
        foreach ($store in $storeNames) {
            $path="Cert:\LocalMachine\$store\$($receipt.thumb)"
            if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path }
        }
    }
    Remove-PackageFiles $root $receipt
}

$bundle=$files.Clone()
foreach ($p in @($root,$data,"$root\driver","$root\awdl","$root\radio","$root\radio\firmware",$manifest)) { Assert-PlainPath $p }
if ($Action -ne 'Demand' -and (Get-Process -Name AppleCast,nekodrop -ErrorAction SilentlyContinue)) { throw 'Close Apple Cast and NekoDrop first.' }
if (Test-Path -LiteralPath $manifest) {
    $receipt=Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json
    if ($receipt.driver -eq 'nekodrop_winusb') { $driverName=$receipt.driver }
    if (!$receipt.driver) {
        # Existing MT7921 installation, from the previous signed bundle.
        $files['nekodrop-engine.exe']='CC97FD6F52418EE10DEA73A0879A4A19AA5A001E3C1DD6FD9A9C75EFC5FE0A6A'
        $files['driver\winawdl_regproxy.inf']='8CB0DB988D5E4DAF025699F3AEE76FD44E727BF541B329D1F26F4092BDD4FD99'
    }
    if ($receipt.image -ne $image) { throw 'Receipt mismatch.' }
    foreach ($rule in $receipt.rules) {
        if ($rule -notin $rules) { throw 'Unexpected firewall rule.' }
    }
    if ($Action -eq 'Demand') {
        if (!$receipt.ready) { throw 'Incomplete installation.' }
        Set-ManualReceiver
    }
    elseif ($Action -eq 'Update') { Update-AirDrop }
    elseif ($Action -eq 'Uninstall') { Undo-Deployment }
    else {
        $existing=Get-CimInstance Win32_Service -Filter "Name='NekoDropService'"
        if (!$receipt.ready -or $existing.PathName -ne $image -or (Get-FileHash -LiteralPath $engine).Hash -ne $files['nekodrop-engine.exe']) { throw 'Incomplete or different installation.' }
        Set-ManualReceiver
    }
    Show-Result
    return
}
if ($Action -ne 'Install') { throw 'No installation receipt. Nothing removed.' }
if ([Environment]::OSVersion.Version.Build -lt 19041 -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { throw 'Windows x64 build 19041 or later required.' }
if ((Test-Path -LiteralPath $root) -or (Test-Path -LiteralPath $data) -or (Get-Service $service -ErrorAction SilentlyContinue) -or (Get-ProxyInf)) { throw 'Existing installation or driver detected. No overwrite.' }
if (Get-NetFirewallRule -Name $rules -ErrorAction SilentlyContinue) { throw 'Firewall name conflict.' }
foreach ($rel in $files.Keys) {
    if ((Get-FileHash -LiteralPath (Join-Path $source $rel)).Hash -ne $files[$rel]) { throw "Checksum mismatch: $rel" }
}
. "$PSScriptRoot\cards-airdrop.ps1"
$adapters = @(Get-NetAdapter -Physical)
if ([Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces() | Where-Object {
    $_.NetworkInterfaceType -eq 'Wireless80211' -and $_.OperationalStatus -eq 'Up'
}) { throw 'Disconnect Wi-Fi first.' }
$wifi = @(Get-PnpDevice -Class Net -PresentOnly | Where-Object {
    $id=$_.InstanceId
    $_.Status -eq 'OK' -and (Get-AirCard $id $_.FriendlyName) -and
        ($adapters | Where-Object { $_.PnPDeviceID -eq $id -and $_.Status -eq 'Disconnected' })
})
if (!$wifi.Count) { throw 'No idle supported WLAN adapter.' }
if ($wifi.Count -gt 1) {
    if (!$Interactive) { throw 'Select an adapter in interactive setup.' }
    for ($i=0;$i -lt $wifi.Count;$i++) { Write-Host "$($i+1) $($wifi[$i].FriendlyName)" }
    $pick=Read-Host 'Select idle WLAN adapter'
    if ($pick -notmatch '^[1-9][0-9]?$' -or [int]$pick -gt $wifi.Count) { throw 'Invalid selection.' }
    $wifi=@($wifi[[int]$pick-1])
}
$card=Get-AirCard $wifi[0].InstanceId $wifi[0].FriendlyName
if (@(Get-PnpDevice -Class Net -PresentOnly | Where-Object { $_.InstanceId -match ('^'+[regex]::Escape($card)+'(?=&|\\|$)') }).Count -ne 1) { throw 'Duplicate WLAN hardware IDs. Unplug the duplicate.' }
if ($card.StartsWith('USB')) { $driverName='nekodrop_winusb' }
$vendorInf=(Get-PnpDeviceProperty -InstanceId $wifi[0].InstanceId -KeyName 'DEVPKEY_Device_DriverInfPath').Data
if (!$vendorInf) { throw 'Cannot identify original WLAN driver.' }
$receipt = [ordered]@{ driver=$driverName; card=$card; firmware=@(); instance=$wifi[0].InstanceId; vendorInf=$vendorInf; image=$image; thumb=''; inf=''; service=$false; config=$false; rules=@(); ready=$false }
New-Item -ItemType Directory -Path $root | Out-Null
try {
    Save-Receipt
    Prepare-Package $root $files $receipt
    New-Item -ItemType Directory -Path $data | Out-Null
    $receipt.config=$true
    & "$env:SystemRoot\System32\icacls.exe" $data /inheritance:r /grant:r '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' | Out-Null
    if ($LASTEXITCODE) { throw 'Cannot protect configuration.' }
    @{ mode='ondemand'; pausedAfterQuit=$true; manualCard=$card } | ConvertTo-Json | Set-Content -LiteralPath "$data\service.json" -Encoding ascii
    Sign-Package $root $receipt
    Register-Package $receipt
    $common=@{Direction='Inbound';Action='Allow';RemoteAddress='fe80::/64';Program=$engine;Profile='Any';Group='Apple Cast AirDrop'}
    New-NetFirewallRule @common -Name $rules[0] -DisplayName 'Apple Cast AirDrop receive' -Protocol TCP -LocalPort '8771-8779','18771-18779','28771-28779' | Out-Null
    $receipt.rules+=$rules[0]
    Save-Receipt
    New-NetFirewallRule @common -Name $rules[1] -DisplayName 'Apple Cast AirDrop discovery' -Protocol UDP -LocalPort 5353 | Out-Null
    $receipt.rules+=$rules[1]
    Save-Receipt
    New-Service -Name $service -BinaryPathName $image -DisplayName 'Apple Cast AirDrop (WLAN)' -StartupType Manual | Out-Null
    $receipt.service=$true
    Save-Receipt
    Set-ManualReceiver
    $receipt.ready=$true
    Save-Receipt
} catch {
    $problem=$_
    Write-Warning "Install failed at line $($problem.InvocationInfo.ScriptLineNumber): $problem"
    Undo-Deployment
    throw $problem
}
Show-Result
