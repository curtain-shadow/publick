#!/usr/bin/env bash
# Render 构建脚本：装依赖 → 收集静态文件 → 建库 → 重建纹样 → 回填文案
set -e
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py import_from_media
python manage.py import_pattern_details
