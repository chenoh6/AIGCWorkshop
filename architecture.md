# AIGC 提示词 Web 系统 — 架构设计文档

> 版本：V1.2 | 日期：2026-04-28 | Schema B + 内嵌 tags | 10 面板体系

---

## 一、项目概述

基于现有 picture_extractor skill 升级为全栈 Web 系统。

| 层 | 选型 |
|---|------|
| 前端 | Vue 3 + Element Plus + vuedraggable |
| 后端 | FastAPI (Python 3.10+) + SQLAlchemy |
| 数据库 | SQLite（单文件） |
| 部署 | Docker Compose |

---

## 二、10 面板分类体系

### 2.1 总览

| # | key | 中文 | 选法 | 说明 |
|---|-----|------|------|------|
| 1 | styles | 风格质感 | 单选 | photorealistic, anime, broken aesthetic... |
| 2 | characters | 主体人物 | 单选 | 1girl, solo, young, fair skin... |
| 3 | expressions | 人物表情 | 单选 | cold stare, gentle smile, aloof... |
| 4 | clothing | 穿搭配饰 | **多选** | 上装/下装/鞋子/丝袜/赤脚/配饰，每子类 1 个 |
| 5 | details | 细节质感 | **多选** | 纹身/皮肤质感/发丝/身体特征，每子类 1 个 |
| 6 | props | 道具物品 | 单选 | folding fan, jade sword, wine glass... |
| 7 | poses | 动作姿态 | 单选 | kneeling, standing, lying down... |
| 8 | composition | 构图空间 | **多选** | 拍摄角度/框景/空间关系/镜头，每子类 1 个 |
| 9 | scenes | 场景环境 | 单选 | concrete steps, old mansion, bamboo forest... |
| 10 | lighting | 光影色调 | 单选 | afternoon backlight, hard flash, golden hour... |

### 2.2 子类定义

**clothing 子类：**

| key | 中文 | 示例 |
|-----|------|------|
| tops | 上装 | qipao, blouse, vest, off-shoulder, jacket |
| bottoms | 下装 | tight skirt, wide-leg pants, slit dress, shorts |
| shoes | 鞋子 | red stilettos, embroidered flats, leather boots |
| hosiery | 丝袜/袜子 | black stockings, nude pantyhose, fishnet, knee-highs |
| bare | 赤脚 | barefoot, bare legs, exposed toes |
| accessories | 配饰 | gold earrings, jade hairpin, choker, bracelet |

**details 子类：**

| key | 中文 | 示例 |
|-----|------|------|
| skin | 皮肤质感 | moist glossy skin, water droplets, dewy texture, skin reflection |
| tattoo | 纹身 | black-grey tribal wing tattoo, back tattoo, arm sleeve |
| hair | 发丝 | backlit hair strands, wet hair, messy bun, flowing hair |
| body | 身体特征 | visible collarbone, slender fingers, veins, freckles, moles |

**composition 子类：**

| key | 中文 | 示例 |
|-----|------|------|
| angle | 拍摄角度 | overhead shot, low angle, front view, bird's eye, worm's eye |
| framing | 框景/镜面 | mirror reflection shot, framed by doorway, through window, silhoutte |
| spatial | 空间关系 | confined in cardboard box, half-submerged, upper body only visible, tight framing around body, narrow corridor |
| lens | 镜头 | 35mm, 85mm, wide angle, macro, shallow depth of field, tilt-shift |

### 2.3 合并顺序

```python
CATEGORY_ORDER = [
    "styles", "characters", "expressions",
    "clothing", "details", "props",
    "poses", "composition", "scenes", "lighting"
]

CATEGORY_MULTI = {"clothing", "details", "composition"}  # 允许多选的分类
```

compostion 紧邻 scenes：前者定「怎么拍/空间关系」，后者定「拍什么环境」。

---

## 三、复合 prompt 存储规则

