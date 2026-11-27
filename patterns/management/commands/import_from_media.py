# -*- coding: utf-8 -*-
"""从 media 图片重建纹样记录（原 MySQL 库已不可达）。

名称来自 scripts/translate_pattern_names.py 的翻译结果；
分类按名称关键词做粗分（动物/植物/自然/吉祥/几何），用于首页浏览。
"""
from __future__ import annotations

import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from patterns.models import Pattern, PatternCategory

TMPL_CATS = [
    ("动物纹", "龙、凤、麒麟、狮、虎、马、鹿、鱼、鸟等"),
    ("植物纹", "花、莲、牡丹、菊、梅、兰、竹、松等"),
    ("自然与器物纹", "云、水、雷、日、月、宝器、八宝、八吉祥等"),
    ("吉祥文字纹", "福、寿、喜、禄、吉、祥、如意等"),
    ("几何与其他", "回纹、万字、龟背、其他组合纹样"),
]

RULES = [
    ("动物纹", ["龙", "鳳", "凤", "麒麟", "狮", "虎", "马", "馬", "鹿", "羊", "鱼", "魚", "鸟", "鳥",
              "鹤", "龜", "龟", "蝠", "蝴蝶", "鸳鸯", "孔雀", "象", "牛", "兔", "猴", "鸡", "鸡"]),
    ("植物纹", ["花", "莲", "蓮", "牡丹", "菊", "梅", "兰", "蘭", "竹", "松", "叶", "葉", "果", "葫芦",
              "葡萄", "石榴", "桃", "草", "柳", "桂"]),
    ("自然与器物纹", ["云", "雲", "水", "雷", "日", "月", "星", "山", "海", "八宝", "八吉祥", "宝",
                  "寶", "如意", "钱", "錢", "锭", "燈", "灯", "鼎", "钟", "鐘"]),
    ("吉祥文字纹", ["福", "寿", "壽", "喜", "禄", "祿", "吉", "祥", "囍", "卍", "万字"]),
]


def classify(name: str) -> str:
    for cat, kws in RULES:
        if any(k in name for k in kws):
            return cat
    return "几何与其他"


class Command(BaseCommand):
    help = "从 media 图片重建纹样数据"

    def add_arguments(self, parser):
        parser.add_argument("--clear", action="store_true", help="先清空已有纹样")

    def handle(self, *args, **opts):
        root = Path(settings.BASE_DIR)
        names = json.loads((root / "data" / "pattern_names.json").read_text(encoding="utf-8"))
        media = Path(settings.MEDIA_ROOT)
        hd = sorted(p.stem for p in (media / "images" / "hd").glob("*.jpg"))

        if opts["clear"]:
            n, _ = Pattern.objects.all().delete()
            self.stdout.write(f"已清空 {n} 条旧记录")

        cats = {}
        for cname, cdesc in TMPL_CATS:
            obj, _ = PatternCategory.objects.get_or_create(name=cname, defaults={"description": cdesc})
            cats[cname] = obj

        created = 0
        for stem in hd:
            cname = classify(names.get(stem, stem))
            Pattern.objects.update_or_create(
                pinyin=stem,
                defaults={
                    "name": names.get(stem, stem),
                    "category": cats[cname],
                    "thumbnail": f"images/thumb/{stem}.jpg",
                    "image_hd": f"images/hd/{stem}.jpg",
                    "is_recommended": created < 8,
                    "status": True,
                },
            )
            created += 1

        self.stdout.write(self.style.SUCCESS(
            f"导入完成：{created} 条纹样，{len(cats)} 个分类"))
