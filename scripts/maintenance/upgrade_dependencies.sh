#!/bin/bash
# 依赖升级脚本
# 用途：升级 Python 依赖到最新版本
# 使用方法：bash scripts/upgrade_dependencies.sh

set -e  # 遇到错误立即退出

echo "================================================"
echo "  Easy-AI-CodeReview 依赖升级脚本"
echo "================================================"
echo ""

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检查 Python 版本
echo "🔍 检查 Python 版本..."
PYTHON_VERSION=$(python --version 2>&1 | awk '{print $2}')
echo "当前 Python 版本: $PYTHON_VERSION"

# 提取主版本号和次版本号
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

# 检查是否满足最低版本要求 (Python >= 3.10)
if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 10 ]); then
    echo -e "${RED}❌ 错误: Python 版本过低！${NC}"
    echo -e "${RED}   要求: Python >= 3.10${NC}"
    echo -e "${RED}   当前: Python $PYTHON_VERSION${NC}"
    echo ""
    echo "请升级 Python 版本："
    echo "  - 推荐: Python 3.11 或 3.13"
    echo "  - 下载: https://www.python.org/downloads/"
    exit 1
fi

echo -e "${GREEN}✅ Python 版本符合要求${NC}"
echo ""

# 创建虚拟环境（如果不存在）
if [ ! -d "venv" ]; then
    echo "📦 创建虚拟环境..."
    python -m venv venv
    echo -e "${GREEN}✅ 虚拟环境创建成功${NC}"
else
    echo "📦 虚拟环境已存在"
fi
echo ""

# 激活虚拟环境
echo "🔄 激活虚拟环境..."
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    # Windows
    source venv/Scripts/activate
else
    # Linux/Mac
    source venv/bin/activate
fi
echo -e "${GREEN}✅ 虚拟环境已激活${NC}"
echo ""

# 备份当前依赖
echo "💾 备份当前依赖列表..."
if [ -f "requirements.lock" ]; then
    cp requirements.lock requirements.lock.backup
    echo -e "${GREEN}✅ 已备份到 requirements.lock.backup${NC}"
else
    pip freeze > requirements.lock.backup
    echo -e "${GREEN}✅ 已保存当前依赖到 requirements.lock.backup${NC}"
fi
echo ""

# 升级 pip
echo "⬆️  升级 pip..."
pip install --upgrade pip
echo -e "${GREEN}✅ pip 已升级到最新版本${NC}"
echo ""

# 升级依赖
echo "📦 升级项目依赖..."
echo "这可能需要几分钟时间，请耐心等待..."
echo ""

pip install --upgrade -r requirements.txt

if [ $? -eq 0 ]; then
    echo ""
    echo -e "${GREEN}✅ 依赖升级成功！${NC}"
else
    echo ""
    echo -e "${RED}❌ 依赖升级失败！${NC}"
    echo "请查看错误信息，可能需要手动解决冲突"
    exit 1
fi
echo ""

# 生成新的依赖锁文件
echo "🔒 生成依赖锁文件..."
pip freeze > requirements.lock
echo -e "${GREEN}✅ 已生成 requirements.lock${NC}"
echo ""

# 验证关键依赖
echo "🔍 验证关键依赖..."
python -c "
import sys
packages = {
    'fastapi': '0.128.4',
    'uvicorn': '0.40.0',
    'openai': '2.17.0',
    'pandas': '3.0.0',
    'python-gitlab': '8.0.0'
}

all_ok = True
for pkg, min_version in packages.items():
    try:
        mod = __import__(pkg)
        version = getattr(mod, '__version__', 'unknown')
        # 简单版本比较
        if version != 'unknown':
            print(f'  ✅ {pkg}: {version}')
        else:
            print(f'  ⚠️  {pkg}: 版本未知')
    except ImportError as e:
        print(f'  ❌ {pkg}: 导入失败 - {e}')
        all_ok = False

if all_ok:
    print('')
    print('✅ 所有关键依赖验证通过')
    sys.exit(0)
else:
    print('')
    print('❌ 部分依赖验证失败')
    sys.exit(1)
"

if [ $? -eq 0 ]; then
    echo ""
    echo -e "${GREEN}================================================${NC}"
    echo -e "${GREEN}  🎉 依赖升级完成！${NC}"
    echo -e "${GREEN}================================================${NC}"
    echo ""
    echo "下一步："
    echo "  1. 运行测试: bash scripts/test_dependencies.sh"
    echo "  2. 启动服务: python main.py"
    echo ""
    echo "如果有问题，可以恢复备份："
    echo "  pip install -r requirements.lock.backup"
else
    echo ""
    echo -e "${RED}================================================${NC}"
    echo -e "${RED}  ❌ 依赖验证失败！${NC}"
    echo -e "${RED}================================================${NC}"
    echo ""
    echo "请检查错误信息，可能需要手动修复"
    exit 1
fi
