# Build a Q8_0 GGUF from a distil LoRA adapter (and one from its untouched base), for llama-server on Windows.
#   pwsh tools/build_gguf.ps1 -Build <folder> -Model Qwen3-0.6B
# <folder> holds: bin\ (llama.cpp Windows release), src\ (source of the SAME tag), hackathon\merge.py (distil-labs/hackathon),
# venv\ (torch transformers peft accelerate sentencepiece gguf), models\<Model>-base\ (from Hugging Face),
# adapters\<Model>\ (extracted from `distil slm download`). Model files never go in git.
param([Parameter(Mandatory)][string]$Build, [Parameter(Mandatory)][string]$Model, [double]$MinFreeGB = 4)
$ErrorActionPreference = 'Stop'
$py = "$Build\venv\Scripts\python.exe"
$quant = (Get-ChildItem "$Build\bin" -Recurse -Filter llama-quantize.exe | Select-Object -First 1).FullName
$conv = (Get-ChildItem "$Build\src" -Recurse -Filter convert_hf_to_gguf.py | Select-Object -First 1).FullName
$base = "$Build\models\$Model-base"; $gguf = "$Build\gguf"; New-Item -ItemType Directory -Force $gguf | Out-Null
$env:PYTHONUTF8 = '1'; $env:HF_HUB_OFFLINE = '1'
$env:PYTHONPATH = (Join-Path (Split-Path $conv) 'gguf-py')   # the converter's own gguf, same tag
function Step($what, [scriptblock]$do) {
  $free = (Get-PSDrive C).Free / 1GB
  if ($free -lt $MinFreeGB) { throw "only $([math]::Round($free,1)) GB free before: $what" }
  "$(Get-Date -Format HH:mm:ss) $what ($([math]::Round($free,1)) GB free)"
  & $do; if ($LASTEXITCODE) { throw "$what failed ($LASTEXITCODE)" }
}
# the adapter names its base by Hugging Face id: point a copy at the local folder so nothing is downloaded again
$work = "$Build\work\$Model"; New-Item -ItemType Directory -Force $work | Out-Null
Copy-Item "$Build\adapters\$Model\*" $work -Recurse -Force -Exclude model.tar
$cfg = Get-Content "$work\model-adapter\adapter_config.json" -Raw | ConvertFrom-Json
$cfg.base_model_name_or_path = $base
[IO.File]::WriteAllText("$work\model-adapter\adapter_config.json", ($cfg | ConvertTo-Json -Depth 8))
Step "merge $Model" { & $py "$Build\hackathon\merge.py" $work "$Build\models\$Model-merged" }
foreach ($v in @(@('tuned', "$Build\models\$Model-merged"), @('base', $base))) {
  $f16 = "$gguf\$Model-$($v[0])-f16.gguf"; $q8 = "$gguf\$Model-$($v[0])-Q8_0.gguf"
  Step "convert $Model $($v[0])" { & $py $conv $v[1] --outfile $f16 --outtype f16 2>&1 | Select-Object -Last 2 }
  Step "quantize $Model $($v[0])" { & $quant $f16 $q8 Q8_0 2>&1 | Select-Object -Last 2 }
  "$((Get-FileHash $q8 -Algorithm SHA256).Hash.ToLower())  $(Split-Path $q8 -Leaf)  $((Get-Item $q8).Length) bytes"
}
"$(Get-Date -Format HH:mm:ss) BUILD DONE $Model"
