# Frees a port for run.bat. A process that belongs to this project (its command
# line points into the repo - an old Rhetora API or web server, e.g. a uvicorn
# worker left behind after its window was closed) is stopped. Anything else
# holding the port is reported and the script exits 1, so run.bat stops.
param(
    [Parameter(Mandatory = $true)][int]$Port,
    [Parameter(Mandatory = $true)][string]$Root
)

$root = (Resolve-Path $Root).Path.TrimEnd('\')
$owners = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
    Select-Object -ExpandProperty OwningProcess -Unique
if (-not $owners) { exit 0 }

foreach ($id in $owners) {
    $proc = Get-CimInstance Win32_Process -Filter "ProcessId = $id" -ErrorAction SilentlyContinue
    if ($null -eq $proc) {
        # The owner is gone but the port is still open: uvicorn --reload's worker
        # inherited the socket and outlived its reloader (closing the API window
        # does this). Windows still lists the dead reloader's PID as the owner.
        $orphans = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
            $_.ParentProcessId -eq $id -or $_.CommandLine -like "*spawn_main(parent_pid=$id,*"
        }
        foreach ($o in $orphans) {
            Write-Host "[rhetora] port $Port was held by a leftover server worker ($($o.Name), PID $($o.ProcessId)) - stopping it."
            Stop-Process -Id $o.ProcessId -Force -ErrorAction SilentlyContinue
        }
        continue
    }
    $line = "$($proc.CommandLine) $($proc.ExecutablePath)"
    if ($line.IndexOf($root, [StringComparison]::OrdinalIgnoreCase) -ge 0) {
        Write-Host "[rhetora] port $Port was held by an old Rhetora server ($($proc.Name), PID $id) - stopping it."
        # Its children too: uvicorn --reload runs the app in a child process.
        Get-CimInstance Win32_Process -Filter "ParentProcessId = $id" -ErrorAction SilentlyContinue |
            ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
        Stop-Process -Id $id -Force -ErrorAction SilentlyContinue
    } else {
        Write-Host "[rhetora] port $Port is in use by another program: $($proc.Name) (PID $id)."
        Write-Host "          Close it, or change the port at the top of run.bat."
        exit 1
    }
}

# Give Windows a moment to release the socket.
for ($i = 0; $i -lt 20; $i++) {
    if (-not (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)) { exit 0 }
    Start-Sleep -Milliseconds 250
}
Write-Host "[rhetora] port $Port is still busy. Close the old server window and try again."
exit 1
