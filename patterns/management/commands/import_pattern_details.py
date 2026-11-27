# -*- coding: utf-8 -*-
"""把 data/pattern_details.json 里的文案回填到纹样记录。

幂等：按名称匹配、只更新文案字段，可重复执行（Render 每次构建都会跑）。
"""
from __future__ import annotations

import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from patterns.models import Pattern

FIELDS = ("meaning", "story", "origin", "application", "meaning_tags")


class Command(BaseCommand):
    help = "从 data/pattern_details.json 回填纹样文案"

    def handle(self, *args, **opts):
        path = Path(settings.BASE_DIR) / "data" / "pattern_details.json"
        if not path.exists():
            self.stdout.write(self.style.WARNING(f"未找到 {path}，跳过"))
            return
        details = json.loads(path.read_text(encoding="utf-8"))

        updated = missing = 0
        for p in Pattern.objects.all():
            d = details.get(p.name)
            if not d:
                missing += 1
                continue
            for f in FIELDS:
                setattr(p, f, d.get(f, "") or "")
            p.save(update_fields=list(FIELDS) + ["updated_at"])
            updated += 1

        self.stdout.write(self.style.SUCCESS(
            f"文案回填完成：更新 {updated} 条，未匹配 {missing} 条（共 {Pattern.objects.count()}）"))
