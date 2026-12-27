# Makes a Dev Drive in a virtual disk file and has Windows attach it at each start, or removes it. It touches no other
# disk. Run it in a PowerShell that was started as administrator.
#
#   .\dev-drive.ps1 -File D:\dev.vhdx -Letter R -MaximumGB 100    makes the drive. The file grows as it is filled
#   .\dev-drive.ps1 -File D:\dev.vhdx                             a file that is there: only attaches it at each start
#   .\dev-drive.ps1 -File D:\dev.vhdx -Remove                     detaches it, then asks before it deletes the file
#
# See dev-drive.md, beside this script.
#Requires -RunAsAdministrator
[CmdletBinding()]
param(
  [Parameter(Mandatory)][string]$File,
  [ValidatePattern('^[A-Za-z]$')][string]$Letter = 'R',
  [ValidateRange(50, 65536)][int]$MaximumGB = 100,
  [switch]$Remove
)
$ErrorActionPreference = 'Stop'
$File = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($File)
# `diskpart` reads its commands in the computer's own code page.
if ($File -match '[^ -~]') { throw "$File has letters outside ASCII: take another path" }

function New-DevDisk {
  if (Test-Path "${Letter}:\") { throw "the letter $Letter is taken" }
  $words = "create vdisk file=`"$File`" maximum=$($MaximumGB * 1024) type=expandable`r`nselect vdisk file=`"$File`"`r`nattach vdisk noerr"
  $script = Join-Path $env:TEMP "dev-drive-$PID.txt"
  Set-Content $script $words -Encoding ascii
  try { diskpart /s $script | Out-Host } finally { Remove-Item $script }
  $image = Get-DiskImage -ImagePath $File
  if (-not $image.Attached) { throw 'the new disk is not attached' }
  $disk = Get-Disk -Number $image.Number
  # Only the disk that is this file, and only while it is empty, is formatted.
  if ($disk.Location -ne $File) { throw "disk $($disk.Number) lies at $($disk.Location), not in the new file" }
  if ($disk.PartitionStyle -ne 'RAW') { throw "disk $($disk.Number) is not empty" }
  $disk | Initialize-Disk -PartitionStyle GPT
  New-Partition -DiskNumber $disk.Number -UseMaximumSize -DriveLetter $Letter | Out-Null
  Format-Volume -DriveLetter $Letter -DevDrive -NewFileSystemLabel 'dev' -Confirm:$false | Out-Null
  fsutil devdrv query "${Letter}:" | Out-Host
}

# A disk that `diskpart` or a double click attached is gone after a restart. This attaches it so that it stays.
function Register-AtStart {
  Add-Type -Namespace Dev -Name Disk -MemberDefinition @'
[StructLayout(LayoutKind.Sequential)] public struct Kind { public uint Device; public Guid Vendor; }
[DllImport("virtdisk.dll", CharSet = CharSet.Unicode)] public static extern uint OpenVirtualDisk(ref Kind kind, string path, uint access, uint flags, IntPtr parameters, out IntPtr handle);
[DllImport("virtdisk.dll")] public static extern uint AttachVirtualDisk(IntPtr handle, IntPtr security, uint flags, uint provider, IntPtr parameters, IntPtr overlapped);
[DllImport("kernel32.dll")] public static extern bool CloseHandle(IntPtr handle);
'@
  if ((Get-DiskImage -ImagePath $File).Attached) { Dismount-DiskImage -ImagePath $File | Out-Null }
  try {
    $kind = New-Object Dev.Disk+Kind
    $kind.Device = 3
    $kind.Vendor = [Guid]'ec984aec-a0f9-47e9-901f-71415a66345b'
    $handle = [IntPtr]::Zero
    $failed = [Dev.Disk]::OpenVirtualDisk([ref]$kind, $File, 0x003f0000, 0, [IntPtr]::Zero, [ref]$handle)
    if ($failed) { throw "OpenVirtualDisk: error $failed" }
    # PERMANENT_LIFETIME and AT_BOOT
    $failed = [Dev.Disk]::AttachVirtualDisk($handle, [IntPtr]::Zero, 0x404, 0, [IntPtr]::Zero, [IntPtr]::Zero)
    [Dev.Disk]::CloseHandle($handle) | Out-Null
    if ($failed) { throw "AttachVirtualDisk: error $failed" }
  } catch {
    if (-not (Get-DiskImage -ImagePath $File).Attached) { Mount-DiskImage -ImagePath $File | Out-Null }
    throw "$File is attached until the next start only. $($_.Exception.Message)"
  }
  Write-Host "$File is attached, also at each start of Windows"
}

function Remove-DevDisk {
  if ((Get-DiskImage -ImagePath $File).Attached) { Dismount-DiskImage -ImagePath $File | Out-Null }
  Get-ChildItem 'HKLM:\SYSTEM\CurrentControlSet\Control\AutoAttachVirtualDisks' -ErrorAction SilentlyContinue |
    Where-Object { "$($_.GetValue('Path'))".EndsWith($File, [StringComparison]::OrdinalIgnoreCase) } |
    Remove-Item
  Remove-Item $File -Confirm
}

if ($Remove) {
  Remove-DevDisk
} else {
  if (-not (Test-Path $File)) { New-DevDisk }
  Register-AtStart
}
