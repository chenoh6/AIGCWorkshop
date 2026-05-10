# 2026-04-28 21:46 — 前端组件补全 & 双服务启动

## 做了什么

补全了前端全部 14 个缺失文件（4 页面 + 9 组件 + 1 CSS），安装依赖并启动双服务。

## 文件清单（本次新增）

### 页面
- `src/pages/HomePage.vue` — 首页（模板网格 + 搜索）
- `src/pages/ModulesPage.vue` — 素材管理（10 面板 CRUD）
- `src/pages/WorkbenchPage.vue` — 标签工作台（选 tag → 合并 prompt）
- `src/pages/TemplateDetail.vue` — 模板详情（查看/复制 prompt）

### 组件
- `src/layout/NavHeader.vue` — 导航栏
- `src/components/CategoryTabs.vue` — 10 面板分类切换
- `src/components/SubcategoryTabs.vue` — 子分类切换（穿搭/细节/构图）
- `src/components/ModuleCard.vue` — 模块卡片
- `src/components/ModuleForm.vue` — 模块增删改弹窗
- `src/components/TagCloud.vue` — 标签云选择器
- `src/components/SelectedPanel.vue` — 已选标签面板
- `src/components/MergeResult.vue` — 合并结果展示
- `src/components/HoverPromptLayer.vue` — 悬浮面板提示

### 样式
- `src/assets/style.css` — 暗色主题全局样式

## 遇到的坑

- pydantic==2.5.2 需要从源码编译 Rust（maturin），且 crates.io 被墙 → 改为 >=2.6.0，直接用已有预编译 wheel 解决
- requirements.txt 版本已更新为灵活范围

## 当前状态

- 后端 `http://localhost:8000` (uvicorn, reload 模式)
- 前端 `http://localhost:3000` (Vite dev server)
- 直接打开 localhost:3000 使用
