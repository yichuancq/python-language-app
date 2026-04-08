"""
实时：抓取电脑扬声器回放（loopback）→ 语音识别 → 翻译成中文。

主流技术栈（可单独使用其中一部分）：
  - 采集：WASAPI loopback（soundcard 封装）
  - 识别：OpenAI Whisper 本地推理；优先 faster-whisper（CTranslate2 + 可选 Silero VAD），否则回退 pywhispercpp + ggml
  - 翻译：deep-translator（MyMemory / Google）

依赖（按需安装）：
  pip install soundcard numpy deep-translator
  pip install faster-whisper          # 推荐：首次会下载模型
  # 回退时再装：pip install pywhispercpp

环境变量示例：
  set MIC2_ENGINE=faster              # faster | cpp | auto（默认 auto）
  set FASTER_WHISPER_MODEL=small      # tiny/base/small/medium/large-v3 等
  set WHISPER_GGML_PATH=D:\\path\\ggml-medium.bin
  set MIC_WINDOW_SEC=5
  set MIC_HOP_SEC=1
  set MIC_TRANSLATE_BACKEND=mymemory  # 或 google
  set WHISPER_N_THREADS=8             # pywhispercpp CPU 线程数（medium 在 CPU 上很慢，见模块注释）
  set WHISPER_LANGUAGE=en             # 默认按英文转写原文；auto 或空=自动识别语种
  set MIC_BUF_MAX_MULT=4              # transcription_widget：缓冲上限=窗口秒数×该系数，防推理极慢时撑爆内存
"""
from __future__ import annotations

import multiprocessing
import os
import sys
from abc import ABC, abstractmethod
from typing import Optional, Tuple


def _whisper_cpp_threads() -> int:
    raw = os.environ.get("WHISPER_N_THREADS")
    if raw is not None and raw.strip().isdigit():
        return max(1, int(raw.strip()))
    n = multiprocessing.cpu_count() or 4
    return max(4, min(16, n))


def _whisper_lang_faster() -> Optional[str]:
    """默认英语；None 表示自动识别。"""
    raw = os.environ.get("WHISPER_LANGUAGE", "en").strip()
    if raw.lower() in ("", "auto"):
        return None
    return raw


def _whisper_lang_cpp() -> str:
    """默认英语；空字符串表示自动识别（pywhispercpp 约定）。"""
    raw = os.environ.get("WHISPER_LANGUAGE", "en").strip()
    if raw.lower() in ("", "auto"):
        return ""
    return raw


import numpy as np
import soundcard as sc
from deep_translator import GoogleTranslator, MyMemoryTranslator

SAMPLE_RATE = 16000
WINDOW_SEC = float(os.environ.get("MIC_WINDOW_SEC", "5"))
HOP_SEC = float(os.environ.get("MIC_HOP_SEC", "1"))
READ_CHUNK_SEC = 0.25
TRANSLATE_BACKEND = os.environ.get("MIC_TRANSLATE_BACKEND", "mymemory").strip().lower()

_DEFAULT_GGML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ggml-medium.bin")


class ASRBackend(ABC):
    @abstractmethod
    def transcribe_to_english(self, audio_f32_mono_16k: np.ndarray) -> Tuple[str, Optional[str]]:
        """返回 (英文转写或翻译结果, 检测到的语言代码或 None)"""

    @abstractmethod
    def transcribe_natural(self, audio_f32_mono_16k: np.ndarray) -> Tuple[str, Optional[str]]:
        """按说话原语言转写（适合「字幕式」界面）。"""


class FasterWhisperBackend(ASRBackend):
    def __init__(self, model_id: str) -> None:
        from faster_whisper import WhisperModel

        device = os.environ.get("FW_DEVICE", "cpu")
        ctype = os.environ.get("FW_COMPUTE_TYPE", "int8")
        self._model = WhisperModel(model_id, device=device, compute_type=ctype)
        self._lang = _whisper_lang_faster()

    def transcribe_to_english(self, audio: np.ndarray) -> Tuple[str, Optional[str]]:
        # 默认：英文语音 → 英文原文，再交给 MT 译中；WHISPER_LANGUAGE=auto 时转写检测到的语种原文
        segments, info = self._model.transcribe(
            audio.astype(np.float32),
            language=self._lang,
            task="transcribe",
            vad_filter=True,
            beam_size=int(os.environ.get("FW_BEAM_SIZE", "5")),
        )
        parts = [s.text.strip() for s in segments if s.text and s.text.strip()]
        return " ".join(parts), (info.language or None)

    def transcribe_natural(self, audio: np.ndarray) -> Tuple[str, Optional[str]]:
        segments, info = self._model.transcribe(
            audio.astype(np.float32),
            language=self._lang,
            task="transcribe",
            vad_filter=True,
            beam_size=int(os.environ.get("FW_BEAM_SIZE", "5")),
        )
        parts = [s.text.strip() for s in segments if s.text and s.text.strip()]
        return " ".join(parts), (info.language or None)


