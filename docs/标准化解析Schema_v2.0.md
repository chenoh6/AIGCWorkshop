# AI 生图文件存储系统 — 标准化解析 Schema v2.0

> 版本: v2.0
> 基于现有 10 维分析结构 + `多类型图片标准化解析范式_模板.md` + `AI资产存储Schema规范_v1.0.yml` 融合设计

---

## 一、设计目标

1. **可复现** — 包含生成完整图片所需的全部关键信息（风格、构图、光影、色彩、关键词、参数）
2. **可检索** — 通过分类、标签、评级等字段实现多维筛选
3. **可编辑** — 所有 AI 自动填充字段均支持人工修正
4. **向后兼容** — 现有 10 维分析数据无需迁移即可融入新 Schema
5. **场景自适应** — 人像/漫画/商业设计/风景各有专属详情字段

---

## 二、Schema 总览

### 2.1 15 个顶级模块

```
parse_result (顶层 JSON)
  ├── 1. classification      # 分类信息（体裁/类别/场景/布局）
  ├── 2. styles              # 开放风格关键词
  ├── 3. characters          # 角色描述
  ├── 4. clothing            # 穿搭配饰（结构化）
  ├── 5. details             # 细节质感（结构化）
  ├── 6. props/poses/scenes/lighting  # 四个单值维度
  ├── 7. composition         # 构图空间（结构化）
  ├── 8. text_content/role   # 文字内容（盲区1修复）
  ├── 9. scenario_detail     # 场景特定字段（四选一）
  ├── 10. generation_params  # AI 生成参数（用户输入）
  ├── 11. prompt             # 原始提示词原文（用户输入）
  ├── 12. style_meta/color/lens/quality  # 受限元数据
  ├── 13. references[]       # 参考图关联
  ├── 14. version_history[]  # 版本历史
  ├── 15. panels[] + story_flow  # 多面板内容
  └── 16. parse_meta         # 解析元数据
```

### 2.2 字段来源分布

| 来源 | 模块 | 说明 |
|------|------|------|
| AI 分析 | 1-9, 15 | 视觉模型可观测字段 |
| 用户手动输入 | 10, 11, 13 | AI 不可观测（参数/提示词/参考选择） |
| AI + 用户编辑 | 12 | 自动填充后可编辑 |
| 系统自动生成 | 14, 16 | 内部管理字段 |

---

## 三、完整字段定义

### 3.1 classification — 分类信息

```yaml
classification:
  genre:                  # string, enum, 体裁
    enum: [anime, portrait, landscape, commercial, illustration, reference]
    description: "驱动存储层次结构。AI 分析自动判定，可手动覆写。"

  category:               # string, enum, 资产类别
    enum: [CHAR, SCENE, OBJ, ILLUSTRATION, CONCEPT]
    description: "现有 5 类系统。回答'图是什么'。"

  scenario:               # string, enum, 解析场景
    enum: [人像, 漫画, 商业设计, 风景, UNKNOWN]
    description: "驱动 scenario_detail 四选一。"

  scenario_confidence:    # float, 0.0-1.0
    description: "场景分类置信度。≥0.85 自动归档，0.6-0.85 标记审查，<0.6 UNKNOWN。"

  layout_type:            # string, enum
    enum: [单张插画, 多格漫画, 三视图, 文字排版, 故事板, 其他]
    description: "画面布局/分镜结构。"

  panel_count:            # int, min=1, default=1
    description: "面板数量。1=单图，>1=多格。"

  sub_tags:               # array<string>
    description: "子标签。如 ['单人', '半身'] 或 ['室外', '夜景']。"
```

### 3.2-3.7 — 现有 10 维分析（完全保留）

