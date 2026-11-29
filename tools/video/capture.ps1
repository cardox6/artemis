param([string]$Name,[string]$Cmd,[int]$Seconds=40)
$v = if ($env:ARTEMIS_VIDEO_DIR) { $env:ARTEMIS_VIDEO_DIR } else { Join-Path $PSScriptRoot '..\..\..\laptop-build\video' }
New-Item -ItemType Directory -Force $v | Out-Null; $v = (Resolve-Path $v).Path
$p=Start-Process conhost.exe -ArgumentList 'pwsh','-NoProfile','-File',"`"$PSScriptRoot\take_child.ps1`"",'-Cmd',"`"$Cmd`"",'-Hold',"$Seconds" -PassThru
Start-Sleep 4
ffmpeg -v error -y -f gdigrab -draw_mouse 0 -framerate 30 -i title=ArtemisDemo -t $Seconds -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -vf "pad=ceil(iw/2)*2:ceil(ih/2)*2" "$v\take_$Name.mp4"
Get-CimInstance Win32_Process -Filter "Name='pwsh.exe'" | ? { $_.CommandLine -like '*take_child.ps1*' } | % { Stop-Process -Id $_.ProcessId -Force }
