# A Dev Drive for Coil

Coil keeps many small files, and a file takes at least one cluster of its drive. On a drive with 1 MB clusters, proving
a library from nothing took 191 s on one computer. The same on a Dev Drive of that computer took 116 s (medians of five
rounds).

Coil says once a day, at most, when its home lies on a drive with clusters over 64 KB. It never makes a drive and never
asks for administrator rights. You make the drive, one time, as follows.

## What it is

A [Dev Drive](https://learn.microsoft.com/en-us/windows/dev-drive/) is a drive for development files that Windows 11
formats with ReFS. A copy of a file on it shares the file's blocks (from Windows 11 24H2). If the drive is trusted,
Microsoft Defender scans its files after they are opened, not before. It can be a file on a drive that you have, so
nothing is repartitioned.

It needs Windows 11 build 22621.2338 or later, 8 GB of memory, 50 GB of free space and administrator rights.

## Make it by the Settings

1. Open **Settings**, then **System > Storage > Advanced storage settings > Disks & volumes**.
2. Select **Create dev drive**, then **Create new VHD**.
3. Take the format **VHDX**, the type **Dynamically expanding** and at least 50 GB. A path on `C:` is offered: choose
   the drive with the room.
4. Restart Windows once. If the drive is gone after it, run the script below with `-File` and the path of the file.

## Make it by a script

In a PowerShell that was started as administrator, in the folder of [`dev-drive.ps1`](dev-drive.ps1):

```powershell
Set-ExecutionPolicy -Scope Process RemoteSigned
.\dev-drive.ps1 -File D:\dev.vhdx -Letter R -MaximumGB 100
```

`fsutil devdrv query R:` says whether the drive is trusted, and `fsutil devdrv trust R:` trusts it. A virtual disk that
was brought from another computer has to be trusted again.

## Move Coil's home

Here the home is `D:\tools\coil` and the new one is `R:\coil`. `coil` without words prints where the home is.

1. End every run of `coil`.
2. Copy the home, without the states of the projects, which are made again:

   ```powershell
   robocopy D:\tools\coil R:\coil /E /XD D:\tools\coil\states D:\tools\coil\exe D:\tools\coil\run
   ```

3. Run `R:\coil\coil.exe` from now on: put `R:\coil` into `PATH` in place of `D:\tools\coil`. If `COIL_HOME` or
   `COIL_TOOLCHAIN` is set, change it too.
4. The first run there reads each file of the toolchain once. Nothing is proved anew for the toolchain, and kept answers
   count as before.
5. When a `build` passed there, delete `D:\tools\coil`.

## Undo it

1. Copy the home back in the same way, from `R:\coil` to the old place, and set `PATH` back.
2. Remove the drive. By the script, which asks before it deletes the file:

   ```powershell
   .\dev-drive.ps1 -File D:\dev.vhdx -Remove
   ```

   By the Settings: **Disks & volumes**, **Properties** of the drive, **Delete**. Then **Detach VHD** in Disk
   Management, and delete the `.vhdx` file.
