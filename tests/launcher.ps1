$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot\..\output\Stellar_Portable"
$launcher=Start-Process -FilePath (Resolve-Path '.\StellarResonance.exe') -PassThru -WindowStyle Hidden
for($i=0;$i -lt 55;$i++){
    Start-Sleep -Milliseconds 500
    $child=Get-CimInstance Win32_Process -Filter "ParentProcessId=$($launcher.Id) AND Name='python.exe'"
    if($child){
        $process=Get-Process -Id $child.ProcessId
        $title=$process.MainWindowTitle
        if ($title -match 'STELLAR RESONANCE' -and $process.Responding){
            Write-Output $title
            Start-Sleep -Seconds 3
            if(!$process.CloseMainWindow()){throw 'Close failed'}
            if(!$launcher.WaitForExit(10000)){throw 'Launcher still running'}
            if($process.ExitCode -ne 0 -and $null -ne $process.ExitCode){throw 'Abnormal exit'}
            Write-Output 'Responsive studio launched and closed'
            exit 0
        }
    }
}
throw 'No responsive studio window'
