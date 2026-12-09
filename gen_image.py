#!/usr/bin/env python3
"""通用生图脚本 —— 调用任意 OpenAI 兼容的 images/generations 接口。

两个子命令：
  generate（默认）  python gen_image.py "描述" [--model xxx] [--size ...] [--output ...]
  configure         python gen_image.py configure [--base-url ... --api-key ... --model ...]
                    python gen_image.py configure --model gpt-image-1   （只改模型）
                    python gen_image.py configure --show                （查看当前配置，key 脱敏）
                    python gen_image.py configure --reset               （清空配置，下次触发弹窗）

配置优先级（高 -> 低）：命令行参数 > 环境变量 > config.json > 内置默认值。
环境变量：IMAGE_API_BASE / IMAGE_API_KEY / IMAGE_MODEL / IMAGE_SIZE / IMAGE_RESPONSE / IMAGE_REFERER
"""

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
from urllib.parse import urlparse

SKILL_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(SKILL_DIR, "config.json")

ENV_MAP = {
    "IMAGE_API_BASE": "base_url",
    "IMAGE_API_KEY": "api_key",
    "IMAGE_MODEL": "model",
    "IMAGE_SIZE": "size",
    "IMAGE_RESPONSE": "response_format",
    "IMAGE_REFERER": "referer",
}
DEFAULTS = {
    "base_url": "",
    "api_key": "",
    "model": "",
    "size": "1024x1024",
    "response_format": "url",
    "referer": "",
    "n": 1,
    "timeout": 180,
}
EDITABLE = tuple(DEFAULTS.keys()) + ("extra_body",)


def load_config(path=None):
    path = path or CONFIG_PATH
    cfg = dict(DEFAULTS)
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                user = json.load(f)
            if isinstance(user, dict):
                cfg.update({k: v for k, v in user.items() if k in EDITABLE})
        except (OSError, ValueError) as e:
            print(f"[!] 配置文件读取失败，忽略: {e}", file=sys.stderr)
    for var, key in ENV_MAP.items():
        val = os.environ.get(var)
        if val:
            cfg[key] = val
    return cfg


def has_file_config(path=None):
    return os.path.isfile(path or CONFIG_PATH)


def write_config(updates, path=None):
    path = path or CONFIG_PATH
    cfg = dict(DEFAULTS)
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                old = json.load(f)
            if isinstance(old, dict):
                cfg.update({k: v for k, v in old.items() if k in EDITABLE})
        except (OSError, ValueError):
            pass
    for k, v in updates.items():
        if k in EDITABLE and v is not None:
            cfg[k] = v
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return cfg


def mask_key(key):
    key = str(key or "")
    return key[:6] + "***" + key[-4:] if len(key) > 12 else ("***" if key else "(未设置)")


def cmd_configure(argv):
    p = argparse.ArgumentParser(prog="gen_image.py configure", description="配置生图接口")
    for name in ("base-url", "api-key", "model", "size", "response-format", "referer"):
        p.add_argument(f"--{name}", default=None)
    p.add_argument("--n", type=int, default=None)
    p.add_argument("--timeout", type=int, default=None)
    p.add_argument("--extra-body", default=None, help='JSON 字符串，如 \'{"quality":"hd"}\'')
    p.add_argument("--show", action="store_true", help="显示当前配置（key 脱敏）")
    p.add_argument("--reset", action="store_true", help="删除配置文件")
    p.add_argument("--config", default=CONFIG_PATH, help="配置文件路径")
    a = p.parse_args(argv)

    if a.reset:
        if os.path.isfile(a.config):
            os.remove(a.config)
            print("[√] 已删除配置文件，下次使用会重新弹窗配置")
        else:
            print("[i] 配置文件本就不存在")
        return

    if a.show:
        cfg = load_config(a.config)
        print(f"配置文件: {a.config}")
        print(f"  base_url      = {cfg['base_url'] or '(未设置)'}")
        print(f"  api_key       = {mask_key(cfg['api_key'])}")
        print(f"  model         = {cfg['model'] or '(未设置)'}")
        print(f"  size          = {cfg['size']}")
        print(f"  response_format = {cfg['response_format']}")
        print(f"  referer       = {cfg['referer'] or '(自动推导)'}")
        print(f"  n             = {cfg['n']}")
        print(f"  timeout       = {cfg['timeout']}")
        print(f"  extra_body    = {cfg.get('extra_body') or {}}")
        return

    updates = {
        "base_url": a.base_url,
        "api_key": a.api_key,
        "model": a.model,
        "size": a.size,
        "response_format": a.response_format,
        "referer": a.referer,
        "n": a.n,
        "timeout": a.timeout,
    }
    if a.extra_body is not None:
        try:
            updates["extra_body"] = json.loads(a.extra_body)
        except ValueError as e:
            print(f"[x] --extra-body 不是合法 JSON: {e}", file=sys.stderr)
            sys.exit(2)
    if not any(v is not None for v in updates.values()):
        p.print_help()
        return
    cfg = write_config(updates, a.config)
    print(f"[√] 配置已写入 {a.config}")
    print(f"    base_url = {cfg['base_url'] or '(未设置)'}")
    print(f"    model    = {cfg['model'] or '(未设置)'}")
    print(f"    api_key  = {mask_key(cfg['api_key'])}")


