# universal-image-gen · 通用生图技能

一个可分发给第三方安装的 WorkBuddy 技能。安装后由使用者提供 **base_url / api_key / model**，即可接入任意 OpenAI 兼容的 `images/generations` 生图接口。适用于 OpenAI 官方、Azure OpenAI、第三方中转、自建服务等。

## 特点

- **一键安装**：一条命令装好，不用手动复制文件
- **零手动配置**：首次使用时 WorkBuddy 弹窗收集接口地址 / Key / 模型，填完即存
- **零依赖**：只用 Python 标准库，不需要 pip install
- **多厂商兼容**：OpenAI schema，返回 `data[].url` 或 `data[].b64_json` 的接口都支持
- **可随时重配**：换模型、换 Key 都有命令，无需编辑文件

## 一、安装（一条命令）

**macOS / Linux / Git Bash：**

```bash
curl -fsSL https://raw.githubusercontent.com/SecSunshine/universal-image-gen/main/install.sh | bash
```

**Windows PowerShell：**

```powershell
irm https://raw.githubusercontent.com/SecSunshine/universal-image-gen/main/install.ps1 | iex
```

脚本会把 `SKILL.md`、`gen_image.py`、`config.example.json` 下载到 `~/.workbuddy/skills/universal-image-gen/`，然后提示重启 WorkBuddy。

**无需手动配置、无需复制文件、无需编辑 JSON**。重启后直接说"生成一张 XX 图"，技能会弹窗问你接口地址、Key、模型。

### 前置条件

只要机器上有 Python 3（`python3 --version` 有输出即可）。若不在 PATH，WorkBuddy 自带的托管 Python 也能用；脚本只用标准库。

### 自定义安装位置 / 私有仓库

```bash
# 指定目标目录
bash install.sh "/path/to/skills/universal-image-gen"

# 私有仓库（需 raw 链接可访问）或改分支
REPO="你的用户名/你的仓库" BRANCH="main" bash install.sh
```

## 二、首次使用（弹窗配置）

安装后第一次在 WorkBuddy 里说"生成一张 XX 图"，技能检测到没有配置，会**弹窗**问三项：

| 弹窗字段 | 说明 | 示例 |
|---------|------|------|
| 接口地址 `base_url` | 完整端点 | `https://api.openai.com/v1/images/generations` |
| API Key `api_key` | 服务商给的密钥 | `sk-...` |
| 模型 `model` | 模型名 | `gpt-image-1` / `gpt-image-2.6` / `dall-e-3` |

你填完，技能自动写盘并继续出图。**全程不用打开文件编辑**。

## 三、换模型 / 重新配置

以后想改配置，直接对 WorkBuddy 说人话即可，例如"把生图模型换成 gpt-image-1"、"重新配置生图接口"。技能会弹窗问要改的字段，然后部分更新（不动其它配置）。

对应的底层命令（也可手动跑，`<SKILL_DIR>` 是技能目录）：

```bash
PY="$(command -v python3 || command -v python)"

# 只改模型（Key、地址都不变）
"$PY" "<SKILL_DIR>/gen_image.py" configure --model "gpt-image-1"

# 只改 Key
"$PY" "<SKILL_DIR>/gen_image.py" configure --api-key "新key"

# 只改接口地址
"$PY" "<SKILL_DIR>/gen_image.py" configure --base-url "https://.../v1/images/generations"

# 查看当前配置（Key 自动脱敏）
"$PY" "<SKILL_DIR>/gen_image.py" configure --show

# 清空配置，下次使用重新弹窗
"$PY" "<SKILL_DIR>/gen_image.py" configure --reset
```

## 四、常见接口配置示例

**OpenAI 官方**
```
base_url: https://api.openai.com/v1/images/generations
model:    gpt-image-1
```

**DALL·E 3**
```
base_url: https://api.openai.com/v1/images/generations
model:    dall-e-3
size:     1024x1024
```

**第三方中转**（把域名和模型名换成服务商提供的）
```
base_url: https://your-relay.com/v1/images/generations
model:    gpt-image-2.6
referer:  https://your-relay.com/
```

返回 `b64_json` 而非 `url` 的接口：把 `response_format` 设为 `b64_json`，脚本会自动解码保存。

某些服务商把密钥放在 `api-key` 头而不是 `Authorization: Bearer`——在 `gen_image.py` 的 `generate()` 里改 headers 即可，这是唯一需要动代码的地方。

## 五、不想把 key 写进文件？

用环境变量，优先级高于 `config.json`：

```bash
export IMAGE_API_BASE="https://api.openai.com/v1/images/generations"
export IMAGE_API_KEY="sk-..."
export IMAGE_MODEL="gpt-image-1"
```

Windows PowerShell：

```powershell
$env:IMAGE_API_BASE="https://api.openai.com/v1/images/generations"
$env:IMAGE_API_KEY="sk-..."
$env:IMAGE_MODEL="gpt-image-1"
```

## 六、注意事项

1. **不要把生图接口当作"自定义对话模型"写进 `models.json`** —— 那是 chat/responses 协议，生图接口不响应对话。本技能是直接调 `images/generations` 端点的唯一正确路径。
2. `config.json` 含密钥，**不要提交到公开仓库**；仓库里只有 `config.example.json`（占位符）。
3. 脚本请求头带 `User-Agent: curl/8.0`，下载图片时带 `Referer`（默认从 `base_url` 域名推导，可用 `referer` 字段覆盖）。部分中转/CDN 对默认 urllib UA 返回 403，这两处别删。
4. 网络抖动（连接被拒 / 502 / SSL EOF）时脚本直接报错退出，不静默重试。
5. 涉及真人肖像时留意合规。

## 七、文件清单

| 文件 | 是否含密钥 | 用途 |
|------|-----------|------|
| `SKILL.md` | 否 | 技能定义与弹窗配置流程 |
| `gen_image.py` | 否 | 主脚本（生成 + configure 子命令） |
| `config.example.json` | 否（占位符） | 配置模板 |
| `install.sh` | 否 | macOS/Linux/Git Bash 一键安装 |
| `install.ps1` | 否 | Windows PowerShell 一键安装 |
| `README.md` | 否 | 本文档 |
| `config.json` | **是** | 首次弹窗后自动生成，不随包分发 |
