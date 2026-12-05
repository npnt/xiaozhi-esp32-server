import time
import asyncio
from collections import deque
from config.logger import setup_logging

TAG = __name__
logger = setup_logging()


class AudioRateController:
    """
    Bộ điều khiển tốc độ âm thanh - Kiểm soát chính xác việc gửi âm thanh theo thời lượng khung hình 60ms
    Giải quyết vấn đề sai số tích lũy thời gian khi có độ đồng thời cao
    """

    def __init__(self, frame_duration=60, send_delay=0):
        """
        Args:
            frame_duration: Thời lượng một khung âm thanh đơn lẻ (ms), mặc định 60ms
            send_delay: Khoảng thời gian gửi tùy chỉnh (ms).
                        0 = gửi theo nhịp frame_duration;
                        >0 = gửi theo nhịp send_delay (luồng chính không chờ đưa vào hàng đợi, không đệm trước)
        """
        # Khoảng thời gian điều tiết luồng (ms): dùng giá trị cấu hình khi send_delay > 0, ngược lại dùng frame_duration
        self.interval_ms = send_delay if send_delay > 0 else frame_duration
        self.queue = deque()
        self.play_position = 0  # Vị trí phát ảo (ms)
        self.start_timestamp = None  # Dấu thời gian bắt đầu (chỉ đọc, không sửa đổi)
        self.pending_send_task = None
        self.logger = logger
        self.queue_empty_event = asyncio.Event()  # Sự kiện hàng đợi rỗng
        self.queue_empty_event.set()  # Trạng thái ban đầu là rỗng
        self.queue_has_data_event = asyncio.Event()  # Sự kiện hàng đợi có dữ liệu
        self._last_queue_empty_time = 0  # Thời điểm hàng đợi rỗng gần nhất (giây)

    def reset(self):
        """Đặt lại trạng thái bộ điều khiển"""
        if self.pending_send_task and not self.pending_send_task.done():
            self.pending_send_task.cancel()
            # Sau khi hủy tác vụ, tác vụ sẽ được dọn dẹp ở vòng lặp sự kiện tiếp theo, không cần chờ chặn

        self.queue.clear()
        self.play_position = 0
        self.start_timestamp = None  # Được thiết lập bởi gói âm thanh đầu tiên
        self._last_queue_empty_time = 0  # Đặt lại thời gian
        # Xử lý các sự kiện liên quan
        self.queue_empty_event.set()
        self.queue_has_data_event.clear()

    def add_audio(self, opus_packet):
        """Thêm gói âm thanh vào hàng đợi"""
        # Nếu hàng đợi trước đó rỗng, cần điều chỉnh dấu thời gian để duy trì tính liên tục của thời gian phát
        # Nhờ vậy trong lúc chờ gọi công cụ, âm thanh mới thêm vào sẽ không bị phát sớm
        # Nếu khoảng cách rất ngắn (<1 khung hình), nghĩa là truyền phát luồng bình thường, không cần đặt lại
        if len(self.queue) == 0 and self.play_position > 0:
            elapsed_since_empty = (time.monotonic() - self._last_queue_empty_time) * 1000
            # Chỉ khi khoảng cách vượt quá thời lượng 1 khung hình mới coi là "tiếp tục sau khi tạm dừng" thực sự
            if elapsed_since_empty >= self.interval_ms:
                self.start_timestamp = time.monotonic() - (self.play_position / 1000)
                self.logger.bind(tag=TAG).debug(
                    f"Hàng đợi khôi phục từ trạng thái rỗng, đặt lại dấu thời gian, vị trí phát hiện tại: {self.play_position}ms, khoảng cách: {elapsed_since_empty:.0f}ms"
                )

        self.queue.append(("audio", opus_packet))
        # Xử lý các sự kiện liên quan
        self.queue_empty_event.clear()
        self.queue_has_data_event.set()

    def add_message(self, message_callback):
        """
        Thêm tin nhắn vào hàng đợi (gửi ngay lập tức, không chiếm thời gian phát)

        Args:
            message_callback: Hàm callback gửi tin nhắn async def()
        """
        if len(self.queue) == 0 and self.play_position > 0:
            elapsed_since_empty = (time.monotonic() - self._last_queue_empty_time) * 1000
            if elapsed_since_empty >= self.interval_ms:
                self.start_timestamp = time.monotonic() - (self.play_position / 1000)
                self.logger.bind(tag=TAG).debug(
                    f"Hàng đợi khôi phục từ trạng thái rỗng, đặt lại dấu thời gian, vị trí phát hiện tại: {self.play_position}ms, khoảng cách: {elapsed_since_empty:.0f}ms"
                )

        self.queue.append(("message", message_callback))
        # Xử lý các sự kiện liên quan
        self.queue_empty_event.clear()
        self.queue_has_data_event.set()

    def _get_elapsed_ms(self):
        """Lấy thời gian đã trôi qua (ms)"""
        if self.start_timestamp is None:
            return 0
        return (time.monotonic() - self.start_timestamp) * 1000

    async def check_queue(self, send_audio_callback):
        """
        Kiểm tra hàng đợi và gửi âm thanh/tin nhắn đúng thời điểm

        Args:
            send_audio_callback: Hàm callback gửi âm thanh async def(opus_packet)
        """
        while self.queue:
            item = self.queue[0]
            item_type = item[0]

            if item_type == "message":
                # Loại tin nhắn: gửi ngay lập tức, không chiếm thời gian phát
                _, message_callback = item
                self.queue.popleft()
                try:
                    await message_callback()
                except Exception as e:
                    self.logger.bind(tag=TAG).error(f"Gửi tin nhắn thất bại: {e}")
                    raise

            elif item_type == "audio":
                if self.start_timestamp is None:
                    self.start_timestamp = time.monotonic()

                _, opus_packet = item

                # Vòng lặp chờ cho đến khi đến thời điểm gửi
                while True:
                    # Tính chênh lệch thời gian
                    elapsed_ms = self._get_elapsed_ms()
                    output_ms = self.play_position

                    if elapsed_ms < output_ms:
                        # Chưa đến thời điểm gửi, tính thời gian cần chờ
                        wait_ms = output_ms - elapsed_ms

                        # Sau khi chờ xong tiếp tục kiểm tra (cho phép bị ngắt)
                        try:
                            await asyncio.sleep(wait_ms / 1000)
                        except asyncio.CancelledError:
                            self.logger.bind(tag=TAG).debug("Tác vụ gửi âm thanh đã bị hủy")
                            raise
                        # Sau khi kết thúc chờ, kiểm tra lại thời gian (lặp lại về while True)
                    else:
                        # Đã đến thời điểm gửi, thoát khỏi vòng lặp chờ
                        break

                # Đã đến thời điểm gửi, lấy ra khỏi hàng đợi và gửi đi
                self.queue.popleft()
                self.play_position += self.interval_ms
                try:
                    await send_audio_callback(opus_packet)
                except Exception as e:
                    self.logger.bind(tag=TAG).error(f"Gửi âm thanh thất bại: {e}")
                    raise

        # Cập nhật sự kiện sau khi xử lý xong hàng đợi
        self.queue_empty_event.set()
        self.queue_has_data_event.clear()
        self._last_queue_empty_time = time.monotonic()  # Ghi lại thời điểm hàng đợi rỗng

    def start_sending(self, send_audio_callback):
        """
        Khởi chạy tác vụ gửi bất đồng bộ

        Args:
            send_audio_callback: Hàm callback gửi âm thanh

        Returns:
            asyncio.Task: Tác vụ gửi
        """

        async def _send_loop():
            try:
                while True:
                    # Chờ sự kiện hàng đợi có dữ liệu, không dùng polling để tránh tốn CPU
                    await self.queue_has_data_event.wait()

                    await self.check_queue(send_audio_callback)
            except asyncio.CancelledError:
                self.logger.bind(tag=TAG).debug("Vòng lặp gửi âm thanh đã dừng")
            except Exception as e:
                self.logger.bind(tag=TAG).error(f"Lỗi ngoại lệ trong vòng lặp gửi âm thanh: {e}")

        self.pending_send_task = asyncio.create_task(_send_loop())
        return self.pending_send_task

    def stop_sending(self):
        """Dừng tác vụ gửi"""
        if self.pending_send_task and not self.pending_send_task.done():
            self.pending_send_task.cancel()
            self.logger.bind(tag=TAG).debug("Đã hủy tác vụ gửi âm thanh")
