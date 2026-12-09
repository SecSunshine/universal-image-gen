---
name: universal-image-gen
slug: universal-image-gen
version: 1.0.0
displayName: Universal Image Generation
summary: 通用生图技能：接口地址、模型、密钥由用户自配，支持任意 OpenAI 兼容生图端点，首次使用弹窗配置
description: 通用生图技能，通过用户自配的 OpenAI 兼容 images/generations 接口生成图片。支持任意厂商（OpenAI、Azure、第三方中转、自建服务），model/base_url/api_key 由用户配置文件或环境变量提供。当用户要求"生成图片/画一张图"，且希望通过自定义接口而非 WorkBuddy 内置 ImageGen 出图时使用；也用于用户要求安装、配置、迁移、重新配置通用生图技能的场景。
description_zh: 通用生图技能，自带接口配置，首次使用弹窗收集 base_url / Key / 模型，支持任意 OpenAI 兼容生图接口
description_en: Universal image generation skill with bring-your-own endpoint; interactive first-use setup for any OpenAI-compatible images API
tags:
  - image-generation
  - workbuddy
  - openai-compatible
  - bring-your-own-key
license: MIT
homepage: https://github.com/SecSunshine/universal-image-gen
---

# Universal Image Generation

可分发、零第三方依赖的生图技能。接口地址、模型名、密钥全部由用户提供，可接任意 OpenAI 兼容的 `images/generations` 端点。

## 文件

- `gen_image.py`：主脚本（Python 标准库）
- `config.example.json`：配置模板
- `config.json`：用户实际配置（**不要提交到 git**）

## 定位 Python

所有命令前先定位 Python：

```bash
PY="$(command -v python3 || command -v python)"
# 若为空，用 WorkBuddy 托管 Python：
# PY="$HOME/.workbuddy/binaries/python/versions/3.13.12/python3"
```

`<SKILL_DIR>` 指本 SKILL.md 所在目录的绝对路径。

## ⚠️ 首次使用：必须弹窗收集配置（强制流程）

**每次触发本技能时，先检查 `<SKILL_DIR>/config.json` 是否存在且包含 `base_url`、`api_key`、`model`。** 缺失任一项时，禁止编造 key、禁止直接报错就停，必须：

1. 用 `AskUserQuestion` 弹窗收集配置（一次性弹出，不要问完一项再问下一项）：
   - **接口地址** `base_url`：完整端点，如 `https://api.openai.com/v1/images/generations`
   - **API Key** `api_key`：用户的密钥
   - **模型** `model`：如 `gpt-image-1` / `gpt-image-2.6` / `dall-e-3`
   - 可选：尺寸（默认 1024x1024）、响应格式（默认 url）
   - 若用户不清楚填什么，给一个常见选项说明，但不要替他生成密钥。
2. 用户回答后，用 `configure` 子命令写入配置：

```bash
"$PY" "<SKILL_DIR>/gen_image.py" configure \
  --base-url "用户给的地址" --api-key "用户给的key" --model "用户给的模型"
```

3. 写入成功后，继续完成用户的生图请求。

**不要让用户手动编辑 JSON 文件**——这是本技能的核心约定。

## 后续：更改模型 / 重新配置

用户说"换个模型""改配置""重新配置生图"时，先弹窗问要改的字段，再用部分更新命令（只传要改的字段，其它保持不变）：

```bash
# 只改模型
"$PY" "<SKILL_DIR>/gen_image.py" configure --model "gpt-image-1"

# 只改 key
"$PY" "<SKILL_DIR>/gen_image.py" configure --api-key "新key"

# 改接口地址
"$PY" "<SKILL_DIR>/gen_image.py" configure --base-url "https://.../v1/images/generations"
```

查看当前配置（key 自动脱敏）：

```bash
"$PY" "<SKILL_DIR>/gen_image.py" configure --show
```

清空配置（下次使用会重新弹窗）：

```bash
"$PY" "<SKILL_DIR>/gen_image.py" configure --reset
```

## 生成图片

配置就绪后：

```bash
cd "<当前工作区绝对路径>" && \
"$PY" "<SKILL_DIR>/gen_image.py" \
"图片描述文字" --size 1024x1024 --output 有意义的名字.png
```

工作流：

1. 检查配置（缺失则按上面弹窗流程处理）。
2. 根据用户意图写清晰的英文 prompt（主体、动作、场景、光线、风格、画质）。
3. 执行命令，等待约 30s（视接口而定）。
4. 脚本打印 `[√] 已保存: ...` 后，用 `present_files` 展示图片。
5. 接口报错时如实告知用户，不要静默重试。

## 配置来源与优先级

命令行参数 > 环境变量 > `config.json` > 默认值。

环境变量（不想落盘 key 时用）：`IMAGE_API_BASE` / `IMAGE_API_KEY` / `IMAGE_MODEL` / `IMAGE_SIZE` / `IMAGE_RESPONSE` / `IMAGE_REFERER`。

`config.json` 字段：

| 字段 | 必填 | 说明 |
|------|------|------|
| base_url | 是 | 完整端点，通常以 `/v1/images/generations` 结尾 |
| api_key | 是 | Bearer 密钥 |
| model | 是 | 模型名 |
| size | 否 | 默认 `1024x1024` |
| response_format | 否 | `url` 或 `b64_json`，默认 `url` |
| referer | 否 | 下载 Referer；留空则从 base_url 域名推导 |
| n | 否 | 一次生成几张，默认 1 |
| timeout | 否 | 超时秒数，默认 180 |
| extra_body | 否 | 追加请求体字段，如 `{"quality":"hd"}` |

## 兼容性假设

- 请求遵循 OpenAI `images/generations` schema：`model` / `prompt` / `n` / `size` / `response_format`。
- 响应遵循 `data[].url` 或 `data[].b64_json`。
- 请求头带 `User-Agent: curl/8.0`，下载带 `Referer`（默认接口域名）。部分中转对 urllib 默认 UA 返回 403，这两处别删。

## 注意

- 不要把生图接口当作"自定义对话模型"写进 `models.json` —— 那是 chat/responses 协议，不响应生图。
- `config.json` 含密钥，不要提交到公开仓库；用环境变量是更安全的替代。
- 涉及真人肖像时留意合规。
- 网络抖动（连接被拒 / 502 / SSL EOF）时脚本直接报错退出，不静默重试。
