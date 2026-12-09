# universal-image-gen 一键安装脚本 (Windows PowerShell)
# 用法: irm https://raw.githubusercontent.com/SecSunshine/universal-image-gen/main/install.ps1 | iex
# 或:   .\install.ps1 [-SkillDir "C:\Users\<用户名>\.workbuddy\skills\universal-image-gen"]

param(
    [string]$Repo = "SecSunshine/universal-image-gen",
    [string]$Branch = "main",
    [string]$SkillDir = "$env:USERPROFILE\.workbuddy\skills\universal-image-gen"
)

$ErrorActionPreference = "Stop"
$Base = "https://raw.githubusercontent.com/$Repo/$Branch"

Write-Host "[*] universal-image-gen 安装"
Write-Host "    来源: $Base"
Write-Host "    目标: $SkillDir"

New-Item -ItemType Directory -Force -Path $SkillDir | Out-Null

$Files = @("SKILL.md", "gen_image.py", "config.example.json")
foreach ($f in $Files) {
    Write-Host "[*] 下载 $f ..."
    Invoke-WebRequest -Uri "$Base/$f" -OutFile (Join-Path $SkillDir $f) -UseBasicParsing
}

Write-Host ""
Write-Host "[√] 安装完成: $SkillDir"
Write-Host "[i] 无需手动配置。直接在 WorkBuddy 里说「生成一张 XX 图」，"
Write-Host "    技能会弹窗询问接口地址 / Key / 模型，填完即可使用。"
Write-Host "[i] 之后可用以下命令管理配置："
Write-Host "    python <SKILL_DIR>\gen_image.py configure --show     # 查看配置"
Write-Host "    python <SKILL_DIR>\gen_image.py configure --model X  # 换模型"
Write-Host "    python <SKILL_DIR>\gen_image.py configure --reset    # 清空重配"
