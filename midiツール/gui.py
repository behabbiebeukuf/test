#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Game Song → MIDI (Simple Windows GUI) — v2

- v6: Fast / stable (DSP-based, mono-ish)
- v7: Polyphonic / heavier (Basic Pitch AI, chords possible)

Important:
- This GUI can be launched with any Python.
- The actual transcription is run by a mode-specific Python interpreter:
    .venv_v6\Scripts\python.exe  (if exists)
    .venv_v7\Scripts\python.exe  (if exists)

If you see "No module named 'librosa'":
- It means you didn't install dependencies for the Python that is running the script.
- Run setup_v6.bat (for v6) or setup_v7_py311.bat (for v7).
"""

from __future__ import annotations

import os
import sys
import threading
import subprocess
import queue
import shlex
from dataclasses import dataclass
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_DIR = Path(__file__).resolve().parent
V6_SCRIPT = APP_DIR / "v6" / "transcribe_v6.py"
V7_SCRIPT = APP_DIR / "v7" / "transcribe_v7_poly.py"

VENV_V6 = APP_DIR / ".venv_v6"
VENV_V7 = APP_DIR / ".venv_v7"


def _exists(p: Path) -> bool:
    try:
        return p.exists()
    except Exception:
        return False


def _venv_python(venv_dir: Path) -> Path:
    if sys.platform.startswith("win"):
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def _pick_python(mode: str) -> Path:
    mode = (mode or "").strip().lower()
    if mode == "v7":
        p = _venv_python(VENV_V7)
        if _exists(p):
            return p
    else:
        p = _venv_python(VENV_V6)
        if _exists(p):
            return p

    # Backward compatibility: old .venv
    legacy = _venv_python(APP_DIR / ".venv")
    if _exists(legacy):
        return legacy

    return Path(sys.executable)


def _preflight(python_exe: Path, mode: str) -> tuple[bool, str]:
    """Returns (ok, message)."""
    mode = (mode or "").strip().lower()
    checks = ["librosa", "pretty_midi"]
    if mode == "v7":
        checks.append("basic_pitch")

    for mod in checks:
        r = subprocess.run(
            [str(python_exe), "-c", f"import {mod}"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if r.returncode != 0:
            err = (r.stderr or r.stdout or "").strip()
            return False, f"Missing module: {mod}\n\nPython: {python_exe}\n\n{err}"

    # Warn if v7 is running on Python 3.12+ (TensorFlow/basic-pitch may not support)
    if mode == "v7":
        vr = subprocess.run(
            [str(python_exe), "-c", "import sys; print(sys.version_info[:2])"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        ver = (vr.stdout or "").strip()
        if "(3, 12" in ver or "(3, 13" in ver:
            return False, (
                "v7 is running on Python 3.12+ which often breaks TensorFlow/basic-pitch.\n\n"
                "Fix: install Python 3.11, then run setup_v7_py311.bat (it creates .venv_v7).\n\n"
                f"Detected: {ver}\nPython: {python_exe}"
            )

    return True, "OK"


@dataclass
class RunConfig:
    mode: str  # "v6" or "v7"
    input_path: str
    out_path: str
    stems_dir: str
    cache_stems: bool
    segment_start: str
    segment_end: str
    quant: str
    bpm: str

    # v6 options
    analysis_sr: str
    dyn_vel: bool
    legato: bool
    legato_gap: str
    snap_key_safe: bool
    key_conf_thresh: str
    snap_max: str
    refine2: bool
    analyze_bars: bool
    warp_iter: str
    drum_split: bool

    # v7 options
    basic_pitch_sens: str
    basic_pitch_frame: str
    beats_per_bar: str


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Game Song → MIDI (Simple GUI)")
        self.geometry("920x640")
        self.minsize(880, 560)

        self.proc: subprocess.Popen | None = None
        self.worker: threading.Thread | None = None
        self.log_q: queue.Queue[str] = queue.Queue()

        # --- Vars ---
        self.mode = tk.StringVar(value="v6")

        self.input_path = tk.StringVar(value="")
        self.out_path = tk.StringVar(value=str(APP_DIR / "out.mid"))
        self.stems_dir = tk.StringVar(value=str(APP_DIR / "stems"))
        self.cache_stems = tk.BooleanVar(value=True)

        self.segment_start = tk.StringVar(value="")
        self.segment_end = tk.StringVar(value="")

        self.quant = tk.StringVar(value="0.25")
        self.bpm = tk.StringVar(value="")

        # v6 vars
        self.analysis_sr = tk.StringVar(value="22050")
        self.dyn_vel = tk.BooleanVar(value=True)
        self.legato = tk.BooleanVar(value=True)
        self.legato_gap = tk.StringVar(value="0.12")
        self.snap_key_safe = tk.BooleanVar(value=True)
        self.key_conf_thresh = tk.StringVar(value="0.58")
        self.snap_max = tk.StringVar(value="1")
        self.refine2 = tk.BooleanVar(value=True)
        self.analyze_bars = tk.BooleanVar(value=True)
        self.warp_iter = tk.StringVar(value="2")
        self.drum_split = tk.BooleanVar(value=False)

        # v7 vars
        self.basic_pitch_sens = tk.StringVar(value="0.60")
        self.basic_pitch_frame = tk.StringVar(value="0.30")
        self.beats_per_bar = tk.StringVar(value="4")

        # --- UI ---
        self._build_ui()
        self.after(80, self._drain_log_queue)
        self._update_mode_ui()

    # ---------------- UI ----------------
    def _build_ui(self):
        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")

        # Mode
        mode_box = ttk.LabelFrame(top, text="Mode", padding=10)
        mode_box.pack(side="left", fill="y", padx=(0, 10))

        ttk.Radiobutton(mode_box, text="v6 (Fast / stable)", variable=self.mode, value="v6",
                        command=self._update_mode_ui).pack(anchor="w")
        ttk.Radiobutton(mode_box, text="v7 (Polyphonic / heavy)", variable=self.mode, value="v7",
                        command=self._update_mode_ui).pack(anchor="w")

        # Input / Output
        io = ttk.LabelFrame(top, text="Input / Output", padding=10)
        io.pack(side="left", fill="x", expand=True)

        row = ttk.Frame(io)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Input audio").pack(side="left")
        ttk.Entry(row, textvariable=self.input_path).pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(row, text="Browse...", command=self._browse_input).pack(side="left")

        row = ttk.Frame(io)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Output MIDI").pack(side="left")
        ttk.Entry(row, textvariable=self.out_path).pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(row, text="Save as...", command=self._browse_output).pack(side="left")

        # Common opts
        common = ttk.LabelFrame(self, text="Common options", padding=10)
        common.pack(fill="x", padx=10, pady=(0, 10))

        r = ttk.Frame(common)
        r.pack(fill="x", pady=2)
        ttk.Label(r, text="Stems dir").pack(side="left")
        ttk.Entry(r, textvariable=self.stems_dir, width=40).pack(side="left", padx=8)
        ttk.Checkbutton(r, text="cache_stems", variable=self.cache_stems).pack(side="left", padx=8)
        ttk.Button(r, text="Open stems folder", command=self._open_stems_folder).pack(side="left")

        r = ttk.Frame(common)
        r.pack(fill="x", pady=2)
        ttk.Label(r, text="Quant (beats)").pack(side="left")
        ttk.Combobox(r, textvariable=self.quant, values=["0.125", "0.25", "0.5", "1.0"], width=7, state="readonly").pack(side="left", padx=8)
        ttk.Label(r, text="BPM (blank=auto)").pack(side="left", padx=(12, 0))
        ttk.Entry(r, textvariable=self.bpm, width=10).pack(side="left", padx=8)

        r = ttk.Frame(common)
        r.pack(fill="x", pady=2)
        ttk.Label(r, text="Segment (sec) start").pack(side="left")
        ttk.Entry(r, textvariable=self.segment_start, width=8).pack(side="left", padx=8)
        ttk.Label(r, text="end").pack(side="left")
        ttk.Entry(r, textvariable=self.segment_end, width=8).pack(side="left", padx=8)
        ttk.Label(r, text="(blank = full)  Example: 0 30").pack(side="left", padx=8)

        # Mode-specific frames
        self.v6_box = ttk.LabelFrame(self, text="v6 options (recommended)", padding=10)
        self.v6_box.pack(fill="x", padx=10, pady=(0, 10))

        self.v7_box = ttk.LabelFrame(self, text="v7 options (polyphonic AI)", padding=10)
        self.v7_box.pack(fill="x", padx=10, pady=(0, 10))

        self._build_v6_options(self.v6_box)
        self._build_v7_options(self.v7_box)

        # Run controls
        ctl = ttk.Frame(self, padding=10)
        ctl.pack(fill="x")
        self.btn_run = ttk.Button(ctl, text="Run", command=self._on_run)
        self.btn_run.pack(side="left")
        self.btn_stop = ttk.Button(ctl, text="Stop", command=self._on_stop, state="disabled")
        self.btn_stop.pack(side="left", padx=8)
        ttk.Button(ctl, text="Open output folder", command=self._open_output_folder).pack(side="left", padx=8)

        # Log area
        log_box = ttk.LabelFrame(self, text="Log", padding=8)
        log_box.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.log = tk.Text(log_box, height=16, wrap="word")
        self.log.pack(side="left", fill="both", expand=True)
        sc = ttk.Scrollbar(log_box, orient="vertical", command=self.log.yview)
        sc.pack(side="right", fill="y")
        self.log.configure(yscrollcommand=sc.set)

        self._log_line("Ready. Pick a song and click Run.")
        self._log_line("Tip: run setup_v6.bat first (recommended).")

    def _build_v6_options(self, parent: ttk.LabelFrame):
        r = ttk.Frame(parent); r.pack(fill="x", pady=2)
        ttk.Label(r, text="analysis_sr").pack(side="left")
        ttk.Entry(r, textvariable=self.analysis_sr, width=8).pack(side="left", padx=8)
        ttk.Checkbutton(r, text="dyn_vel", variable=self.dyn_vel).pack(side="left", padx=8)
        ttk.Checkbutton(r, text="legato", variable=self.legato).pack(side="left", padx=8)
        ttk.Label(r, text="gap").pack(side="left")
        ttk.Entry(r, textvariable=self.legato_gap, width=6).pack(side="left", padx=6)

        r = ttk.Frame(parent); r.pack(fill="x", pady=2)
        ttk.Checkbutton(r, text="snap_key_safe", variable=self.snap_key_safe).pack(side="left")
        ttk.Label(r, text="conf_thresh").pack(side="left", padx=(12, 0))
        ttk.Entry(r, textvariable=self.key_conf_thresh, width=6).pack(side="left", padx=6)
        ttk.Label(r, text="snap_max").pack(side="left", padx=(12, 0))
        ttk.Entry(r, textvariable=self.snap_max, width=4).pack(side="left", padx=6)

        r = ttk.Frame(parent); r.pack(fill="x", pady=2)
        ttk.Checkbutton(r, text="refine2", variable=self.refine2).pack(side="left")
        ttk.Checkbutton(r, text="analyze_bars", variable=self.analyze_bars).pack(side="left", padx=12)
        ttk.Label(r, text="warp_iter").pack(side="left")
        ttk.Spinbox(r, from_=0, to=6, textvariable=self.warp_iter, width=5).pack(side="left", padx=6)
        ttk.Checkbutton(r, text="drum_split", variable=self.drum_split).pack(side="left", padx=12)

    def _build_v7_options(self, parent: ttk.LabelFrame):
        r = ttk.Frame(parent); r.pack(fill="x", pady=2)
        ttk.Label(r, text="basic_pitch_sens (0.3-0.8)").pack(side="left")
        ttk.Entry(r, textvariable=self.basic_pitch_sens, width=6).pack(side="left", padx=8)
        ttk.Label(r, text="basic_pitch_frame (0.1-0.5)").pack(side="left", padx=(12, 0))
        ttk.Entry(r, textvariable=self.basic_pitch_frame, width=6).pack(side="left", padx=8)

        r = ttk.Frame(parent); r.pack(fill="x", pady=2)
        ttk.Checkbutton(r, text="refine2", variable=self.refine2).pack(side="left")
        ttk.Label(r, text="warp_iter").pack(side="left", padx=(12, 0))
        ttk.Spinbox(r, from_=0, to=6, textvariable=self.warp_iter, width=5).pack(side="left", padx=8)
        ttk.Checkbutton(r, text="drum_split", variable=self.drum_split).pack(side="left", padx=12)

        r = ttk.Frame(parent); r.pack(fill="x", pady=2)
        ttk.Label(r, text="beats_per_bar").pack(side="left")
        ttk.Spinbox(r, from_=3, to=7, textvariable=self.beats_per_bar, width=5).pack(side="left", padx=8)

        hint = ttk.Label(parent, text="NOTE: v7 needs Python 3.11 + basic-pitch (TensorFlow). If it fails, use v6.")
        hint.pack(anchor="w", pady=(6, 0))

    def _update_mode_ui(self):
        m = self.mode.get().strip().lower()
        if m == "v7":
            self.v6_box.pack_forget()
            self.v7_box.pack(fill="x", padx=10, pady=(0, 10))
            self._log_line("Mode: v7 (polyphonic). Heavier but chords are possible.")
        else:
            self.v7_box.pack_forget()
            self.v6_box.pack(fill="x", padx=10, pady=(0, 10))
            self._log_line("Mode: v6 (fast/stable). Recommended first.")

    # ---------------- actions ----------------
    def _browse_input(self):
        fp = filedialog.askopenfilename(
            title="Select audio",
            filetypes=[
                ("Audio", "*.mp3 *.wav *.flac *.ogg *.m4a"),
                ("All files", "*.*"),
            ],
        )
        if fp:
            self.input_path.set(fp)
            base = Path(fp).stem
            self.out_path.set(str(APP_DIR / f"{base}_out.mid"))

    def _browse_output(self):
        fp = filedialog.asksaveasfilename(
            title="Save MIDI as",
            defaultextension=".mid",
            filetypes=[("MIDI", "*.mid"), ("All files", "*.*")],
        )
        if fp:
            self.out_path.set(fp)

    def _open_output_folder(self):
        out = Path(self.out_path.get().strip() or "")
        if not out:
            return
        folder = out.parent if out.suffix else out
        self._open_folder(folder)

    def _open_stems_folder(self):
        self._open_folder(Path(self.stems_dir.get().strip() or APP_DIR / "stems"))

    def _open_folder(self, folder: Path):
        folder = folder.resolve()
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        try:
            if sys.platform.startswith("win"):
                os.startfile(str(folder))  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.run(["open", str(folder)], check=False)
            else:
                subprocess.run(["xdg-open", str(folder)], check=False)
        except Exception as e:
            messagebox.showerror("Open folder failed", str(e))

    def _on_run(self):
        if self.proc is not None:
            messagebox.showinfo("Busy", "Already running.")
            return

        cfg = self._collect_config()
        if not cfg:
            return

        script = V7_SCRIPT if cfg.mode == "v7" else V6_SCRIPT
        if not _exists(script):
            messagebox.showerror("Missing script", f"Script not found:\n{script}")
            return

        py = _pick_python(cfg.mode)
        ok, msg = _preflight(py, cfg.mode)
        if not ok:
            # Give a clear next step
            if cfg.mode == "v7":
                hint = "\n\nNext step: run setup_v7_py311.bat (requires Python 3.11 installed)."
            else:
                hint = "\n\nNext step: run setup_v6.bat."
            messagebox.showerror("Dependencies missing", msg + hint)
            self._log_line("[ERROR] " + (msg.splitlines()[0] if msg else "Deps missing"))
            return

        cmd = self._build_cmd(cfg, script, py)
        self._log_line("")
        self._log_line("PYTHON:")
        self._log_line(f"  {py}")
        self._log_line("COMMAND:")
        self._log_line("  " + " ".join(shlex.quote(c) for c in cmd))
        self._log_line("")

        self.btn_run.configure(state="disabled")
        self.btn_stop.configure(state="normal")

        self.worker = threading.Thread(target=self._run_subprocess, args=(cmd,), daemon=True)
        self.worker.start()

    def _on_stop(self):
        if self.proc is None:
            return
        try:
            self._log_line("[!] Stopping...")
            self.proc.terminate()
        except Exception:
            pass

    def _collect_config(self) -> RunConfig | None:
        inp = self.input_path.get().strip()
        outp = self.out_path.get().strip()
        if not inp:
            messagebox.showwarning("Input missing", "Select an input audio file.")
            return None
        if not Path(inp).exists():
            messagebox.showwarning("Input missing", "Input file does not exist.")
            return None
        if not outp:
            messagebox.showwarning("Output missing", "Set an output MIDI file path.")
            return None

        return RunConfig(
            mode=self.mode.get().strip().lower(),
            input_path=inp,
            out_path=outp,
            stems_dir=self.stems_dir.get().strip() or "stems",
            cache_stems=bool(self.cache_stems.get()),
            segment_start=self.segment_start.get().strip(),
            segment_end=self.segment_end.get().strip(),
            quant=self.quant.get().strip(),
            bpm=self.bpm.get().strip(),

            analysis_sr=self.analysis_sr.get().strip(),
            dyn_vel=bool(self.dyn_vel.get()),
            legato=bool(self.legato.get()),
            legato_gap=self.legato_gap.get().strip(),
            snap_key_safe=bool(self.snap_key_safe.get()),
            key_conf_thresh=self.key_conf_thresh.get().strip(),
            snap_max=self.snap_max.get().strip(),
            refine2=bool(self.refine2.get()),
            analyze_bars=bool(self.analyze_bars.get()),
            warp_iter=self.warp_iter.get().strip(),
            drum_split=bool(self.drum_split.get()),

            basic_pitch_sens=self.basic_pitch_sens.get().strip(),
            basic_pitch_frame=self.basic_pitch_frame.get().strip(),
            beats_per_bar=self.beats_per_bar.get().strip(),
        )

    def _build_cmd(self, cfg: RunConfig, script: Path, python_exe: Path) -> list[str]:
        cmd = [str(python_exe), str(script), "--input", cfg.input_path, "--out", cfg.out_path]
        cmd += ["--stems_dir", cfg.stems_dir]
        if cfg.cache_stems:
            cmd += ["--cache_stems"]

        if cfg.quant:
            cmd += ["--quant", cfg.quant]
        if cfg.bpm:
            cmd += ["--bpm", cfg.bpm]
        if cfg.segment_start and cfg.segment_end:
            cmd += ["--segment", cfg.segment_start, cfg.segment_end]

        if cfg.mode == "v6":
            if cfg.analysis_sr:
                cmd += ["--analysis_sr", cfg.analysis_sr]
            if cfg.dyn_vel:
                cmd += ["--dyn_vel"]
            if cfg.legato:
                cmd += ["--legato"]
                if cfg.legato_gap:
                    cmd += ["--legato_gap", cfg.legato_gap]
            if cfg.snap_key_safe:
                cmd += ["--snap_key_safe"]
                if cfg.key_conf_thresh:
                    cmd += ["--key_conf_thresh", cfg.key_conf_thresh]
                if cfg.snap_max:
                    cmd += ["--snap_max", cfg.snap_max]
            if cfg.refine2:
                cmd += ["--refine2"]
            if cfg.analyze_bars:
                cmd += ["--analyze_bars"]
            if cfg.warp_iter:
                cmd += ["--warp_iter", cfg.warp_iter]
            if cfg.drum_split:
                cmd += ["--drum_split"]
        else:
            if cfg.basic_pitch_sens:
                cmd += ["--basic_pitch_sens", cfg.basic_pitch_sens]
            if cfg.basic_pitch_frame:
                cmd += ["--basic_pitch_frame", cfg.basic_pitch_frame]
            if cfg.refine2:
                cmd += ["--refine2"]
            if cfg.warp_iter:
                cmd += ["--warp_iter", cfg.warp_iter]
            if cfg.drum_split:
                cmd += ["--drum_split"]
            if cfg.beats_per_bar:
                cmd += ["--beats_per_bar", cfg.beats_per_bar]

        return cmd

    def _run_subprocess(self, cmd: list[str]):
        try:
            Path(self.out_path.get().strip()).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass

        try:
            self.proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True,
            )
            assert self.proc.stdout is not None
            for line in self.proc.stdout:
                self.log_q.put(line.rstrip("\n"))
            rc = self.proc.wait()
            self.log_q.put(f"[Done] exit code = {rc}")
        except FileNotFoundError as e:
            self.log_q.put(f"[ERROR] {e}")
        except Exception as e:
            self.log_q.put(f"[ERROR] {repr(e)}")
        finally:
            self.proc = None
            self.log_q.put("__GUI__ENABLE_RUN__")

    def _drain_log_queue(self):
        try:
            while True:
                msg = self.log_q.get_nowait()
                if msg == "__GUI__ENABLE_RUN__":
                    self.btn_run.configure(state="normal")
                    self.btn_stop.configure(state="disabled")
                    self._log_line("Ready.")
                    continue
                self._log_line(msg)
        except queue.Empty:
            pass
        self.after(80, self._drain_log_queue)

    def _log_line(self, s: str):
        self.log.insert("end", s + "\n")
        self.log.see("end")


def main():
    if not _exists(V6_SCRIPT):
        messagebox.showwarning("Missing files", f"v6 script not found: {V6_SCRIPT}")
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
