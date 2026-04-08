"""
浮动「录音转写」小窗：扬声器环回 + 本地 Whisper 转写（效果接近常见语音助手悬浮条）。

依赖:
  pip install PyQt5 soundcard numpy
  pip install faster-whisper
  # 或 pywhispercpp + ggml（与 microphone2 相同）

运行:
  python transcription_widget.py

与 microphone2 共用环境变量（MIC2_ENGINE、WHISPER_GGML_PATH、MIC_WINDOW_SEC 等）。
默认 WHISPER_LANGUAGE=en：按英文转写原文；设为 auto 则自动识别语种。

分段模式（默认开）：攒一小段音频 → 识别（可选翻译）→ 再录下一段，像「实时」一句句出字。
  MIC_SEGMENT_MODE=0 关闭，恢复滑窗连续转写。
  MIC_SEGMENT_VAD=1 静音切段；=0 则每 MIC_SEGMENT_FIXED_SEC 秒切一段。
  MIC_SEGMENT_TRANSLATE=1 每段后英译中（deep-translator）。

提速：小模型、WHISPER_N_THREADS；CPU 上 medium 很慢。
"""
from __future__ import annotations

import html
import os
import sys
import threading
import time
from collections import deque
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Deque, List, Optional

# import mic2 前生效
os.environ.setdefault("MIC_SEGMENT_MODE", "1")
os.environ.setdefault("MIC_SEGMENT_TRANSLATE", "1")
os.environ.setdefault("MIC_SEGMENT_VAD", "1")
os.environ.setdefault("MIC_SEGMENT_MAX_SEC", "7")
os.environ.setdefault("MIC_SEGMENT_MIN_SEC", "0.35")
os.environ.setdefault("MIC_VAD_END_SEC", "0.55")
os.environ.setdefault("MIC_SEGMENT_FIXED_SEC", "3")
os.environ.setdefault("MIC_WINDOW_SEC", "3")
os.environ.setdefault("MIC_HOP_SEC", "0.75")

import numpy as np
import soundcard as sc
from PyQt5.QtCore import QPoint, Qt, QThread, QTimer, pyqtSignal
from PyQt5.QtGui import QBrush, QColor, QPainter, QPen
from PyQt5.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

# 与 microphone2 同目录，保证可 import
_WINDOW_DIR = os.path.dirname(os.path.abspath(__file__))
if _WINDOW_DIR not in sys.path:
    sys.path.insert(0, _WINDOW_DIR)

import microphone2 as mic2  # noqa: E402

SAMPLE_RATE = mic2.SAMPLE_RATE
WINDOW_SEC = mic2.WINDOW_SEC
HOP_SEC = mic2.HOP_SEC
READ_CHUNK_SEC = mic2.READ_CHUNK_SEC


def _env_bool(key: str, default: bool = False) -> bool:
    v = os.environ.get(key, str(int(default))).strip().lower()
    return v in ("1", "true", "yes", "on")