class PyWhisperCppBackend(ASRBackend):
    def __init__(self, ggml_path: str) -> None:
        from pywhispercpp.model import Model

        self._n_threads = _whisper_cpp_threads()
        self._lang_cpp = _whisper_lang_cpp()
        prog = os.environ.get("WHISPER_PRINT_PROGRESS", "").strip() in ("1", "true", "yes")
        self._model = Model(
            model=ggml_path,
            language=self._lang_cpp,
            translate=False,
            no_context=True,
            print_progress=prog,
            n_threads=self._n_threads,
        )

    def transcribe_to_english(self, audio: np.ndarray) -> Tuple[str, Optional[str]]:
        segs = self._model.transcribe(
            audio.astype(np.float32),
            translate=False,
            language=self._lang_cpp,
            n_threads=self._n_threads,
        )
        parts = [s.text.strip() for s in segs if s.text and s.text.strip()]
        text = " ".join(parts)
        lang: Optional[str] = None if self._lang_cpp == "" else self._lang_cpp
        if self._lang_cpp == "":
            try:
                (code, _p), _ = self._model.auto_detect_language(
                    audio.astype(np.float32), n_threads=self._n_threads
                )
                lang = code
            except Exception:
                pass
        return text, lang

    def transcribe_natural(self, audio: np.ndarray) -> Tuple[str, Optional[str]]:
        # whisper_full 会先打「auto-detected language」日志，再长时间跑解码；CPU+medium 时像「卡住」实为仍在算。
        # 默认英文时不再额外 auto_detect，避免重复算 mel。
        segs = self._model.transcribe(
            audio.astype(np.float32),
            translate=False,
            language=self._lang_cpp,
            n_threads=self._n_threads,
        )
        parts = [s.text.strip() for s in segs if s.text and s.text.strip()]
        lang: Optional[str] = None if self._lang_cpp == "" else self._lang_cpp
        return " ".join(parts), lang


def _select_backend() -> ASRBackend:
    mode = os.environ.get("MIC2_ENGINE", "auto").strip().lower()
    if mode == "faster":
        mid = os.environ.get("FASTER_WHISPER_MODEL", "small")
        print(f"[ASR] faster-whisper 模型: {mid}")
        return FasterWhisperBackend(mid)
    if mode == "cpp":
        path = os.environ.get("WHISPER_GGML_PATH", _DEFAULT_GGML)
        if not os.path.isfile(path):
            sys.exit(f"未找到 ggml 模型: {path}")
        print(f"[ASR] pywhispercpp: {path}")
        return PyWhisperCppBackend(path)
    # auto
    try:
        mid = os.environ.get("FASTER_WHISPER_MODEL", "small")
        print(f"[ASR] auto → faster-whisper ({mid})")
        return FasterWhisperBackend(mid)
    except Exception as e:
        print(f"[ASR] faster-whisper 不可用 ({e})，回退 pywhispercpp")
        path = os.environ.get("WHISPER_GGML_PATH", _DEFAULT_GGML)
        if not os.path.isfile(path):
            sys.exit("请安装 faster-whisper 或提供 WHISPER_GGML_PATH 指向有效 .bin")
        return PyWhisperCppBackend(path)


def _make_translator():
    if TRANSLATE_BACKEND == "google":
        return GoogleTranslator(source="en", target="zh-CN")
    return MyMemoryTranslator(source="english", target="chinese simplified")


def en_to_zh(translator, text: str) -> str:
    text = (text or "").strip()
    if not text:
        return ""
    try:
        return translator.translate(text)
    except Exception:
        return text


def incremental_text(prev_full: str, curr_full: str) -> Tuple[str, str]:
    prev = (prev_full or "").strip()
    curr = (curr_full or "").strip()
    if not curr:
        return "", prev_full
    if curr == prev:
        return "", curr
    if prev and curr.startswith(prev):
        return curr[len(prev) :].strip(), curr
    pw, cw = prev.split(), curr.split()
    for k in range(min(len(pw), len(cw)), 0, -1):
        if pw[-k:] == cw[:k]:
            return " ".join(cw[k:]).strip(), curr
    return curr, curr


def main() -> None:
    backend = _select_backend()
    translator = _make_translator()
    window_n = int(SAMPLE_RATE * WINDOW_SEC)
    hop_n = int(SAMPLE_RATE * HOP_SEC)
    read_n = max(1, int(SAMPLE_RATE * READ_CHUNK_SEC))

    speaker = sc.default_speaker()
    lang_hint = os.environ.get("WHISPER_LANGUAGE", "en").strip() or "auto"
    print(
        f"✅ 环回监听：语种={lang_hint}（原文转写→英译中），窗口 {WINDOW_SEC}s / 步长 {HOP_SEC}s，MT={TRANSLATE_BACKEND}"
    )

    buf = np.zeros(0, dtype=np.float32)
    last_full = ""
    last_lang: Optional[str] = None

    with sc.get_microphone(id=speaker.id, include_loopback=True).recorder(
        samplerate=SAMPLE_RATE, channels=1
    ) as mic:
        while True:
            chunk = mic.record(numframes=read_n)
            mono = np.asarray(chunk[:, 0], dtype=np.float32)
            buf = np.concatenate([buf, mono])
            if len(buf) < window_n:
                continue

            full_en, lang = backend.transcribe_to_english(buf)
            if lang and lang != last_lang:
                print(f"【语言】{lang}")
                last_lang = lang

            inc, last_full = incremental_text(last_full, full_en)
            if inc:
                zh = en_to_zh(translator, inc)
                print("【EN】", inc)
                print("【ZH】", zh)

            buf = buf[hop_n:]


if __name__ == "__main__":
    main()
