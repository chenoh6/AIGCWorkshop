import json

with open(r"c:\Users\GWEI\Desktop\project_AI_Animate (1)\all_modules.json", "r", encoding="utf-8") as f:
    raw = json.load(f)

items = raw["data"]["items"]

# Organize by category
categories = {
    "styles": {"name": "风格质感", "type": "单选", "description": "整体画面风格"},
    "characters": {"name": "主体人物", "type": "单选", "description": "人物特征"},
    "expressions": {"name": "人物表情", "type": "单选", "description": "面部表情"},
    "clothing": {"name": "穿搭配饰", "type": "多选", "description": "服装、鞋袜、配饰等"},
    "details": {"name": "细节质感", "type": "多选", "description": "皮肤、纹身、发丝等细节"},
    "props": {"name": "道具物品", "type": "单选", "description": "手持或场景道具"},
    "poses": {"name": "动作姿态", "type": "单选", "description": "人物姿势"},
    "composition": {"name": "构图空间", "type": "多选", "description": "拍摄角度、镜头、空间关系"},
    "scenes": {"name": "场景环境", "type": "单选", "description": "背景环境"},
    "lighting": {"name": "光影色调", "type": "单选", "description": "光照效果"},
}

output = []
for cat_key, cat_info in categories.items():
    cat_items = [i for i in items if i["category"] == cat_key]

    # Group by subcategory if exists
    sub_groups = {}
    for i in cat_items:
        sub = i.get("subcategory") or "__main__"
        if sub not in sub_groups:
            sub_groups[sub] = []
        sub_groups[sub].append({
            "id": i["id"],
            "name": i["name"],
            "content": i["content"],
            "tags": i.get("tags", []),
            "weight": i.get("weight", 1.0)
        })

    entry = {
        "category": cat_key,
        "label": cat_info["name"],
        "type": cat_info["type"],
        "description": cat_info["description"],
        "options": []
    }

    # If has subcategories, use them
    if len(sub_groups) > 1 or "__main__" not in sub_groups:
        for sub_key in sorted(sub_groups.keys()):
            if sub_key == "__main__":
                entry["options"] = sub_groups[sub_key]
            else:
                entry["options"].append({
                    "subcategory": sub_key,
                    "items": sub_groups[sub_key]
                })
    else:
        entry["options"] = sub_groups["__main__"]

    output.append(entry)

result = {
    "version": "1.0",
    "description": "AIGC 提示词素材库 - 图片解析模板",
    "usage": "对图片进行解析时，按10个分类逐项提取对应的prompt标签",
    "categories": output
}

# Write pretty JSON
with open(r"c:\Users\GWEI\Desktop\project_AI_Animate (1)\prompt_library_template.json", "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

print(f"Done! {sum(len(c['options']) for c in output if c['category'] in categories)} items across {len(output)} categories")
for c in output:
    count = len(c["options"])
    print(f"  {c['label']:10s} ({c['category']:15s}) : {count} entries")
