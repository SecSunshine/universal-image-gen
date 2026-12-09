#!/usr/bin/env bash
# universal-image-gen 一键安装脚本 (macOS / Linux / Git Bash)
# 用法: curl -fsSL https://raw.githubusercontent.com/SecSunshine/universal-image-gen/main/install.sh | bash
# 或:   bash install.sh [目标技能目录]

set -euo pipefail

REPO="${REPO:-SecSunshine/universal-image-gen}"
BRANCH="${BRANCH:-main}"
BASE="https://raw.githubusercontent.com/${REPO}/${BRANCH}"
SKILL_DIR="${1:-${HOME}/.workbuddy/skills/universal-image-gen}"

echo "[*] universal-image-gen 安装"
echo "    来源: ${BASE}"
echo "    目标: ${SKILL_DIR}"

mkdir -p "${SKILL_DIR}"

FILES="SKILL.md gen_image.py config.example.json"
for f in ${FILES}; do
  echo "[*] 下载 ${f} ..."
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL "${BASE}/${f}" -o "${SKILL_DIR}/${f}"
  elif command -v wget >/dev/null 2>&1; then
    wget -q "${BASE}/${f}" -O "${SKILL_DIR}/${f}"
  else
    echo "[x] 需要 curl 或 wget" >&2
    exit 1
  fi
done

chmod +x "${SKILL_DIR}/gen_image.py" 2>/dev/null || true

echo ""
echo "[√] 安装完成: ${SKILL_DIR}"
echo "[i] 无需手动配置。直接在 WorkBuddy 里说「生成一张 XX 图」，"
echo "    技能会弹窗询问接口地址 / Key / 模型，填完即可使用。"
echo "[i] 之后可用以下命令管理配置："
echo "    python <SKILL_DIR>/gen_image.py configure --show     # 查看配置"
echo "    python <SKILL_DIR>/gen_image.py configure --model X  # 换模型"
echo "    python <SKILL_DIR>/gen_image.py configure --reset    # 清空重配"
