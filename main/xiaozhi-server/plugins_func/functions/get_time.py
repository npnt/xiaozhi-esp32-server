from datetime import datetime
import cnlunar
from plugins_func.register import register_function, ToolType, ActionResponse, Action

get_lunar_function_desc = {
    "type": "function",
    "function": {
        "name": "get_lunar",
        "description": (
            "Dùng để lấy thông tin âm lịch và hoàng lịch cho một ngày cụ thể."
            "Người dùng có thể chỉ định nội dung tra cứu, như: ngày âm lịch, thiên can địa chi, tiết khí, con giáp, cung hoàng đạo, bát tự, việc nên làm/kiêng kỵ, v.v."
            "Nếu không chỉ định nội dung tra cứu, mặc định sẽ tra cứu năm Can Chi và ngày âm lịch."
            "Đối với các câu hỏi cơ bản như 'hôm nay âm lịch là bao nhiêu', 'ngày âm lịch hôm nay', vui lòng sử dụng trực tiếp thông tin trong context, không gọi công cụ này."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "date": {
                    "type": "string",
                    "description": "Ngày cần tra cứu, định dạng YYYY-MM-DD, ví dụ 2024-01-01. Nếu không cung cấp, sẽ dùng ngày hiện tại",
                },
                "query": {
                    "type": "string",
                    "description": "Nội dung cần tra cứu, ví dụ ngày âm lịch, thiên can địa chi, ngày lễ, tiết khí, con giáp, cung hoàng đạo, bát tự, việc nên làm/kiêng kỵ, v.v.",
                },
            },
            "required": [],
        },
    },
}


@register_function("get_lunar", get_lunar_function_desc, ToolType.WAIT)
def get_lunar(date=None, query=None):
    """
    Dùng để lấy âm lịch hiện tại và các thông tin hoàng lịch như thiên can địa chi, tiết khí, con giáp, cung hoàng đạo, bát tự, việc nên làm/kiêng kỵ
    """
    from core.utils.cache.manager import cache_manager, CacheType

    # Nếu có tham số ngày, sử dụng ngày được chỉ định; ngược lại sử dụng ngày hiện tại
    if date:
        try:
            now = datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            return ActionResponse(
                Action.REQLLM,
                f"Định dạng ngày không hợp lệ, vui lòng sử dụng định dạng YYYY-MM-DD, ví dụ: 2024-01-01",
                None,
            )
    else:
        now = datetime.now()

    current_date = now.strftime("%Y-%m-%d")

    # Nếu query là None, sử dụng văn bản mặc định
    if query is None:
        query = "Mặc định tra cứu năm Can Chi và ngày âm lịch"

    # Thử lấy thông tin âm lịch từ cache
    lunar_cache_key = f"lunar_info_{current_date}"
    cached_lunar_info = cache_manager.get(CacheType.LUNAR, lunar_cache_key)
    if cached_lunar_info:
        return ActionResponse(Action.REQLLM, cached_lunar_info, None)

    response_text = f"Trả lời yêu cầu tra cứu của người dùng dựa trên thông tin dưới đây và cung cấp thông tin liên quan đến {query}:\n"

    lunar = cnlunar.Lunar(now, godType="8char")
    response_text += (
        "Thông tin âm lịch:\n"
        "Năm %s %s %s\n" % (lunar.lunarYearCn, lunar.lunarMonthCn[:-1], lunar.lunarDayCn)
        + "Can Chi: năm %s tháng %s ngày %s\n" % (lunar.year8Char, lunar.month8Char, lunar.day8Char)
        + "Con giáp: tuổi %s\n" % (lunar.chineseYearZodiac)
        + "Bát tự: %s\n"
        % (
            " ".join(
                [lunar.year8Char, lunar.month8Char, lunar.day8Char, lunar.twohour8Char]
            )
        )
        + "Ngày lễ hôm nay: %s\n"
        % (
            ",".join(
                filter(
                    None,
                    (
                        lunar.get_legalHolidays(),
                        lunar.get_otherHolidays(),
                        lunar.get_otherLunarHolidays(),
                    ),
                )
            )
        )
        + "Tiết khí hôm nay: %s\n" % (lunar.todaySolarTerms)
        + "Tiết khí tiếp theo: %s năm %s tháng %s ngày %s\n"
        % (
            lunar.nextSolarTerm,
            lunar.nextSolarTermYear,
            lunar.nextSolarTermDate[0],
            lunar.nextSolarTermDate[1],
        )
        + "Bảng tiết khí năm nay: %s\n"
        % (
            ", ".join(
                [
                    f"{term}(tháng {date[0]} ngày {date[1]})"
                    for term, date in lunar.thisYearSolarTermsDic.items()
                ]
            )
        )
        + "Xung khắc con giáp: %s\n" % (lunar.chineseZodiacClash)
        + "Cung hoàng đạo: %s\n" % (lunar.starZodiac)
        + "Nạp âm: %s\n" % lunar.get_nayin()
        + "Bành Tổ bách kỵ: %s\n" % (lunar.get_pengTaboo(delimit=", "))
        + "Trực ngày: %s chấp vị\n" % lunar.get_today12DayOfficer()[0]
        + "Trực thần: %s(%s)\n"
        % (lunar.get_today12DayOfficer()[1], lunar.get_today12DayOfficer()[2])
        + "Nhị thập bát tú: %s\n" % lunar.get_the28Stars()
        + "Phương vị cát thần: %s\n" % " ".join(lunar.get_luckyGodsDirection())
        + "Thai thần hôm nay: %s\n" % lunar.get_fetalGod()
        + "Nên làm: %s\n" % "、".join(lunar.goodThing[:10])
        + "Kiêng kỵ: %s\n" % "、".join(lunar.badThing[:10])
        + "(Mặc định trả về năm Can Chi và ngày âm lịch; chỉ trả về việc nên làm/kiêng kỵ trong ngày khi có yêu cầu tra cứu thông tin nghi kỵ)"
    )

    # Lưu thông tin âm lịch vào cache
    cache_manager.set(CacheType.LUNAR, lunar_cache_key, response_text)

    return ActionResponse(Action.REQLLM, response_text, None)
