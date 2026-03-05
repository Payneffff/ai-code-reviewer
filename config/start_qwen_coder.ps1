# start_qwen_coder.ps1
$env:CUDA_VISIBLE_DEVICES = "0"
$MODEL_PATH = "D:\model\Qwen3.5-35B-A3B-GGUF\Qwen3.5-35B-A3B-UD-Q4_K_M.gguf"
$LLAMA_PATH = "D:\model\llama.cpp\build\bin\Release"

cd $LLAMA_PATH

Write-Host "🚀 启动 Qwen3.5 代码助手..." -ForegroundColor Cyan
Write-Host "📁 模型: Q4_K_M (19.85GB)" -ForegroundColor Yellow
Write-Host "🔧 模式: 非思考模式" -ForegroundColor Yellow
Write-Host "🌐 端口: http://localhost:18080" -ForegroundColor Green
Write-Host ""

# 构建参数数组（解决续行符解析问题）
$arguments = @(
    "--model", $MODEL_PATH
    "--alias", "Qwen3.5-Coder"
    "--host", "0.0.0.0"
    "--port", 18080
    "-ngl", 90
    "--ctx-size", 32768
    "--temp", 0.6
    "--top-p", 0.8
    "--top-k", 20
    "--min-p", 0.00
    "--repeat-penalty", 1.1
    "--jinja"
    "--chat-template", "qwen3"
    '--chat-template-kwargs', '{"enable_thinking": false}'
    "--parallel", 2
)

& ".\llama-server.exe" $arguments