| 规则 | 条件 | 例子 |
|------|------|------|
| **拆多行** | 元素可独立替换 | 「逆光发丝」→ details/hair；「黑灰纹身」→ details/tattoo |
| **存整行** | 强耦合，拆开无复用意义 | 「大面积暗角+低明度+冷色弱对比」→ 一条 lighting 模块 |

判断标准：**拆开后单独替换另一个同类元素，是否有意义。**

---

## 四、数据库

### 4.1 prompt_modules

```sql
CREATE TABLE prompt_modules (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    category    TEXT    NOT NULL,           -- 10 分类之一
    subcategory TEXT    DEFAULT NULL,       -- clothing/details/composition 专用
    content     TEXT    NOT NULL,           -- 英文 prompt 片段
    tags        TEXT    NOT NULL DEFAULT '[]',
    weight      REAL    NOT NULL DEFAULT 1.0,
    source_char TEXT    DEFAULT NULL,
    image_url   TEXT    DEFAULT NULL,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_modules_category ON prompt_modules(category);
CREATE INDEX idx_modules_subcategory ON prompt_modules(subcategory);
```

### 4.2 prompt_templates

```sql
CREATE TABLE prompt_templates (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    preview_url TEXT    DEFAULT NULL,
    modules     TEXT    NOT NULL DEFAULT '[]',  -- Schema B 快照 JSON
    positive    TEXT    NOT NULL,
    negative    TEXT    NOT NULL,
    module_ids  TEXT    DEFAULT NULL,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);
```

### 4.3 示例数据（从长 prompt 拆出）

```json
[
  {"name": "昏黑老宅", "category": "scenes", "subcategory": null,
   "content": "dim old mansion interior, worn wooden floors, decaying walls",
   "tags": ["old mansion","dim","indoor","decaying"]},

  {"name": "镜面俯拍", "category": "composition", "subcategory": "framing",
   "content": "overhead mirror reflection shot, looking down, reflective surface",
   "tags": ["overhead","mirror","俯拍","reflection"]},

  {"name": "硬光低明暗调", "category": "lighting", "subcategory": null,
   "content": "hard flash lighting, direct light, heavy vignette, low brightness, cool muted colors, low contrast, faint ambient light, dark atmospheric feel",
   "tags": ["hard flash","vignette","low key","cool tones","ambient","幽暗"]},

  {"name": "破碎美学", "category": "styles", "subcategory": null,
   "content": "broken aesthetic, shattered beauty, emotional documentary style, minimalist composition feel",
   "tags": ["broken aesthetic","documentary","emotional","极简"]},

  {"name": "病态清冷", "category": "expressions", "subcategory": null,
   "content": "sickly cold aura, morbid elegance, distant detached expression",
   "tags": ["cold","sickly","morbid","aloof","distant"]},

  {"name": "逆光发丝", "category": "details", "subcategory": "hair",
   "content": "backlit hair strands, hair glowing in rim light, fine flyaway hairs, luminous hair edges",
   "tags": ["backlit","hair","rim light","flyaway","逆光"]},

  {"name": "湿润油亮腿肤", "category": "details", "subcategory": "skin",
   "content": "moist glossy skin on legs, water shine effect, skin reflection, microscopic water droplets, smooth luminous skin texture, dewy wet look, latex-like sheen on skin",
   "tags": ["moist","glossy","water","dewy","skin","legs","油亮","湿润"]},

  {"name": "黑灰部落翅膀纹身", "category": "details", "subcategory": "tattoo",
   "content": "black-grey tribal wing tattoo on back, detailed ink work, sharp linework",
   "tags": ["tattoo","tribal","wing","black-grey","back"]},

  {"name": "纸箱限制", "category": "composition", "subcategory": "spatial",
   "content": "body confined inside a large open cardboard box, only upper body and head visible above the box edge, lower body completely hidden by the box, natural frame-within-frame effect, wrapped and restricted visual narrative",
   "tags": ["cardboard box","confined","framed","spatial","restricted"]},

  {"name": "酒红旗袍", "category": "clothing", "subcategory": "tops",
   "content": "deep wine-red silk qipao, gold embroidery, mandarin collar, form-fitting",
   "tags": ["wine-red","qipao","silk","embroidery"]},

  {"name": "黑色丝袜", "category": "clothing", "subcategory": "hosiery",
   "content": "black semi-transparent stockings, glossy sheen, subtle skin show-through",
   "tags": ["black","stockings","semi-transparent","glossy"]},

  {"name": "红色尖头高跟", "category": "clothing", "subcategory": "shoes",
   "content": "red pointed-toe stilettos, patent leather, 10cm heel",
   "tags": ["red","stilettos","patent leather","high heel"]},

  {"name": "折扇", "category": "props", "subcategory": null,
   "content": "holding a jade-handled folding fan, fan partially open, elegant gesture",
   "tags": ["fan","jade","holding"]},

  {"name": "跪姿回眸", "category": "poses", "subcategory": null,
   "content": "kneeling on surface, upper body turned back, looking back over shoulder",
   "tags": ["kneeling","turned body","looking back"]}
]
```

