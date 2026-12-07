from __future__ import annotations

import io
import math
import struct
import sys
import threading
import time
import wave


class MorseAlertService:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.master_enabled = True
        self.enabled_tags = {'SOS': True, 'EMG': True, 'ALR': True}
        self.sample_rate = 22050

    def apply_alert_settings(self, state: dict | None) -> None:
        state = state or {}
        self.master_enabled = bool(state.get('master_enabled', True))
        self.enabled_tags = {
            'SOS': bool(state.get('sos_enabled', True)),
            'EMG': bool(state.get('emg_enabled', True)),
            'ALR': bool(state.get('alr_enabled', True)),
        }

    def current_alert_settings(self) -> dict:
        return {
            'master_enabled': self.master_enabled,
            'sos_enabled': self.enabled_tags.get('SOS', True),
            'emg_enabled': self.enabled_tags.get('EMG', True),
            'alr_enabled': self.enabled_tags.get('ALR', True),
        }

    def is_enabled_for(self, tag: str) -> bool:
        token = self._normalize(tag)
        return self.master_enabled and self.enabled_tags.get(token, False)

    def play_tag(self, tag: str, repeat: int = 2) -> bool:
        token = self._normalize(tag)
        if token not in {'SOS', 'EMG', 'ALR'}:
            return False
        if not self.is_enabled_for(token):
            return False
        threading.Thread(target=self._play_worker, args=(token, repeat), daemon=True).start()
        return True

    def _normalize(self, tag: str) -> str:
        token = (tag or '').strip().upper().strip('[]')
        if token == 'ALERT':
            token = 'ALR'
        return token

    def _play_worker(self, token: str, repeat: int) -> None:
        with self._lock:
            for idx in range(max(1, repeat)):
                if token == 'SOS':
                    self._play_sweep_up(340)
                elif token == 'EMG':
                    self._play_straight(360, 1360)
                elif token == 'ALR':
                    self._play_sweep_down(380)
                if idx < repeat - 1:
                    time.sleep(0.20)

    def _play_sweep_up(self, duration_ms: int) -> None:
        self._play_sweep(760, 1960, duration_ms)

    def _play_sweep_down(self, duration_ms: int) -> None:
        self._play_sweep(1880, 680, duration_ms)

    def _play_straight(self, duration_ms: int, freq: int = 1360) -> None:
        if sys.platform.startswith('win'):
            try:
                import winsound
                wav = self._build_tone_wav(freq_start=freq, freq_end=freq, duration_ms=duration_ms, amplitude=0.75)
                winsound.PlaySound(wav, winsound.SND_MEMORY)
                return
            except Exception:
                pass
        self._fallback_beep(duration_ms)

    def _play_sweep(self, start_freq: int, end_freq: int, duration_ms: int) -> None:
        if sys.platform.startswith('win'):
            try:
                import winsound
                wav = self._build_tone_wav(freq_start=start_freq, freq_end=end_freq, duration_ms=duration_ms, amplitude=0.82)
                winsound.PlaySound(wav, winsound.SND_MEMORY)
                return
            except Exception:
                pass
        self._fallback_beep(duration_ms)

    def _build_tone_wav(self, freq_start: float, freq_end: float, duration_ms: int, amplitude: float = 0.8) -> bytes:
        frames = int(self.sample_rate * (duration_ms / 1000.0))
        attack = max(1, int(frames * 0.08))
        release = max(1, int(frames * 0.12))
        samples = []
        phase = 0.0
        for i in range(frames):
            t = i / max(1, frames - 1)
            freq = freq_start + (freq_end - freq_start) * t
            phase += 2.0 * math.pi * freq / self.sample_rate
            env = 1.0
            if i < attack:
                env = i / attack
            elif i > frames - release:
                env = max(0.0, (frames - i) / release)
            value = math.sin(phase) * amplitude * env
            samples.append(struct.pack('<h', int(max(-1.0, min(1.0, value)) * 32767)))
        buf = io.BytesIO()
        with wave.open(buf, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(self.sample_rate)
            wf.writeframes(b''.join(samples))
        return buf.getvalue()

    def _fallback_beep(self, duration_ms: int) -> None:
        try:
            from PySide6.QtWidgets import QApplication
            app = QApplication.instance()
            if app is not None:
                app.beep()
        except Exception:
            pass
        time.sleep(duration_ms / 1000.0)

    def sequence_for_tag(self, tag: str, repeat: int = 2) -> list[tuple[str, int]]:
        token = self._normalize(tag)
        if token == 'SOS':
            kind = 'sweep_up'
            dur = 340
        elif token == 'EMG':
            kind = 'straight'
            dur = 360
        elif token == 'ALR':
            kind = 'sweep_down'
            dur = 380
        else:
            return []
        seq: list[tuple[str, int]] = []
        for idx in range(max(1, repeat)):
            seq.append((kind, dur))
            if idx < repeat - 1:
                seq.append(('gap_ms', 200))
        return seq
