# 7 Free Browser-Local Tools & Pre-Upload Checklist for E-Commerce Images (2000×2000 White Padding ZIP, RGB 255, XMP/ICC & Video Safe Zones)

> **🇨🇳 中文卖家速查入口（2026 电商视觉规范 + 7 款零上传工具 + 按张付费避坑手册）**  
> 如果你在运营 **淘宝 / 天猫、拼多多、抖店、京东、亚马逊、Shopify 或 TikTok Shop**，可直接阅读本仓库中文完整手册 👉 **[《2026 国内与跨境电商主图、详情页与视频规范速查手册（附按张付费 4 条避坑清单）》](./docs/china-crossborder-visual-guide-2026.md)**。  
> - 7 款免登录、文件不上传本地浏览器工具合集：[APEXER 免费电商浏览器工具合集](https://apexerai.com/free-tools?source=github_guide_2026)  
> - 新增第 7 款详情页长图切图与 ZIP 打包工具（淘宝 `750px`/京东/拼多多/Amazon A+）：[详情页长图切图与 ZIP 打包工具](https://apexerai.com/tools/detail-page-image-slicer?source=github_guide_2026) ｜ 配套指南：[电商详情页长图切图实操指南](https://apexerai.com/blog/ecommerce-detail-page-long-image-slicer-guide?source=github_guide_2026)  
> - 透明人民币按量计费、按张避坑指南与免登录预算测算器（¥9.90 起、积分永久有效、失败不扣费）：[APEXER 官网定价页](https://apexerai.com/pricing?source=github_guide_2026) ｜ [电商 AI 做图按张付费永久积分避坑指南](https://apexerai.com/blog/ecommerce-ai-pay-as-you-go-credits-guide?source=github_guide_2026)
> - 🎬 **9:16 商品视频防包装小字变糊开源 Skill（Agent / 卖家可读）**：[**`skills/product-video-9x16-preflight/SKILL.md`**](./skills/product-video-9x16-preflight/SKILL.md)（含 `16:9→9:16` `31.6%` 保宽公式、淘宝商详不展示 `9:16` 边界与 5 步预检，直连本地 [商品视频安全区预览工具](https://apexerai.com/tools/product-video-safe-zone-preview?source=github_video_2026)）  
> - 👕 **2026 视频防糊 + 服装鞋靴 AI 虚拟试穿 5 项保真核验清单（中文实操）**：[**`docs/video-anti-blur-and-apparel-qa-2026.md`**](./docs/video-anti-blur-and-apparel-qa-2026.md)（含平铺/挂拍 vs 鞋靴分流、领口/印花/小字/五金/光影核验表，直连 [服装虚拟试穿方案](https://apexerai.com/solutions/apparel-virtual-try-on?source=github_video_2026)）
> - 🖼️ **白底检边、竖拍鞋靴补白与长图切图开源 Skill（Agent / 卖家可读）**：[**`skills/ecommerce-image-whitebg-slicer-preflight/SKILL.md`**](./skills/ecommerce-image-whitebg-slicer-preflight/SKILL.md)（覆盖白底 `RGB(255,255,255)` 巡边、`1200×1800` 补白适配 `2000×2000` 与 `750px/790px/970px` 长图分片切图，直连 [APEXER 免费电商浏览器工具合集](https://apexerai.com/free-tools?source=github_preflight_skill)）
> - 🎨 **色彩 ICC、EXIF 方向、透明 PNG 与 XMP 合规预检开源 Skill**（Agent / 卖家可读）：[**`skills/ecommerce-image-color-exif-xmp-preflight/SKILL.md`**](./skills/ecommerce-image-color-exif-xmp-preflight/SKILL.md)（覆盖破除 300 DPI 误区、`Display P3/Adobe RGB` 转 `sRGB`、`EXIF 1–8` 防双重旋转、透明 PNG 双底查白边与导图后写 XMP 顺序，直连 [APEXER 免费电商浏览器工具合集](https://apexerai.com/free-tools?source=github_color_skill)）
> - 🧩 **多平台批量缩放补白与超长详情页智能避字切图端到端工作流开源 Skill**（MIT · Agent / 卖家可读）：[**`skills/ecommerce-batch-resize-and-smart-slicer-workflow/SKILL.md`**](./skills/ecommerce-batch-resize-and-smart-slicer-workflow/SKILL.md)（覆盖 7 平台 11 组比例矩阵、1–10 图串行显存回收、分片绕开 `16,384px` 留白切图与 STORE ZIP 打包，直连 [APEXER 免费电商浏览器工具合集](https://apexerai.com/free-tools?source=github_batch_slicer_skill)）

> *Example & Disclosure Note: The product walkthrough below uses a **24-in-1 precision ratchet screwdriver bit set in a hinged ABS organizer case with laser-etched bit size markings (Example — not a live test)** to illustrate client-side verification mechanics. Full affiliation disclosure is included at the end.*

If you list products on Amazon, Temu, Shopee, TikTok Shop, or Ozon, pre-upload visual cleanup is full of repetitive, deterministic chores:

- Resizing 10 landscape SKU photos into **Amazon `2000×2000` squares with pure white `RGB(255,255,255)` padding** without slicing off edges—and bundling them into a ZIP file;
- Checking whether a "white" background is actually `RGB(255,255,255)` instead of `RGB(248,248,248)` shadow haze;
- Inspecting whether an image carries **Display P3 / CMYK** (which turns washed-out gray after marketplace re-encoding), **EXIF Orientation** tags (which flip portraits sideways), or structured **`XMP dc:subject`** tags;
- Catching white halo fringes on transparent PNG cutouts before placing them on dark banners;
- Verifying `16:9 → 9:16` product video center-crops so key specs don't get cropped out or buried under mobile HUD buttons.

None of these checks require uploading unreleased SKU photos to a third-party server or creating an account. Every one of them can run **fully client-side** inside the browser using Canvas 2D, `ArrayBuffer` binary parsing, and zero-dependency ZIP assembly.

---

## Quickstart: Zero-Dependency Python 3.10+ Preflight CLI (MIT License)

These command-line tools use the Python 3.10+ standard library (including `zlib`) with no third-party Python packages required. The PNG white-background checker supports 8-bit non-interlaced PNG color types `0` (grayscale), `2` (RGB), and `6` (RGBA) using bounded decompression and row-by-row reconstruction; the metadata inspector checks JPEG/PNG container structure and selected EXIF/ICC/XMP hints only (it does not decode image pixel streams or certify that a file contains no location data); the video tool prints a suggested POSIX FFmpeg command (running that command separately requires a compatible FFmpeg installation with `libx264`).

### Normal Zero-Exit Flow

Use a fresh directory. If any of the three target files already exists, generation exits `3` unless you pass `--force`. The generated fixtures contain two synthetic 120x120 PNGs and one minimal 1x1 synthetic grayscale JPEG carrying Orientation 6, a 56-byte EXIF TIFF with a GPS sub-IFD containing only a `GPSVersionID` entry (no location coordinates), XMP keyword markup, and a Display P3 ICC profile text hint:

```bash
python3 scripts/generate_test_fixtures.py --out fixtures
python3 -m unittest discover -s tests -v
python3 scripts/check_main_image_whitebg.py fixtures/pass_whitebg.png --json
python3 scripts/inspect_media_metadata.py fixtures/pass_whitebg.png --fail-on-warnings
python3 scripts/inspect_media_metadata.py fixtures/warn_p3_gps_xmp.jpg
python3 scripts/generate_video_safezone_ffmpeg.py --preset tiktok_shop_9x16 --input master.mp4 --output preview.mp4
```

### Independent Negative-Case Examples (Non-Zero CI Gate Exit Codes)

Run each negative example separately (do not paste into a `set -e` shell expecting exit `0`):

1. Off-white `#FAFAFA` / low-fill PNG (expected exit code **`1`**):
```bash
python3 scripts/check_main_image_whitebg.py fixtures/fail_offwhite_small.png --json
```

2. Metadata strict mode on synthetic warning JPEG (expected exit code **`2`**):
```bash
python3 scripts/inspect_media_metadata.py fixtures/warn_p3_gps_xmp.jpg --fail-on-warnings
```

> **Exit-Code Policy**: Use a fresh directory. If any of the three target files already exists, generation exits `3` unless you pass `--force`. The white-background check returns `1` when a supported image fails its checks. The metadata inspector can report warnings and still return `0`. With `--fail-on-warnings`, those warnings return `2`. File and format errors handled by the inspectors return `3`. Argument parsing can also return `2`. Check the JSON result and the diagnostic output before interpreting the exit code.

- **Companion Zero-Upload Browser Suite (Free, No Login)**: [https://apexerai.com/en/free-tools?source=github_v11](https://apexerai.com/en/free-tools?source=github_v11) (files are processed locally in the browser; the CLI itself makes no network requests).
- **License & Scope**: Repository files are released under the [MIT License](./LICENSE) (does not extend to FFmpeg or external marketplace guidelines). These technical checks do not guarantee marketplace listing approval.

---

## 1. Architecture of 7 Zero-Upload Browser-Local E-Commerce Utilities

To keep pre-upload triage fast and private, the [APEXER Free Browser Tools Hub](https://apexerai.com/en/free-tools?source=github_checklist) splits these tasks into seven focused browser utilities. No login is required and files never leave your device:

| # | Browser-Local Tool (Zero Login, Zero Upload) | Core Seller Problem Solved | Client-Side Mechanics | Honest Boundaries to Know First |
|---|---|---|---|---|
| **1** | [Batch E-Commerce Image Resizer & White Padding](https://apexerai.com/en/tools/ecommerce-image-batch-resizer?source=github_checklist) | Resize 1–10 images to Amazon `2000×2000` (or marketplace presets) with pure white `RGB(255,255,255)` padding + one-click ZIP download | Offscreen Canvas aspect-fit scaling + `RGB(255,255,255)` fill + zero-dependency **STORE ZIP** (`CRC32` + UTF-8 flag `0x0800`) | **Adds white padding without background removal/cutout.** **Canvas exports strip XMP metadata**—re-embed and verify `XMP dc:subject` when AI-performer disclosure applies. |
| **2** | [E-commerce Image Size & Safe Crop Previewer](https://apexerai.com/en/tools/ecommerce-image-size-crop-preview?source=github_checklist) | Side-by-side **fit-with-padding vs. center-crop** preview across 7 marketplaces / 11 presets | Ratio & integer bounding-box geometry across Amazon, TikTok Shop, Temu, Shopee, Ozon, Taobao, and Doudian | **Ozon presets display aspect ratio only** (no invented hard pixel requirements). Upscaling tiny sources still loses sharpness. |
| **3** | [Amazon Main Image Checker (1–10 Batch)](https://apexerai.com/en/tools/amazon-main-image-checker?source=github_checklist) | Batch-check up to 10 main images for pure white borders, framing fill, and AI-marker strings | RGBA edge sampling for `RGB(255,255,255)` + non-white bounding-box fill estimate (with slightly-below-85% alerts) + keyword scan | Border sampling does not replace zooming edges; **AI-performer check is keyword-only** (pair with Tool #4 for structured XMP). |
| **4** | [Image XMP, Color Profile & EXIF Inspector](https://apexerai.com/en/tools/image-xmp-color-inspector?source=github_checklist) | Diagnose washed-out uploads, rotated portraits, and compliance XMP metadata | Binary JPEG/PNG segment parser for **read-only** `XMP dc:subject`, ICC profiles (`sRGB` / `Display P3` / `Adobe RGB` / `CMYK`), and `EXIF Orientation` | **Strictly read-only**—does not edit source files. Always verify platform disclosure & exemption rules in Seller Central. |
| **5** | [Transparent PNG Edge Checker & sRGB JPG Compressor](https://apexerai.com/en/tools/transparent-png-edge-and-srgb-compressor?source=github_checklist) | Catch semi-transparent white fringes or fake checkerboards + compress locally to 1–5MB | Dual pure-black / pure-white backdrop toggle + client-side `1–5MB` sRGB JPG test compression & export | **Important warning: exported JPG files do not retain XMP metadata.** Re-embed XMP afterward if required. |
| **6** | [Product Video Safe-Zone Preview](https://apexerai.com/en/tools/product-video-safe-zone-preview?source=github_checklist) | Preview multi-ratio center crops (`16:9`, `1:1`, `3:4`, `9:16`) and mobile UI margins on local MP4s | Local `<video>` dimension read + centered crop math + SVG safe-zone overlays | **Taobao product detail pages do not display `9:16`.** Margin overlays are illustrative references—always verify on a real phone. |
| **7** | [Detail-Page Long Image Slicer & ZIP Exporter](https://apexerai.com/en/tools/detail-page-image-slicer?source=github_checklist) | Slice tall marketplace detail pages (Taobao `750px`, JD, PDD & Amazon A+ presets) with custom cut lines, `>2MB` orange file-size alerts, zero-padded sequential naming (`01.jpg`, `02.jpg`), and zero-dependency ZIP export | Per-slice offscreen Canvas rendering (bypasses `16384px` single-canvas cap) + interactive cut lines + zero-dependency STORE ZIP | Browser-local only, zero file uploads; **Canvas/JPG exports strip XMP metadata** (re-embed & verify `XMP dc:subject` whenever AI-performer disclosure applies); local slicing and exports do not guarantee marketplace approval |

*All seven tools are local diagnostic, slicing, and export utilities. None of them guarantee marketplace review approval.*

---

## 2. Walkthrough: Batching a 24-in-1 Ratchet Screwdriver Kit Without Uploads

Take a realistic multi-SKU scenario: **10 landscape product photos (`1600×1066`) of a 24-in-1 precision ratchet screwdriver bit set in a hinged ABS organizer case with laser-etched bit size markings (Example — not a live test)**—open flat so all 24 chrome hex bits and the driver handle are visible across the frame.

### Step A — Why `2000×2000` Fit-with-Padding Beats Center-Crop (and How Zero-Dependency STORE ZIP Works)
If you feed a `1600×1066` open-case photo into a `1:1` center-crop, you slice off ~33% of the width—cutting right through the outer Torx and hex bit slots on both edges.

Instead, a pure client-side batch resizer computes:

```js
// Illustrative client-side aspect-fit padding geometry (Example — not production code)
function computeFitPadding(srcW, srcH, targetW, targetH) {
  const scale = Math.min(targetW / srcW, targetH / srcH);
  const drawW = Math.round(srcW * scale);
  const drawH = Math.round(srcH * scale);
  const offsetX = Math.floor((targetW - drawW) / 2);
  const offsetY = Math.floor((targetH - drawH) / 2);
  return { drawW, drawH, offsetX, offsetY };
}
```

Paint the canvas solid `#FFFFFF` (`RGB(255,255,255)`), draw the scaled image centered, export via `canvas.toBlob()`, and pack 1–10 resulting blobs into a **ZIP archive using Method `0` (STORE)**—no heavy WASM or compression library needed, because JPEG/PNG payloads are already compressed. You only need standard `CRC32` checksums, the UTF-8 filename flag (`0x0800`), local headers, central directory records, and `URL.revokeObjectURL()` cleanup after download.

That exact workflow is live in the zero-login [Batch E-Commerce Image Resizer & White Padding](https://apexerai.com/en/tools/ecommerce-image-batch-resizer?source=github_checklist) tool. Two engineering caveats are easy to overlook:
1. **White padding is not background removal**: if the screwdriver kit still sits on a gray workbench, padding only adds `#FFFFFF` bars outside the original frame.
2. **Canvas re-encoding strips metadata**: `canvas.toBlob()` writes fresh pixel streams without original XMP packets.

### Step B — Running Metadata & White-Border Checks in the Right Order
Because both Canvas resizing (Tool #1) and local sRGB JPG compression (Tool #5) strip XMP metadata, always sequence your pipeline as:

1. **Compare crop vs. padding** across marketplaces in [E-commerce Image Size & Safe Crop Previewer](https://apexerai.com/en/tools/ecommerce-image-size-crop-preview?source=github_checklist);
2. **Batch resize + white-pad to ZIP** (1–10 images) in [Batch E-Commerce Image Resizer & White Padding](https://apexerai.com/en/tools/ecommerce-image-batch-resizer?source=github_checklist);
3. **Check PNG cutouts** (if layering isolated hex bits onto banners) on black and white backdrops in [Transparent PNG Edge Checker & sRGB JPG Compressor](https://apexerai.com/en/tools/transparent-png-edge-and-srgb-compressor?source=github_checklist), noting that exported JPGs drop XMP;
4. **Re-embed any required AI-performer XMP metadata** on your final files, then verify structured `XMP dc:subject`, `sRGB` ICC profile, and `EXIF Orientation` in [Image XMP, Color Profile & EXIF Inspector](https://apexerai.com/en/tools/image-xmp-color-inspector?source=github_checklist);
5. **Run a 1–10 image batch sanity pass** on white edges and framing fill in [Amazon Main Image Checker](https://apexerai.com/en/tools/amazon-main-image-checker?source=github_checklist)—remembering that soft case shadows can artificially inflate bounding-box fill estimates, so zoom edges manually;
6. **Verify `9:16` / `3:4` / `1:1` video crops** in [Product Video Safe-Zone Preview](https://apexerai.com/en/tools/product-video-safe-zone-preview?source=github_checklist) before uploading ratchet-action clips (when cropping `16:9` to `9:16`, only ~31.6% of horizontal width survives, and Taobao product detail pages do not display `9:16`).

### Step C — Three Client-Side Engineering Gotchas Worth Checking Before You Ship
- **Color-space & orientation silent shifts**: Mobile cameras often embed `Display P3` ICC profiles and `EXIF Orientation` tags (`6` or `8`). If a marketplace strips EXIF or assumes untagged pixels are `sRGB`, anodized black ABS plastic turns muddy gray and vertical shots lie sideways. Always bake upright pixels and convert to `sRGB` before batching.
- **Shadow inflation vs. pale edges**: Automated bounding-box framing checks treat soft drop shadows under the ABS case as foreground pixels (inflating the fill percentage), while bright highlights on chrome hex bits can merge into `#FFFFFF` borders. Treat local framing scores as triage signals and zoom edges manually.
- **Object-URL memory cleanup**: When previewing 10 high-resolution SKU images or multi-megabyte MP4 clips in one tab, release every temporary blob URL with `URL.revokeObjectURL()` on replace or unmount to keep low-RAM laptops responsive.

---

## 3. When You Need Full Production Assets: Workflows, Real Output Records & Transparent Pricing

If your team moves beyond pre-upload checks into producing listing main images, detail sets, or multi-shot product videos, **APEXER** ([About & Official Entity](https://apexerai.com/en/about?source=github_checklist) — operated by `杭州艾普智象科技有限公司`; **an AI product image, product video, and desktop AI Canvas workbench for cross-border sellers, NOT a CRM, sales lead-generation tool, or customer-support bot**) provides dedicated zero-login workflow guides and factual production case records:

- **Marketplace Solutions**: [E-Commerce AI Visual Solutions Hub](https://apexerai.com/en/solutions?source=github_checklist), including [Shopify & DTC Storefront AI Visual Workflow](https://apexerai.com/en/solutions/shopify-dtc-sellers?source=github_checklist), [Mainland China E-Commerce AI Visual Workflow](https://apexerai.com/en/solutions/china-ecommerce-sellers?source=github_checklist), and [Temu & Shopee Cross-Border AI Visual Workflow](https://apexerai.com/en/solutions/temu-shopee-sellers?source=github_checklist);
- **Factual Production Case Records (`8BitDo`, 2026-11-03 — deliverables documented with zero fabricated CTR/conversion claims)**: [5× 1:1 2K Main Images Case](https://apexerai.com/en/cases/product-main-images?source=github_checklist) and [10× 9:16 2K Detail-Page Case](https://apexerai.com/en/cases/detail-page-images?source=github_checklist);
- **Pay-As-You-Go Pricing in Exact `CNY` (No Monthly Subscription, Non-Expiring Credits)**: Explore live tiers and try the built-in zero-login **Budget & Image Yield Real-Time Estimator** on [APEXER English Pricing](https://apexerai.com/en/pricing?source=github_checklist). Bundles start from **`CNY 9.90`** (`990` regular credits, ~22–39 images on homepage/creative tools or ~6–39 on product-image design; eligible first personal recharge doubles base credits to `1,980` credits for **~44–79 images**, as low as ~`CNY 0.13`/image at the upper estimate; once per account & verified phone number) up to `CNY 4,999.00` team packs (`699,860` credits, ~15,552–27,994 images, ~`CNY 0.18`/image at upper estimate; team packs keep permanent team-owner status without first-recharge doubling). Live pre-run quotes apply, **failed runs are not charged**, and **video tasks quote live by selected model, duration, and aspect ratio without fixed clip counts** *(exact `CNY` pricing only; dynamic image ranges adjust with pricing/model rates; real-time display on the pricing page and checkout applies)*.

### Transparent Platform Boundaries
- **Zero-Login Access**: All 7 browser utilities, `/en/solutions`, `/en/cases/*`, `/en/pricing` (including the live estimator), and English guides require zero login.
- **Main Workbench Account**: Currently requires a **Mainland China mobile number capable of receiving SMS verification codes** to register; supports **15 interface languages** (switching UI language does not change generated output language) and **20 product-image text languages (or no text)**.
- **Desktop AI Canvas**: Requires a desktop browser and does **not** auto-stitch individual clips into one finished video.

*Disclosure: I am affiliated with APEXER (`https://apexerai.com/en/about?source=github_checklist`). Local pre-checks and exports are diagnostic aids and do not guarantee marketplace review approval.*
