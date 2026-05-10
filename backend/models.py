from sqlalchemy import Column, Integer, String, Float, Text, create_engine, Table, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
import os
import json

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/prompts.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# --- Association Tables ---
image_tags = Table(
    "image_tags", Base.metadata,
    Column("image_id", Integer, ForeignKey("image_records.id"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("tags.id"), primary_key=True),
)

asset_tags = Table(
    "asset_tags", Base.metadata,
    Column("asset_id", Integer, ForeignKey("assets.id"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("tags.id"), primary_key=True),
)


class Tag(Base):
    __tablename__ = "tags"
    id   = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True, index=True)


class Asset(Base):
    __tablename__ = "assets"
    id            = Column(Integer, primary_key=True, index=True)
    image_id      = Column(Integer, ForeignKey("image_records.id"), nullable=True)
    name          = Column(String, nullable=False)
    region_coords = Column(String, nullable=True)    # JSON: {x,y,w,h} crop region
    thumbnail     = Column(String, nullable=True)     # cropped sub-image path
    source_url    = Column(String, nullable=True)     # original image url
    analysis_text = Column(Text, nullable=True)       # extracted description
    created_at    = Column(String, nullable=False, default="")
    tags = relationship("Tag", secondary=asset_tags, lazy="selectin")

    # --- v2.0 扩展字段 ---
    parse_result  = Column(Text, nullable=True)        # 完整解析 JSON（15 模块 Schema v2.0）
    genre         = Column(String, nullable=True, index=True)  # anime/portrait/landscape/...
    tenant_id     = Column(String, nullable=True, index=True)
    storage_path  = Column(String, nullable=True)       # 体裁目录中的相对路径
    version_seq   = Column(Integer, nullable=True)       # 序列号
    version_num   = Column(Integer, nullable=True, default=1)  # 版本号

    def get_parse_result(self) -> dict | None:
        if self.parse_result:
            try:
                return json.loads(self.parse_result)
            except (json.JSONDecodeError, TypeError):
                return None
        return None

    def set_parse_result(self, data: dict):
        self.parse_result = json.dumps(data, ensure_ascii=False)


class PromptModule(Base):
    __tablename__ = "prompt_modules"
    id          = Column(Integer, primary_key=True, index=True)
    name        = Column(String, nullable=False)
    category    = Column(String, nullable=False, index=True)
    subcategory = Column(String, nullable=True, index=True)
    content     = Column(Text, nullable=False)
    tags        = Column(Text, nullable=False, default="[]")
    weight      = Column(Float, nullable=False, default=1.0)
    source_char = Column(String, nullable=True)
    image_url   = Column(String, nullable=True)
    created_at  = Column(String, nullable=False, default="")
    updated_at  = Column(String, nullable=False, default="")

class PromptTemplate(Base):
    __tablename__ = "prompt_templates"
    id          = Column(Integer, primary_key=True, index=True)
    name        = Column(String, nullable=False)
    preview_url = Column(String, nullable=True)
    modules     = Column(Text, nullable=False, default="[]")
    positive    = Column(Text, nullable=False)
    negative    = Column(Text, nullable=False)
    module_ids  = Column(Text, nullable=True)
    created_at  = Column(String, nullable=False, default="")

class ImageRecord(Base):
    __tablename__ = "image_records"
    id           = Column(Integer, primary_key=True, index=True)
    filename     = Column(String, nullable=False)
    original_name = Column(String, nullable=True)
    analysis     = Column(Text, nullable=False, default="{}")
    analysis_mode = Column(String, nullable=True, default="portrait")  # portrait / design
    full_prompt  = Column(Text, nullable=True)
    image_url    = Column(String, nullable=True)
    thumbnail_url = Column(String, nullable=True)
    created_at   = Column(String, nullable=False, default="")
    tags = relationship("Tag", secondary=image_tags, lazy="selectin")
    assets = relationship("Asset", backref="image_record", lazy="selectin")

    # --- v2.0 扩展字段 ---
    parse_result = Column(Text, nullable=True)   # 解析预留存（分析后转给 Asset）
    genre        = Column(String, nullable=True)


class ReferenceLink(Base):
    """参考图关联：AI 资产 → 参考图 N:M"""
    __tablename__ = "reference_links"
    id           = Column(Integer, primary_key=True, index=True)
    asset_id     = Column(Integer, ForeignKey("assets.id"), nullable=True)
    ref_asset_id = Column(Integer, ForeignKey("assets.id"), nullable=True)
    ref_type     = Column(String, nullable=True)   # style/composition/lighting/color/character/scene
    description  = Column(Text, nullable=True)


class StorageIndex(Base):
    """存储索引缓存（对应 YAML 规范的 _system/index.json）"""
    __tablename__ = "storage_index"
    id            = Column(Integer, primary_key=True, index=True)
    asset_id      = Column(Integer, ForeignKey("assets.id"))
    tenant_id     = Column(String, nullable=True, index=True)
    genre         = Column(String, nullable=True)
    category      = Column(String, nullable=True)
    storage_path  = Column(String, nullable=True, unique=True)
    style_primary = Column(String, nullable=True)
    rating        = Column(Integer, nullable=True)
    created_at    = Column(String, nullable=True)


class CharacterCard(Base):
    """角色卡：从 Asset.parse_result 提取的人物资产"""
    __tablename__ = "character_cards"
    id            = Column(Integer, primary_key=True, index=True)
    asset_id      = Column(Integer, ForeignKey("assets.id"), nullable=True)
    name          = Column(String, nullable=False)
    image_url     = Column(String, nullable=True)
    features_text = Column(Text, nullable=True)   # 人设简介特征（面部/穿搭/人设）
    gen_prompt    = Column(Text, nullable=True)    # 专属生图提示词
    tags          = Column(Text, nullable=True, default="[]")  # JSON list
    created_at    = Column(String, nullable=False, default="")

    asset = relationship("Asset", backref="character_cards", lazy="selectin")

    def get_tags(self) -> list:
        if self.tags:
            try: return json.loads(self.tags)
            except: return []
        return []

    def set_tags(self, tags_list: list):
        self.tags = json.dumps(tags_list, ensure_ascii=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
