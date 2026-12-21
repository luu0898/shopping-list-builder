#!/usr/bin/env python3
"""Build an interactive shopping-list HTML from a JSON spec and the bundled template.

Usage:
    python build_list.py <spec.json> <output.html>

spec.json format:
{
  "title": "食材采购清单",                 # required
  "subtitle": "买一样划一样 ...",          # optional
  "storage_key": "grocery_buy_list_v1",    # optional; unique localStorage key
  "categories": ["海鲜水产", "蔬菜", ...],  # optional; display order, "其他补充" appended if absent
  "add_placeholder": "补充要买的食材…",      # optional
  "add_unit": "斤",                        # optional; default unit for added items
  "footer": "状态仅保存在本机浏览器",         # optional
  "extra_html": "...",                     # optional raw HTML block (e.g. contact info)
  "items": [                               # required
    {"name": "虾", "qty": "1斤", "need": 1, "unit": "斤", "cat": "海鲜水产", "note": ""},
    {"name": "西红柿", "qty": "4个", "need": 4, "unit": "个", "cat": "蔬菜"}
  ]
}

Each item:
  name   (required) item name
  qty    (optional) display quantity text, defaults to "{need}{unit}"
  need   (optional) number of units to buy, default 1 (>1 enables partial-purchase choices)
  unit   (optional) unit label, default "件"
  cat    (optional) category name, defaults to "其他补充"
  note   (optional) extra note shown under the name
"""

import json
import os
import re
import sys


def build(spec_path, output_path):
    here = os.path.dirname(os.path.abspath(__file__))
    template_path = os.path.join(here, "..", "assets", "template.html")
    with open(template_path, "r", encoding="utf-8") as f:
        html = f.read()
    with open(spec_path, "r", encoding="utf-8") as f:
        spec = json.load(f)

    if "title" not in spec:
        raise ValueError("spec.json must contain 'title'")
    items = spec.get("items", [])
    if not isinstance(items, list):
        raise ValueError("'items' must be a list")

    # Normalize items: assign ids, fill defaults
    cats = list(spec.get("categories", []))
    normalized = []
    for i, it in enumerate(items):
        need = it.get("need", 1)
        try:
            need = int(need)
        except (ValueError, TypeError):
            need = 1
        if need < 1:
            need = 1
        unit = it.get("unit", "件") or "件"
        cat = it.get("cat") or (cats[-1] if cats else "其他补充")
        normalized.append({
            "id": it.get("id", "i%d" % (i + 1)),
            "name": it.get("name", ""),
            "qty": it.get("qty", "%s%s" % (need, unit)),
            "need": need,
            "unit": unit,
            "cat": cat,
            "note": it.get("note", ""),
        })
        if cat not in cats:
            cats.append(cat)
    if "其他补充" not in cats:
        cats.append("其他补充")

    # A stable, unique localStorage key per list unless explicitly provided
    storage_key = spec.get("storage_key") or ("shopping_list_" + re.sub(r"[^a-zA-Z0-9]", "", spec["title"])[:16] or "default")

    replacements = {
        "__TITLE__": spec["title"],
        "__SUBTITLE__": spec.get("subtitle", "买一样划一样 · 状态自动保存在本机"),
        "__STORAGE_KEY__": storage_key,
        "__ITEMS_JSON__": json.dumps(normalized, ensure_ascii=False),
        "__CATS_JSON__": json.dumps(cats, ensure_ascii=False),
        "__ADD_PLACEHOLDER__": spec.get("add_placeholder", "补充要买的物品…"),
        "__ADD_UNIT__": spec.get("add_unit", "件"),
        "__FOOTER__": spec.get("footer", "状态仅保存在本机浏览器，换设备不会同步"),
        "__EXTRA_HTML__": spec.get("extra_html", ""),
    }
    for key, value in replacements.items():
        html = html.replace(key, value)

    leftover = re.findall(r"__[A-Z_]+__", html)
    if leftover:
        raise ValueError("Unresolved template placeholders: %s" % sorted(set(leftover)))

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    print("OK: wrote %s (%d items, %d categories, key=%s)" % (output_path, len(normalized), len(cats), storage_key))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python build_list.py <spec.json> <output.html>", file=sys.stderr)
        sys.exit(2)
    build(sys.argv[1], sys.argv[2])
