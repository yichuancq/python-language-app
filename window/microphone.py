# pip install deep-translator
# D:\python-language-app\ggml-small.bin
# https://github.com/ggml-org/whisper.cpp/blob/master/models/README.md
import os
import soundcard as sc
import numpy as np
from deep_translator import GoogleTranslator, MyMemoryTranslator
from pywhispercpp.model import Model

# ==================== 配置 ====================
MODEL_PATH = r"D:\python-language-app\window\ggml-medium.bin"
TRANSLATE_BACKEND = os.environ.get("MIC_TRANSLATE_BACKEND", "mymemory").strip().lower()
# 默认按英文转写原文；设为空或 auto 则自动识别语种
WHISPER_LANGUAGE = os.environ.get("WHISPER_LANGUAGE", "en").strip()
_CPP_LANG = "" if WHISPER_LANGUAGE.lower() in ("", "auto") else WHISPER_LANGUAGE
WHISPER_N_THREADS = int(os.environ["WHISPER_N_THREADS"]) if os.environ.get("WHISPER_N_THREADS", "").strip().isdigit() else 8

# 实时：用较长上下文做识别，再按步长滑动窗口，避免「只听一小段、语种固定」的问题
SAMPLE_RATE = 16000
WINDOW_SEC = float(os.environ.get("MIC_WINDOW_SEC", "5"))   # 每次送给 Whisper 的上下文长度
HOP_SEC = float(os.environ.get("MIC_HOP_SEC", "1"))         # 多久推理一次（越小越「实时」，CPU 越高）
READ_CHUNK_SEC = 0.25                                       # 每轮从声卡读取的块长

# 每隔几次推理打印一次「侦测语言」（额外算 mel，怕 ctx 异常可设 MIC_LANG_EVERY=0）
LANG_PROBE_EVERY = int(os.environ.get("MIC_LANG_EVERY", "2"))
# ==========================================================


def _make_en_zh_translator():
    if TRANSLATE_BACKEND == "google":
        return GoogleTranslator(source="en", target="zh-CN")
    return MyMemoryTranslator(source="english", target="chinese simplified")


def en_to_zh(text: str) -> str:
    text = (text or "").strip()
    if not text:
        return ""
    try:
        return _translator.translate(text)
    except Exception:
        return text


def incremental_text(prev_full: str, curr_full: str) -> tuple[str, str]:
    """重叠窗口下，Whisper 会反复解码相近内容；只输出相对上一窗口全文的新增片段。"""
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


_translator = _make_en_zh_translator()
WINDOW_SAMPLES = int(SAMPLE_RATE * WINDOW_SEC)
HOP_SAMPLES = int(SAMPLE_RATE * HOP_SEC)
READ_FRAMES = max(1, int(SAMPLE_RATE * READ_CHUNK_SEC))

print("正在加载本地模型...")
print(f"语种: {WHISPER_LANGUAGE or 'auto'} | 窗口 {WINDOW_SEC}s / 步长 {HOP_SEC}s | 英译中: {TRANSLATE_BACKEND}")
model = Model(
    model=MODEL_PATH,
    language=_CPP_LANG,
    translate=False,
    no_context=True,
    print_progress=False,
    n_threads=WHISPER_N_THREADS,
)

default_speaker = sc.default_speaker()
print("✅ 启动成功！正在监听电脑声音（系统回放 loopback）...")

audio_buffer = np.zeros(0, dtype=np.float32)
last_whisper_full = ""
hop_i = 0

with sc.get_microphone(id=default_speaker.id, include_loopback=True).recorder(
    samplerate=SAMPLE_RATE, channels=1
) as mic:
    while True:
        data = mic.record(numframes=READ_FRAMES)
        mono = np.asarray(data[:, 0], dtype=np.float32)
        audio_buffer = np.concatenate([audio_buffer, mono])

        if len(audio_buffer) < WINDOW_SAMPLES:
            continue

        hop_i += 1
        if _CPP_LANG == "" and LANG_PROBE_EVERY and hop_i % LANG_PROBE_EVERY == 0:
            try:
                (dlang, prob), _ = model.auto_detect_language(
                    audio_buffer.astype(np.float32), n_threads=WHISPER_N_THREADS
                )
                print(f"【侦测语言】{dlang} ({float(prob):.2f})")
            except Exception:
                pass

        segments = model.transcribe(
            audio_buffer.astype(np.float32),
            translate=False,
            language=_CPP_LANG,
            n_threads=WHISPER_N_THREADS,
        )
        full_en = " ".join(s.text.strip() for s in segments if s.text and s.text.strip())

        inc, last_whisper_full = incremental_text(last_whisper_full, full_en)
        if inc:
            zh = en_to_zh(inc)
            print("【英文】", inc)
            print("【中文】", zh)

        audio_buffer = audio_buffer[HOP_SAMPLES:]
