#!/usr/bin/env python3
"""由 nai_repro.py 自动生成的复现脚本
原图参数来源: pick1-bathroom-glass.png
模型 (Source): NovelAI Diffusion V5 0ADF9AB7
生成时间: 2026-12-27 10:15

用法: 把下面 API_KEY 换成你自己的 Key，然后 python3 本文件即可。
     Key 在你用的中转站控制台「令牌 / API Key」页创建，不要把带 Key 的文件发给任何人。
依赖: pip install requests
"""

import base64

import requests

# ============ 在这里填你的配置 ============
BASE_URL = "https://api.shaulaapi.com/v1"   # 示例站 Shaulaapi；换成你自己用的兼容接口地址也行
API_KEY = "sk-请在这里填你自己的Key"          # ← 只改这一行
MODEL = 'nai-diffusion-5-full'
# ==========================================

PROMPT = '0.4::artist:ciloranko::, 0.7::artist:freng::, artist:kagaku o, 0.6::artist:mors gn::, artist:adelie cat, artist:huwari (dnwls3010), 0.8::artist:nagata gata::, 0.9::artist:as4 s2 ::, artist:imasaki kei, 1.1::artist:wanke::, year 2026, year 2025, 3d, high detail, masterpiece, best quality, very aesthetic, highres, best illustration, novel illustration, -3::simple illustration::, -1::censored::, -3::artist collaboration::, -2::multiple views, flat color::, -1::simple background::, high complexity, very aesthetic, masterpiece, no text,\nnsfw,3::finished editorial lookbook,analog film grain,film grain,faded color,light leak,gravure (style)::,soft contrast,mild bloom,heavy fine grain,-3::border::不透明なシャワールームのガラスの向こうで、男女が水を浴びながらセックスしている.女の顔と胸は曇りガラスに密着して押し潰されている.男は女の腰に手を置き、後ろから挿入している.from above,from side,4::frosted glass,shower screen,out of focus foreground,wet blur,depth of field::,'
NEGATIVE_PROMPT = 'lowres, artistic error, film grain, scan artifacts, worst quality, bad quality, jpeg artifacts, very displeasing, chromatic aberration, dithering, halftone, screentone, multiple views, logo, too many watermarks, negative space, blank page, blurry, lowres, error, film grain, scan artifacts, worst quality, bad quality, jpeg artifacts, very displeasing, chromatic aberration, multiple views, logo, too many watermarks, white blank page, blank page, {{{body out of crane game, feet out of crab game, body out of glass}}}}, more than one claw hook, {{{{bad_anatomy}}}}, {bad_feet}, bad_hands, {{{bad_proportions}}}, {blurry}, cloned_face, cropped, {{{deformed}}}, {{{disfigured}}}, error, {{{extra_arms}}}, {extra_digit}, {{{extra_legs}}}, {{extra_limbs}}, {fewer_digits}, {fused_fingers}, ink_eyes, ink_hair, jpeg_artifacts, {{{{long_neck}}}}, low_quality, {malformed_limbs}, {{missing_arms}}, {missing_fingers}, {{missing_legs}}, {mutated_hands, {{{mutation}}}, normal_quality, out_of_frame, owres, {{poorly_drawn_face}}, {{poorly_drawn_hands}}, {{too_many_fingers}}, {{{ugly}}}'
SIZE = '832x1216'              # 原图尺寸 832x1216
SEED = 2222787353                # 固定这个 seed 才能复现同一张构图
STEPS = 28
SCALE = 5.5
SAMPLER = 'k_euler_ancestral'
NOISE_SCHEDULE = 'karras'
CFG_RESCALE = 0.0
VARIANTS = 4        # >1 时从 SEED 开始连出多张变体
CHARACTER_CAPTIONS = [
    {
        "prompt": "girl,3::blur silhouette face::,nipples,wet hair,wet body,embarrassed,standing under the shower stream,body pressed flat to the glass,looking at viewer,showering,splashing water,legs apart,",
        "x": 0.3,
        "y": 0.3
    },
    {
        "prompt": "boy,muscular male,nude,positioned behind her,standing,pinning her to the glass,hands on her hips,thrusting,half inserted,head cropped,",
        "x": 0.7,
        "y": 0.3
    }
]


def main():
    body = {
        "model": MODEL,
        "prompt": PROMPT,
        "size": SIZE,
        "n": 1,
        "response_format": "b64_json",
    }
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
            headers={"Authorization": "Bearer " + API_KEY,
                      "Content-Type": "application/json"},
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
