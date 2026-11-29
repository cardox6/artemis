# Serve one GGUF with llama-server on this machine only, Qwen3 thinking off.
#   pwsh tools/serve_model.ps1 -Server <path to llama-server.exe> -Gguf <file.gguf> -Port 8080
# 8080 = the tuned model, 8081 = the stock base model (the ports in .env.example).
param([Parameter(Mandatory)][string]$Server, [Parameter(Mandatory)][string]$Gguf, [int]$Port = 8080, [int]$Threads = 8)
& $Server -m $Gguf --host 127.0.0.1 --port $Port --jinja --chat-template-kwargs '{\"enable_thinking\": false}' -c 4096 -np 1 -t $Threads
