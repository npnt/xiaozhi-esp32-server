import os
import uuid
import asyncio
from datetime import datetime
import requests
from core.providers.tts.base import TTSProviderBase
from config.logger import setup_logging

TAG = __name__
logger = setup_logging()


class TTSProvider(TTSProviderBase):
    def __init__(self, config, delete_audio_file):
        super().__init__(config, delete_audio_file)
        self.api_url = config.get("api_url", "http://vieneu-tts:8000/v1/audio/speech")
        self.voice = config.get("voice", "default")
        self.speed = float(config.get("speed", 1.0))
        self.timeout = float(config.get("timeout", self.tts_timeout))
        # VieNeu trả WAV chuẩn mặc định; đồng bộ với đuôi file của generate_filename()
        self.audio_file_type = config.get("format", "wav").lstrip(".").lower()

    def generate_filename(self, extension=None):
        ext = extension if extension else f".{self.audio_file_type}"
        if not ext.startswith("."):
            ext = f".{ext}"
        return os.path.join(
            self.output_file,
            f"tts-{datetime.now().date()}@{uuid.uuid4().hex}{ext}",
        )

    def _request_speech_sync(self, text: str) -> bytes:
        payload = {
            "text": text,
            "voice": self.voice,
            "speed": self.speed,
        }
        resp = requests.post(self.api_url, json=payload, timeout=self.timeout)
        if resp.status_code != 200:
            raise RuntimeError(f"VieNeu TTS HTTP {resp.status_code}: {resp.text[:200]}")
        if not resp.content:
            raise RuntimeError("VieNeu TTS trả về dữ liệu âm thanh rỗng")
        return resp.content

    async def text_to_speak(self, text, output_file):
        try:
            audio_bytes = await asyncio.to_thread(self._request_speech_sync, text)
            if output_file:
                parent_dir = os.path.dirname(output_file)
                if parent_dir:
                    os.makedirs(parent_dir, exist_ok=True)
                with open(output_file, "wb") as f:
                    f.write(audio_bytes)
                return None
            return audio_bytes
        except Exception as e:
            logger.bind(tag=TAG).error(f"Lỗi gọi VieNeu TTS: {e}")
            raise Exception(f"Yêu cầu VieNeu TTS thất bại: {e}")