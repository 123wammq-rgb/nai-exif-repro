#!/usr/bin/env python3
"""nai_repro.py — NovelAI 图片 EXIF 一键复现脚本生成器

把一张 NovelAI 生成的 PNG 拖进来，自动读出它内嵌的生成参数
（prompt / 负面 / seed / steps / scale / 采样器 / 尺寸 / 角色提示词），
生成一个可以直接运行的 Python 复现脚本：填上你自己的 API Key 就能出图。

用法:
    python3 nai_repro.py input.png                 # 生成 repro_input.py
    python3 nai_repro.py input.png -o my.py        # 指定输出文件名
    python3 nai_repro.py input.png --variants 4    # 复现脚本里带 seed 批量变体
    python3 nai_repro.py input.png --seed-offset 1 # seed +1 再复现
    python3 nai_repro.py input.png --size 1216x832 # 换尺寸（接口支持的尺寸才行）
    python3 nai_repro.py input.png --print-only    # 只看解析结果，不生成脚本

本工具只用 Python 标准库，不联网、不上传任何东西，解析全在本地完成。
生成的复现脚本走 OpenAI 兼容风格的图片接口（/v1/images/generations），
任何兼容的 NovelAI 中转都能用，示例地址见脚本里的 BASE_URL。
"""

import argparse
import json
import struct
import sys
import zlib

PNG_SIG = b"\x89PNG\r\n\x1a\n"

# 中转接口目前支持的出图尺寸（和 NovelAI 常用尺寸一致）
SUPPORTED_SIZES = {(832, 1216), (1216, 832), (1024, 1024)}


def read_png_text_chunks(path):
    """读取 PNG 的 tEXt / zTXt / iTXt 文本块，返回 {关键词: 文本}。"""
    with open(path, "rb") as f:
        data = f.read()
    if not data.startswith(PNG_SIG):
        raise SystemExit("不是 PNG 文件。NovelAI 导出的原图是 PNG；"
                         "被图站压缩/转码成 JPG、WebP 的图通常已经丢了参数，复现不了。")
    chunks = {}
    pos = len(PNG_SIG)
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8].decode("latin1")
        payload = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        try:
            if ctype == "tEXt":
                key, _, val = payload.partition(b"\x00")
                chunks[key.decode("latin1")] = val.decode("utf-8", "replace")
            elif ctype == "zTXt":
                key, _, rest = payload.partition(b"\x00")
                chunks[key.decode("latin1")] = zlib.decompress(rest[1:]).decode("utf-8", "replace")
            elif ctype == "iTXt":
                key, _, rest = payload.partition(b"\x00")
                comp_flag = rest[0]
                rest = rest[2:]
                _, _, rest = rest.partition(b"\x00")   # language
                _, _, text = rest.partition(b"\x00")   # translated keyword
                if comp_flag:
                    text = zlib.decompress(text)
                chunks[key.decode("latin1")] = text.decode("utf-8", "replace")
        except Exception:
            continue
        if ctype == "IEND":
            break
    return chunks


def guess_model(source, comment):
    """从 Source 文本块（如 'NovelAI Diffusion V5 0ADF9AB7'）推断接口模型 ID。"""
    s = (source or "") + " " + str(comment.get("model_name", ""))
    if "V5" in s:
        return "nai-diffusion-5-full"
    if "V4.5" in s or "V4_5" in s:
        return "nai-diffusion-4-5-full"
    if "V4" in s:
        return "nai-diffusion-4-full"
    if "V3" in s:
        return "nai-diffusion-3"
    if "Furry" in s:
        return "nai-diffusion-furry-3"
    return "nai-diffusion-5-full"


def extract_character_captions(comment):
    """把 V4/V5 的角色提示词（v4_prompt.char_captions）转成接口的 character_captions 格式。"""
    v4p = comment.get("v4_prompt") or {}
    v4n = comment.get("v4_negative_prompt") or {}
    pos_caps = (v4p.get("caption") or {}).get("char_captions") or []
    neg_caps = (v4n.get("caption") or {}).get("char_captions") or []
    out = []
    for i, cap in enumerate(pos_caps):
        text = (cap or {}).get("char_caption", "").strip()
        if not text:
            continue
        item = {"prompt": text}
        if i < len(neg_caps):
            neg = (neg_caps[i] or {}).get("char_caption", "").strip()
            if neg:
                item["negative"] = neg
        centers = (cap or {}).get("centers") or []
        if centers:
            item["x"] = centers[0].get("x", 0.5)
            item["y"] = centers[0].get("y", 0.5)
        out.append(item)
    return out[:6]  # 接口最多 6 个角色


