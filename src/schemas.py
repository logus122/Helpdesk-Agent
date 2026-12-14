import os
import re
from typing import Literal
import json
from pydantic import BaseModel, Field, ValidationError, field_validator
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

IntentType = Literal[
    "check_order",
    "check_stock",
    "return_refund",
    "policy_faq",
    "other",
]


class IntentClassification(BaseModel):
    intent: IntentType = Field(
        description="Phân loại ý định chính của khách hàng vào 1 trong 5 nhóm của Hajiro Book."
    )
    order_id: str | None = Field(
        default=None,
        description="Mã đơn hàng nếu có (ví dụ: DH1001, DH3005). Trả về null nếu khách không đề cập.",
    )
    phone: str | None = Field(
        default=None,
        description="Số điện thoại liên hệ của khách hàng (10 chữ số, bắt đầu bằng 0). Trả về null nếu không có.",
    )

    @field_validator("order_id")
    @classmethod
    def normalize_order_id(cls, v: str | None) -> str | None:
        return v.strip().upper() if v else None


def classify_intent(user_message: str, fake: bool = True, max_retries: int = 2) -> IntentClassification:
    """Phân loại ý định và bóc tách order_id, phone từ tin nhắn khách hàng."""
    if fake:
        # Logic giả lập bằng regex/từ khóa để test offline không cần API key
        order_match = re.search(r"\bDH\d{4}\b", user_message, re.IGNORECASE)
        phone_match = re.search(r"\b0\d{9}\b", user_message)
        text = user_message.lower()

        if any(w in text for w in ["đơn", "giao tới đâu", "vận đơn", "dh"]):
            intent: IntentType = "check_order"
        elif any(w in text for w in ["còn hàng", "tập", "tồn kho", "giá bao nhiêu", "truyện"]):
            intent = "check_stock"
        elif any(w in text for w in ["hoàn tiền", "đổi trả", "rách", "thiếu quà", "lỗi"]):
            intent = "return_refund"
        elif any(w in text for w in ["chính sách", "phí ship", "vận chuyển", "bảo hành"]):
            intent = "policy_faq"
        else:
            intent = "other"

        return IntentClassification(
            intent=intent,
            order_id=order_match.group(0) if order_match else None,
            phone=phone_match.group(0) if phone_match else None,
        )

    # 1. Khởi tạo client trỏ về server của Khoa CNTT
    client = OpenAI(
        base_url="https://api-fit.hcmus.edu.vn/v1",
        api_key=os.getenv("FITAI_API_KEY"),
    )

    # 2. Nhúng JSON Schema của Pydantic vào system prompt
    schema_str = json.dumps(IntentClassification.model_json_schema(), ensure_ascii=False)
    messages = [
        {
            "role": "system",
            "content": (
                "Bạn là hệ thống phân loại ý định khách hàng cho tiệm sách Hajiro Book. "
                "Chỉ trả về duy nhất một đối tượng JSON hợp lệ, không giải thích thêm, "
                "tuân thủ đúng JSON Schema sau:\n"
                f"{schema_str}"
            ),
        },
        {"role": "user", "content": user_message},
    ]

    # 3. Gọi Qwen-27B + Validate bằng Pydantic + Retry nếu sai schema
    for attempt in range(max_retries + 1):
        response = client.chat.completions.create(
            model="Qwen-27B",
            messages=messages,
            temperature=0,
        )
        raw_content = (response.choices[0].message.content or "{}").strip()

        # Cắt bỏ markdown ```json ... ``` nếu Qwen-27B tự động bọc vào
        if raw_content.startswith("```"):
            raw_content = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_content, flags=re.DOTALL).strip()

        try:
            return IntentClassification.model_validate_json(raw_content)
        except ValidationError as e:
            if attempt == max_retries:
                raise RuntimeError(f"Model trả sai schema sau {max_retries + 1} lần thử: {e}")
            messages.append({"role": "assistant", "content": raw_content})
            messages.append({
                "role": "user",
                "content": f"JSON bạn trả về bị lỗi validation:\n{e}\nHãy sửa lại cho đúng schema.",
            })
    raise NotImplementedError("Hãy điền code gọi LLM API của bạn ở đây khi chạy chế độ real.")


if __name__ == "__main__":
    # Chạy thử nghiệm nhanh để kiểm tra schema hoạt động
    samples = [
        "Kiểm tra giúp mình đơn hàng DH1001 giao tới đâu rồi? SĐT 0901234567",
        "Bộ truyện Dandadan đã có tập 30 chưa shop?",
        "Chào shop nhé!",
    ]
    for msg in samples:
        res = classify_intent(msg, fake=True)
        print(f"Input: {msg}\nOutput JSON: {res.model_dump_json()}\n")