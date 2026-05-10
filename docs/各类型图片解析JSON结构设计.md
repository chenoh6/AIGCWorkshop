# 各类型图片解析 JSON 结构设计

## 设计原则

1. **按类型分离** — 每个图片类型有独立的 JSON 模板，互不干扰
2. **不跨场景混填** — 人物字段只出现在 `portrait_detail`，不会在顶层重复
3. **空白结构** — 只保留字段名和空值，枚举规则在代码层维护
4. **技术向字段共用** — 风格/色彩/镜头/画质/构图作为通用维度，每个类型按需保留

---

## 一、通用技术维度（各类型按需裁剪保留）

以下字段群是图片底层技术参数，跨类型共享，但每个类型只保留有用的子集：

| 维度 | 字段 | 适用场景 |
|------|------|---------|
| 风格 | `styles` / `primary_style` / `secondary_styles[]` / `rendering` | 全部 |
| 构图 | `angle` / `framing` / `rule` | 全部 |
| 色彩 | `color_palette[]` / `dominant_color` / `color_temp` / `saturation` / `contrast` / `color_scheme` | 全部 |
| 镜头 | `focal_length` / `aperture` / `dof` / `bokeh` | 人像、风景 |
| 画质 | `resolution` / `sharpness` / `noise` / `artifacts` | 全部 |

---

## 二、人像（Portrait）

**核心定位**：以人物为主体，精细化描述外貌特征、穿搭、姿态、光线、背景。
**顶层人物字段全部归入此模块**，不在顶层重复。

```json
{
  "styles": "",
  "primary_style": "",
  "secondary_styles": [],
  "rendering": "",
  "color_palette": [],
  "dominant_color": "",
  "color_temp": "",
  "saturation": "",
  "contrast": "",
  "color_scheme": "",
  "focal_length": "",
  "aperture": "",
  "dof": "",
  "bokeh": "",
  "resolution": "",
  "sharpness": "",
  "noise": "",
  "artifacts": "",
  "portrait_detail": {
    "gender": "",
    "age_group": "",
    "ethnicity_guess": "",
    "skin_tone": "",
    "face_visibility": "",
    "expression": "",
    "expression_intensity": 0,
    "eye_contact": "",
    "face_shape": "",
    "eye_type": "",
    "gaze_direction": "",
    "body_framing": "",
    "pose": "",
    "outfit_style": "",
    "outfit_formality": "",
    "makeup_visible": "",
    "hair_color": "",
    "hair_length": "",
    "hair_texture": "",
    "clothing": {
      "tops": "",
      "bottoms": "",
      "shoes": "",
      "hosiery": "",
      "bare": "",
      "accessories": ""
    },
    "skin_detail": "",
    "tattoo_detail": "",//删除
    "bg_type": "",
    "lighting_type": "",
    "lighting_intensity": "",
    "shot_type": "",
    "camera_angle": ""
  }
}
```

---

## 三、漫画/动漫（Anime / Manga）

**核心定位**：手绘/板绘风格图片，关注画风类型、线稿特征、上色方式、分镜结构、角色比例。
**人物外貌字段不在此重复，归入人像模块**。

```json
{
  "styles": "",
  "primary_style": "",
  "secondary_styles": [],
  "rendering": "",
  "scene_category": "",
  "art_style": "",
  "era": "",
  "coloring": "",
  "sub_style": "",
  "line_style": "",
  "line_weight_variant": "",
  "character_count": 0,
  "character_type": [],
  "chibi_ratio": "",
  "eye_style": "",
  "nose_style": "",
  "panel_layout": "",
  "composition_type": "",
  "color_palette": [],
  "saturation_level": "",
  "dominant_color": "",
  "color_temp": "",
  "contrast": "",
  "composition_rule": "",
  "lighting_type": "",
  "shot_type": "",
  "camera_angle": ""
}
```

---

## 四、风景（Landscape）

**核心定位**：自然/城市环境，关注场景类型、时空信息、气象条件、光影方向、构图规则。

