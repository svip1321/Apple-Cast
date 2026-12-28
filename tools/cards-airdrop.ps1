# Exact WLAN matches from the shipped, pinned NekoDrop driver packages.
function Get-AirCard([string]$Id, [string]$Name) {
    if ($Id -match '^PCI\\VEN_8086&DEV_A840&' -and $Name -match '\bBE211\b') { return }
    foreach ($prefix in $script:airIds) {
        if ($Id -match ('^'+[regex]::Escape($prefix)+'(?=&|\\|$)')) {
            return $prefix.Substring(0,21)
        }
    }
}
$script:airIds = foreach ($inf in 'winawdl_regproxy','nekodrop_winusb') {
    $driver = Join-Path (Split-Path -Parent $PSScriptRoot) "runtime\airdrop\driver\$inf.inf"
    foreach ($line in [IO.File]::ReadLines($driver)) {
        if ($line -match ',\s*((?:PCI\\VEN_[A-F0-9]{4}&DEV_[A-F0-9]{4}|USB\\VID_[A-F0-9]{4}&PID_[A-F0-9]{4})(?:&SUBSYS_[A-F0-9]{8}|&MI_02)?)\s*$') {
            $Matches[1]
        }
    }
}
if ($script:airIds.Count -ne 47) { throw 'Incomplete AirDrop driver catalog.' }
