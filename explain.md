bds_spider 
- giới hạn cào max 999999 (số lớn để đảm bảo cào được nhiều nhất có thể)
- domain bds.com.vn

- start_requests: lấy data từ 5 chuyên mục
  + nhà mặt phố
  + nhà riêng
  + căn hộ chung cu
  + nhà biệt thự liền kề
--> scrapy.request theo thứ tự chuyên mục

- parse_home_page: lấy url của các chuyên mục theo từng khu vực (dựa vào province ban đầu), truy cập bằng css 
<ul class="list-menu-nhadat-service clearfix">
  <li>
    <h3><a href="https://bds.com.vn/mua-ban-nha-dat-quan-dong-da"  title="Mua bán nhà đất Quận Đống Đa">Quận Đống Đa</a> <i>(9430)</i></h3>
  </li>

- parse_province_page: xử lý nhảy trang
  + nếu có trang nhảy chỉ định -> nhảy thẳng tới đó
  + nếu không có chỉ định
    ~ tới dev title-item-nhadat để lấy link từng bài viết chi tiết (nếu ở trang 1 thì dev khác nhưng cơ bản là tương tự), gọi parse_real_estate_page
    ~ tự động chuyển trang khi chưa đạt tới giới hạn lấy

- parse_real_estate_page: 
lưu trữ các bài viết vào file bds_item, chia theo từng miền (title, description, price, square,...)

pipelines
- TextNormalizePipeline: sử dụng underthesea để chuẩn hóa và demoji để loại bỏ emoji trong title, description và address

- AddressCorrection: xử lý địa chỉ, tách địa chỉ thành từng thành phần (tỉnh, quận, phường), nếu không tìm thấy chính xác thì sử dụng geoapivietnam để đoán đúng 

- FieldsPreprocessingPipeline: đưa dữ liệu về dạng số, bao gồm diện tích (bỏ đơn vị, chuyển về float), giá (truyển về sang vnd), ngày đăng(y/m/n)

- DuplicateCheckPipeline: lọc các bài tương tự nhau bằng cosine similarity (chuyển sang tf-idf rồi tính), nếu tiêu đề giống 95% hoặc nội dung giống 99% thì loại bỏ
