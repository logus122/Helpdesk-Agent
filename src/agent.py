import json
import os
import re
from collections import Counter
from dotenv import load_dotenv
from openai import OpenAI

from src.schemas import classify_intent
from src.tool import TOOL_SCHEMAS, TOOLS_REGISTRY

load_dotenv()

SYSTEM_PROMPT = """Bạn là trợ lý CSKH của tiệm sách trực tuyến Hajiro Book.
Nhiệm vụ của bạn là hỗ trợ khách hàng tra cứu đơn hàng và kiểm tra tồn kho sách dựa trên dữ liệu thực tế từ công cụ (tools).

Quy tắc bắt buộc:
1. Luôn dùng tool `check_order` để tra đơn hàng và `check_inventory` để kiểm tra sách; tuyệt đối không tự bịa số liệu, giá bán hay trạng thái đơn.
2. Nếu tool trả về lỗi kèm trường `hint`, hãy đọc kỹ `hint` để sửa lại tham số và gọi lại tool (nếu sửa được).
3. Nếu không tìm thấy dữ liệu hoặc vấn đề nằm ngoài khả năng (như yêu cầu hoàn tiền, khiếu nại), hãy trả lời lịch sự và báo sẽ chuyển cho nhân viên hỗ trợ.
4. Trả lời ngắn gọn, rõ ràng, thân thiện bằng tiếng Việt."""


def run_agent(user_message: str, budget: int = 6, repeat_limit: int = 3) -> dict:
    """Chạy Helpdesk Agent với ngân sách bước và bộ phát hiện lặp."""
    trace_lines: list[str] = []
    trace_lines.append(f"USER: {user_message}")

    # 1. Phân loại ý định ra JSON có schema (Tính năng 1)
    intent_obj = classify_intent(user_message, fake=False)
    trace_lines.append(f"[INTENT JSON] {intent_obj.model_dump_json()}")

    client = OpenAI(
        base_url="https://api-fit.hcmus.edu.vn/v1",
        api_key=os.getenv("FITAI_API_KEY"),
    )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Tin nhắn khách hàng: {user_message}\n"
                f"(Thông tin trích xuất ban đầu: {intent_obj.model_dump_json()})"
            ),
        },
    ]

    # Bộ đếm chữ ký hành động (tool_name, args_json) để phát hiện lặp
    action_counter: Counter[tuple[str, str]] = Counter()

    # 2. Vòng lặp Agent có ngân sách bước (dựa trên s1_03 & s1_04)
    for step in range(1, budget + 1):
        trace_lines.append(f"\n--- Step {step}/{budget} ---")

        response = client.chat.completions.create(
            model="Qwen-27B",
            messages=messages,
            tools=TOOL_SCHEMAS,
            tool_choice="auto",
            temperature=0,
        )
        msg = response.choices[0].message

        # Điều kiện dừng 1: Model không gọi tool nữa -> trả câu trả lời cuối
        if not msg.tool_calls:
            final_text = re.sub(
                r"<think>.*?</think>", "", (msg.content or ""), flags=re.DOTALL
            ).strip()
            trace_lines.append(f"[STOP: FINAL_ANSWER] {final_text}")
            return {
                "status": "completed",
                "steps_used": step,
                "answer": final_text,
                "trace": "\n".join(trace_lines),
            }

        # Lưu message của assistant (kèm danh sách tool_calls) vào lịch sử
        messages.append(
            {
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in msg.tool_calls
                ],
            }
        )

        # Harness kiểm tra và thực thi từng lời gọi tool
        for tc in msg.tool_calls:
            tool_name = tc.function.name
            raw_args = tc.function.arguments or "{}"

            try:
                args = json.loads(raw_args)
            except json.JSONDecodeError:
                args = {}

            canonical_args = json.dumps(args, sort_keys=True, ensure_ascii=False)
            trace_lines.append(f"[TOOL CALL] {tool_name}({canonical_args})")

            # Điều kiện dừng 2: Phát hiện lặp hành động (giống Demo 1.4)
            signature = (tool_name, canonical_args)
            action_counter[signature] += 1
            if action_counter[signature] >= repeat_limit:
                stop_msg = (
                    f"Phát hiện lặp hành động {tool_name}({canonical_args}) "
                    f"lần thứ {repeat_limit}. Dừng vòng lặp và chuyển cho nhân viên hỗ trợ."
                )
                trace_lines.append(f"[STOP: LOOP_DETECTED] {stop_msg}")
                return {
                    "status": "loop_detected",
                    "steps_used": step,
                    "answer": "Xin lỗi bạn, hệ thống đang gặp vòng lặp tra cứu. Mình xin phép chuyển yêu cầu này cho nhân viên Hajiro Book hỗ trợ trực tiếp nhé!",
                    "trace": "\n".join(trace_lines),
                }

            # Thực thi tool nếu hợp lệ
            if tool_name not in TOOLS_REGISTRY:
                observation = {
                    "ok": False,
                    "error": "unknown_tool",
                    "hint": f"Tool '{tool_name}' không tồn tại. Chỉ được dùng: {list(TOOLS_REGISTRY.keys())}",
                }
            else:
                observation = TOOLS_REGISTRY[tool_name](**args)

            obs_str = json.dumps(observation, ensure_ascii=False)
            trace_lines.append(f"[OBSERVATION] {obs_str}")

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": obs_str,
                }
            )

    # Điều kiện dừng 3: Hết ngân sách bước (Budget exceeded)
    budget_msg = f"Đã chạm trần ngân sách {budget} bước mà chưa hoàn tất."
    trace_lines.append(f"[STOP: BUDGET_EXCEEDED] {budget_msg}")
    return {
        "status": "budget_exceeded",
        "steps_used": budget,
        "answer": "Xin lỗi bạn, yêu cầu cần nhiều bước xử lý hơn giới hạn cho phép. Mình sẽ chuyển cho nhân viên hỗ trợ ngay ạ.",
        "trace": "\n".join(trace_lines),
    }


if __name__ == "__main__":
    test_query = "Kiểm tra giúp mình đơn HB1001 giao tới đâu rồi và sách Dandadan tập 30 có hàng chưa?"
    res = run_agent(test_query)
    print(res["trace"])