```json
{
  "styles": "",
  "primary_style": "",
  "secondary_styles": [],
  "rendering": "",
  "scene_category": "",
  "natural_element": "",
  "urban_element": "",
  "time_of_day": "",
  "season": "",
  "weather": "",
  "atmosphere": "",
  "palette": [],
  "dominant_color": "",
  "saturation": "",
  "contrast": "",
  "color_temp_guess": 0,
  "aspect_ratio_guess": "",
  "shot_type": "",
  "horizon_position": "",
  "composition_rule": "",
  "light_source": "",
  "light_direction": "",
  "shadows_length": "",
  "focal_length": "",
  "dof": "",
  "resolution": "",
  "sharpness": ""
}
```

---

## 五、商业设计（Commercial）

**核心定位**：商业用途视觉内容（产品摄影、UI/UX、海报、品牌），关注设计类型、产品特征、排版文字、布光方式。

```json
{
  "styles": "",
  "primary_style": "",
  "secondary_styles": [],
  "design_type": "",
  "industry": "",
  "product_count": 0,
  "product_focus": "",
  "product_state": "",
  "bg_type": "",
  "text_role": "",
  "color_scheme": "",
  "palette": [],
  "dominant_color": "",
  "color_temp": "",
  "composition": "",
  "shot_distance": "",
  "perspective": "",
  "resolution_quality": "",
  "retouching_level": "",
  "lighting_setup": "",
  "focal_length": "",
  "aperture": "",
  "dof": "",
  "sharpness": "",
  "noise": "",
  "artifacts": ""
}
```

---

## 六、插画（Illustration）

**核心定位**：艺术创作类图片（概念艺术、角色设计、场景原画等），介于漫画与风景之间。

```json
{
  "styles": "",
  "primary_style": "",
  "secondary_styles": [],
  "rendering": "",
  "subject_type": "",
  "scene_category": "",
  "art_style": "",
  "composition_type": "",
  "composition_rule": "",
  "color_palette": [],
  "dominant_color": "",
  "color_temp": "",
  "saturation": "",
  "contrast": "",
  "color_scheme": "",
  "focal_length": "",
  "dof": "",
  "bokeh": "",
  "resolution": "",
  "sharpness": "",
  "noise": "",
  "artifacts": ""
}
```

---

## 七、未分类（Unclassified）

**核心定位**：无法判定类型的图片，保留最小有用字段集，等待人工处理。

```json
{
  "styles": "",
  "scenes": "",
  "dominant_color": "",
  "color_palette": []
}
```

---

## 附：字段去重对照

### 当前存在重复、需清理的字段

| 顶层字段（将被移除） | 所属场景模块 | 说明 |
|-------------------|------------|------|
| `characters` | portrait_detail | 归入 portrait_detail 描述 |
| `expressions` | portrait_detail.expression | 归入 portrait_detail |
| `clothing` | portrait_detail.clothing | 归入 portrait_detail |
| `details` | portrait_detail | 拆入 portrait_detail 各字段 |
| `props` | portrait_detail | 归入 portrait_detail |
| `poses` | portrait_detail.pose | 归入 portrait_detail |
| `face_shape` | portrait_detail.face_shape | 归入 portrait_detail |
| `eye_type` | portrait_detail.eye_type | 归入 portrait_detail |
| `nose_type` | portrait_detail | 归入 portrait_detail |
| `lip_type` | portrait_detail | 归入 portrait_detail |
| `eyebrow_type` | portrait_detail | 归入 portrait_detail |

### 顶层保留的跨场景字段

以下字段不涉及人物特征，各类型按需保留：

| 维度 | 字段 |
|------|------|
| 风格 | `styles` / `primary_style` / `secondary_styles[]` / `rendering` |
| 构图 | `composition.angle` / `composition.framing` / `composition.rule` |
| 色彩 | `color_palette[]` / `dominant_color` / `color_temp` / `saturation` / `contrast` / `color_scheme` |
| 镜头 | `focal_length` / `aperture` / `dof` / `bokeh` |
| 画质 | `resolution` / `sharpness` / `noise` / `artifacts` |
| 场景 | `scenes` |
| 光线 | `lighting` |


