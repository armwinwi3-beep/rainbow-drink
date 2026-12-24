"""จุดเข้าใช้งานของ Vercel: ทุก /api/* วิ่งมาที่ไฟล์นี้"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from server.app import app  # noqa: E402,F401
