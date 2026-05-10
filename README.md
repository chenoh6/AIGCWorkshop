# AIGC 提示词 Web 系统

> **Prompt Workbench** — 一个为AI绘画优化的全栈Web应用，用于组织、管理、复用提示词（Prompts），以及图片分析与资产库管理。

![Version](https://img.shields.io/badge/version-2.0-blue)
![Status](https://img.shields.io/badge/status-active-green)

---

## 项目概述

本系统包含**两大部分**：

| 模块 | 说明 |
|------|------|
| **提示词工坊** | 10分类面板的提示词管理体系，支持提示词的组织、编辑、合并和复用 |
| **图片智能分析** | 上传图片 → AI自动分析（人像/设计双模式）→ 标签管理 → 资产库沉淀 |

---

## 技术栈

| 层 | 技术选型 |
|---|---------|
| **前端** | Vue 3 + Element Plus + Vite + vuedraggable |
| **后端** | FastAPI (Python 3.10+) + SQLAlchemy |
| **数据库** | SQLite（单文件存储） |
| **AI视觉** | Qwen-VL-Plus（通义千问）/ Spark MaaS 备用 |

---

## 项目结构

```
project_AI_Animate/
├── backend/                          # FastAPI 后端
│   ├── main.py                      # 应用入口 + 路由注册 + 静态文件挂载
│   ├── models.py                    # 数据模型（6张表）
│   ├── schemas.py                   # Pydantic 数据验证
│   ├── requirements.txt             # Python 依赖
│   ├── core/
│   │   ├── qwen_analyze.py          # Qwen VL 视觉分析（当前在用）
│   │   ├── spark_analyze.py         # Spark MaaS 视觉分析（备用）
│   │   └── merge.py                 # 提示词合并逻辑
│   ├── routers/
│   │   ├── modules.py               # 模块管理 API
│   │   ├── templates.py             # 模板管理 API
│   │   ├── workbench.py             # 工作台 API
│   │   ├── import_data.py           # 数据导入 API
│   │   ├── gallery.py               # 图片库 CRUD + AI分析
│   │   ├── tags.py                  # 标签系统 CRUD + 关联
│   │   └── assets.py                # 资产库 CRUD
│   └── data/
│       ├── prompts.db               # SQLite 数据库
│       ├── uploads/                 # 上传图片存储
│       ├── assets/                  # 资产缩略图存储
│       └── qwen_config.json         # AI API Key 配置
│
├── frontend/                         # Vue 3 前端
│   ├── package.json                 # 前端依赖
│   ├── vite.config.js               # Vite 配置 + API代理
│   ├── index.html                   # 入口 HTML
│   └── src/
│       ├── App.vue                  # 根组件
│       ├── main.js                  # Vue 应用入口
│       ├── api/                     # API 服务层
│       │   ├── modules.js           # 模块 API
│       │   ├── templates.js         # 模板 API
│       │   ├── workbench.js         # 工作台 API
│       │   ├── gallery.js           # 图片库 API
│       │   ├── tags.js              # 标签 API
│       │   └── assets.js            # 资产库 API
│       ├── pages/                   # 页面组件
│       │   ├── HomePage.vue         # 主页
│       │   ├── ModulesPage.vue      # 模块管理页
│       │   ├── WorkbenchPage.vue    # 工作台页
│       │   ├── TemplateDetail.vue   # 模板详情页
│       │   ├── GalleryPage.vue      # 图片库页（AI分析 + 标签）
│       │   └── AssetLibrary.vue     # 资产库页
│       ├── components/              # 可复用组件
│       │   ├── CategoryTabs.vue     # 分类标签
│       │   ├── SubcategoryTabs.vue  # 子分类标签
│       │   ├── ModuleCard.vue       # 模块卡片
│       │   ├── ModuleForm.vue       # 模块表单
│       │   ├── SelectedPanel.vue    # 选中面板
│       │   ├── MergeResult.vue      # 合并结果
│       │   ├── TagCloud.vue         # 标签云
│       │   └── HoverPromptLayer.vue # 提示层
│       ├── layout/
│       │   └── NavHeader.vue        # 导航栏
│       └── router/
│           └── index.js             # 路由配置
│
└── data/
    └── materials/                   # 素材库
```

---

## 数据模型

| 表 | 说明 | 关键字段 |
|----|------|----------|
| `prompt_modules` | 提示词模块 | name, category, subcategory, content, weight |
| `prompt_templates` | 预设模板 | name, modules, positive, negative |
| `image_records` | 图片记录 | filename, analysis(JSON), analysis_mode, full_prompt, tags |
| `tags` | 标签 | name (唯一) |
| `assets` | 资产元素 | name, region_coords, thumbnail, analysis_text, tags |
| `image_tags` | 图片-标签关联 | image_id, tag_id (多对多) |
| `asset_tags` | 资产-标签关联 | asset_id, tag_id (多对多) |

---

## 图片分析模板

### 人像模式 (portrait)

```json
{
  "style_tags": "风格标签",
  "subject": "主体描述",
  "scene": "场景描述",
  "lighting": "光线色调",
  "composition": {
    "angle": "拍摄角度",
    "framing": "景别",
    "aspect_ratio": "宽高比",
    "spatial": "空间布局"
  },
  "character_details": {
    "expression": "表情",
    "pose": "姿势",
    "body_orientation": {
      "head": "头部朝向",
      "torso": "躯干朝向",
      "arms": "手臂位置",
      "hips": "臀部朝向",
      "legs": "腿部位置",
      "feet": "脚部方向"
    }
  },
  "clothing": {
    "tops": "上装",
    "bottoms": "下装",
    "dress": "连衣裙",
    "outerwear": "外套",
    "shoes": "鞋类",
    "hosiery": "袜品（材质/透度/纹理）",
    "bare_skin": "裸露皮肤",
    "accessories": "配饰"
  },
  "props": "道具",
  "effects": "特效",
  "quality": { "camera": "", "resolution": "", "texture": "" },
  "negative_prompt": "反向提示词"
}
```

### 设计模式 (design)

```json
{
  "design_type": "设计类型",
  "layout": "布局结构",
  "typography": { "font_styles": "", "text_content": "", "text_hierarchy": "", "text_effects": "" },
  "color_palette": "配色方案",
  "visual_elements": "图形元素",
  "negative_space": "留白",
  "composition_analysis": "设计原理",
  "style_tags": "风格标签",
  "effects": "视觉效果",
  "quality": { "resolution": "", "rendering": "" }
}
```

---

## API 端点

### 提示词系统

| 方法 | 路径 | 说明 |
|------|------|------|
| GET/POST | `/api/modules` | 模块列表/创建 |
| PUT/DELETE | `/api/modules/{id}` | 更新/删除模块 |
| GET/POST | `/api/templates` | 模板列表/创建 |
| PUT/DELETE | `/api/templates/{id}` | 更新/删除模板 |
| POST | `/api/workbench/merge` | 合并提示词 |
| POST | `/api/import/upload` | 数据导入 |

### 图片库

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/gallery/upload` | 上传图片 |
| GET | `/api/gallery` | 图片列表（含标签） |
| GET | `/api/gallery/{id}` | 单张图片详情 |
| DELETE | `/api/gallery/{id}` | 删除图片 |
| POST | `/api/gallery/{id}/analyze-with-ai?mode=` | AI分析（portrait/design） |
| PUT | `/api/gallery/{id}/analyze` | 手动保存分析结果 |
| GET/POST | `/api/gallery/ai-key` | 获取/设置AI API Key |

### 标签系统

| 方法 | 路径 | 说明 |
|------|------|------|
| GET/POST | `/api/tags` | 标签列表/创建 |
| DELETE | `/api/tags/{id}` | 删除标签 |
| GET/POST | `/api/tags/images/{id}` | 获取/设置图片标签 |
| POST | `/api/tags/assets/{id}` | 设置资产标签 |

### 资产库

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/assets?tag=` | 资产列表（按标签筛选） |
| POST | `/api/assets` | 创建资产（含缩略图上传） |
| DELETE | `/api/assets/{id}` | 删除资产 |

---

## 快速开始

### 前置要求

- Python 3.10+
- Node.js 16+ 和 npm/yarn

### 后端启动

```bash
cd backend
python -m venv venv
venv\Scripts\activate    # Windows
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

API 文档：http://localhost:8000/docs

### 前端启动

```bash
cd frontend
npm install
npm run dev
```

前端地址：http://localhost:3000（通过 Vite 代理 `/api`、`/uploads`、`/assets` 到后端）

### 配置 AI 分析

1. 启动后打开前端 → 图片库
2. 点击"设置 API Key"，填入通义千问 DashScope API Key
3. 上传图片 → 点击"AI分析"

---

## 核心工作流

```
上传图片 → AI自动分析(人像/设计) → 生成结构化JSON → 构建full_prompt
                                                 → 打标签(自定义Tag)
                                                 → 保存为资产(Asset)
```

---

## License

MIT
