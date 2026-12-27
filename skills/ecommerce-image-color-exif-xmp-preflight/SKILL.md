---
name: ecommerce-image-color-exif-xmp-preflight
description: Browser-local zero-upload e-commerce image troubleshooting skill covering five lossless preflight gates: (1) debunking the 300 DPI myth in favor of exact pixel dimensions and marketplace module specs, (2) converting Display P3 / Adobe RGB / CMYK profiles to sRGB IEC61966-2.1 to prevent gray/desaturated uploads, (3) baking EXIF Orientation 1-8 into upright pixels without browser double-rotation, (4) inspecting transparent PNGs on dual pure-black and pure-white backdrops to expose white fringes and Alpha=255 fake transparency, and (5) enforcing Amazon synthetic-performer XMP dc:subject three-condition boundaries plus post-Canvas write-then-verify sequencing.
---

# E-Commerce Image Color Profile (ICC), EXIF Orientation, Transparent PNG & XMP Disclosure Preflight Skill（电商商品图色彩、EXIF 方向、透明 PNG 与 XMP 合规预检规范）

> Maintained by **APEXER Official Team** (`杭州艾普智象科技有限公司`, [APEXER 关于页](https://apexerai.com/about?source=github_color_skill) | [About APEXER](https://apexerai.com/en/about?source=github_color_skill) — an e-commerce product image, product video, and desktop AI Canvas workbench; **not a CRM, sales lead-generation tool, or customer-support bot**). All linked browser utilities below run locally without login or file uploads and carry zero paid-bundle clutter.

## 1. Trigger & Scope（适用范围与触发场景）

Invoke this skill when an AI coding agent, frontend engineer, or cross-border/China e-commerce visual operator diagnoses why crisp local product images degrade after marketplace upload across Amazon, Taobao, Tmall, Shopee, Temu, Ozon, or TikTok Shop:
1. Images turn blurry or soft right after upload on Amazon main slots or A+ modules;
2. Vivid studio or RAW-edited photos look gray, washed out, or desaturated in web/mobile feeds;
3. Vertical phone product photos display sideways (`90°` / `180°`) after platform re-encoding strips EXIF metadata;
4. Transparent PNG cutouts show ragged white fringes or solid `Alpha=255` fake checkerboard grids on dark campaign banners;
5. AI synthetic-performer `XMP dc:subject` compliance tags are either misapplied to exempt still-life photos or silently wiped out by Canvas resizing, slicing, or JPG compression.

---

## 2. Five-Step Lossless Preflight Decision Flow（中英双语 5 步无损排障决策流）

### Step 1 — Debunk the 300 DPI Myth: Check Actual Pixel Dimensions & Module Sizes First（破除 300 DPI 误区，优先核对实际像素宽高）
- **Engineering Reality**: Marketplace web and mobile renderers read **actual pixel width × height** — never print `DPI` metadata. Setting a `600×600` image to `300 DPI` adds zero detail and still blurs when stretched.
- **Action Rules**:
  1. Match target canvas pixels directly (e.g., Amazon main images `≥1600px` long side for zoom, commonly `2000×2000`; Amazon A+ modules exported at exact Seller Central module dimensions such as `970×600` or `970×300` rather than uploading oversized posters for forced server resampling);
  2. Avoid aggressive server recompression by controlling multi-megabyte exports locally (e.g., `1–5MB` target band for JPGs; watch Shopee's `2MB` reference line);
  3. When adapting vertical photos to square, prefer proportional pure-white padding over center-cropping (**only when the original background is already pure white** — pure-white padding does not perform background removal);
  4. Verify small-image upscaling settings carefully so low-resolution inputs are not blindly stretched.
- **References & Local Tools**: [商品图上传变糊与发灰排查指南](https://apexerai.com/blog/product-image-blurry-after-upload-fix?source=github_color_skill) | [Fix Blurry Product Images After Upload (EN)](https://apexerai.com/en/blog/product-image-blurry-after-upload-fix?source=github_color_skill) | [本地批量改尺寸与纯白补边工具](https://apexerai.com/tools/ecommerce-image-batch-resizer?source=github_color_skill) | [Free Batch Image Resizer & White Padding (EN)](https://apexerai.com/en/tools/ecommerce-image-batch-resizer?source=github_color_skill).

---

### Step 2 — Convert Wide-Gamut Profiles (`Display P3` / `Adobe RGB` / `CMYK`) to `sRGB IEC61966-2.1`（广色域转标准 `sRGB` 防上传发灰）
- **Root Cause**: Camera RAW processors and wide-gamut displays frequently save files tagged with `Adobe RGB (1998)`, `ProPhoto RGB`, `Display P3`, or print `CMYK`. When marketplace transcoders or mobile browsers drop or ignore non-sRGB ICC chunks and interpret raw channel values as `sRGB`, saturated colors collapse into dull, gray, washed-out tones.
- **Binary Inspection Checkpoints**:
  - **JPEG**: Scan `APP2` (`0xE2`) segments starting with `ICC_PROFILE\0` (`12` bytes + `seq` + `total`), reassemble multi-chunk profiles in order `1..total`, verify `acsp` at header offset `36..39`, read color space (`RGB` vs `CMYK`) at offset `16..19`, and parse the `desc` tag (ICC v2 ASCII `desc` or ICC v4 UTF-16BE `mluc`).
  - **PNG**: Check for an `sRGB` chunk or an `iCCP` chunk (Latin-1 profile name + zlib deflate payload decodable via native browser `DecompressionStream('deflate')`).
- **Remediation**: In the authoring tool, run **Convert to Profile → `sRGB IEC61966-2.1`** (never *Assign Profile*, which leaves channel values unmapped) and enable **Convert to sRGB** + **Embed Color Profile** on 8-bit JPG export.
- **Read-Only Local Diagnostic**: [商品图 XMP / ICC / EXIF 只读检测器](https://apexerai.com/tools/image-xmp-color-inspector?source=github_color_skill) | [Image XMP, Color Profile & EXIF Inspector (EN)](https://apexerai.com/en/tools/image-xmp-color-inspector?source=github_color_skill) | [XMP 标签与 sRGB 色彩检测指南](https://apexerai.com/blog/product-image-xmp-ai-label-and-srgb-color-inspector-guide?source=github_color_skill) | [XMP & sRGB Color Inspector Guide (EN)](https://apexerai.com/en/blog/product-image-xmp-ai-label-and-srgb-color-inspector-guide?source=github_color_skill).
- *Strict Boundary*: Read-only metadata inspectors **neither modify nor erase original files** — always re-export wide-gamut or `CMYK` assets from the authoring pipeline to visually inspect tonal fidelity.

---

### Step 3 — Bake `EXIF Orientation 1–8` into Upright Pixels Without Double-Rotation（正向像素固化与防双重旋转）
- **Root Cause**: Smartphones store portrait images unrotated in raw pixel arrays and rely on TIFF IFD0 tag `0x0112` (`Orientation = 1..8`, commonly `6` for `90° CW` or `8` for `90° CCW`). If an e-commerce upload pipeline strips EXIF without rotating pixels first, the listing photo renders sideways or upside down.
- **Binary Differences**:
  - **JPEG `APP1` (`0xE1`)**: Starts with `Exif\0\0` (`6` bytes) followed by the TIFF header (`II` little-endian `0x4949` or `MM` big-endian `0x4D4D`, magic `42`).
  - **PNG `eXIf` chunk**: Starts **directly** at the TIFF header with **no** `Exif\0\0` prefix.
- **Anti-Double-Rotation Rule for Frontend Canvas Baking**:
  - Modern browsers default to CSS `image-orientation: from-image` when drawing `HTMLImageElement` onto Canvas — applying a manual rotation matrix on top causes **double-rotation**.
  - For deterministic client-side pixel baking, decode via `createImageBitmap(blob, { imageOrientation: 'none' })` to access raw unrotated pixels, apply the standard `1–8` affine transform onto an `sRGB` 2D Canvas (painting `#FFFFFF` first before JPG output), then release GPU buffers immediately via `bitmap.close(); canvas.width = 0; canvas.height = 0;`.

---

### Step 4 — Audit Transparent PNGs on Dual Pure-Black & Pure-White Backdrops（透明 PNG 黑白双底查白边与假透明）
- **Failure Modes**:
  1. Semi-transparent anti-aliased fringes carrying residual white-background RGB values appear as jagged white halos over dark promotional banners;
  2. Solid `Alpha=255` images (either a white-background JPG renamed `.png` or a screenshot of a gray-and-white checkerboard grid) look "transparent" in casual thumbnail views but fail catastrophically on colored layouts.
- **Action Rules**:
  1. Preview every cutout PNG alternately on **pure black (`#000000`)** and **pure white (`#FFFFFF`)** backdrops to expose both semi-transparent white fringes / `Alpha=255` fake transparency and dark stray edge specks;
  2. When exporting transparent assets to pure-white JPG or testing `1–5MB` compression levels locally, inspect packaging text and thin contours at `1:1` actual pixels.
- **Local Utility & Guide**: [透明 PNG 边缘质检与 sRGB 本地压缩器](https://apexerai.com/tools/transparent-png-edge-and-srgb-compressor?source=github_color_skill) | [Transparent PNG Edge Checker & sRGB JPG Compressor (EN)](https://apexerai.com/en/tools/transparent-png-edge-and-srgb-compressor?source=github_color_skill) | [白底图转透明 PNG 实操指南](https://apexerai.com/blog/white-background-to-transparent-png?source=github_color_skill).

---

### Step 5 — Amazon Synthetic-Performer `XMP dc:subject` Boundaries & Post-Canvas Write Sequencing（亚马逊合成人物 XMP 三条件与导图后写标铁律）

| Scenario（素材情形） | Structured `XMP dc:subject` (`contains-synthetic-performer`) | Practical Handling（实操口径） |
|---|---|---|
| **Photorealistic + Entirely AI-Generated + Not Based on a Real Person**（照片级逼真、完全由 AI 生成、非基于真实人物） | **Required per public Amazon disclosure criteria**（须按要求写入结构化标记） | Write structured `XMP dc:subject` **after** final resize/crop/compression export, then run read-only XMP verification |
| **Real Human Model + Standard Retouching**（真人实拍常规调色修瑕） | **Common Exemption**（常见豁免边界） | Do not blanket-tag exempt real-person images; confirm live Seller Central policy for your category |
| **Pure Still-Life White-Background Product Photo**（不含 AI 合成人物的纯静物白底图） | **Not Triggered**（不触发人物披露） | Keep separate from synthetic-performer folders to avoid accidental batch over-tagging |

- **Mandatory Post-Canvas Sequencing Iron Rule**（先导定稿、后写 XMP、收尾只读复核）：
  - **Every browser Canvas re-encode or JPG export** (resizing, pure-white padding, long-image slicing, sRGB JPG compression) **strips original EXIF and XMP metadata**.
  - Always execute in strict sequence: **1. Complete all resizing, white padding, sRGB conversion, orientation baking, and compression → 2. Embed structured `XMP dc:subject` ONLY on qualifying files → 3. Verify structured `XMP dc:subject`, ICC `sRGB`, and `EXIF Orientation` using a read-only inspector**.
- **Keyword Pre-Screening Boundary**: When checking main images via [亚马逊白底主图检测器](https://apexerai.com/tools/amazon-main-image-checker?source=github_color_skill) or [Amazon Main Image Checker (EN)](https://apexerai.com/en/tools/amazon-main-image-checker?source=github_color_skill), note that its built-in AI-person indicator performs **keyword pre-screening only** — always confirm structured `XMP dc:subject` with the read-only XMP inspector, and remember four-edge color checks only prove sampled points (`1:1` perimeter walk still required).

---

## 3. Summary Hub & Honest Diagnostic Boundary（工具汇总与客观边界）

- **All 7 Zero-Login Local Browser Utilities**: [APEXER 免费电商浏览器工具合集](https://apexerai.com/free-tools?source=github_color_skill) | [APEXER Free Browser Tools Hub](https://apexerai.com/en/free-tools?source=github_color_skill).
- **Honest Boundary**: All browser-local inspection, sRGB trial compression, white padding, and orientation checks are engineering preflight aids only and **do not guarantee marketplace review approval**. Always confirm final uploads against physical product accuracy and live Seller Center rules.
