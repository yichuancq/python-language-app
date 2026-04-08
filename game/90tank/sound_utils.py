import io
import math
import random
import struct
import wave
import pygame


def _write_wav_bytes(samples, sample_rate=22050):
    """Encode normalized mono samples (-1..1) as 16-bit PCM WAV bytes."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)

        frames = bytearray()
        for sample in samples:
            clamped = max(-1.0, min(1.0, sample))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wav_file.writeframes(frames)
    return buffer.getvalue()


def _make_gunshot_wav_bytes(sample_rate=22050):
    """
    Procedural tank shot: short click + metallic body + very quick decay.
    """
    duration = 0.11
    frame_count = int(sample_rate * duration)
    samples = []
    rng = random.Random()

    for i in range(frame_count):
        t = i / sample_rate
        n = i / max(1, frame_count - 1)

        # Sharp attack and fast decay
        attack = min(1.0, t / 0.004)
        decay = math.exp(-22.0 * n)
        env = attack * decay

        # Slight frequency sweep to feel less synthetic
        freq1 = 880.0 - 220.0 * n
        freq2 = 1320.0 - 300.0 * n
        tone = 0.55 * math.sin(2 * math.pi * freq1 * t) + 0.25 * math.sin(2 * math.pi * freq2 * t)

        # Noisy transient to mimic mechanical blast
        noise = (rng.random() * 2.0 - 1.0) * 0.65 * math.exp(-30.0 * n)

        sample = (tone + noise) * env * 0.8
        samples.append(sample)

    return _write_wav_bytes(samples, sample_rate=sample_rate)


def _make_explosion_wav_bytes(sample_rate=22050):
    """
    Procedural explosion: low rumble + noise tail + downward pitch contour.
    """
    duration = 0.42
    frame_count = int(sample_rate * duration)
    samples = []
    rng = random.Random()

    phase_low = 0.0
    phase_mid = 0.0

    for i in range(frame_count):
        t = i / sample_rate
        n = i / max(1, frame_count - 1)

        # Fast attack then slower tail
        attack = min(1.0, t / 0.01)
        decay = math.exp(-3.8 * n)
        env = attack * decay

        # Downward frequencies create a more realistic "boom"
        freq_low = 95.0 - 45.0 * n
        freq_mid = 180.0 - 90.0 * n
        phase_low += 2 * math.pi * freq_low / sample_rate
        phase_mid += 2 * math.pi * freq_mid / sample_rate

        low = math.sin(phase_low)
        mid = math.sin(phase_mid)

        # Colored-ish noise (weighted by decay)
        noise = (rng.random() * 2.0 - 1.0) * (0.55 - 0.30 * n)
        tail = (rng.random() * 2.0 - 1.0) * 0.2 * math.exp(-6.0 * n)

        sample = (0.62 * low + 0.28 * mid + 0.55 * noise + tail) * env * 0.95
        samples.append(sample)

    return _write_wav_bytes(samples, sample_rate=sample_rate)


class SoundManager:
    def __init__(self):
        self.enabled = False
        self.shoot_sound = None

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)

            shoot_bytes = _make_gunshot_wav_bytes(sample_rate=22050)
            self.shoot_sound = pygame.mixer.Sound(file=io.BytesIO(shoot_bytes))
            self.shoot_sound.set_volume(0.42)
            self.enabled = True
        except Exception:
            # Audio failure should not block gameplay.
            self.enabled = False

    def play_shoot(self):
        if self.enabled and self.shoot_sound:
            self.shoot_sound.play()

    def play_explosion(self):
        # Explosion sound is intentionally disabled.
        return