### 4.4 模板快照示例（10 面板全选）

```json
{
  "modules": [
    {"id": 50, "category": "styles", "content": "broken aesthetic, emotional documentary style"},
    {"id": 1, "category": "characters", "content": "1girl, solo, young, fair skin, delicate features"},
    {"id": 5, "category": "expressions", "content": "sickly cold aura, morbid elegance, distant expression"},
    {"id": 10, "category": "clothing", "subcategory": "tops", "content": "deep wine-red silk qipao..."},
    {"id": 11, "category": "clothing", "subcategory": "hosiery", "content": "black semi-transparent stockings..."},
    {"id": 12, "category": "clothing", "subcategory": "shoes", "content": "red pointed-toe stilettos..."},
    {"id": 6, "category": "details", "subcategory": "hair", "content": "backlit hair strands..."},
    {"id": 7, "category": "details", "subcategory": "skin", "content": "moist glossy skin on legs..."},
    {"id": 8, "category": "details", "subcategory": "tattoo", "content": "black-grey tribal wing tattoo..."},
    {"id": 20, "category": "props", "content": "holding jade-handled folding fan..."},
    {"id": 14, "category": "poses", "content": "kneeling, body turned back, looking back..."},
    {"id": 9, "category": "composition", "subcategory": "spatial", "content": "body confined inside cardboard box..."},
    {"id": 3, "category": "composition", "subcategory": "framing", "content": "overhead mirror reflection shot..."},
    {"id": 40, "category": "scenes", "content": "dim old mansion interior, decaying walls..."},
    {"id": 4, "category": "lighting", "content": "hard flash, heavy vignette, cool muted tones..."}
  ]
}
```

---

## 五、API 设计

### 5.1 模块 CRUD

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/modules` | 列表（?category=&subcategory=&search=&tag=&page=&page_size=） |
| GET | `/api/modules/{id}` | 详情 |
| POST | `/api/modules` | 创建 |
| PUT | `/api/modules/{id}` | 更新 |
| DELETE | `/api/modules/{id}` | 删除 |
| GET | `/api/modules/tags/all` | 聚合全部标签（去重） |

### 5.2 模板

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/templates` | 列表 |
| GET | `/api/templates/{id}` | 详情（含 module_snapshots） |
| POST | `/api/templates` | 保存 |
| DELETE | `/api/templates/{id}` | 删除 |

**GET /api/templates/{id} 返回：**

```json
{
  "code": 200,
  "data": {
    "id": 1,
    "name": "老宅-纸箱-病态清冷",
    "preview_url": "/static/previews/mansion_box.jpg",
    "full_prompt": "broken aesthetic, emotional documentary style, 1girl, solo, young, fair skin, sickly cold aura, morbid elegance, distant expression, deep wine-red silk qipao, black semi-transparent stockings, red pointed-toe stilettos, backlit hair strands, moist glossy skin on legs, black-grey tribal wing tattoo on back, holding jade-handled folding fan, kneeling, body turned back, looking back, body confined inside cardboard box, overhead mirror reflection shot, dim old mansion interior, hard flash, heavy vignette, cool muted tones",
    "negative": "worst quality, blurry, ugly, deformed, bad anatomy, extra limbs, mutated hands, watermark, text",
    "module_snapshots": [ "...10 panels worth of entries..." ]
  }
}
```

