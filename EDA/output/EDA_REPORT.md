# Báo cáo EDA - dữ liệu bất động sản

## Tổng quan
- Số file JSON duyệt: **302**
- Số file không đọc được hoặc không phải danh sách JSON: **1**
- Số bản ghi hợp lệ: **3,728**
- Số bài đăng có post_id duy nhất: **3,728**
- Bản ghi lặp theo post_id: **0**
- Bản ghi lặp theo link: **0**
- Khoảng ngày đăng: **2022-08-04 00:00:00 -> 2026-06-17 00:00:00**

## Thống kê cột số
- Giá trung vị: **5,20 tỷ đồng**
- Diện tích trung vị: **100,00 m2**
- Giá/m2 trung vị: **50,50 triệu đồng/m2**
- Tỷ lệ thiếu giá: **13,30%**
- Tỷ lệ thiếu diện tích: **3,57%**
- Bản ghi có giá >100 tỷ: **44**
- Bản ghi có diện tích >1000 m2: **75**

## Loại bất động sản
- Nhà phố: 1,749 (46.9%)
- Nhà riêng: 701 (18.8%)
- Biệt thự: 676 (18.1%)
- Chung cư: 602 (16.1%)

## Top tỉnh/thành
- Đà Nẵng: 178 (4.8%)
- Hồ Chí Minh: 178 (4.8%)
- Bình Dương: 175 (4.7%)
- Hà Nội: 173 (4.6%)
- Khánh Hòa: 164 (4.4%)
- Lâm Đồng: 154 (4.1%)
- Thừa Thiên Huế: 118 (3.2%)
- Quảng Ninh: 106 (2.8%)
- Hải Phòng: 105 (2.8%)
- Bình Định: 99 (2.7%)
- Vĩnh Phúc: 99 (2.7%)
- Bình Thuận: 96 (2.6%)
- Bắc Ninh: 95 (2.5%)
- Đồng Nai: 95 (2.5%)
- Thanh Hóa: 92 (2.5%)

## Giá nhà trung vị theo tỉnh/thành
- Hà Nội: 22,80 tỷ đồng (trung vị 289,72 triệu/m2, 159 bài)
- Lâm Đồng: 12,50 tỷ đồng (trung vị 99,11 triệu/m2, 149 bài)
- Đà Nẵng: 12,00 tỷ đồng (trung vị 114,13 triệu/m2, 164 bài)
- Hồ Chí Minh: 10,00 tỷ đồng (trung vị 123,27 triệu/m2, 161 bài)
- Điện Biên: 8,89 tỷ đồng (trung vị 118,51 triệu/m2, 3 bài)
- Hà Giang: 8,60 tỷ đồng (trung vị 94,09 triệu/m2, 1 bài)
- Phú Yên: 8,00 tỷ đồng (trung vị 62,50 triệu/m2, 40 bài)
- Hưng Yên: 8,00 tỷ đồng (trung vị 102,40 triệu/m2, 67 bài)
- Quảng Nam: 8,00 tỷ đồng (trung vị 57,73 triệu/m2, 69 bài)
- Khánh Hòa: 7,90 tỷ đồng (trung vị 90,58 triệu/m2, 153 bài)
- Nam Định: 7,00 tỷ đồng (trung vị 89,74 triệu/m2, 5 bài)
- Thừa Thiên Huế: 6,65 tỷ đồng (trung vị 57,14 triệu/m2, 103 bài)
- Hòa Bình: 6,00 tỷ đồng (trung vị 20,41 triệu/m2, 46 bài)
- Sơn La: 6,00 tỷ đồng (trung vị 48,52 triệu/m2, 32 bài)
- Quảng Ngãi: 5,85 tỷ đồng (trung vị 52,59 triệu/m2, 30 bài)

## Xu hướng giá nhà chung theo năm
- Năm 2022: trung vị 2,80 tỷ đồng (287 bài); năm cơ sở trong dữ liệu
- Năm 2023: trung vị 2,70 tỷ đồng (477 bài); tăng -3,57% so với năm trước
- Năm 2024: trung vị 3,98 tỷ đồng (526 bài); tăng 47,22% so với năm trước
- Năm 2025: trung vị 4,00 tỷ đồng (546 bài); tăng 0,63% so với năm trước
- Năm 2026: trung vị 8,89 tỷ đồng (1,396 bài); tăng 122,22% so với năm trước

- Lưu ý: xu hướng này phản ánh bài đăng trong mẫu crawl, không phải chỉ số giá thị trường chính thức.

## Quan sát dữ liệu
- Giá và diện tích phân bố lệch phải; nên dùng trung vị và phân vị khi mô hình.
- Không phát hiện bản ghi trùng post_id hoặc link trong dữ liệu hiện tại.
- Giá và diện tích có giá trị cực lớn bất thường, có thể là ngoại lai hoặc lỗi crawler.
- Giá/m2 là biến hình thành từ giá và diện tích, nên được xem là biến hỗ trợ so sánh khu vực.
- Cần xử lý trường hợp thiếu giá, thiếu diện tích và nhiều trường extra_infos trước modeling.

## Bước tiếp theo
1. Kiểm tra ngoại lai sau khi cắt theo phân vị hợp lý.
2. Giữ post_id/link làm khóa duy nhất và kiểm tra lại khi crawl thêm dữ liệu.
3. Tách dữ liệu theo loại bất động sản và tỉnh/thành trước khi xây mô hình.
4. Cân nhắc các chiến lược suy đoán hoặc loại bỏ bản ghi thiếu giá/diện tích.

## Truong hop file loi
- `crawled_data\ba-ria-vung-tau\bds68_spider_ba-ria-vung-tau_nhamatpho.json`