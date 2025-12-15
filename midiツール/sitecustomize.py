# -*- coding: utf-8 -*-
"""
sitecustomize.py (Windows向け)
Pythonは起動時に sitecustomize を自動importします(存在する場合)。
ここで FFmpeg の DLL 置き場(ffmpeg\\bin)を DLL検索パスに追加して、
torchcodec / torchaudio / demucs が Windows で落ちる問題を回避します。

参照: torchaudio>=2.9 では音声読み込みに torchcodec を使う場合があり、
Windowsでは FFmpeg DLL の探索に os.add_dll_directory が必要になることがあります。
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path


def _add_dll_dir(p: Path) -> bool:
    try:
        p = Path(p)
        if not p.exists():
            return False
        if hasattr(os, "add_dll_directory"):
            os.add_dll_directory(str(p))
        os.environ["PATH"] = str(p) + os.pathsep + os.environ.get("PATH", "")
        return True
    except Exception:
        return False


def _find_ffmpeg_bin() -> Path | None:
    # 1) env var (FFMPEG_BIN or FFMPEG_DIR)
    for k in ("FFMPEG_BIN", "FFMPEG_DIR", "FFMPEG_DLL_DIR"):
        v = os.environ.get(k)
        if not v:
            continue
        pv = Path(v)
        if (pv / "ffmpeg.exe").exists():
            return pv
        if (pv / "bin" / "ffmpeg.exe").exists():
            return pv / "bin"

    here = Path(__file__).resolve().parent

    # 2) bundled: ./ffmpeg/bin
    p = here / "ffmpeg" / "bin"
    if (p / "ffmpeg.exe").exists():
        return p

    # 3) PATH: where/which ffmpeg
    ff = shutil.which("ffmpeg")
    if ff:
        return Path(ff).resolve().parent

    return None


p = _find_ffmpeg_bin()
if p:
    _add_dll_dir(p)
