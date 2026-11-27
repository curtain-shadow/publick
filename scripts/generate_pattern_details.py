# -*- coding: utf-8 -*-
"""为 174 条纹样生成展示文案（寓意 / 纹样故事 / 起源 / 应用场景 / 寓意标签）。

原 MySQL 库丢失导致这些字段为空，这里用 DeepSeek 补齐。
约束：只写传统纹样的通用文化常识，**不编造具体文物名、朝代、出土信息**——
拿不准的一律用概括表述，避免简历项目里出现假考据。
"""
from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(r"D:\软件工程\纹承堂\chinese_pattern_library (13)\chinese_pattern_library")
NAMES = ROOT / "data" / "pattern_names.json"
OUT = ROOT / "data" / "pattern_details.json"

env_path = Path(r"D:\profession\rag_kb\.env")
KEY = next((l.split("=", 1)[1].strip() for l in env_path.read_text(encoding="utf-8").splitlines()
            if l.startswith("DEEPSEEK_API_KEY=")), "")
if not KEY:
    sys.exit("未找到 DEEPSEEK_API_KEY")

TAGS = ["fu", "lu", "shou", "xi", "cai", "ji", "xiang", "ruyi"]

SYS = (
    "你是中国传统文化与纹样研究者。用户给出纹样名称列表，请为每个纹样写展示文案。\n"
    "严格要求：\n"
    "1. 只使用传统文化中的通用共识，**不要编造具体文物名称、年代、出土地点、馆藏信息**；\n"
    "2. 若某个纹样的确切起源说不清，就用概括表述（如「多见于明清以来的装饰工艺」）；\n"
    "3. 语言简洁、可用于网站展示，不要有「该纹样」这类空话开头；\n"
    f"4. meaning_tags 只能从这些值里选：{TAGS}，可多选，没有就给空数组。\n"
    "输出 JSON：{\"纹样名\": {\"meaning\": \"寓意，40字内\", \"story\": \"纹样故事，90字内\", "
    "\"origin\": \"起源，80字内\", \"application\": \"应用场景，60字内\", \"meaning_tags\": [\"fu\",\"ji\"]}}"
)


def ask(batch: list[str]) -> dict:
    body = json.dumps({
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": json.dumps(batch, ensure_ascii=False)},
        ],
        "temperature": 0.3,
        "response_format": {"type": "json_object"},
    }).encode()
    req = urllib.request.Request(
        "https://api.deepseek.com/chat/completions", data=body,
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        data = json.loads(r.read().decode())
    text = data["choices"][0]["message"]["content"].strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-z]*\n?|\n?```$", "", text).strip()
    return json.loads(text)


def main() -> None:
    names_map = json.loads(NAMES.read_text(encoding="utf-8"))
    names = sorted(set(names_map.values()))
    print(f"待生成 {len(names)} 个纹样")

    result: dict[str, dict] = {}
    if OUT.exists():
        result = json.loads(OUT.read_text(encoding="utf-8"))
        print(f"已有 {len(result)} 条，续跑")

    CHUNK = 20
    todo = [n for n in names if n not in result]
    for i in range(0, len(todo), CHUNK):
        batch = todo[i:i + CHUNK]
        try:
            got = ask(batch)
        except Exception as e:  # noqa: BLE001
            print(f"  批次失败（{e}），跳过 {len(batch)} 条")
            continue
        for name, d in got.items():
            if name not in batch:
                continue
            tags = [t for t in (d.get("meaning_tags") or []) if t in TAGS]
            result[name] = {
                "meaning": (d.get("meaning") or "").strip(),
                "story": (d.get("story") or "").strip(),
                "origin": (d.get("origin") or "").strip(),
                "application": (d.get("application") or "").strip(),
                "meaning_tags": ",".join(tags),
            }
        OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"  批次 {i//CHUNK + 1}: +{len(got)}，累计 {len(result)}/{len(names)}")

    print(f"完成 {len(result)}/{len(names)}，已写 {OUT}")


if __name__ == "__main__":
    main()