def parse_nai(path):
    chunks = read_png_text_chunks(path)
    raw = chunks.get("Comment")
    if not raw:
        raise SystemExit("这张图里没有找到 NovelAI 的 Comment 参数块。\n"
                         "常见原因：图被截图、被图站转码、或者它根本不是 NovelAI 直出的原图。\n"
                         "请用图站/群里下载的『原图』文件再试。")
    try:
        c = json.loads(raw)
    except json.JSONDecodeError:
        raise SystemExit("Comment 块存在但不是合法 JSON，图可能被二次处理过，放弃解析。")

    v4p = (c.get("v4_prompt") or {}).get("caption") or {}
    v4n = (c.get("v4_negative_prompt") or {}).get("caption") or {}
    params = {
        "prompt": c.get("prompt") or v4p.get("base_caption") or "",
        "negative_prompt": c.get("uc") or v4n.get("base_caption") or "",
        "seed": c.get("seed"),
        "steps": c.get("steps"),
        "scale": c.get("scale"),
        "sampler": c.get("sampler"),
        "noise_schedule": c.get("noise_schedule"),
        "cfg_rescale": c.get("cfg_rescale"),
        "width": c.get("width"),
        "height": c.get("height"),
        "model": guess_model(chunks.get("Source", ""), c),
        "source": chunks.get("Source", ""),
        "character_captions": extract_character_captions(c),
        "smea": bool(c.get("sm") or c.get("sm_dyn")),
    }
    if not params["prompt"]:
        raise SystemExit("Comment 里没有 prompt 字段，这张图的参数不完整，无法复现。")
    return params


SCRIPT_TEMPLATE = '''#!/usr/bin/env python3
"""由 nai_repro.py 自动生成的复现脚本
原图参数来源: {origin}
模型 (Source): {source}
生成时间: {created}

用法: 把下面 API_KEY 换成你自己的 Key，然后 python3 本文件即可。
     Key 在你用的中转站控制台「令牌 / API Key」页创建，不要把带 Key 的文件发给任何人。
依赖: pip install requests
"""

import base64

import requests

# ============ 在这里填你的配置 ============
BASE_URL = "https://api.shaulaapi.com/v1"   # 示例站 Shaulaapi；换成你自己用的兼容接口地址也行
API_KEY = "sk-请在这里填你自己的Key"          # ← 只改这一行
MODEL = {model!r}
# ==========================================

PROMPT = {prompt!r}
NEGATIVE_PROMPT = {negative!r}
SIZE = {size!r}              # 原图尺寸 {width}x{height}
SEED = {seed}                # 固定这个 seed 才能复现同一张构图
STEPS = {steps}
SCALE = {scale}
SAMPLER = {sampler!r}
NOISE_SCHEDULE = {noise_schedule!r}
CFG_RESCALE = {cfg_rescale}
VARIANTS = {variants}        # >1 时从 SEED 开始连出多张变体
CHARACTER_CAPTIONS = {char_caps}


def main():
    body = {{
        "model": MODEL,
        "prompt": PROMPT,
        "size": SIZE,
        "n": 1,
        "response_format": "b64_json",
    }}
    if NEGATIVE_PROMPT:
        body["negative_prompt"] = NEGATIVE_PROMPT
    if STEPS is not None:
        body["steps"] = STEPS
    if SCALE is not None:
        body["scale"] = SCALE
    if SAMPLER:
        body["sampler"] = SAMPLER
    if NOISE_SCHEDULE:
        body["noise_schedule"] = NOISE_SCHEDULE
    if CFG_RESCALE:
        body["cfg_rescale"] = CFG_RESCALE
    if CHARACTER_CAPTIONS:
        body["character_captions"] = CHARACTER_CAPTIONS

    for i in range(VARIANTS):
        payload = dict(body)
        if SEED is not None:
            payload["seed"] = SEED + i
        resp = requests.post(
            BASE_URL + "/images/generations",
            headers={{"Authorization": "Bearer " + API_KEY,
                      "Content-Type": "application/json"}},
            json=payload, timeout=180,
        )
        if resp.status_code != 200:
            print("第", i + 1, "张失败:", resp.status_code, resp.text[:300])
            continue
        b64 = resp.json()["data"][0]["b64_json"]
        raw = base64.b64decode(b64)
        ext = "webp" if raw[:4] == b"RIFF" else "png"
        name = "repro_%d.%s" % (payload.get("seed", i), ext)
        with open(name, "wb") as f:
            f.write(raw)
        print("已保存", name, len(raw), "bytes")


if __name__ == "__main__":
    main()
'''