```yaml
styles:                   # string, 自由文本风格关键词
  description: "保持现有格式不变。如 'cyberpunk, ink wash, realistic, anime'"

characters:               # string, 角色描述
  description: "如 'a young girl in school uniform'"

expressions:              # string, 表情描述
  description: "如 'gentle, aloof, smiling, serious'"

clothing:
  tops:                   # string
  bottoms:                # string
  shoes:                  # string
  hosiery:                # string, 袜子/材质/透明度
  bare:                   # string, 裸露皮肤
  accessories:            # string, 配饰

details:
  skin:                   # string
  tattoo:                 # string
  hair:                   # string
  body:                   # string

props:                    # string, 道具物品
poses:                    # string, 动作姿态
scenes:                   # string, 场景环境
lighting:                 # string, 光影色调

composition:
  angle:                  # string, 角度
  framing:                # string, 景别
  lens:                   # string, 镜头
  layout:                 # string, enum [单图, 二分格, 三分格, 四分格, 多格, 故事板, 三视图, 文字排版, 其他, ""]
  rule:                   # string, 构图规则 [三分法, 对称, 引导线, 黄金螺旋, ...]
```

### 3.8 文字内容（盲区修复）

```yaml
text_content:             # string, 画面中可读文字，多段用 | 分隔
text_role:                # string, enum
  enum: [对话叙事, 拟声词, 标题/LOGO, 仅装饰, 无文字]
```

### 3.9 scenario_detail — 场景特定字段（四选一）

#### 3.9.1 人像详情

```yaml
scenario_detail:
  type: portrait
  portrait:
    subject_count:        # int
    gender:               # enum: [男, 女, 无法判断]
    age_group:            # enum: [婴儿, 儿童, 少年, 青年, 中年, 老年]
    ethnicity_guess:      # string
    skin_tone:            # string
    face_visibility:      # enum: [全脸清晰, 侧脸, 半遮, 背影/无脸]
    expression:           # string（与顶层 expressions 互补）
    expression_intensity: # int, 1-5
    eye_contact:          # enum: [直视镜头, 看别处, 闭眼, 无法判断]
    face_shape:           # string
    eye_type:             # string
    body_framing:         # string
    gaze_direction:       # string
    outfit_style:         # string
    outfit_formality:     # string
    makeup_visible:       # enum: [无, 淡妆, 明显, 浓妆, 无法判断]
    hair_color:           # string
    hair_length:          # string
    hair_texture:         # string
    bg_type:              # string
    lighting_type:        # string
    lighting_intensity:   # string
    shot_type:            # string
    camera_angle:         # string
    dof:                  # string
    bokeh_quality:        # string
```

#### 3.9.2 漫画详情

```yaml
scenario_detail:
  type: manga
  manga:
    art_style:            # enum: [日本漫画, 美式漫画, 欧洲漫画, 韩式网漫, 中式国漫, 同人/插画, 像素风, 其他]
    era:                  # string, 如 "2020年代"
    coloring:             # enum: [全彩, 黑白, 灰度, 双色调, 局部上色, 彩页]
    sub_style:            # string
    line_style:           # enum: [细线, 标准, 粗线, 毛笔感, 铅笔感, 钢笔感, 无描边]
    line_weight_variant:  # enum: [均匀, 粗细变化, 极强变化]
    screen_tone:          # boolean
    halftone_visible:     # boolean
    speed_lines:          # boolean
    effects_burst:        # boolean
    character_count:      # int
    character_type:       # array<string>
    chibi_ratio:          # string
    eye_style:            # string
    panel_layout:         # enum: [无(单幅), 2格, 3-4格, 多格, 跨页]
    speech_bubbles:       # boolean
    sfx_text:             # boolean
    reading_direction:    # enum: [右→左(日式), 左→右(美式/中式), 不适用]
    composition_type:     # string
    color_palette:        # array<string>
    saturation_level:     # string
```

#### 3.9.3 商业设计详情

