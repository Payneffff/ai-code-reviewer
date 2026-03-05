# start_qwen_coder.ps1 - 写代码专用配置
$env:CUDA_VISIBLE_DEVICES = "0"
$MODEL_PATH = "D:\model\Qwen3.5-35B-A3B-GGUF\Qwen3.5-35B-A3B-UD-Q4_K_M.gguf"
$LLAMA_PATH = "D:\model\llama.cpp\build\bin\Release"

cd $LLAMA_PATH

# 启动命令
& ".\llama-server.exe" --model $MODEL_PATH --alias "Qwen3.5-Coder" --host "0.0.0.0" --port 18080 -ngl 90 --ctx-size 32768 --parallel 2 --threads 8 --temp 0.6 --top-p 0.95 --top-k 20 --min-p 0.00
