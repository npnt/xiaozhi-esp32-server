import time
import wave
import os
import sys
import io
import glob
from config.logger import setup_logging
from typing import Optional, Tuple, List
from core.providers.asr.dto.dto import InterfaceType
from core.providers.asr.base import ASRProviderBase

import numpy as np
import sherpa_onnx

from modelscope.hub.file_download import model_file_download

TAG = __name__
logger = setup_logging()


# Bắt luồng đầu ra tiêu chuẩn (stdout)
class CaptureOutput:
    def __enter__(self):
        self._output = io.StringIO()
        self._original_stdout = sys.stdout
        sys.stdout = self._output

    def __exit__(self, exc_type, exc_value, traceback):
        sys.stdout = self._original_stdout
        self.output = self._output.getvalue()
        self._output.close()

        # Xuất nội dung bắt được qua logger
        if self.output:
            logger.bind(tag=TAG).info(self.output.strip())


class ASRProvider(ASRProviderBase):
    def __init__(self, config: dict, delete_audio_file: bool):
        super().__init__()
        self.interface_type = InterfaceType.LOCAL
        self.model_dir = config.get("model_dir")
        self.output_dir = config.get("output_dir") or "tmp/"
        self.model_type = config.get("model_type", "sense_voice")  # Hỗ trợ: paraformer / zipformer
        self.num_threads = int(config.get("num_threads", 2))
        self.delete_audio_file = delete_audio_file

        if not self.model_dir:
            raise ValueError("Cấu hình ASR thiếu tham số 'model_dir'")

        # Đảm bảo thư mục xuất tệp tạm tồn tại
        os.makedirs(self.output_dir, exist_ok=True)

        with CaptureOutput():
            if self.model_type == "zipformer":
                encoder_path, decoder_path, joiner_path, tokens_path = (
                    self._resolve_zipformer_files(self.model_dir)
                )
                logger.bind(tag=TAG).info(
                    f"Đang tải mô hình Zipformer: encoder={os.path.basename(encoder_path)}, "
                    f"decoder={os.path.basename(decoder_path)}, "
                    f"joiner={os.path.basename(joiner_path)}"
                )
                self.model = sherpa_onnx.OfflineRecognizer.from_transducer(
                    encoder=encoder_path,
                    decoder=decoder_path,
                    joiner=joiner_path,
                    tokens=tokens_path,
                    num_threads=self.num_threads,
                    sample_rate=16000,
                    feature_dim=80,
                    decoding_method="greedy_search",
                    debug=False,
                )
            elif self.model_type == "paraformer":
                self.model_path, self.tokens_path = self._ensure_single_onnx_model(
                    "model.int8.onnx"
                )
                self.model = sherpa_onnx.OfflineRecognizer.from_paraformer(
                    paraformer=self.model_path,
                    tokens=self.tokens_path,
                    num_threads=self.num_threads,
                    sample_rate=16000,
                    feature_dim=80,
                    decoding_method="greedy_search",
                    debug=False,
                )
            else:  # sense_voice
                self.model_path, self.tokens_path = self._ensure_single_onnx_model(
                    "model.int8.onnx"
                )
                self.model = sherpa_onnx.OfflineRecognizer.from_sense_voice(
                    model=self.model_path,
                    tokens=self.tokens_path,
                    num_threads=self.num_threads,
                    sample_rate=16000,
                    feature_dim=80,
                    decoding_method="greedy_search",
                    debug=False,
                    use_itn=True,
                )

    def _pick_file(self, patterns: List[str], label: str) -> str:
        for pat in patterns:
            full_pat = os.path.join(self.model_dir, pat)
            matches = sorted(glob.glob(full_pat))
            if matches:
                return matches[0]
        raise FileNotFoundError(
            f"Không tìm thấy tệp {label} của Zipformer trong thư mục: {self.model_dir} (mẫu tìm kiếm={patterns})"
        )

    def _resolve_zipformer_files(self, model_dir: str) -> Tuple[str, str, str, str]:
        if not os.path.isdir(model_dir):
            raise FileNotFoundError(f"Thư mục mô hình Zipformer không tồn tại: {model_dir}")

        encoder_path = self._pick_file(
            [
                "encoder-epoch-12-avg-8.int8.onnx",
                "encoder*.int8.onnx",
                "encoder*.onnx",
            ],
            "encoder",
        )
        decoder_path = self._pick_file(
            [
                "decoder-epoch-12-avg-8.onnx",
                "decoder*.onnx",
            ],
            "decoder",
        )
        joiner_path = self._pick_file(
            [
                "joiner-epoch-12-avg-8.int8.onnx",
                "joiner*.int8.onnx",
                "joiner*.onnx",
            ],
            "joiner",
        )
        tokens_path = os.path.join(model_dir, "tokens.txt")
        if not os.path.isfile(tokens_path):
            raise FileNotFoundError(f"Không tìm thấy tệp tokens.txt trong thư mục: {model_dir}")

        return encoder_path, decoder_path, joiner_path, tokens_path

    def _ensure_single_onnx_model(self, default_onnx_name: str) -> Tuple[str, str]:
        model_files = {
            default_onnx_name: os.path.join(self.model_dir, default_onnx_name),
            "tokens.txt": os.path.join(self.model_dir, "tokens.txt"),
        }
        try:
            for file_name, file_path in model_files.items():
                if not os.path.isfile(file_path):
                    logger.bind(tag=TAG).info(f"Đang tải tệp mô hình: {file_name}")
                    model_file_download(
                        model_id="pengzhendong/sherpa-onnx-sense-voice-zh-en-ja-ko-yue",
                        file_path=file_name,
                        local_dir=self.model_dir,
                    )

                    if not os.path.isfile(file_path):
                        raise FileNotFoundError(f"Tải tệp mô hình thất bại: {file_path}")

            return model_files[default_onnx_name], model_files["tokens.txt"]
        except Exception as e:
            logger.bind(tag=TAG).error(f"Xử lý tệp mô hình thất bại: {str(e)}")
            raise

    def read_wave(self, wave_filename: str) -> Tuple[np.ndarray, int]:
        """
        Tham số:
        wave_filename:
            Đường dẫn đến tệp âm thanh wav. Yêu cầu âm thanh đơn kênh (mono) và mỗi mẫu 16-bit.
            Tần số lấy mẫu không bắt buộc phải là 16kHz.
        Trả về:
        Bộ tuple gồm:
        - Mảng 1 chiều kiểu np.float32 chứa các mẫu âm thanh được chuẩn hóa về dải [-1, 1].
        - Tần số lấy mẫu (sample rate) của tệp wav.
        """

        with wave.open(wave_filename) as f:
            assert f.getnchannels() == 1, f.getnchannels()
            assert f.getsampwidth() == 2, f.getsampwidth()  # tính theo byte (16-bit = 2 bytes)
            num_samples = f.getnframes()
            samples = f.readframes(num_samples)
            samples_int16 = np.frombuffer(samples, dtype=np.int16)
            samples_float32 = samples_int16.astype(np.float32)

            samples_float32 = samples_float32 / 32768
            return samples_float32, f.getframerate()

    def requires_file(self) -> bool:
        return True

    async def speech_to_text(
        self, opus_data: List[bytes], session_id: str, artifacts=None
    ) -> Tuple[Optional[str], Optional[str]]:
        """Luồng xử lý chính chuyển đổi giọng nói thành văn bản (STT)"""
        file_path = None
        try:
            if artifacts is None:
                return "", None
            file_path = artifacts.file_path

            start_time = time.time()
            s = self.model.create_stream()
            samples, sample_rate = self.read_wave(file_path)
            s.accept_waveform(sample_rate, samples)
            self.model.decode_stream(s)
            text = s.result.text
            logger.bind(tag=TAG).debug(
                f"Thời gian nhận dạng giọng nói: {time.time() - start_time:.3f}s | Kết quả: {text}"
            )

            return text, file_path

        except Exception as e:
            logger.bind(tag=TAG).error(f"Nhận dạng giọng nói thất bại: {e}", exc_info=True)
            return "", file_path
        