```yaml
scenario_detail:
  type: commercial
  commercial:
    design_type:          # enum: [产品摄影, 电商白底图, UI/UX界面, 品牌Logo, 海报/banner, 包装设计, 商业空间, 菜单/画册, 社交媒体素材, 信息图表, 其他]
    industry:             # string, 如 "时尚", "美妆", "3C电子"
    product_count:        # int
    product_focus:        # enum: [单品, 组合, 场景搭配, 细节特写]
    product_state:        # string
    bg_type:              # string
    text_presence:        # boolean
    text_role_com:        # string
    logo_visible:         # boolean
    cta_element:          # boolean
    human_present:        # boolean
    color_scheme:         # string
    color_temp:           # string
    composition_type:     # string
    shot_distance:        # string
    perspective:          # string
    resolution_quality:   # string
    retouching_level:     # string
    lighting_setup:       # string
```

#### 3.9.4 风景详情

```yaml
scenario_detail:
  type: landscape
  landscape:
    scene_category:       # enum: [纯自然, 乡村田园, 城市街景, 城市天际线, 室内空间, 水下, 天空/云海, 太空/星际, 废墟, 幻想场景]
    natural_element:      # string
    urban_element:        # string
    time_of_day:          # enum: [清晨, 上午, 正午, 下午, 黄昏, 夜晚, 午夜, 蓝调时刻, 无法判断]
    season:               # enum: [春, 夏, 秋, 冬, 无法判断]
    weather:              # string
    atmosphere:           # string
    palette:              # array<string>
    dominant_color:       # string
    saturation:           # string
    contrast:             # string
    color_temp_guess:     # int, Kelvin
    aspect_ratio_guess:   # string
    shot_type:            # string
    horizon_position:     # string
    composition_rule:     # string
    leading_lines:        # boolean
    light_source:         # string
    light_direction:      # string
    shadows_length:       # string
    volumetric_light:     # boolean
    reflection_visible:   # boolean
    is_hdr:               # boolean
    is_long_exposure:     # boolean
    drone_shot:           # boolean
    tilt_shift:           # boolean
```

### 3.10 generation_params — 生成参数（人工输入）

```yaml
generation_params:
  model:                  # string, 如 "SDXL 1.0", "Flux.1", "Midjourney v6"
  seed:                   # integer, -1 表示随机
  steps:                  # integer
  cfg:                    # float
  sampler:                # string, 如 "Euler a", "DPM++ 2M Karras"
  size:
    width:                # integer
    height:               # integer
  denoising:              # float, 仅 img2img
  clip_skip:              # integer, 默认 1
  hires_fix:              # boolean
  hires_upscaler:         # string
  hires_steps:            # integer
  hires_denoising:        # float
  lora:                   # array<{name: string, weight: float}>
  vae:                    # string, VAE 模型名
```

### 3.11 prompt — 原始提示词（人工输入）

```yaml
prompt:
  positive:               # string, 全文逐字
  negative:               # string, 全文逐字
```

### 3.12 style_meta / color / lens / quality

#### 3.12.1 style_meta

```yaml
style_meta:
  primary:                # enum: [写实摄影, 日系动漫, 韩系半写实, 二次元CG, 厚涂插画, 赛博朋克, 水墨国风, 浮世绘版画, 黏土定格, 低多边形, 90年代OVA, 复古胶片, 亚文化Y2K, Cosplay场照, 单色版画, 玻璃彩绘]
  secondary:              # array<string>
  rendering:              # string, 英文渲染描述
  decade:                 # string, 如 "2020s"
  region:                 # string, 如 "东亚"
```

#### 3.12.2 color

```yaml
color:
  palette:                # array<string>, 2-5 个
  dominant:               # string
  temperature:            # integer, 1000-40000 K
  saturation:             # enum: [极低, 低, 中, 高, 极高]
  contrast:               # enum: [极低, 低, 中, 高, 极高]
  scheme:                 # enum: [互补色, 类似色, 三角色, 单色, 分裂互补, 无彩色]
  hex_primary:            # string, pattern ^#[0-9A-Fa-f]{6}$
```

#### 3.12.3 lens