### 5.3 标签工作台

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/tags` | 标签（?category=&subcategory=） |
| POST | `/api/workbench/merge` | 标签组合 → 生成 prompt |

**POST /api/workbench/merge 请求体：**

```json
{
  "tag_selections": [
    {"tag": "broken aesthetic", "category": "styles"},
    {"tag": "1girl", "category": "characters"},
    {"tag": "cold", "category": "expressions", "subcategory": null},
    {"tag": "wine-red", "category": "clothing", "subcategory": "tops"},
    {"tag": "black", "category": "clothing", "subcategory": "hosiery"},
    {"tag": "red", "category": "clothing", "subcategory": "shoes"},
    {"tag": "backlit", "category": "details", "subcategory": "hair"},
    {"tag": "moist", "category": "details", "subcategory": "skin"},
    {"tag": "tattoo", "category": "details", "subcategory": "tattoo"},
    {"tag": "fan", "category": "props"},
    {"tag": "kneeling", "category": "poses"},
    {"tag": "cardboard box", "category": "composition", "subcategory": "spatial"},
    {"tag": "mirror", "category": "composition", "subcategory": "framing"},
    {"tag": "old mansion", "category": "scenes"},
    {"tag": "hard flash", "category": "lighting"}
  ]
}
```

**返回：**

```json
{
  "code": 200,
  "data": {
    "positive": [
      {"id": 50, "category": "styles", "content": "broken aesthetic, emotional documentary style"},
      {"id": 1, "category": "characters", "content": "1girl, solo, young, fair skin, delicate features"},
      {"id": 5, "category": "expressions", "content": "sickly cold aura, morbid elegance, distant expression"},
      {"id": 10, "category": "clothing", "subcategory": "tops", "content": "deep wine-red silk qipao..."},
      {"id": 11, "category": "clothing", "subcategory": "hosiery", "content": "black semi-transparent stockings..."},
      {"id": 12, "category": "clothing", "subcategory": "shoes", "content": "red pointed-toe stilettos..."},
      {"id": 6, "category": "details", "subcategory": "hair", "content": "backlit hair strands..."},
      {"id": 7, "category": "details", "subcategory": "skin", "content": "moist glossy skin on legs..."},
      {"id": 8, "category": "details", "subcategory": "tattoo", "content": "black-grey tribal wing tattoo..."},
      {"id": 20, "category": "props", "content": "holding jade-handled folding fan..."},
      {"id": 14, "category": "poses", "content": "kneeling, body turned back, looking back..."},
      {"id": 9, "category": "composition", "subcategory": "spatial", "content": "body confined inside cardboard box..."},
      {"id": 3, "category": "composition", "subcategory": "framing", "content": "overhead mirror reflection shot..."},
      {"id": 40, "category": "scenes", "content": "dim old mansion interior, decaying walls..."},
      {"id": 4, "category": "lighting", "content": "hard flash, heavy vignette, cool muted tones..."}
    ],
    "full_prompt": "broken aesthetic, emotional documentary style, 1girl, solo, young, fair skin, sickly cold aura, morbid elegance, distant expression, deep wine-red silk qipao, black semi-transparent stockings, red pointed-toe stilettos, backlit hair strands, moist glossy skin on legs, black-grey tribal wing tattoo on back, holding jade-handled folding fan, kneeling, body turned back, looking back, body confined inside cardboard box, overhead mirror reflection shot, dim old mansion interior, hard flash, heavy vignette, cool muted tones",
    "negative": "worst quality, blurry, ugly, deformed, bad anatomy, extra limbs, mutated hands, watermark, text",
    "order": ["styles","characters","expressions","clothing","details","props","poses","composition","scenes","lighting"]
  }
}
```

### 5.4 数据导入

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/import/from-filesystem` | 遍历 materials/ JSON 批量导入 |

---

