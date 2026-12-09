---
name: universal-image-gen
slug: universal-image-gen
version: 1.0.1
displayName: Universal Image Generation
summary: 把你的生图接口接进 WorkBuddy，第一次用弹窗填地址和密钥，以后说句话就出图
description: 用户自带生图接口的通用技能。接任意 OpenAI 兼容的 images/generations 端点（OpenAI 官方、Azure、第三方中转、自建服务都行），地址和密钥由用户在首次使用时弹窗提供。当用户要画图、生成图片，并且用的是自己配的接口而不是 WorkBuddy 内置生图时使用；换模型、改接口、重新配置也走这里。
description_zh: 接自己的生图接口，第一次用弹窗填地址和密钥，之后说要画什么就行
description_en: Bring your own image API to WorkBuddy; one-time setup, then just ask for an image
tags:
  - image-generation
  - workbuddy
  - openai-compatible
  - bring-your-own-key
license: MIT
homepage: https://github.com/SecSunshine/universal-image-gen
---

# Universal Image Generation

你提供生图接口，WorkBuddy 负责调用。接口地址、模型、密钥都在首次使用时问你，之后说一句"画张 XX"就能出图。只依赖 Python 标准库，不用装任何第三方包，也不绑定某一家服务商。

## 文件

- `gen_image.py` —— 主脚本
- `config.example.json` —— 配置模板
- `config.json` —— 你的配置，生成后别提交到 git

## 先找到 Python

```bash
PY="$(command -v python3 || command -v python)"
# 找不到的话，用 WorkBuddy 自带的：
# PY="$HOME/.workbuddy/binaries/python/versions/3.13.12/python3"
```

下文 `<SKILL_DIR>` 指这个 SKILL.md 所在的目录。

## 首次使用：弹窗问配置

触发本技能时先看 `<SKILL_DIR>/config.json`，如果 `base_url`、`api_key`、`model` 有缺项，就弹窗问用户，别猜、别拿空配置硬跑。

用 `AskUserQuestion` 一次问齐（别一项一项问）：

- 接口地址 `base_url`，例如 `https://api.openai.com/v1/images/generations`
- API Key `api_key`
- 模型 `model`，例如 `gpt-image-1` / `gpt-image-2.6` / `dall-e-3`
- 尺寸和响应格式可选，默认 `1024x1024` 和 `url`

用户不知道填什么就举个常见例子，但别替他编密钥。拿到答案后写盘：

```bash
"$PY" "<SKILL_DIR>/gen_image.py" configure \
  --base-url "用户给的地址" --api-key "用户给的key" --model "用户给的模型"
```

写完继续把图生成出来。全程别让用户自己去改 JSON。

## 换模型 / 改配置

用户说"换个模型""重新配置"时，先问清楚要改哪项，然后只传那一项，其它保持原样：

```bash
"$PY" "<SKILL_DIR>/gen_image.py" configure --model "gpt-image-1"
"$PY" "<SKILL_DIR>/gen_image.py" configure --api-key "新key"
"$PY" "<SKILL_DIR>/gen_image.py" configure --base-url "https://.../v1/images/generations"
```

查看当前配置（密钥会打码）：

```bash
"$PY" "<SKILL_DIR>/gen_image.py" configure --show
```

清空配置，下次重新弹窗：

```bash
"$PY" "<SKILL_DIR>/gen_image.py" configure --reset
```

## 生成图片

配置好后：

```bash
cd "<当前工作区绝对路径>" && \
"$PY" "<SKILL_DIR>/gen_image.py" \
"图片描述文字" --size 1024x1024 --output 有意义的名字.png
```

步骤：先看配置有没有缺（缺就走上面的弹窗）→ 按用户意图写一段英文 prompt（主体、动作、场景、光线、风格、画质）→ 执行，一般等几十秒 → 脚本打印 `[√] 已保存: ...` 后用 `present_files` 展示图片。接口报错就如实告诉用户，别闷头重试。

## 配置从哪来

优先级：命令行 > 环境变量 > `config.json` > 默认值。

不想把密钥写进文件时用环境变量：`IMAGE_API_BASE` / `IMAGE_API_KEY` / `IMAGE_MODEL` / `IMAGE_SIZE` / `IMAGE_RESPONSE` / `IMAGE_REFERER`。

`config.json` 字段：

| 字段 | 必填 | 说明 |
|------|------|------|
| base_url | 是 | 完整端点，一般以 `/v1/images/generations` 结尾 |
| api_key | 是 | Bearer 密钥 |
| model | 是 | 模型名 |
| size | 否 | 默认 `1024x1024` |
| response_format | 否 | `url` 或 `b64_json`，默认 `url` |
| referer | 否 | 下载时的 Referer；留空就按 base_url 的域名推 |
| n | 否 | 一次出几张，默认 1 |
| timeout | 否 | 超时秒数，默认 180 |
| extra_body | 否 | 往请求体里加字段，如 `{"quality":"hd"}` |

## 接口要满足什么

请求用 OpenAI 的 `images/generations` 格式：`model` / `prompt` / `n` / `size` / `response_format`。返回 `data[].url` 或 `data[].b64_json` 都认。请求头带 `User-Agent: curl/8.0`，下载时带 `Referer`（默认取接口域名）——有些中转会拦 urllib 的默认 UA，这两处别动。

## 几点提醒

- 这是生图接口，别写进 `models.json` 当对话模型——那边走 chat/responses 协议，生图接口不认。
- `config.json` 里有密钥，别传公开仓库；介意的话改用环境变量。
- 生成真人肖像留意合规。
- 网络抖动（连接被拒、502、SSL EOF）时脚本会直接报错退出，不自动重试。