```yaml
lens:
  focal_length:           # enum: [14mm, 24mm, 35mm, 50mm, 85mm, 135mm, 200mm, 超广角, 鱼眼, 微距]
  aperture:               # enum: [f/1.2, f/1.4, f/2.0, f/2.8, f/4.0, f/5.6, f/8.0, f/11, f/16]
  dof:                    # enum: [极浅, 浅景深, 中景深, 深景深, 全景深]
  bokeh:                  # string
  flare:                  # string
  filter:                 # string
```

#### 3.12.4 quality

```yaml
quality:
  resolution:             # enum: [512p, 1K, 2K, 4K, 8K]
  sharpness:              # enum: [柔焦, 正常, 锐利, 超锐]
  noise:                  # enum: [无, 轻微, 明显, 风格化噪点]
  artifacts:              # string
  post_process:           # array<string>
  raw_output:             # boolean
```

### 3.13 references — 参考图关联

```yaml
references:               # array
  - ref_id:               # string, 被引用资产 ID 或 storage_path
    ref_type:              # enum: [style, composition, lighting, color, character, scene]
    description:           # string, 使用说明
```

### 3.14 version_history — 版本历史

```yaml
version_history:          # array
  - version:              # string, "v1", "v2"
    date:                 # string, YYYY-MM-DD
    change_type:          # enum: [initial, seed_only, params_tweaked, prompt_modified, model_changed]
    seed:                 # integer
    diff:                 # string, 自然语言差异描述
```

### 3.15 panels — 多面板内容

```yaml
panels:                   # array, panel_count > 1 时填充
  - index:                # integer, 1-based
    content:              # string, 面板内容描述
    characters:           # string, 该面板角色
    scene:                # string, 该面板场景
    dialogue:             # string, 该面板对话/文字
story_flow:               # string, 多面板叙事流
```

### 3.16 parse_meta — 解析元数据

```yaml
parse_meta:
  parse_version:          # string, 解析器版本, default "2.0"
  parse_time:             # string, ISO datetime
  parse_model:            # string, 用于分析的 AI 模型
  parse_mode:             # enum: [portrait, design], 使用的提示模式
  tenant_id:              # string, 多租户 ID
  source:                 # enum: [ai_generated, external, manual_upload]
```

---

## 四、与现有系统的映射关系

### 4.1 当前 10 维 → 新 Schema

| 当前字段 | 新 Schema 位置 | 兼容性 |
|---------|---------------|--------|
| `styles` | `styles`（开放文本）+ `style_meta.primary`（枚举） | 向后兼容 |
| `characters` | `characters` | 完全一致 |
| `expressions` | `expressions` + `scenario_detail.portrait.expression` | 兼容扩展 |
| `clothing.{5子项}` | `clothing.{5子项}` | 完全一致 |
| `details.{4子项}` | `details.{4子项}` | 完全一致 |
| `props` | `props` | 完全一致 |
| `poses` | `poses` + `scenario_detail.portrait.pose` | 兼容扩展 |
| `composition.{3子项}` | `composition.{3子项 + layout + rule}` | 向后兼容 |
| `scenes` | `scenes` | 完全一致 |
| `lighting` | `lighting` | 完全一致 |

### 4.2 多类型解析模板 → 新 Schema

| 范式模板章节 | 新 Schema 位置 |
|------------|---------------|
| 人像 2.2 全部字段 | `scenario_detail.portrait.*` |
| 漫画 3.2 全部字段 | `scenario_detail.manga.*` |
| 商业设计 4.2 全部字段 | `scenario_detail.commercial.*` |
| 风景 5.2 全部字段 | `scenario_detail.landscape.*` |
| 决策树/置信度 7.1 | `classification.scenario` + `classification.scenario_confidence` |
| Schema 映射 2.4/3.4/4.4/5.4 | 映射到对应新 Schema 模块 |
| 统一输出 6.1 三段结构 | 整体 `parse_result` 设计继承此三段思想 |

### 4.3 YAML 规范 → 新 Schema

