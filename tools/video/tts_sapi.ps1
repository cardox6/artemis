param([int]$Rate=1)
$v = if ($env:ARTEMIS_VIDEO_DIR) { $env:ARTEMIS_VIDEO_DIR } else { Join-Path $PSScriptRoot '..\..\..\laptop-build\video' }
New-Item -ItemType Directory -Force $v | Out-Null; $v = (Resolve-Path $v).Path
Add-Type -AssemblyName System.Speech
$s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.SelectVoice('Microsoft Zira Desktop'); $s.Rate=$Rate; $tot=0
foreach($x in Get-Content $PSScriptRoot\script.json -Raw | ConvertFrom-Json){ $f="$v\vo_$($x.id).wav"; $s.SetOutputToWaveFile($f); $s.Speak($x.t); $s.SetOutputToNull()
 $d=[double](& ffprobe -v error -show_entries format=duration -of csv=p=0 $f); $tot+=$d; "{0,-3} {1,5:N1}s {2} words" -f $x.id,$d,($x.t -split '\s+').Count }
"total {0:N1}s at rate {1}" -f $tot,$Rate