class TranscriptionWorker(QThread):
    """环回采集；滑窗模式或分段模式（攒段 → 识别 → 下一段）。"""

    model_loaded = pyqtSignal()
    waveform = pyqtSignal(list)
    transcript = pyqtSignal(str, str)
    segment_ready = pyqtSignal(str, str)
    failed = pyqtSignal(str)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._running = True
        self._paused = False
        self.backend: Optional[mic2.ASRBackend] = None
        self._translator = None
        self._rms_window: Deque[float] = deque(maxlen=48)
        self._buf_lock = threading.Lock()
        self._asr_future: Optional[Future] = None
        self.segment_mode = _env_bool("MIC_SEGMENT_MODE", True)

    def set_paused(self, on: bool) -> None:
        self._paused = on

    def is_paused(self) -> bool:
        return self._paused

    def stop(self) -> None:
        self._running = False

    def _transcribe_snapshot(self, audio: np.ndarray):
        assert self.backend is not None
        return self.backend.transcribe_natural(audio)

    def _process_segment(self, audio: np.ndarray) -> tuple[str, str]:
        assert self.backend is not None
        text, _ = self.backend.transcribe_natural(audio)
        text = (text or "").strip()
        zh = ""
        if self._translator and text:
            zh = mic2.en_to_zh(self._translator, text)
        return text, zh

    def run(self) -> None:
        try:
            self.backend = mic2._select_backend()
            if _env_bool("MIC_SEGMENT_TRANSLATE", True) and self.segment_mode:
                self._translator = mic2._make_translator()
        except Exception as e:
            self.failed.emit(str(e))
            return
        self.model_loaded.emit()

        if self.segment_mode:
            self._run_segment_loop()
        else:
            self._run_sliding_loop()

    def _run_sliding_loop(self) -> None:
        window_n = int(SAMPLE_RATE * WINDOW_SEC)
        hop_n = int(SAMPLE_RATE * HOP_SEC)
        read_n = max(1, int(SAMPLE_RATE * READ_CHUNK_SEC))
        buf_max = int(
            SAMPLE_RATE * WINDOW_SEC * float(os.environ.get("MIC_BUF_MAX_MULT", "4"))
        )

        buf = np.zeros(0, dtype=np.float32)
        last_full = ""
        committed = ""

        speaker = sc.default_speaker()
        executor = ThreadPoolExecutor(max_workers=1)
        try:
            with sc.get_microphone(id=speaker.id, include_loopback=True).recorder(
                samplerate=SAMPLE_RATE, channels=1
            ) as mic:
                while self._running:
                    chunk = mic.record(numframes=read_n)
                    mono = np.asarray(chunk[:, 0], dtype=np.float32)
                    rms = float(np.sqrt(np.mean(mono**2) + 1e-12))
                    self._rms_window.append(min(1.0, rms * 8.0))
                    self.waveform.emit(list(self._rms_window))

                    if self._pending_asr_done():
                        try:
                            full_text, _lang = self._asr_future.result()
                            inc, last_full = mic2.incremental_text(last_full, full_text)
                            if inc:
                                committed = (committed + " " + inc).strip()
                            c = committed.strip()
                            ft = full_text.strip()
                            draft = (
                                ft[len(c) :].strip() if ft.startswith(c) else ft
                            )
                            self.transcript.emit(committed, draft)
                        except Exception as e:
                            self.failed.emit(str(e))
                        finally:
                            with self._buf_lock:
                                buf = buf[hop_n:]
                            self._asr_future = None

                    if self._paused:
                        time.sleep(0.02)
                        continue

                    with self._buf_lock:
                        buf = np.concatenate([buf, mono])
                        if len(buf) > buf_max:
                            buf = buf[-buf_max:]
                        can_start = (
                            self._asr_future is None and len(buf) >= window_n
                        )
                        snap = buf[:window_n].copy() if can_start else None
                        if can_start:
                            self._asr_future = executor.submit(
                                self._transcribe_snapshot, snap
                            )
        except Exception as e:
            self.failed.emit(str(e))
        finally:
            executor.shutdown(wait=False)

    def _run_segment_loop(self) -> None:
        read_n = max(1, int(SAMPLE_RATE * READ_CHUNK_SEC))
        use_vad = _env_bool("MIC_SEGMENT_VAD", True)
        max_seg = int(
            SAMPLE_RATE * float(os.environ.get("MIC_SEGMENT_MAX_SEC", "7"))
        )
        min_seg = int(
            SAMPLE_RATE * float(os.environ.get("MIC_SEGMENT_MIN_SEC", "0.35"))
        )
        silence_end = int(
            SAMPLE_RATE * float(os.environ.get("MIC_VAD_END_SEC", "0.55"))
        )
        fixed_n = int(
            SAMPLE_RATE * float(os.environ.get("MIC_SEGMENT_FIXED_SEC", "3"))
        )
        silence_rms = float(os.environ.get("MIC_VAD_SILENCE_RMS", "0.012"))
        speech_rms = float(os.environ.get("MIC_VAD_SPEECH_RMS", "0.028"))

        seg_buf = np.zeros(0, dtype=np.float32)
        had_speech = False
        silent_acc = 0
        asr_queue: deque = deque()

        speaker = sc.default_speaker()
        executor = ThreadPoolExecutor(max_workers=1)
        try:
            with sc.get_microphone(id=speaker.id, include_loopback=True).recorder(
                samplerate=SAMPLE_RATE, channels=1
            ) as mic:
                while self._running:
                    chunk = mic.record(numframes=read_n)
                    mono = np.asarray(chunk[:, 0], dtype=np.float32)
                    rms = float(np.sqrt(np.mean(mono**2) + 1e-12))
                    self._rms_window.append(min(1.0, rms * 8.0))
                    self.waveform.emit(list(self._rms_window))

                    if self._pending_asr_done():
                        try:
                            en, zh = self._asr_future.result()
                            if en:
                                self.segment_ready.emit(en, zh)
                        except Exception as e:
                            self.failed.emit(str(e))
                        finally:
                            self._asr_future = None

                    if self._asr_future is None and asr_queue:
                        self._asr_future = executor.submit(
                            self._process_segment, asr_queue.popleft()
                        )

                    if self._paused:
                        time.sleep(0.02)
                        continue

                    seg_buf = np.concatenate([seg_buf, mono])

                    def flush_segment() -> None:
                        nonlocal seg_buf, had_speech, silent_acc
                        if len(seg_buf) < min_seg:
                            seg_buf = np.zeros(0, dtype=np.float32)
                            had_speech = False
                            silent_acc = 0
                            return
                        asr_queue.append(seg_buf.copy())
                        seg_buf = np.zeros(0, dtype=np.float32)
                        had_speech = False
                        silent_acc = 0

                    if use_vad:
                        if rms >= speech_rms:
                            had_speech = True
                            silent_acc = 0
                        elif had_speech and rms < silence_rms:
                            silent_acc += len(mono)
                        else:
                            silent_acc = 0

                        if had_speech and silent_acc >= silence_end:
                            flush_segment()
                        elif len(seg_buf) >= max_seg:
                            take = seg_buf[:max_seg].copy()
                            asr_queue.append(take)
                            seg_buf = seg_buf[max_seg:]
                            had_speech = len(seg_buf) > 0 and (
                                float(np.sqrt(np.mean(seg_buf**2) + 1e-12))
                                >= speech_rms
                            )
                            silent_acc = 0
                    else:
                        if len(seg_buf) >= fixed_n:
                            asr_queue.append(seg_buf[:fixed_n].copy())
                            seg_buf = seg_buf[fixed_n:]
        except Exception as e:
            self.failed.emit(str(e))
        finally:
            executor.shutdown(wait=False)

    def _pending_asr_done(self) -> bool:
        return self._asr_future is not None and self._asr_future.done()


