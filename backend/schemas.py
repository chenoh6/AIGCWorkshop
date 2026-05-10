from pydantic import BaseModel, Field
from typing import Optional, List

# ============================================================
# v2.0 标准化解析 Schema — 完整 Pydantic 模型
# ============================================================

class ClassificationResult(BaseModel):
    """分类信息（体裁/类别/场景）"""
    genre: str = Field("", description="体裁: anime/portrait/landscape/commercial/illustration/reference")
    category: str = Field("", description="资产类别: CHAR/SCENE/OBJ/ILLUSTRATION/CONCEPT")
    scenario: str = Field("", description="解析场景: 人像/漫画/商业设计/风景/UNKNOWN")
    scenario_confidence: float = Field(0.0, ge=0.0, le=1.0)
    layout_type: str = Field("", description="画面布局: 单张插画/多格漫画/三视图/文字排版/故事板/其他")
    panel_count: int = Field(1, ge=1)
    sub_tags: list[str] = Field(default_factory=list)


class PortraitDetail(BaseModel):
    """人像场景详情"""
    subject_count: Optional[int] = None
    gender: str = ""
    age_group: str = ""
    ethnicity_guess: str = ""
    skin_tone: str = ""
    face_visibility: str = ""
    expression: str = ""
    expression_intensity: Optional[int] = None
    eye_contact: str = ""
    face_shape: str = ""
    eye_type: str = ""
    body_framing: str = ""
    gaze_direction: str = ""
    outfit_style: str = ""
    outfit_formality: str = ""
    makeup_visible: str = ""
    hair_color: str = ""
    hair_length: str = ""
    hair_texture: str = ""
    bg_type: str = ""
    lighting_type: str = ""
    lighting_intensity: str = ""
    shot_type: str = ""
    camera_angle: str = ""
    dof: str = ""
    bokeh_quality: str = ""


class MangaDetail(BaseModel):
    """漫画场景详情"""
    art_style: str = ""
    era: str = ""
    coloring: str = ""
    sub_style: str = ""
    line_style: str = ""
    line_weight_variant: str = ""
    character_count: Optional[int] = None
    character_type: list[str] = Field(default_factory=list)
    chibi_ratio: str = ""
    eye_style: str = ""
    panel_layout: str = ""
    composition_type: str = ""
    color_palette: list[str] = Field(default_factory=list)
    saturation_level: str = ""


class CommercialDetail(BaseModel):
    """商业设计场景详情"""
    design_type: str = ""
    industry: str = ""
    product_count: Optional[int] = None
    product_focus: str = ""
    product_state: str = ""
    bg_type: str = ""
    text_role_com: str = ""
    color_scheme: str = ""
    color_temp: str = ""
    composition_type: str = ""
    shot_distance: str = ""
    perspective: str = ""
    resolution_quality: str = ""
    retouching_level: str = ""
    lighting_setup: str = ""


class LandscapeDetail(BaseModel):
    """风景场景详情"""
    scene_category: str = ""
    natural_element: str = ""
    urban_element: str = ""
    time_of_day: str = ""
    season: str = ""
    weather: str = ""
    atmosphere: str = ""
    palette: list[str] = Field(default_factory=list)
    dominant_color: str = ""
    saturation: str = ""
    contrast: str = ""
    color_temp_guess: Optional[int] = None
    aspect_ratio_guess: str = ""
    shot_type: str = ""
    horizon_position: str = ""
    composition_rule: str = ""
    leading_lines: Optional[bool] = None
    light_source: str = ""
    light_direction: str = ""
    shadows_length: str = ""
    volumetric_light: Optional[bool] = None
    reflection_visible: Optional[bool] = None
    is_hdr: Optional[bool] = None
    is_long_exposure: Optional[bool] = None
    drone_shot: Optional[bool] = None
    tilt_shift: Optional[bool] = None


class ScenarioDetail(BaseModel):
    """场景特定详情容器（四选一）"""
    type: str = ""
    portrait: Optional[PortraitDetail] = None
    manga: Optional[MangaDetail] = None
    commercial: Optional[CommercialDetail] = None
    landscape: Optional[LandscapeDetail] = None


class GenerationParams(BaseModel):
    """AI 生成参数（人工输入）"""
    model: str = ""
    seed: Optional[int] = None
    steps: Optional[int] = None
    cfg: Optional[float] = None
    sampler: str = ""
    size: Optional[dict] = None
    denoising: Optional[float] = None
    clip_skip: Optional[int] = None
    hires_fix: Optional[bool] = None
    hires_upscaler: str = ""
    hires_steps: Optional[int] = None
    hires_denoising: Optional[float] = None
    lora: list[dict] = Field(default_factory=list)
    vae: str = ""


class PromptText(BaseModel):
    """原始提示词"""
    positive: str = ""
    negative: str = ""


class StyleMeta(BaseModel):
    """风格元数据"""
    primary: str = ""
    secondary: list[str] = Field(default_factory=list)
    rendering: str = ""
    decade: str = ""
    region: str = ""


