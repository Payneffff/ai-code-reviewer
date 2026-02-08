# Git 历史清理 - 团队成员迁移指南

## 📌 重要通知

项目 Git 历史已进行清理优化，移除了大量无用文件（htmlcov、__pycache__、package-lock.json 等）。**所有团队成员需要按照以下步骤同步本地仓库。**

---

## ⚠️ 必须执行的操作（所有团队成员）

### 方式 1：完整克隆（推荐）✅

**优点**：最安全，确保完全同步
**缺点**：需要重新配置本地设置

```bash
# 1️⃣ 备份当前工作（如果有未提交的更改）
cd Easy-AI-CodeReview
git stash push -m "备份本地更改"

# 2️⃣ 备份本地配置文件（重要！）
cp config/.env config/.env.backup
cp .vscode/settings.json .vscode/settings.json.backup 2>/dev/null || true

# 3️⃣ 删除旧仓库
cd ..
rm -rf Easy-AI-CodeReview

# 4️⃣ 重新克隆
git clone http://192.168.10.10:3380/common/Easy-AI-CodeReview.git
cd Easy-AI-CodeReview

# 5️⃣ 恢复配置文件
cp config/.env.backup config/.env 2>/dev/null || echo "需要重新配置 config/.env"
mkdir -p .vscode
cp ../settings.json.backup .vscode/settings.json 2>/dev/null || true

# 6️⃣ 恢复本地更改（如果有）
git stash pop

# 7️⃣ 重新安装依赖
pip install -r requirements.txt
cd web && npm install && cd ..

# 8️⃣ 验证
git status
# 应该显示：Your branch is up to date with 'origin/main'.
```

---

### 方式 2：强制重置（保留本地配置）⚡

**优点**：快速，保留所有本地配置
**缺点**：如果本地有未推送的提交会丢失

```bash
# 1️⃣ 备份未提交的更改
git stash push -m "迁移前备份"

# 2️⃣ 清理远程历史缓存
git remote prune origin

# 3️⃣ 强制重置到远程新历史
git fetch origin
git reset --hard origin/main

# 4️⃣ 清理本地无用对象
git for-each-ref --format='delete %(refname)' refs/original | git update-ref --stdin
git reflog expire --expire=now --all
git gc --prune=now --aggressive

# 5️⃣ 恢复本地更改
git stash pop

# 6️⃣ 验证
git status
git log --oneline -5
```

---

### 方式 3：创建新分支（保守方案）🛡️

**优点**：最安全，不影响现有分支
**缺点**：需要切换到新分支

```bash
# 1️⃣ 备份当前分支
git branch backup-$(date +%Y%m%d)

# 2️⃣ 清理远程缓存
git remote prune origin

# 3️⃣ 获取最新历史
git fetch origin

# 4️⃣ 基于远程创建新分支
git checkout -b main-new origin/main

# 5️⃣ 删除旧本地 main 分支（可选）
git branch -D main

# 6️⃣ 重命名新分支为 main
git branch -m main-new main

# 7️⃣ 设置上游分支
git branch -u origin/main

# 8️⃣ 验证
git status
```

---

## 🔍 验证同步成功

执行以下命令验证是否成功同步：

```bash
# 1. 检查分支状态
git status
# ✅ 应该显示：Your branch is up to date with 'origin/main'.

# 2. 检查最新提交
git log --oneline -5
# ✅ 应该包含：chore: 清理无用文件并优化 Docker 配置

# 3. 检查仓库大小
du -sh .git
# ✅ 应该约为 8.7M 左右

# 4. 检查是否有无用文件残留
git ls-files | grep -E "(htmlcov|__pycache__|package-lock.json)"
# ✅ 应该没有输出（说明这些文件已被清理）
```

---

## ⚙️ 环境重新配置

同步完成后，可能需要重新配置：

### 1. 配置环境变量
```bash
cd config
cp .env.dist .env
# 编辑 .env 设置必要配置
```

### 2. 重新安装依赖
```bash
# 后端依赖
pip install -r requirements.txt

# 前端依赖
cd web
npm install
cd ..
```

### 3. 初始化 Git Hooks（前端）
```bash
cd web
npm run prepare
```

### 4. 验证服务启动
```bash
# 后端
python main.py

# 前端（另一个终端）
cd web
npm run dev
```

---

## ❌ 常见问题解决

### Q1: 推送失败 "rejecting non-fast-forward"
**原因**：远程历史已被重写，本地历史与远程不一致

**解决**：
```bash
git fetch origin
git reset --hard origin/main
```

### Q2: "fatal: refusing to merge unrelated histories"
**原因**：历史分叉，Git 认为是两个无关的仓库

**解决**：
```bash
git fetch origin
git reset --hard origin/main --allow-unrelated-histories
```

### Q3: 本地有未推送的提交怎么办？
**警告**：强制推送会丢失本地未推送的提交！

**解决**：
```bash
# 1. 创建备份分支
git branch backup-before-cleanup

# 2. 查看未推送的提交
git log origin/main..HEAD

# 3. 如果有重要提交，手动 cherry-pick
git fetch origin
git reset --hard origin/main
git cherry-pick <commit-hash>

# 4. 如果不重要，直接重置
git reset --hard origin/main
```

### Q4: .gitignore 规则不生效？
**原因**：文件已被 Git 跟踪

**解决**：
```bash
# 清理 Git 缓存
git rm -r --cached .
git add .
git commit -m "fix: 重新应用 .gitignore 规则"
```

---

## 📞 需要帮助？

如果遇到问题，请按顺序尝试：

1. 查看本文档的常见问题部分
2. 联系项目维护者
3. 在团队群组提问

---

## 📋 迁移检查清单

完成迁移后，请确认：

- [ ] `git status` 显示与远程同步
- [ ] `git log --oneline -5` 包含最新提交
- [ ] 本地服务可以正常启动
- [ ] 前端自动格式化正常工作
- [ ] `.gitignore` 规则生效
- [ ] 环境变量配置正确

---

## 📅 迁移时间线

- **2026-02-08**: Git 历史清理完成
- **2026-02-08**: 强制推送到远程仓库
- **团队成员操作**: 请在 **3 天内** 完成迁移

---

**最后更新**: 2026-02-08
**维护者**: Claude Code Assistant