| YAML 规范字段 | 新 Schema 位置 |
|-------------|---------------|
| `style.primary` | `style_meta.primary` |
| `color` 块全部 | `color.*` |
| `lens` 块全部 | `lens.*` |
| `quality` 块全部 | `quality.*` |
| `params` 块全部 | `generation_params.*` |
| `prompt` 块 | `prompt.*` |
| `version_history` | `version_history[]` |
| `keywords` | 由 `scenario_detail.portrait.pose/expression` 等 + `auto_tags` 替代 |
| `asset.sub_tags` | `classification.sub_tags` |

---

## 五、前端展示策略

### 5.1 布局方案

```
详情对话框（纵向滚动）
  ├── 第1区：分类标签栏
  │     [体裁] anime  [类别] CHAR  [场景] 漫画  [置信度] ★★★★☆
  │
  ├── 第2区：现有 10 维可编辑标签组（保持不变）
  │     穿衣风格 | 人物动作 | 环境场景 | 画面构图
  │
  ├── 第3区：场景详情（折叠面板，根据 scenario 切换）
  │     [+] 人像详细字段 / 漫画详细字段 / 商业设计 / 风景
  │
  ├── 第4区：生成参数（折叠面板）
  │     Model: [_____]  Seed: [_____]  Steps: [_____]
  │     CFG: [_____]  Sampler: [_____]  Size: [___x___]
  │
  ├── 第5区：原始提示词（折叠面板，只读）
  │     Positive: [textarea]
  │     Negative: [textarea]
  │
  ├── 第6区：色彩/镜头/质量（折叠面板，枚举下拉）
  │     调色板 | 主色调 | 焦段 | 光圈 | 分辨率 | 锐度
  │
  ├── 第7区：参考图（折叠面板）
  │     [+] 添加参考 [el-select 搜索参考图]
  │
  └── 第8区：评级与用途
        [el-rate]  [input, max 100 chars]
```

### 5.2 阶段落地顺序

| 阶段 | 内容 | 工作量 |
|------|------|--------|
| v2.0 Step 1 | 后端存 `parse_result` JSON + 体裁 + 场景详情 | 小 |
| v2.0 Step 2 | 前端增加体裁过滤 Tab + 场景详情折叠面板 | 中 |
| v2.0 Step 3 | 生成参数 + 原始提示词表单 | 中 |
| v2.0 Step 4 | 色彩/镜头/质量编辑 + 评级与用途 | 中 |
| v2.0 Step 5 | 参考图选择和版本历史 | 大 |

---

## 六、红线约束

| # | 规则 | 后果 |
|---|------|------|
| 1 | 不编造不可观测字段（生成参数/提示词必须人工输入） | 污染→误导再生 |
| 2 | scenario_detail 四选一互斥，不同时填充两个 | 冗余→混乱 |
| 3 | 置信度 < 0.6 不走自动归档 | 阻断→人工 |
| 4 | 10 维核心字段至少各有一个非空值 | 索引写入失败 |
| 5 | `parse_result` 始终存储完整 JSON，不截断 | 数据丢失 |
| 6 | 存量数据保持 `region_coords` 不变 | 向后兼容 |

---

## 七、JSON Schema

完整的 JSON Schema 验证文件参见项目根目录 `schemas/parse_result_v2.json`（待生成）。

核心验证规则：

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "parse_result_v2",
  "type": "object",
  "required": [
    "classification", "styles", "characters", "expressions",
    "props", "poses", "scenes", "lighting", "parse_meta"
  ],
  "properties": {
    "classification": {
      "type": "object",
      "required": ["genre", "category", "scenario"],
      "properties": {
        "genre": { "enum": ["anime", "portrait", "landscape", "commercial", "illustration", "reference"] },
        "category": { "enum": ["CHAR", "SCENE", "OBJ", "ILLUSTRATION", "CONCEPT"] },
        "scenario": { "enum": ["人像", "漫画", "商业设计", "风景", "UNKNOWN"] }
      }
    }
    // ... 各字段完整定义见第三章
  }
}
```