class ColorMeta(BaseModel):
    """色彩信息"""
    palette: list[str] = Field(default_factory=list)
    dominant: str = ""
    temperature: Optional[int] = None
    saturation: str = ""
    contrast: str = ""
    scheme: str = ""
    hex_primary: str = ""


class LensMeta(BaseModel):
    """镜头信息"""
    focal_length: str = ""
    aperture: str = ""
    dof: str = ""
    bokeh: str = ""
    flare: str = ""
    filter: str = ""


class QualityMeta(BaseModel):
    """品质信息"""
    resolution: str = ""
    sharpness: str = ""
    noise: str = ""
    artifacts: str = ""
    post_process: list[str] = Field(default_factory=list)
    raw_output: Optional[bool] = None


class ReferenceItem(BaseModel):
    """参考图关联"""
    ref_id: str = ""
    ref_type: str = ""
    description: str = ""


class VersionItem(BaseModel):
    """版本历史条目"""
    version: str = ""
    date: str = ""
    change_type: str = ""
    seed: Optional[int] = None
    diff: str = ""


class PanelItem(BaseModel):
    """多面板逐格描述"""
    index: Optional[int] = None
    content: str = ""
    characters: str = ""
    scene: str = ""
    dialogue: str = ""


class ParseMeta(BaseModel):
    """解析元数据"""
    parse_version: str = "2.0"
    parse_time: str = ""
    parse_model: str = ""
    parse_mode: str = ""
    tenant_id: str = ""
    source: str = "ai_generated"


class ImageParsingResult(BaseModel):
    """AI 图像解析结果 v2.0 — 完整 15 模块"""
    classification: ClassificationResult = Field(default_factory=ClassificationResult)
    styles: str = ""
    characters: str = ""
    expressions: str = ""
    clothing: dict = Field(default_factory=lambda: {"tops":"","bottoms":"","shoes":"","hosiery":"","bare":"","accessories":""})
    details: dict = Field(default_factory=lambda: {"skin":"","tattoo":"","hair":"","body":""})
    props: str = ""
    poses: str = ""
    composition: dict = Field(default_factory=lambda: {"angle":"","framing":"","lens":"","layout":"","rule":""})
    scenes: str = ""
    lighting: str = ""
    text_content: str = ""
    text_role: str = ""
    scenario_detail: Optional[ScenarioDetail] = None
    generation_params: GenerationParams = Field(default_factory=GenerationParams)
    prompt: PromptText = Field(default_factory=PromptText)
    style_meta: StyleMeta = Field(default_factory=StyleMeta)
    color: ColorMeta = Field(default_factory=ColorMeta)
    lens: LensMeta = Field(default_factory=LensMeta)
    quality: QualityMeta = Field(default_factory=QualityMeta)
    references: list[ReferenceItem] = Field(default_factory=list)
    version_history: list[VersionItem] = Field(default_factory=list)
    panels: list[PanelItem] = Field(default_factory=list)
    story_flow: str = ""
    parse_meta: ParseMeta = Field(default_factory=ParseMeta)


class ModuleCreate(BaseModel):
    name: str
    category: str
    subcategory: Optional[str] = None
    content: str
    tags: List[str] = []
    weight: float = 1.0
    source_char: Optional[str] = None
    image_url: Optional[str] = None

class ModuleUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    content: Optional[str] = None
    tags: Optional[List[str]] = None
    weight: Optional[float] = None
    source_char: Optional[str] = None
    image_url: Optional[str] = None

class ModuleOut(BaseModel):
    id: int
    name: str
    category: str
    subcategory: Optional[str] = None
    content: str
    tags: list = []
    weight: float = 1.0
    source_char: Optional[str] = None
    image_url: Optional[str] = None
    created_at: str = ""
    updated_at: str = ""

class TemplateCreate(BaseModel):
    name: str
    preview_url: Optional[str] = None
    modules: List[dict] = []
    positive: str
    negative: str
    module_ids: Optional[List[int]] = None

class TemplateOut(BaseModel):
    id: int
    name: str
    preview_url: Optional[str] = None
    modules: list = []
    positive: str
    negative: str
    module_ids: Optional[list] = None
    created_at: str = ""

class TagSelection(BaseModel):
    tag: str
    category: str
    subcategory: Optional[str] = None

class MergeRequest(BaseModel):
    tag_selections: List[TagSelection]

class PaginatedResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list

class ImageAnalysis(BaseModel):
    styles: str = ""
    characters: str = ""
    expressions: str = ""
    clothing: dict = {}
    details: dict = {}
    props: str = ""
    poses: str = ""
    composition: dict = {}
    scenes: str = ""
    lighting: str = ""

class ImageRecordOut(BaseModel):
    id: int
    filename: str
    original_name: str = ""
    analysis: dict = {}
    full_prompt: str = ""
    image_url: str = ""
    thumbnail_url: str = ""
    created_at: str = ""
