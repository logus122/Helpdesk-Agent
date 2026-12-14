# Helpdesk Agent - Hajiro Book

## Giới thiệu doanh nghiệp
**Hajiro Book** là cửa hàng bán lẻ trực tuyến chuyên cung cấp các ấn phẩm sách bản quyền đa dạng như tiểu thuyết, truyện tranh (manga/comic), sách kỹ năng và sách giáo khoa.

Hệ thống **Helpdesk Agent** được xây dựng nhằm tự động hóa quy trình tiếp nhận, phân loại yêu cầu của khách hàng, hỗ trợ tra cứu trạng thái đơn hàng và kiểm tra tình trạng tồn kho theo thời gian thực.

## 5 loại yêu cầu khách hàng thường gặp (`intent`)

1. **`check_order` (Tra cứu đơn hàng):** Khách hàng hỏi về trạng thái xử lý, tiến độ giao hàng, mã vận đơn hoặc thông tin chi tiết của một đơn đã đặt.
   - *Ví dụ:* "Kiểm tra giúp mình đơn hàng HB1001 giao tới đâu rồi?"
2. **`check_stock` (Kiểm tra tồn kho):** Khách hàng hỏi về tình trạng còn hàng, số lượng tồn, giá bán hoặc lịch phát hành của một đầu sách, tập truyện hay phiên bản (bản thường/bản đặc biệt) cụ thể.
   - *Ví dụ:* "Bộ truyện Dandadan đã có tập 30 chưa shop, giá bao nhiêu vậy?"
3. **`return_refund` (Đổi trả & Hoàn tiền):** Khách hàng phản ánh sản phẩm gặp lỗi (rách, móp góc, in lỗi, thiếu quà tặng kèm) và yêu cầu đổi mới hoặc hoàn tiền.
   - *Ví dụ:* "Sách trong đơn HB3005 bị thiếu bookmark quà tặng kèm, shop gửi bù hoặc hoàn tiền giúp mình nhé."
4. **`policy_faq` (Hỏi chính sách cửa hàng):** Khách hàng thắc mắc về biểu phí vận chuyển, thời gian giao hàng dự kiến, điều kiện bảo hành hoặc quy định đổi trả.
   - *Ví dụ:* "Shop có hỗ trợ miễn phí vận chuyển trong bán kính 5 km không?"
5. **`other` (Khác / Ngoài phạm vi):** Các tin nhắn chào hỏi xã giao, spam hoặc những câu hỏi không liên quan đến sản phẩm và dịch vụ của cửa hàng.
   - *Ví dụ:* "Chào shop, chúc shop một ngày tốt lành!"