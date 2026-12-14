import json
import re
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def check_order(order_id: str) -> dict:
    """Tra cứu trạng thái và thông tin chi tiết của đơn hàng theo mã đơn."""
    normalized_id = (order_id or "").strip().upper()

    if not re.fullmatch(r"HB\d{4}", normalized_id):
        return {
            "ok": False,
            "error": "invalid_order_id",
            "hint": "Mã đơn hàng của Hajiro Book phải có dạng 'HB' theo sau bởi 4 chữ số (ví dụ: HB1001). Hãy chuẩn hóa lại mã đơn và gọi lại tool.",
        }

    with open(DATA_DIR / "orders.json", "r", encoding="utf-8") as f:
        orders = json.load(f)

    if normalized_id not in orders:
        return {
            "ok": False,
            "error": "order_not_found",
            "hint": f"Không tìm thấy đơn hàng {normalized_id} trong hệ thống. Hãy báo khách kiểm tra lại mã đơn.",
        }

    return {"ok": True, "order_id": normalized_id, **orders[normalized_id]}


def check_inventory(keyword: str) -> dict:
    """Tìm kiếm sách trong kho theo tên sách hoặc từ khóa để kiểm tra tồn kho và giá bán."""
    query = (keyword or "").strip().lower()
    if not query:
        return {
            "ok": False,
            "error": "empty_keyword",
            "hint": "Cần truyền tên sách hoặc từ khóa cần tìm (ví dụ: 'Dandadan', 'Nhà Giả Kim').",
        }

    with open(DATA_DIR / "inventory.json", "r", encoding="utf-8") as f:
        inventory = json.load(f)

    matches = [book for book in inventory if query in book["title"].lower()]

    if not matches:
        return {
            "ok": False,
            "error": "book_not_found",
            "hint": f"Không tìm thấy sách khớp với '{keyword}'. Thử tìm bằng từ khóa ngắn hơn (ví dụ chỉ tên bộ truyện).",
        }

    return {"ok": True, "count": len(matches), "results": matches}


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "check_order",
            "description": "Tra cứu trạng thái giao hàng và thông tin đơn hàng tại Hajiro Book. Chỉ đọc (Read-only).",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "Mã đơn hàng định dạng DH + 4 chữ số, ví dụ: DH1001",
                    }
                },
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_inventory",
            "description": "Kiểm tra số lượng tồn kho, giá bán và tình trạng phát hành của sách theo tên hoặc từ khóa. Chỉ đọc (Read-only).",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": "Tên sách hoặc tên bộ truyện cần tra cứu, ví dụ: 'Dandadan' hoặc 'Nhà Giả Kim'",
                    }
                },
                "required": ["keyword"],
            },
        },
    },
]

TOOLS_REGISTRY = {
    "check_order": check_order,
    "check_inventory": check_inventory,
}


if __name__ == "__main__":
    print("1. Test sai format:", check_order("1001"))
    print("2. Test đúng format:", check_order("hb1001"))
    print("3. Test tồn kho:", check_inventory("Dandadan"))