人像修改建议
```完全正确！**提前固定风格库、限定可选值**，是解决风格混乱、AI跑偏、重复度低、分类统一的最优方案，直接把「开放式填写」改成「**枚举式固定选项**」，既能自由组合，又能统一规范，下面给你整理好可直接嵌入JSON的**固定风格分类库**+优化后模板。

# 一、固定可直接选用的风格枚举（提前锁死，可自由组合）
## 1. primary_style（主风格，必选1个）
```
日系写实人像,韩系清透人像,暗黑电影感人像,二次元COS写实,赛博朋克人像,复古胶片人像,纯欲氛围感人像,国风清冷人像,欧式油画人像
```
## 2. secondary_styles（次要风格，选1‑2个，数组形式）
```
纯欲慵懒,清冷破碎,暗黑甜酷,忧郁疏离,复古Y2K,故障艺术,蒸汽波,柔光氛围感,港风复古,森系治愈,禁欲高级,甜丧少女
```
## 3. styles（综合风格关键词，自动拼接：主风格+次要风格+质感词）
```
柔光胶片,低饱和氛围感,精致妆造,暗调光影,写实摄影,高清细节,细腻皮肤,电影级质感
```

# 二、优化后「固定风格枚举版」JSON模板（可直接复制使用）
```json
{
  "图片描述": "",
  "styles": "【综合风格词，可自由新增，逗号分隔】",
  "primary_style": "【固定必选：日系写实人像/韩系清透人像/暗黑电影感人像/二次元COS写实/赛博朋克人像/复古胶片人像/纯欲氛围感人像/国风清冷人像】",
  "secondary_styles": ["【固定可选：纯欲慵懒,清冷破碎,暗黑甜酷,忧郁疏离,复古Y2K,柔光氛围感；可自行新增】"],
  "rendering": "",
  "color_temp": "【固定：冷调/暖调/中性】",
  "color_scheme": "",
  "saturation": "【固定：极高/高/中/低/极低】",
  "contrast": "【固定：极高/高/中/低/极低】",
  "focal_length": "",
  "aperture": "",
  "dof": "【固定：极浅/浅景深/中景深/深景深】",
  "bokeh": "【固定：无/轻微/明显/奶油散景】",
  "resolution": "【固定：电影级/专业级/标准高清】",
  "sharpness": "【固定：模糊/柔和/清晰/极锐利】",
  "noise": "【固定：无/轻微/明显/严重】",
  "artifacts": "",
  "portrait_detail": {
    "gender": "【固定：男/女/其他】",
    "age_group": "【儿童/青年/少年/中年/老年】",
    "ethnicity_guess": "",
    "face_visibility": "【固定：全脸清晰/侧脸/半遮/背影】",
    "expression": "【固定基础库：温柔,忧郁,清冷,淡漠,魅惑,慵懒；允许自定义新增情绪词】",
    "expression_intensity": "【严格固定：1‑5整数，不可用max】",
    "eye_contact": "【固定：直视镜头/看别处/低垂眼帘；可扩展，如有其他】",
    "face_shape": "",
    "eye_type": "",
    "gaze_direction": "",
    "body_framing": "【固定：胸像/半身/七分身/近景/全身】",
    "pose": "",
    "outfit_style": "",
    "outfit_formality": "",
    "makeup_visible": "",
    "hair": "",
    "clothing": {
      "tops": "",
      "bottoms": "",
      "shoes": "",
      "hosiery": "",
      "bare": "",
      "accessories": ""
    },
    "skin_detail": "",
    "bg_type": "",
    "lighting_type": "",
    "lighting_intensity": "",
    "volumetric_light": "",
    "shot_type": "",
    "camera_angle": ""
  }
}
```

# 三、为什么必须固定？解决你之前的3个核心痛点
1. **避免风格跑偏**：开放式乱填关键词，AI容易混淆；固定枚举=关键词标准化，生成稳定；
2. **方便批量分类**：主风格固定8‑10类，后期可以按「日系/韩系/COS/赛博」批量归档；
3. **自动联动匹配**：主风格选好后，`styles`、光影、配色、穿搭可以**自动联动适配**（比如选赛博朋克，自动霓虹光+冷调）。
```