def derive_referer(base_url):
    p = urlparse(base_url)
    return f"{p.scheme}://{p.netloc}/" if p.scheme and p.netloc else ""


def generate(cfg, prompt):
    payload = {
        "model": cfg["model"],
        "prompt": prompt,
        "n": int(cfg["n"]),
        "size": cfg["size"],
        "response_format": cfg["response_format"],
    }
    if isinstance(cfg.get("extra_body"), dict):
        payload.update(cfg["extra_body"])
    req = urllib.request.Request(
        cfg["base_url"],
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {cfg['api_key']}",
            "Content-Type": "application/json",
            "User-Agent": "curl/8.0",
            "Accept": "*/*",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=int(cfg["timeout"])) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_bytes(url, referer, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": "curl/8.0", "Referer": referer})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def save_image(item, output, cfg):
    if item.get("url"):
        data = fetch_bytes(item["url"], cfg.get("referer") or derive_referer(cfg["base_url"]), int(cfg["timeout"]))
    elif item.get("b64_json"):
        data = base64.b64decode(item["b64_json"])
    else:
        raise RuntimeError("接口未返回 url 或 b64_json")
    with open(output, "wb") as f:
        f.write(data)
    return len(data)


def cmd_generate(argv):
    p = argparse.ArgumentParser(prog="gen_image.py", description="通用 OpenAI 兼容生图")
    p.add_argument("prompt", nargs="?", help="图片描述文字")
    p.add_argument("--config", default=CONFIG_PATH, help="配置文件路径")
    p.add_argument("--base-url", default=None)
    p.add_argument("--api-key", default=None)
    p.add_argument("--model", default=None)
    p.add_argument("--size", default=None)
    p.add_argument("--response-format", default=None)
    p.add_argument("--output", default="generated_image.png")
    p.add_argument("--n", type=int, default=None)
    a = p.parse_args(argv)

    cfg = load_config(a.config)
    overrides = {
        "base_url": a.base_url, "api_key": a.api_key, "model": a.model,
        "size": a.size, "response_format": a.response_format, "n": a.n,
    }
    for k, v in overrides.items():
        if v is not None:
            cfg[k] = v

    missing = [name for name in ("base_url", "api_key", "model") if not cfg.get(name)]
    if missing:
        print("[x] 缺少必要配置: " + ", ".join(missing), file=sys.stderr)
        print("    请先运行: python gen_image.py configure --base-url ... --api-key ... --model ...", file=sys.stderr)
        sys.exit(3)
    if not a.prompt:
        print("[x] 请提供图片描述文字", file=sys.stderr)
        p.print_usage()
        sys.exit(2)

    print(f"[i] 接口: {cfg['base_url']}")
    print(f"[i] 模型: {cfg['model']}  尺寸: {cfg['size']}  数量: {cfg['n']}")
    print(f"[*] 正在生成: {a.prompt}")
    try:
        result = generate(cfg, a.prompt)
    except urllib.error.HTTPError as e:
        print(f"[x] HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:600]}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as e:
        print(f"[x] 网络错误: {e.reason}", file=sys.stderr)
        sys.exit(1)

    if "error" in result:
        print("[x] 接口错误:", result["error"], file=sys.stderr)
        sys.exit(1)
    items = result.get("data", [])
    if not items:
        print("[x] 接口未返回图片数据", file=sys.stderr)
        sys.exit(1)

    for i, item in enumerate(items):
        out = a.output if len(items) == 1 else f"{i+1}_{a.output}"
        size = save_image(item, out, cfg)
        print(f"[√] 已保存: {out} ({size/1024:.0f} KB)")
    if items[0].get("revised_prompt"):
        print(f"[i] 优化后的提示词: {items[0]['revised_prompt']}")


def main():
    argv = sys.argv[1:]
    if argv and argv[0] in ("configure", "config"):
        cmd_configure(argv[1:])
    else:
        cmd_generate(argv)


if __name__ == "__main__":
    main()
