import asyncio
import time
import aiohttp
import requests
from urllib.parse import urlparse, parse_qs
from typing import Optional, Dict
from config.logger import setup_logging
from core.utils.cache.manager import cache_manager
from core.utils.cache.config import CacheType

TAG = __name__
logger = setup_logging()


class VoiceprintProvider:
    """Nhà cung cấp dịch vụ nhận diện vân giọng"""
    
    def __init__(self, config: dict):
        self.original_url = config.get("url", "")
        self.speakers = config.get("speakers", [])
        self.speaker_map = self._parse_speakers()
        # Ngưỡng độ tương đồng nhận diện vân giọng, mặc định 0.4
        self.similarity_threshold = float(config.get("similarity_threshold", 0.4))
        
        # Phân tích địa chỉ API và khóa
        self.api_url = None
        self.api_key = None
        self.speaker_ids = []
        
        if not self.original_url:
            logger.bind(tag=TAG).warning("Chưa cấu hình URL nhận diện vân giọng, tính năng nhận diện vân giọng sẽ bị vô hiệu hóa")
            self.enabled = False
        else:
            # Phân tích URL và key
            parsed_url = urlparse(self.original_url)
            base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
            
            # Trích xuất key từ tham số truy vấn
            query_params = parse_qs(parsed_url.query)
            self.api_key = query_params.get('key', [''])[0]
            
            if not self.api_key:
                logger.bind(tag=TAG).error("Không tìm thấy tham số key trong URL, tính năng nhận diện vân giọng sẽ bị vô hiệu hóa")
                self.enabled = False
            else:
                # Tạo địa chỉ giao diện identify
                self.api_url = f"{base_url}/voiceprint/identify"
                
                # Trích xuất speaker_ids
                for speaker_str in self.speakers:
                    try:
                        parts = speaker_str.split(",", 2)
                        if len(parts) >= 1:
                            speaker_id = parts[0].strip()
                            self.speaker_ids.append(speaker_id)
                    except Exception:
                        continue
                
                # Kiểm tra xem có cấu hình người nói hợp lệ hay không
                if not self.speaker_ids:
                    logger.bind(tag=TAG).warning("Chưa cấu hình người nói hợp lệ, tính năng nhận diện vân giọng sẽ bị vô hiệu hóa")
                    self.enabled = False
                else:
                    # Thực hiện kiểm tra tình trạng để xác minh máy chủ có khả dụng không
                    if self._check_server_health():
                        self.enabled = True
                        logger.bind(tag=TAG).info(f"Đã bật nhận diện vân giọng: API={self.api_url}, số người nói={len(self.speaker_ids)}, ngưỡng độ tương đồng={self.similarity_threshold}")
                    else:
                        self.enabled = False
                        logger.bind(tag=TAG).warning(f"Máy chủ nhận diện vân giọng không khả dụng, đã vô hiệu hóa nhận diện vân giọng: {self.api_url}")
    
    def _parse_speakers(self) -> Dict[str, Dict[str, str]]:
        """Phân tích cấu hình người nói"""
        speaker_map = {}
        for speaker_str in self.speakers:
            try:
                parts = speaker_str.split(",", 2)
                if len(parts) >= 3:
                    speaker_id, name, description = parts[0].strip(), parts[1].strip(), parts[2].strip()
                    speaker_map[speaker_id] = {
                        "name": name,
                        "description": description
                    }
            except Exception as e:
                logger.bind(tag=TAG).warning(f"Phân tích cấu hình người nói thất bại: {speaker_str}, lỗi: {e}")
        return speaker_map
    
    def _check_server_health(self) -> bool:
        """Kiểm tra trạng thái hoạt động của máy chủ nhận diện vân giọng"""
        if not self.api_url or not self.api_key:
            return False
    
        cache_key = f"{self.api_url}:{self.api_key}"
        
        # Kiểm tra bộ nhớ đệm
        cached_result = cache_manager.get(CacheType.VOICEPRINT_HEALTH, cache_key)
        if cached_result is not None:
            logger.bind(tag=TAG).debug(f"Sử dụng trạng thái hoạt động từ bộ nhớ đệm: {cached_result}")
            return cached_result
        
        # Bộ nhớ đệm đã hết hạn hoặc không tồn tại
        logger.bind(tag=TAG).info("Thực hiện kiểm tra tình trạng máy chủ nhận diện vân giọng")
        
        try:
            # URL kiểm tra tình trạng
            parsed_url = urlparse(self.api_url)
            health_url = f"{parsed_url.scheme}://{parsed_url.netloc}/voiceprint/health?key={self.api_key}"
            
            # Gửi yêu cầu kiểm tra tình trạng
            response = requests.get(health_url, timeout=3)
            
            if response.status_code == 200:
                result = response.json()
                if result.get("status") == "healthy":
                    logger.bind(tag=TAG).info("Kiểm tra tình trạng máy chủ nhận diện vân giọng thành công")
                    is_healthy = True
                else:
                    logger.bind(tag=TAG).warning(f"Trạng thái máy chủ nhận diện vân giọng bất thường: {result}")
                    is_healthy = False
            else:
                logger.bind(tag=TAG).warning(f"Kiểm tra tình trạng máy chủ nhận diện vân giọng thất bại: HTTP {response.status_code}")
                is_healthy = False
                
        except requests.exceptions.ConnectTimeout:
            logger.bind(tag=TAG).warning("Kết nối tới máy chủ nhận diện vân giọng bị quá thời gian")
            is_healthy = False
        except requests.exceptions.ConnectionError:
            logger.bind(tag=TAG).warning("Kết nối tới máy chủ nhận diện vân giọng bị từ chối")
            is_healthy = False
        except Exception as e:
            logger.bind(tag=TAG).warning(f"Lỗi bất thường khi kiểm tra tình trạng máy chủ nhận diện vân giọng: {e}")
            is_healthy = False
        
        # Sử dụng trình quản lý bộ nhớ đệm toàn cục để lưu kết quả
        cache_manager.set(CacheType.VOICEPRINT_HEALTH, cache_key, is_healthy)
        logger.bind(tag=TAG).info(f"Đã lưu kết quả kiểm tra tình trạng vào bộ nhớ đệm: {is_healthy}")
        
        return is_healthy
    
    async def identify_speaker(self, audio_data: bytes, session_id: str) -> Optional[str]:
        """Nhận diện người nói"""
        if not self.enabled or not self.api_url or not self.api_key:
            logger.bind(tag=TAG).debug("Tính năng nhận diện vân giọng đã bị vô hiệu hóa hoặc chưa được cấu hình, bỏ qua nhận diện")
            return None
            
        try:
            api_start_time = time.monotonic()
            
            # Chuẩn bị header yêu cầu
            headers = {
                'Authorization': f'Bearer {self.api_key}',
                'Accept': 'application/json'
            }
            
            # Chuẩn bị dữ liệu multipart/form-data
            data = aiohttp.FormData()
            data.add_field('speaker_ids', ','.join(self.speaker_ids))
            data.add_field('file', audio_data, filename='audio.wav', content_type='audio/wav')
            
            timeout = aiohttp.ClientTimeout(total=10)
            
            # Yêu cầu mạng
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(self.api_url, headers=headers, data=data) as response:
                    
                    if response.status == 200:
                        result = await response.json()
                        speaker_id = result.get("speaker_id")
                        score = result.get("score", 0)
                        total_elapsed_time = time.monotonic() - api_start_time
                        
                        logger.bind(tag=TAG).info(f"Thời gian nhận diện vân giọng: {total_elapsed_time:.3f}s")
                        
                        # Kiểm tra ngưỡng độ tương đồng
                        if score < self.similarity_threshold:
                            logger.bind(tag=TAG).warning(f"Độ tương đồng nhận diện vân giọng {score:.3f} thấp hơn ngưỡng {self.similarity_threshold}")
                            return "未知说话人"
                        
                        if speaker_id and speaker_id in self.speaker_map:
                            result_name = self.speaker_map[speaker_id]["name"]
                            logger.bind(tag=TAG).info(f"Nhận diện vân giọng thành công: {result_name} (độ tương đồng: {score:.3f})")
                            return result_name
                        else:
                            logger.bind(tag=TAG).warning(f"ID người nói chưa được nhận diện: {speaker_id}")
                            return "未知说话人"
                    else:
                        logger.bind(tag=TAG).error(f"Lỗi API nhận diện vân giọng: HTTP {response.status}")
                        return None
                        
        except asyncio.TimeoutError:
            elapsed = time.monotonic() - api_start_time
            logger.bind(tag=TAG).error(f"Nhận diện vân giọng bị quá thời gian: {elapsed:.3f}s")
            return None
        except Exception as e:
            elapsed = time.monotonic() - api_start_time
            logger.bind(tag=TAG).error(f"Nhận diện vân giọng thất bại: {e}")
            return None