## 六、前端设计

### 6.1 路由

```
/                         → 首页（模板 grid + hover 浮层）
/modules                  → 素材管理（10 分类 tabs + 子类 tabs）
/workbench                → 标签工作台
/template/:id             → 模板详情
```

### 6.2 组件树

```
App.vue
├── layout/NavHeader.vue

├── pages/HomePage.vue                    # 首页
│   └── components/HoverPromptLayer.vue      # hover 浮层 10 面板

├── pages/ModulesPage.vue                 # 素材管理
│   ├── components/CategoryTabs.vue           # 10 分类 tabs
│   ├── components/SubcategoryTabs.vue        # clothing/details/composition 二级 tabs
│   ├── components/ModuleCard.vue             # 素材卡片 grid
│   └── components/ModuleForm.vue             # 新增/编辑弹窗

├── pages/WorkbenchPage.vue               # 标签工作台
│   ├── components/TagCloud.vue               # 10 分类色块标签云
│   ├── components/SelectedPanel.vue          # 已选区（多选面板允许多条目）
│   ├── components/PromptPreview.vue          # 实时预览
│   └── components/MergeResult.vue            # 合并结果 → 复制/保存

└── api/
    ├── modules.js
    ├── templates.js
    └── workbench.js
```

### 6.3 Hover 浮层

```
┌───────────────────────────────────────┐
│  模板名                     [复制全部]  │
├───────────────────────────────────────┤
│  🎨 风格   broken aesthetic...    [📋] │
│  👤 人物   1girl, solo, young...   [📋] │
│  😶 表情   sickly cold aura...     [📋] │
│  👗 穿搭   ┐                         │
│     │ 旗袍 wine silk qipao...    [📋] │
│     │ 丝袜 black stockings...    [📋] │
│     │ 高跟 red stilettos...      [📋] │
│     └                               │
│  💎 细节   ┐                         │
│     │ 发丝 backlit hair...       [📋] │
│     │ 肤质 moist glossy skin...  [📋] │
│     │ 纹身 tribal wing tattoo... [📋] │
│     └                               │
│  🪭 道具   holding folding fan   [📋] │
│  🏃 姿势   kneeling, looking...  [📋] │
│  🎬 构图   ┐                         │
│     │ 空间 confined in box...   [📋] │
│     │ 镜面 mirror reflection... [📋] │
│     └                               │
│  🏙️ 场景   dim old mansion...    [📋] │
│  ☀️ 光影   hard flash, vignette... [📋] │
└───────────────────────────────────────┘
```

### 6.4 工作台交互

| 区域 | 行为 |
|------|------|
| 标签云 | 10 区色块分组；clothing/details/composition 按子类再分。点击选中/取消 |
| 已选区 | 多选面板允许多条目（每子类 1 个），单选面板单击替换。vuedraggable 整体拖拽排序 |
| 预览 | "已选 X/10 面板" 进度提示；实时拼接预览 |
| 合并 | 调 POST /api/workbench/merge → 展示结果 → 复制正向/负向 → 保存模板 |

---

## 七、核心代码

### 7.1 merge.py

