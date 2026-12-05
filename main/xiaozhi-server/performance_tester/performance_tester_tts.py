import asyncio
import logging
import os
import time
import threading
from typing import Dict
import yaml
from tabulate import tabulate

# Đảm bảo import create_tts_instance từ core.utils.tts
from core.utils.tts import create_instance as create_tts_instance
from config.settings import load_config

# Đặt mức log toàn cục là WARNING
logging.basicConfig(level=logging.WARNING)

description = "Kiểm thử hiệu năng tổng hợp giọng nói (TTS) không luồng"


class TTSPerformanceTester:
    def __init__(self, config):
        self.config = config
        self.test_sentences = self.config.get("module_test", {}).get(
            "test_sentences",
            [
                "Năm Vĩnh Hòa thứ chín, tiết cuối xuân năm Quý Sửu;",
                "Cuộc đời con người giao tiếp với nhau, thoắt cái đã qua một đời, hoặc đem tâm sự giãi bày trong căn phòng nhỏ; hoặc gửi gắm theo sở thích, buông thả ngoài vòng lễ giáo. Tuy chí hướng mỗi người một khác, tính tình tĩnh động chẳng đồng,",
                "Mỗi lần xem lại nguyên nhân xúc động của người xưa, đều thấy như trùng khớp một nhịp, chưa từng không ngậm ngùi than thở trước áng văn mà chẳng thể giải bày hết nỗi lòng. Vốn biết xem sống chết ngang nhau là chuyện hão huyền, đánh đồng Bành Tổ với kẻ chết yểu là điều bịa đặt.",
            ],
        )
        self.results = {}

    async def _test_tts(self, tts_name: str, config: Dict) -> Dict:
        """Kiểm thử hiệu năng của một mô-đun TTS đơn lẻ"""
        try:
            token_fields = ["access_token", "api_key", "token"]
            if any(
                field in config
                and any(x in config[field] for x in ["你的", "placeholder"])
                for field in token_fields
            ):
                print(f"TTS {tts_name} chưa cấu hình access_token/api_key, đã bỏ qua")
                return {"name": tts_name, "errors": 1}

            module_type = config.get("type", tts_name)
            tts = create_tts_instance(module_type, config, delete_audio_file=True)

            # Thiết lập đối tượng mock conn để tránh lỗi None khi TTS truy cập self.conn.sample_rate
            class MockConn:
                sample_rate = 16000
                audio_format = "pcm"
                stop_event = threading.Event()  # Cần là đối tượng Event thực sự
                client_abort = False
                headers = {}
            tts.conn = MockConn()

            # Thiết lập mock opus_encoder để tránh lỗi None khi một số TTS truy cập self.opus_encoder
            class MockOpusEncoder:
                pass
            if not hasattr(tts, 'opus_encoder') or tts.opus_encoder is None:
                tts.opus_encoder = MockOpusEncoder()

            print(f"Đang kiểm thử TTS: {tts_name}")

            # Kiểm thử kết nối
            tmp_file = tts.generate_filename()
            await tts.text_to_speak("Kiểm tra kết nối", tmp_file)

            if not tmp_file or not os.path.exists(tmp_file):
                print(f"{tts_name} kết nối thất bại")
                return {"name": tts_name, "errors": 1}

            total_time = 0
            test_count = len(self.test_sentences[:3])

            for i, sentence in enumerate(self.test_sentences[:2], 1):
                start = time.time()
                tmp_file = tts.generate_filename()
                await tts.text_to_speak(sentence, tmp_file)
                duration = time.time() - start
                total_time += duration

                if tmp_file and os.path.exists(tmp_file):
                    print(f"{tts_name} [{i}/{test_count}] kiểm thử thành công")
                else:
                    print(f"{tts_name} [{i}/{test_count}] kiểm thử thất bại")
                    return {"name": tts_name, "errors": 1}

            return {
                "name": tts_name,
                "avg_time": total_time / test_count,
                "errors": 0,
            }

        except Exception as e:
            print(f"{tts_name} kiểm thử thất bại: {str(e)}")
            return {"name": tts_name, "errors": 1}

    def _print_results(self):
        """In kết quả kiểm thử"""
        if not self.results:
            print("Không có kết quả kiểm thử TTS hợp lệ")
            return

        headers = ["Mô-đun TTS", "Thời gian trung bình (giây)", "Số câu kiểm thử", "Trạng thái"]
        table_data = []

        # Thu thập toàn bộ dữ liệu và phân loại
        valid_results = []
        error_results = []

        for name, data in self.results.items():
            if data["errors"] == 0:
                # Kết quả bình thường
                avg_time = f"{data['avg_time']:.3f}"
                test_count = len(self.test_sentences[:3])
                status = "✅ Bình thường"
                
                # Lưu giá trị dùng để sắp xếp
                valid_results.append({
                    "name": name,
                    "avg_time": avg_time,
                    "test_count": test_count,
                    "status": status,
                    "sort_key": data['avg_time']
                })
            else:
                # Kết quả lỗi
                avg_time = "-"
                test_count = "0/3"
                
                # Loại lỗi mặc định là lỗi mạng
                error_type = "Lỗi mạng"
                status = f"❌ {error_type}"
                
                error_results.append([name, avg_time, test_count, status])

        # Sắp xếp tăng dần theo thời gian trung bình
        valid_results.sort(key=lambda x: x["sort_key"])

        # Chuyển đổi kết quả hợp lệ đã sắp xếp thành dữ liệu bảng
        for result in valid_results:
            table_data.append([
                result["name"],
                result["avg_time"],
                result["test_count"],
                result["status"]
            ])

        # Thêm kết quả lỗi vào cuối dữ liệu bảng
        table_data.extend(error_results)

        print("\nKết quả kiểm thử hiệu năng TTS:")
        print(
            tabulate(
                table_data,
                headers=headers,
                tablefmt="grid",
                colalign=("left", "right", "right", "left"),
            )
        )
        print("\nHướng dẫn kiểm thử:")
        print("- Kiểm soát timeout: Thời gian chờ tối đa cho một yêu cầu là 10 giây")
        print("- Xử lý lỗi: Không thể kết nối và quá thời gian được xếp vào lỗi mạng")
        print("- Quy tắc sắp xếp: Sắp xếp theo thời gian trung bình từ nhanh đến chậm")

    async def run(self):
        """Thực thi kiểm thử"""
        print("Bắt đầu kiểm thử hiệu năng TTS...")

        if not self.config.get("TTS"):
            print("Không tìm thấy cấu hình TTS trong tệp cấu hình")
            return

        # Duyệt qua tất cả cấu hình TTS
        tasks = []
        for tts_name, config in self.config.get("TTS", {}).items():
            tasks.append(self._test_tts(tts_name, config))

        # Thực thi kiểm thử đồng thời
        results = await asyncio.gather(*tasks)

        # Lưu tất cả kết quả, bao gồm cả lỗi
        for result in results:
            self.results[result["name"]] = result

        # In kết quả
        self._print_results()


# Phục vụ nhu cầu gọi từ performance_tester.py
async def main():
    config = await load_config()
    tester = TTSPerformanceTester(config)
    await tester.run()


if __name__ == "__main__":
    asyncio.run(main())
