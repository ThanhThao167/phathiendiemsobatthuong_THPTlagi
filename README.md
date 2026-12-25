<img src="hinh/logo.webp" alt="Logo Trường THPT La Gi" width="140">

# Xây dựng ứng dụng Python phát hiện và cảnh báo điểm số bất thường

**Trường THPT La Gi – Sở Giáo dục và Đào tạo Lâm Đồng**
Sáng kiến kinh nghiệm của cô **Triệu Thị Kim Khoa** và cô **Trương Ngọc Đan Thanh** · Liên hệ: khoatrieu0988@gmail.com

Ứng dụng web giúp giáo viên bộ môn tải lên bảng điểm của mình và thấy ngay điểm bất thường của từng lớp.

## Chức năng

- Đọc trực tiếp biểu mẫu nhập điểm của trường (`.xls`, `.xlsx`, `.csv`), mỗi lớp một sheet, nhiều tệp cùng lúc. Cột "Mã học sinh" có thể để ẩn hoặc không có.
- **Xem từng lớp**: chọn lớp, chọn ngưỡng Z-score, thấy ngay các vấn đề của lớp, em còn thiếu điểm trong khi lớp đã có, biểu đồ và bảng điểm tô màu.
- **Tổng hợp các lớp đang dạy**: đánh giá riêng từng khối 10, 11, 12; mỗi lớp chỉ được so với các lớp cùng khối (điểm trung bình từng cột, tỉ lệ mức kết quả).
- Báo cáo Excel, biểu mẫu trống và bảng điểm demo môn Tin học.
- Đối chiếu với danh sách toàn trường (không bắt buộc); ẩn họ tên và mã khi trình chiếu.

## Tiêu chí

| Mức | Dấu hiệu |
|---|---|
| 🔴 Cần sửa | Điểm ngoài 0–10; gõ sai dạng số; quá một chữ số thập phân; ĐTB sai công thức; trùng mã; không khớp danh sách trường |
| 🟠 Nên kiểm tra | Thiếu điểm so với lớp; điểm 0; điểm rất khác lạ |
| 🟡 Theo dõi | \|Z\| vượt ngưỡng đang chọn (mặc định 3) so với lớp (và lệch từ 1,5 điểm); lệch từ 3 điểm so với các cột còn lại của em; thường xuyên và định kỳ chênh từ 2,5 điểm |

Điểm bất thường không có nghĩa là điểm sai. Giáo viên là người quyết định cuối cùng.

## Chạy trên máy tính

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Đưa lên Streamlit Community Cloud

1. Đăng nhập https://share.streamlit.io bằng tài khoản GitHub.
2. Chọn **Create app**, chọn kho mã này, nhánh `main`, tệp chính `app.py`.
3. Bấm **Deploy** và chờ vài phút.

## Dữ liệu

Mọi tệp trong `data_mau/` là **dữ liệu mô phỏng**: họ tên, mã học sinh (bắt đầu bằng 99), ngày sinh và điểm đều do máy sinh.
`loi_da_cai_dat.csv` ghi vị trí các lỗi đã cài để kiểm chứng. **Không đưa bảng điểm thật lên GitHub**; `.gitignore` đã chặn sẵn tệp Excel và CSV ngoài `data_mau/`.

```bash
python cong_cu/sinh_du_lieu.py   # sinh lại dữ liệu mẫu
python cong_cu/danh_gia.py       # đo tỉ lệ tìm thấy lỗi
python -m pytest -q              # kiểm thử (cần pip install pytest)
```

## Tham khảo

Kế thừa tiêu chí Z-score và độ lệch cá biệt từ SKKN “Phát hiện bất thường trong dữ liệu điểm học sinh bằng Python” của cô Nguyễn Thị Thanh Thảo, Trường THPT Marie Curie:
https://github.com/ThanhThao167/Phathiendiemsobatthuong