```python
"""合并引擎 — 10 面板体系"""

CATEGORY_ORDER = [
    "styles", "characters", "expressions",
    "clothing", "details", "props",
    "poses", "composition", "scenes", "lighting"
]

CATEGORY_MULTI = {"clothing", "details", "composition"}

DEFAULT_NEGATIVE = (
    "worst quality, low quality, blurry, ugly, deformed, bad anatomy, "
    "extra limbs, mutated hands, bad hands, watermark, text, signature"
)

def merge_modules(modules: list[dict]) -> dict:
    grouped: dict[str, list] = {}
    for m in modules:
        cat = m["category"]
        if cat not in grouped:
            grouped[cat] = []
        if not any(x["content"] == m["content"] for x in grouped[cat]):
            grouped[cat].append(m)

    ordered = []
    for cat in CATEGORY_ORDER:
        if cat in grouped:
            ordered.extend(grouped[cat])

    full_prompt = ", ".join(m["content"] for m in ordered)

    snapshot = []
    for m in ordered:
        s = {"id": m.get("id"), "category": m["category"], "content": m["content"]}
        if m.get("subcategory"):
            s["subcategory"] = m["subcategory"]
        snapshot.append(s)

    return {
        "positive": snapshot,
        "full_prompt": full_prompt,
        "negative": DEFAULT_NEGATIVE,
        "order": CATEGORY_ORDER,
    }


def merge_by_tags(tag_selections: list[dict], db) -> dict:
    import json
    from models import PromptModule

    selected = []
    for sel in tag_selections:
        cat = sel["category"]
        tag = sel["tag"]
        subcat = sel.get("subcategory")

        q = db.query(PromptModule).filter(PromptModule.category == cat)
        if subcat:
            q = q.filter(PromptModule.subcategory == subcat)

        for m in q.all():
            if not m.tags:
                continue
            try:
                tags_list = json.loads(m.tags)
            except json.JSONDecodeError:
                continue
            if tag in tags_list:
                selected.append({
                    "id": m.id, "category": m.category,
                    "subcategory": m.subcategory, "content": m.content,
                })
                break

    return merge_modules(selected)
```

### 7.2 标签聚合

```python
import json
from sqlalchemy.orm import Session

def aggregate_tags(db: Session) -> list[dict]:
    from models import PromptModule
    rows = db.query(PromptModule.id, PromptModule.category,
                     PromptModule.subcategory, PromptModule.tags).all()

    tag_map: dict[str, list] = {}
    for _, cat, subcat, tags_json in rows:
        if not tags_json:
            continue
        try:
            tags = json.loads(tags_json)
        except json.JSONDecodeError:
            continue
        for tag in tags:
            tag = tag.strip()
            if not tag:
                continue
            if tag not in tag_map:
                tag_map[tag] = []
            tag_map[tag].append({"category": cat, "subcategory": subcat})

    return [{"name": t, "contexts": ctx} for t, ctx in sorted(tag_map.items())]
```

---

## 八、部署

```
project_AI_Animate/
├── architecture.md
├── docker-compose.yml
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt      # fastapi, uvicorn, sqlalchemy, pydantic
│   ├── main.py
│   ├── models.py
│   ├── schemas.py
│   ├── routers/
│   │   ├── modules.py
│   │   ├── templates.py
│   │   ├── workbench.py
│   │   └── import_data.py
│   ├── core/merge.py
│   └── data/
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── vite.config.js
│   └── src/
└── data/materials/           # 初始素材 JSON 导入源
```

```yaml
# docker-compose.yml
version: '3.8'
services:
  backend:
    build: ./backend
    ports: ["8000:8000"]
    volumes:
      - ./backend/data:/app/data
      - ./data/materials:/app/materials:ro
    environment:
      - DATABASE_URL=sqlite:///./data/prompts.db
  frontend:
    build: ./frontend
    ports: ["3000:80"]
    depends_on: [backend]
```

---

## 九、实施计划

| Phase | 内容 | 预估 |
|-------|------|------|
| 1 | DB + models + merge.py | 半天 |
| 2 | 10 面板 CRUD API + 标签聚合 | 半天 |
| 3 | materials 导入脚本 | 半天 |
| 4 | 首页 hover 浮层 10 面板 | 半天 |
| 5 | 标签工作台 + 多选逻辑 | 半天 |
| 6 | Docker + 联调 | 半天 |
| | **合计** | **3 天** |

---

## 附录：面板映射表

| key | 中文 | 图标 |
|-----|------|------|
| styles | 风格质感 | 🎨 |
| characters | 主体人物 | 👤 |
| expressions | 人物表情 | 😶 |
| clothing | 穿搭配饰 | 👗 |
| details | 细节质感 | 💎 |
| props | 道具物品 | 🪭 |
| poses | 动作姿态 | 🏃 |
| composition | 构图空间 | 🎬 |
| scenes | 场景环境 | 🏙️ |
| lighting | 光影色调 | ☀️ |
