from pathlib import Path
from src.agent import run_agent

SAMPLE_QUERIES = [
    "Kiểm tra giúp mình đơn hàng HB1001 giao tới đâu rồi? SĐT của mình là 0901234567. Tiện cho hỏi truyện Dandadan tập 30 có hàng chưa shop?",
    "Xem giúp mình đơn 1002 giao thành công chưa nhé.",
    "Sách trong đơn HB3005 bị thiếu bookmark quà tặng kèm, shop hoàn tiền giúp mình nhé.",
]


def main() -> None:
    runs_dir = Path(__file__).resolve().parent.parent / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    output_file = runs_dir / "buoi1.txt"

    sections: list[str] = []
    sections.append("=== LAB BUỔI 1: HELPDESK AGENT - HAJIRO BOOK ===\n")

    for idx, query in enumerate(SAMPLE_QUERIES, start=1):
        print(f"Đang chạy câu hỏi mẫu {idx}/3...")
        result = run_agent(query, budget=6, repeat_limit=3)

        block = [
            f"{'=' * 60}",
            f"CASE {idx} | STATUS: {result['status']} | STEPS USED: {result['steps_used']}",
            f"{'=' * 60}",
            result["trace"],
            "",
        ]
        sections.append("\n".join(block))

    full_output = "\n".join(sections)
    output_file.write_text(full_output, encoding="utf-8")
    print(f"\nHoàn tất! Đã lưu toàn bộ kết quả vào: {output_file}")


if __name__ == "__main__":
    main()