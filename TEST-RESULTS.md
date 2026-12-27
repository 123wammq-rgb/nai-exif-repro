# 自测记录（TEST-RESULTS）

测试日期：2026-12-27。结论先行：**工具真能跑**——用一张本地真实的 NovelAI V5 原图跑通了「解析 → 生成脚本 → 脚本语法校验」全链路，另外用一张无参数块的图验证了报错分支。

## 测试 1：真实 NAI 原图解析 + 生成脚本

测试图：`pick1-bathroom-glass.png`（NovelAI 直出 PNG，Software=NovelAI，Source=`NovelAI Diffusion V5 0ADF9AB7`，Comment 块 7,564 字节）。

运行命令：

```bash
python3 nai_repro.py pick1-bathroom-glass.png -o examples/repro_pick1-bathroom-glass.py --variants 4
```

实际输出：

```text
解析结果:
  模型             nai-diffusion-5-full（Source: NovelAI Diffusion V5 0ADF9AB7）
  尺寸             832x1216
  seed           2222787353
  steps          28
  scale(CFG)     5.5
  sampler        k_euler_ancestral
  noise_schedule karras
  cfg_rescale    0.0
  角色提示词          2 个
  prompt        : 0.4::artist:ciloranko::, 0.7::artist:freng::, artist:kagaku o, 0.6::artist:mors gn::, …
  negative      : lowres, artistic error, film grain, scan artifacts, worst quality, bad quality, …

复现脚本已生成: examples/repro_pick1-bathroom-glass.py
```

与原图 EXIF 逐项核对：seed / steps / scale / sampler / 尺寸与 Comment JSON 原值**完全一致**；V4/V5 角色提示词读出 2 个，并带出了各自的中心坐标（x/y），已按接口的 `character_captions` 格式写进脚本。

生成的脚本全文见 [examples/repro_pick1-bathroom-glass.py](examples/repro_pick1-bathroom-glass.py)，核心参数段节选：

```python
BASE_URL = "https://api.shaulaapi.com/v1"   # 示例站 Shaulaapi；换成你自己用的兼容接口地址也行
API_KEY = "sk-请在这里填你自己的Key"          # ← 只改这一行
MODEL = 'nai-diffusion-5-full'
SIZE = '832x1216'
SEED = 2222787353
STEPS = 28
SCALE = 5.5
SAMPLER = 'k_euler_ancestral'
NOISE_SCHEDULE = 'karras'
CFG_RESCALE = 0.0
VARIANTS = 4
CHARACTER_CAPTIONS = [
    {"prompt": "girl, 3::blur silhouette face::, ...", "x": 0.3, "y": 0.3},
    {"prompt": "boy, muscular male, ...", "x": 0.7, "y": 0.3},
]
```

## 测试 2：生成脚本可运行性

```bash
python3 -m py_compile examples/repro_pick1-bathroom-glass.py
# 结果：通过，无语法错误（未实际调用接口出图——那需要填入真实 Key 并产生费用，不在自测范围内）
```

## 测试 3：无参数图的报错分支

测试图：一张没有任何 PNG 文本块的图（参数已被剥离）。

```text
这张图里没有找到 NovelAI 的 Comment 参数块。
常见原因：图被截图、被图站转码、或者它根本不是 NovelAI 直出的原图。
请用图站/群里下载的『原图』文件再试。
```

报错信息能指导用户换原图重试，不是甩一串看不懂的异常。

## 已知边界

- 只支持 PNG（NovelAI 原图格式）；WebP 支持在计划中。
- 原图若开了 SMEA（sm/sm_dyn），中转接口不支持该项，工具会在解析时提示并在脚本中忽略。
- 原图尺寸若不在接口支持的 832x1216 / 1216x832 / 1024x1024 之内，工具会提示用 `--size` 换尺寸。
