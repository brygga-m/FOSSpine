# List mounted local volumes without changing or opening files on them.
[System.IO.DriveInfo]::GetDrives() |
    Where-Object { $_.DriveType -in 'Removable', 'Fixed' } |
    ForEach-Object {
        $drive = $_
        $volume = [ordered]@{
            Drive      = $drive.Name
            Type       = $drive.DriveType
            Ready      = $drive.IsReady
            Label      = $null
            FileSystem = $null
            SizeGiB    = $null
            FreeGiB    = $null
        }
        if ($volume.Ready) {
            try {
                $volume.Label = $drive.VolumeLabel
                $volume.FileSystem = $drive.DriveFormat
                $volume.SizeGiB = [math]::Round($drive.TotalSize / 1GB, 1)
                $volume.FreeGiB = [math]::Round($drive.AvailableFreeSpace / 1GB, 1)
            } catch [System.IO.IOException] {
                $volume.Ready = $false
            }
        }
        [pscustomobject]$volume
    } |
    Format-Table -AutoSize