def render_script(params, origin, variants, seed_offset, size_override):
    import datetime
    seed = params["seed"]
    if seed is not None and seed_offset:
        seed = seed + seed_offset
    width, height = params["width"], params["height"]
    if size_override:
        w, _, h = size_override.partition("x")
        width, height = int(w), int(h)
    size = "%dx%d" % (width, height) if width and height else "832x1216"
    return SCRIPT_TEMPLATE.format(
        origin=origin,
        source=params["source"] or "(无)",
        created=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        model=params["model"],
        prompt=params["prompt"],
        negative=params["negative_prompt"],
        size=size,
        width=width, height=height,
        seed=seed if seed is not None else "None",
        steps=params["steps"] if params["steps"] is not None else "None",
        scale=params["scale"] if params["scale"] is not None else "None",
        sampler=params["sampler"] or "",
        noise_schedule=params["noise_schedule"] or "",
        cfg_rescale=params["cfg_rescale"] if params["cfg_rescale"] is not None else "None",
        variants=variants,
        char_caps=json.dumps(params["character_captions"], ensure_ascii=False, indent=4)
        if params["character_captions"] else "[]",
    )


def print_summary(params):
    def row(k, v):
        print("  %-14s %s" % (k, v))
    print("解析结果:")
    row("模型", "%s（Source: %s）" % (params["model"], params["source"] or "无"))
    row("尺寸", "%sx%s" % (params["width"], params["height"]))
    row("seed", params["seed"])
    row("steps", params["steps"])
    row("scale(CFG)", params["scale"])
    row("sampler", params["sampler"])
    row("noise_schedule", params["noise_schedule"])
    row("cfg_rescale", params["cfg_rescale"])
    row("角色提示词", "%d 个" % len(params["character_captions"]))
    print("  prompt        : %s" % (params["prompt"][:160] + ("…" if len(params["prompt"]) > 160 else "")))
    print("  negative      : %s" % (params["negative_prompt"][:120] + ("…" if len(params["negative_prompt"]) > 120 else "")))
    notes = []
    if params["smea"]:
        notes.append("原图开了 SMEA，中转接口不支持该项，复现脚本里已忽略（对构图影响很小）。")
    if (params["width"], params["height"]) not in SUPPORTED_SIZES and params["width"]:
        notes.append("原图尺寸 %sx%s 不在中转接口支持的 832x1216 / 1216x832 / 1024x1024 之内，"
                     "脚本会照原尺寸提交，若接口报错请用 --size 换成最接近的支持尺寸。"
                     % (params["width"], params["height"]))
    for n in notes:
        print("  注意: " + n)


def main():
    ap = argparse.ArgumentParser(description="NovelAI 图片 EXIF 一键复现脚本生成器")
    ap.add_argument("image", help="NovelAI 生成的 PNG 原图")
    ap.add_argument("-o", "--output", help="输出脚本文件名（默认 repro_<原图名>.py）")
    ap.add_argument("--variants", type=int, default=1, help="复现脚本连出的变体数（seed 递增），默认 1")
    ap.add_argument("--seed-offset", type=int, default=0, help="在原 seed 上加偏移，默认 0")
    ap.add_argument("--size", help="覆盖尺寸，如 1216x832")
    ap.add_argument("--model", help="覆盖模型 ID，如 nai-diffusion-4-5-full")
    ap.add_argument("--print-only", action="store_true", help="只打印解析结果，不生成脚本")
    args = ap.parse_args()

    params = parse_nai(args.image)
    if args.model:
        params["model"] = args.model
    print_summary(params)
    if args.print_only:
        return

    import os
    out = args.output or ("repro_" + os.path.splitext(os.path.basename(args.image))[0] + ".py")
    script = render_script(params, os.path.basename(args.image),
                           max(1, args.variants), args.seed_offset, args.size)
    with open(out, "w", encoding="utf-8") as f:
        f.write(script)
    print("\n复现脚本已生成: %s" % out)
    print("下一步: 打开脚本把 API_KEY 换成你自己的 Key，然后运行 python3 %s" % out)


if __name__ == "__main__":
    main()
