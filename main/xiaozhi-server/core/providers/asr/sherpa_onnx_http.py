import io
import os
import time
import wave
from typing import List, Optional, Tuple
import requests

from config.logger import setup_logging
from core.providers.asr.base import ASRProviderBase
from core.providers.asr.dto.dto import InterfaceType

TAG = __name__
logger = setup_logging()


class ASRProvider(ASRProviderBase):
    def __init__(self, config: dict, delete_audio_file: bool = True):
        super().__init__()
        self.interface_type = InterfaceType.NON_STREAM
        self.config = config or {}
        self.delete_audio_file = delete_audio_file

        self.api_url = (
            self.config.get("api_url")
            or "http://voice-zipformer-stt:8000/v1/audio/transcriptions"
        ).strip()
        self.output_dir = self.config.get("output_dir", "tmp/")
        os.makedirs(self.output_dir, exist_ok=True)

        self.sample_rate = int(self.config.get("sample_rate", 16000))
        self.channels = int(self.config.get("channels", 1))
        self.sample_width = int(self.config.get("sample_width", 2))
        self.timeout = float(self.config.get("timeout", 15))
        self.filename = self.config.get("filename", "audio.wav")

    @staticmethod
    def _is_wav_bytes(data: bytes) -> bool:
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE"

    def _to_wav_bytes(self, pcm_or_wav: bytes) -> bytes:
        if not pcm_or_wav:
            return b""
        if self._is_wav_bytes(pcm_or_wav):
            return pcm_or_wav

        if len(pcm_or_wav) % self.sample_width != 0:
            pcm_or_wav = pcm_or_wav[: -(len(pcm_or_wav) % self.sample_width)]
        if not pcm_or_wav:
            return b""

        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(self.sample_width)
            wf.setframerate(self.sample_rate)
            wf.writeframes(pcm_or_wav)
        return buf.getvalue()

    def _build_wav_payload(
        self,
        audio_datas: Optional[List[bytes]],
        artifacts: Optional[ASRProviderBase.AudioArtifacts] = None,
    ) -> bytes:
        if artifacts and artifacts.pcm_bytes:
            return self._to_wav_bytes(artifacts.pcm_bytes)

        if not audio_datas:
            return b""

        joined = b"".join(chunk for chunk in audio_datas if chunk)
        if not joined:
            return b""

        if all(self._is_wav_bytes(chunk) for chunk in audio_datas if chunk):
            pcm_frames = []
            params = None
            for chunk in audio_datas:
                if not chunk:
                    continue
                with wave.open(io.BytesIO(chunk), "rb") as rf:
                    if params is None:
                        params = rf.getparams()
                    pcm_frames.append(rf.readframes(rf.getnframes()))
            if params is None:
                return b""
            out = io.BytesIO()
            with wave.open(out, "wb") as wf:
                wf.setnchannels(params.nchannels)
                wf.setsampwidth(params.sampwidth)
                wf.setframerate(params.framerate)
                wf.writeframes(b"".join(pcm_frames))
            return out.getvalue()

        return self._to_wav_bytes(joined)

    async def speech_to_text(
        self,
        opus_data: List[bytes],
        session_id: str,
        artifacts: Optional[ASRProviderBase.AudioArtifacts] = None,
    ) -> Tuple[Optional[str], Optional[str]]:
        start_time = time.monotonic()
        wav_bytes = self._build_wav_payload(opus_data, artifacts)

        if not wav_bytes:
            return "", None

        try:
            files = {
                "file": (self.filename, io.BytesIO(wav_bytes), "audio/wav"),
            }
            resp = requests.post(
                self.api_url,
                files=files,
                timeout=self.timeout,
            )
            resp.raise_for_status()
            payload = resp.json() if resp.content else {}
            text = (payload.get("text") or "").strip().lower()
            elapsed = time.monotonic() - start_time
            logger.bind(tag=TAG).debug(
                f"sherpa_onnx_http [{session_id}] ({elapsed:.3f}s) -> {text}"
            )
            return text, None
        except Exception as e:
            logger.bind(tag=TAG).error(
                f"sherpa_onnx_http [{session_id}] request error: {e}"
            )
            return "", None


SherpaOnnxHttpASRProvider = ASRProvider