class WaveBarWidget(QWidget):
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(36)
        self.levels: List[float] = [0.05] * 32

    def set_levels(self, levels: List[float]) -> None:
        if not levels:
            return
        self.levels = levels[-32:]
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        n = len(self.levels)
        if n == 0:
            return
        gap = 2
        bar_w = max(2, (w - (n - 1) * gap) // n)
        color = QColor("#2196F3")
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(color))
        for i, lv in enumerate(self.levels):
            bh = max(3, int((h - 4) * min(1.0, lv)))
            x = i * (bar_w + gap)
            y = h - 2 - bh
            painter.drawRoundedRect(x, y, bar_w, bh, 2, 2)


class TitleBar(QWidget):
    """可拖动标题栏。"""

    def __init__(self, parent_window: QWidget, title: str = "录音转写中...") -> None:
        super().__init__(parent_window)
        self._win = parent_window
        self._drag: Optional[QPoint] = None
        self.setFixedHeight(40)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 8, 0)
        self.label = QLabel(title)
        self.label.setStyleSheet("color:#1976D2;font-size:14px;font-weight:500;")
        layout.addWidget(self.label)
        layout.addStretch()
        self.pin_btn = QPushButton("▣")
        self.pin_btn.setFixedSize(28, 28)
        self.pin_btn.setToolTip("置顶")
        self.pin_btn.setStyleSheet(
            "QPushButton{border:none;color:#1976D2;font-size:14px;}QPushButton:hover{background:#E3F2FD;border-radius:6px;}"
        )
        self.close_btn = QPushButton("✕")
        self.close_btn.setFixedSize(28, 28)
        self.close_btn.setStyleSheet(
            "QPushButton{border:none;color:#757575;font-size:14px;}QPushButton:hover{background:#FFEBEE;border-radius:6px;color:#C62828;}"
        )
        layout.addWidget(self.pin_btn)
        layout.addWidget(self.close_btn)

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            self._drag = e.globalPos() - self._win.frameGeometry().topLeft()
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e) -> None:
        if self._drag and e.buttons() & Qt.LeftButton:
            self._win.move(e.globalPos() - self._drag)
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e) -> None:
        self._drag = None
        super().mouseReleaseEvent(e)


class TranscriptionFloatingWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._always_on_top = True
        self._committed_text = ""
        self._segment_blocks: List[tuple[str, str]] = []
        self._segment_mode = _env_bool("MIC_SEGMENT_MODE", True)
        self._elapsed_sec = 0
        self._timer_on = True

        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.setFixedSize(340, 420)
        self.setStyleSheet(
            """
            TranscriptionFloatingWindow { background: #FFFFFF; border-radius: 14px; }
            QTextBrowser { border: none; background: transparent; }
            """
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.title_bar = TitleBar(
            self,
            "分段转写中…" if self._segment_mode else "录音转写中...",
        )
        self.title_bar.close_btn.clicked.connect(self.close)
        self.title_bar.pin_btn.clicked.connect(self._toggle_pin)
        root.addWidget(self.title_bar)

        body = QWidget()
        body.setStyleSheet("background:#FFFFFF;")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(12, 4, 12, 8)

        self.text_view = QTextBrowser()
        self.text_view.setReadOnly(True)
        self.text_view.setPlaceholderText("正在连接环回音频并加载模型…")
        self.text_view.setMinimumHeight(220)
        self.text_view.setStyleSheet("font-size:14px;")
        bl.addWidget(self.text_view, 1)

        bottom = QHBoxLayout()
        self.time_lbl = QLabel("00:00")
        self.time_lbl.setStyleSheet("color:#1976D2;font-size:15px;font-weight:600;")
        self.wave = WaveBarWidget()
        self.wave.setMinimumWidth(160)

        self.pause_btn = QPushButton("⏸")
        self.pause_btn.setFixedSize(36, 32)
        self.pause_btn.setToolTip("暂停转写")
        self.pause_btn.setStyleSheet(
            "QPushButton{border:none;color:#1976D2;font-size:16px;}QPushButton:hover{background:#E3F2FD;border-radius:8px;}"
        )
        self.done_btn = QPushButton("✓")
        self.done_btn.setFixedSize(36, 32)
        self.done_btn.setToolTip("保存转写并停止")
        self.done_btn.setStyleSheet(
            "QPushButton{border:none;color:#1976D2;font-size:18px;font-weight:bold;}QPushButton:hover{background:#E3F2FD;border-radius:8px;}"
        )

        bottom.addWidget(self.time_lbl)
        bottom.addWidget(self.wave, 1)
        bottom.addWidget(self.pause_btn)
        bottom.addWidget(self.done_btn)
        bl.addLayout(bottom)
        root.addWidget(body)

        self.worker = TranscriptionWorker(self)
        self.worker.model_loaded.connect(self._on_model_loaded)
        self.worker.waveform.connect(self.wave.set_levels)
        self.worker.transcript.connect(self._on_transcript)
        self.worker.segment_ready.connect(self._on_segment)
        self.worker.failed.connect(self._on_failed)
        self.worker.finished.connect(self._on_worker_finished)

        self.pause_btn.clicked.connect(self._toggle_pause)
        self.done_btn.clicked.connect(self._save_and_stop)

        self._sec_timer = QTimer(self)
        self._sec_timer.timeout.connect(self._tick_clock)
        self._sec_timer.start(1000)

        self.worker.start()

    def _toggle_pin(self) -> None:
        self._always_on_top = not self._always_on_top
        flags = self.windowFlags()
        if self._always_on_top:
            flags |= Qt.WindowStaysOnTopHint
            self.title_bar.pin_btn.setStyleSheet(
                "QPushButton{border:none;color:#1976D2;font-size:14px;}QPushButton:hover{background:#E3F2FD;border-radius:6px;}"
            )
        else:
            flags &= ~Qt.WindowStaysOnTopHint
            self.title_bar.pin_btn.setStyleSheet(
                "QPushButton{border:none;color:#9E9E9E;font-size:14px;}QPushButton:hover{background:#F5F5F5;border-radius:6px;}"
            )
        self.setWindowFlags(flags | Qt.FramelessWindowHint | Qt.Tool)
        self.show()

    def _on_model_loaded(self) -> None:
        if self._segment_mode:
            self.text_view.setPlaceholderText(
                "分段模式：说话后短暂静音即识别本段；下方为中文翻译（可关 MIC_SEGMENT_TRANSLATE）。"
            )
        else:
            self.text_view.setPlaceholderText("聆听扬声器中…转写将显示在此处。")

    def _on_segment(self, en: str, zh: str) -> None:
        if not en:
            return
        self._segment_blocks.append((en, zh))
        parts: List[str] = []
        for e, z in self._segment_blocks:
            parts.append(
                f'<p style="color:#424242;margin:6px 0;">{html.escape(e)}</p>'
            )
            if z:
                parts.append(
                    f'<p style="color:#5C6BC0;margin:0 0 8px 12px;font-size:13px;">'
                    f"{html.escape(z)}</p>"
                )
        self.text_view.setHtml("".join(parts))
        sb = self.text_view.verticalScrollBar()
        sb.setValue(sb.maximum())
        self._committed_text = "\n\n".join(
            f"{e}\n{z}" if z else e for e, z in self._segment_blocks
        )

    def _on_transcript(self, committed: str, draft: str) -> None:
        self._committed_text = committed
        c = html.escape(committed)
        d = html.escape(draft)
        spacer = " " if c and d else ""
        self.text_view.setHtml(
            f'<div style="line-height:1.55;font-family:Segoe UI,Microsoft YaHei,sans-serif;">'
            f'<span style="color:#424242;">{c}</span>{spacer}'
            f'<span style="color:#BDBDBD;">{d}</span></div>'
        )
        sb = self.text_view.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _on_failed(self, msg: str) -> None:
        QMessageBox.critical(self, "转写错误", msg)
        self.text_view.setPlainText(f"错误: {msg}")

    def _on_worker_finished(self) -> None:
        pass

    def _tick_clock(self) -> None:
        if not self._timer_on:
            return
        if self.worker.is_paused():
            return
        self._elapsed_sec += 1
        m, s = divmod(self._elapsed_sec, 60)
        self.time_lbl.setText(f"{m:02d}:{s:02d}")

    def _toggle_pause(self) -> None:
        self.worker.set_paused(not self.worker.is_paused())
        if self.worker.is_paused():
            self.pause_btn.setText("▶")
            self.pause_btn.setToolTip("继续转写")
            self.title_bar.label.setText("已暂停")
        else:
            self.pause_btn.setText("⏸")
            self.pause_btn.setToolTip("暂停转写")
            self.title_bar.label.setText(
                "分段转写中…" if self._segment_mode else "录音转写中..."
            )

    def _save_and_stop(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "保存转写", os.path.expanduser("~/transcript.txt"), "文本 (*.txt)"
        )
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(self._committed_text)
            except OSError as e:
                QMessageBox.warning(self, "保存失败", str(e))
                return
        self.worker.stop()
        self.worker.wait(8000)
        self.close()

    def closeEvent(self, event) -> None:
        self.worker.stop()
        self.worker.wait(8000)
        self._sec_timer.stop()
        super().closeEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor("#E0E0E0"), 1))
        painter.setBrush(QBrush(QColor("#FFFFFF")))
        painter.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 12, 12)


def main() -> None:
    os.environ.setdefault("QT_AUTO_SCREEN_SCALE_FACTOR", "1")
    app = QApplication(sys.argv)
    w = TranscriptionFloatingWindow()
    w.move(80, 80)
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
