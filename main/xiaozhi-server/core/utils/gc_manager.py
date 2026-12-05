"""
Module quản lý GC toàn cục
Thực hiện thu gom rác định kỳ, tránh vấn đề khóa GIL do kích hoạt GC quá thường xuyên
"""

import gc
import asyncio
import threading
from config.logger import setup_logging

TAG = __name__
logger = setup_logging()


class GlobalGCManager:
    """Trình quản lý thu gom rác toàn cục"""

    def __init__(self, interval_seconds=300):
        """
        Khởi tạo trình quản lý GC

        Args:
            interval_seconds: Khoảng thời gian thực thi GC (giây), mặc định 300 giây (5 phút)
        """
        self.interval_seconds = interval_seconds
        self._task = None
        self._stop_event = asyncio.Event()
        self._lock = threading.Lock()

    async def start(self):
        """Khởi động tác vụ GC định kỳ"""
        if self._task is not None:
            logger.bind(tag=TAG).warning("Trình quản lý GC đang chạy rồi")
            return

        logger.bind(tag=TAG).info(f"Khởi động trình quản lý GC toàn cục, chu kỳ {self.interval_seconds} giây")
        self._stop_event.clear()
        self._task = asyncio.create_task(self._gc_loop())

    async def stop(self):
        """Dừng tác vụ GC định kỳ"""
        if self._task is None:
            return

        logger.bind(tag=TAG).info("Dừng trình quản lý GC toàn cục")
        self._stop_event.set()

        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

        self._task = None

    async def _gc_loop(self):
        """Tác vụ vòng lặp GC"""
        try:
            while not self._stop_event.is_set():
                # Chờ hết khoảng thời gian chỉ định
                try:
                    await asyncio.wait_for(
                        self._stop_event.wait(), timeout=self.interval_seconds
                    )
                    # Nếu stop_event được thiết lập, thoát vòng lặp
                    break
                except asyncio.TimeoutError:
                    # Hết thời gian chờ nghĩa là đã đến lúc thực thi GC
                    pass

                # Thực thi GC
                await self._run_gc()

        except asyncio.CancelledError:
            logger.bind(tag=TAG).info("Tác vụ vòng lặp GC đã bị hủy")
            raise
        except Exception as e:
            logger.bind(tag=TAG).error(f"Tác vụ vòng lặp GC gặp ngoại lệ: {e}")
        finally:
            logger.bind(tag=TAG).info("Tác vụ vòng lặp GC đã thoát")

    async def _run_gc(self):
        """Thực thi thu gom rác"""
        try:
            # Thực thi GC trong thread pool để tránh chặn event loop
            loop = asyncio.get_running_loop()

            def do_gc():
                with self._lock:
                    before = len(gc.get_objects())
                    collected = gc.collect()
                    after = len(gc.get_objects())
                    return before, collected, after

            before, collected, after = await loop.run_in_executor(None, do_gc)
            logger.bind(tag=TAG).debug(
                f"GC toàn cục thực thi hoàn tất - Đối tượng đã thu hồi: {collected}, "
                f"Số lượng đối tượng: {before} -> {after}"
            )
        except Exception as e:
            logger.bind(tag=TAG).error(f"Lỗi khi thực thi GC: {e}")


# Singleton toàn cục
_gc_manager_instance = None


def get_gc_manager(interval_seconds=300):
    """
    Lấy instance trình quản lý GC toàn cục (mẫu Singleton)

    Args:
        interval_seconds: Khoảng thời gian thực thi GC (giây), mặc định 300 giây (5 phút)

    Returns:
        Instance GlobalGCManager
    """
    global _gc_manager_instance
    if _gc_manager_instance is None:
        _gc_manager_instance = GlobalGCManager(interval_seconds)
    return _gc_manager_instance
