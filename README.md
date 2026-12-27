# NAI 图片 EXIF 一键复现脚本生成器（nai-exif-repro）

> 在图站、群里下载到一张 NovelAI 神图，参数全在图里躺着，却要手动抄提示词、抄 seed、抄采样器去网页里填？把原图喂给这个工具，它自动读出全部生成参数，生成一个**改个 Key 就能直接出图**的 Python 复现脚本。
>
> 本工具的复现脚本走 OpenAI 兼容风格的 NovelAI 接口，示例以 [Shaulaapi](https://shaulaapi.com) 为例（按张计费、支付宝/微信充值）。换成任何一家兼容接口同理，把地址和 Key 换成你那家的即可。

[English version below](#english-nai-exif-to-runnable-repro-script) · 配套教程：[酒馆接中转 API 完整指南](https://github.com/123wammq-rgb/sillytavern-api-guide-cn)

---

## 它解决什么问题

NovelAI 直出的 PNG 里内嵌了完整的生成参数（官方叫 Comment 数据）：prompt、负面、seed、步数、CFG、采样器、尺寸，V4/V5 还有每个角色的独立提示词和位置。这些参数：

- 用普通看图软件**看不到**；
- 用 EXIF 查看器能看到，但只能**看着抄**——画师串动不动几百字带权重语法，抄错一个字符味就不对；
- 抄完还要自己拼请求代码，或者回网页里一个个填。

这个工具把这一步全省了：**图进去，脚本出来**。

## 快速开始

环境：Python 3.8+，工具本身只用标准库，零依赖、零联网、解析全在本地。

```bash
# 1. 解析一张 NAI 原图，生成复现脚本
python3 nai_repro.py 你下载的图.png

# 2. 打开生成的 repro_你下载的图.py，只改一行：把 API_KEY 换成你自己的 Key
#    Key 在中转站控制台「令牌 / API Key」页创建（示例站：https://api.shaulaapi.com/v1）

# 3. 装依赖并运行
pip install requests
python3 repro_你下载的图.py
```

出图接口是按张计费的，固定原 seed 出来的就是原图同款构图；想批量变体见下面的参数。

## 用法与参数

```bash
python3 nai_repro.py input.png                  # 生成 repro_input.py
python3 nai_repro.py input.png -o my.py         # 指定输出文件名
python3 nai_repro.py input.png --print-only     # 只看解析结果，不生成脚本
python3 nai_repro.py input.png --variants 4     # 脚本里带 seed 批量变体（seed、seed+1、seed+2、seed+3）
python3 nai_repro.py input.png --seed-offset 1  # seed+1 再复现（同提示词换一张脸常用）
python3 nai_repro.py input.png --size 1216x832  # 换成横图（尺寸必须是接口支持的）
python3 nai_repro.py input.png --model nai-diffusion-4-5-full  # 手动指定模型
```

## 示例输出

拿一张真实的 V5 原图跑（自测全过程见 [TEST-RESULTS.md](TEST-RESULTS.md)）：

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
```

生成的脚本长这样（节选）：

```python
BASE_URL = "https://api.shaulaapi.com/v1"   # 示例站 Shaulaapi；换成你自己用的兼容接口地址也行
API_KEY = "sk-请在这里填你自己的Key"          # ← 只改这一行
MODEL = 'nai-diffusion-5-full'
PROMPT = '0.4::artist:ciloranko::, 0.7::artist:freng::, ...'
NEGATIVE_PROMPT = 'lowres, artistic error, film grain, ...'
SIZE = '832x1216'
SEED = 2222787353
STEPS = 28
SCALE = 5.5
SAMPLER = 'k_euler_ancestral'
CHARACTER_CAPTIONS = [ ... ]   # V4/V5 角色提示词自动带上，含位置坐标
```

## 能读出什么

| 字段 | 说明 |
|---|---|
| prompt / 负面（uc） | 含画师串与权重语法，原样带出，不截断 |
| seed / steps / scale | 复现三件套，缺一个都出不来原味 |
| sampler / noise_schedule / cfg_rescale | 采样器全套参数 |
| 尺寸 | 原图 width × height |
| 模型 | 从 Source 块识别 V5 / V4.5 / V4 / V3，自动映射成接口模型 ID |
| 角色提示词 | V4/V5 的 char_captions 转成接口的 `character_captions` 格式（最多 6 个） |

## 常见问题

**Q：提示「没有找到 Comment 参数块」？**
你拿的不是原图。截图、被图站压缩转码（JPG/WebP）、被聊天软件二次压缩的图，参数都已经丢了。去图站/原帖下载**原图文件**再试。

**Q：没有 Key 怎么办？**
复现这一步必须调出图接口，Key 就是接口的通行证。在任意一家提供 NovelAI 接口的服务商注册、建 Key 即可；本项目示例用 [Shaulaapi](https://shaulaapi.com)（按张计费、人民币充值，模型列表与价格以站内为准）。

**Q：原图开了 SMEA 怎么办？**
工具会提示：SMEA 是 NovelAI 官网网页端的功能，中转接口普遍不支持，脚本里会忽略它。对构图影响很小，一般照样能复现出八九成。

**Q：原图尺寸接口不支持？**
中转接口常见只支持 832x1216 / 1216x832 / 1024x1024。工具会提示，用 `--size` 换成最接近的即可，seed 和提示词不变。

**Q：Key 安全吗？**
工具本身不联网、不上传，解析全在本地。生成的脚本里 Key 是你自己填的——**别把填好 Key 的脚本发到任何群里或仓库里**。

## 路线图

- [ ] WebP 原图支持
- [ ] curl 版复现脚本输出
- [ ] 批量模式：一个文件夹的图一次全转

## 相关项目

- [酒馆接中转 API 完整指南](https://github.com/123wammq-rgb/sillytavern-api-guide-cn) —— SillyTavern 接入第三方 API 的填法与排错教程，和本工具配套使用。

---

## English: NAI EXIF to Runnable Repro Script

Downloaded a great NovelAI image and want to recreate it? The PNG already carries every generation parameter (prompt, negative, seed, steps, CFG, sampler, size, and per-character captions for V4/V5) in its embedded `Comment` chunk — but viewers only let you *read* them, so you end up copying hundreds of characters by hand.

**nai-exif-repro** turns the image into a ready-to-run Python script:

```bash
python3 nai_repro.py input.png     # writes repro_input.py
# edit one line: API_KEY = "sk-..." (your own key)
pip install requests
python3 repro_input.py
```

- Pure standard library for parsing; runs fully offline, uploads nothing.
- The generated script calls an OpenAI-compatible NovelAI image endpoint (`POST /v1/images/generations`). Examples use [Shaulaapi](https://api.shaulaapi.com/v1) (pay-per-image, CNY top-up); any compatible relay works — just swap `BASE_URL` and your key.
- Extras: `--variants N` for seed batch variations, `--seed-offset`, `--size` and `--model` overrides, `--print-only` to just inspect parameters.
- V4/V5 character captions are converted to the API's `character_captions` format automatically.

See [TEST-RESULTS.md](TEST-RESULTS.md) for a verified run on a real NovelAI V5 image. Companion guide: [SillyTavern relay API setup guide (Chinese)](https://github.com/123wammq-rgb/sillytavern-api-guide-cn).
