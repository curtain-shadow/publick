# -*- coding: utf-8 -*-
"""把 media/images/hd 里的拼音文件名翻成中文纹样名，供重建数据库使用。

背景：原 MySQL 库在已下线的机器上，数据无法导出；但 174 组图片还在，
文件名是纹样名的拼音（baguawen.jpg / anbaxianwen.jpg）。用 DeepSeek 反推中文名，
再按图片重建 Pattern 记录。
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(r"D:\软件工程\纹承堂\chinese_pattern_library (13)\chinese_pattern_library")
HD = ROOT / "media" / "images" / "hd"
OUT = ROOT / "data" / "pattern_names.json"

# 从 RAG 项目的 .env 读 key（同一台机器，不落盘到本项目）
env_path = Path(r"D:\profession\rag_kb\.env")
KEY = ""
for line in env_path.read_text(encoding="utf-8").splitlines():
    if line.startswith("DEEPSEEK_API_KEY="):
        KEY = line.split("=", 1)[1].strip()
if not KEY:
    sys.exit("未找到 DEEPSEEK_API_KEY")

stems = sorted(p.stem for p in HD.glob("*.jpg"))
print(f"待翻译 {len(stems)} 个")

SYS = (
    "你是中国传统文化纹样专家。用户给出一批纹样名称的拼音（可能不带声调、空格粘连），"
    "请给出对应的中文名称。常见规律：wen 结尾通常是「纹」，如 baguawen=八卦纹；"
    "若拼音对应知名纹样（如 anbaxianwen=暗八仙纹、baitouwengwen=白头翁纹），直接给出标准名称；"
    "无法确定时给出最可能的中文写法，不要编造含义。"
    "只输出 JSON 对象，键是原拼音，值是中文名称，不要任何解释。"
)

CHUNK = 60
result: dict[str, str] = {}
for i in range(0, len(stems), CHUNK):
    batch = stems[i:i + CHUNK]
    body = json.dumps({
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": json.dumps(batch, ensure_ascii=False)},
        ],
        "temperature": 0,
        "response_format": {"type": "json_object"},
    }).encode()
    req = urllib.request.Request(
        "https://api.deepseek.com/chat/completions", data=body,
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode())
    text = data["choices"][0]["message"]["content"].strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-z]*\n?|\n?```$", "", text).strip()
    got = json.loads(text)
    result.update({k: v for k, v in got.items() if k in batch})
    print(f"  批次 {i//CHUNK + 1}：得到 {len(got)} 条，累计 {len(result)}")

missing = [s for s in stems if s not in result]
if missing:
    print(f"缺失 {len(missing)} 个，回退为「拼音」占位：{missing[:5]}")
    for s in missing:
        result[s] = s

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"已写 {OUT}")
print("样例：", list(result.items())[:8])
