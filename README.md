# ChatGPT API: bộ cài cho Windows

Trang tải bộ cài. Phần mềm dùng tài khoản ChatGPT của bạn để trả lời, và mở một địa chỉ API trong mạng riêng cho hệ thống backend của bạn gọi. Không cần khóa API trả tiền theo lượt.

Đây không phải sản phẩm của OpenAI.

## Tải bản nào

| | **App** | **Dịch vụ** |
|---|---|---|
| Hợp với | Máy bạn đang dùng hằng ngày | Máy để chạy 24/7 |
| Khi nào chạy | Sau khi bạn đăng nhập Windows | Ngay khi bật máy |
| Quyền quản trị khi cài | Không cần | Cần |
| Trả lời bằng | Tài khoản ChatGPT trả phí, hoặc trang ChatGPT mở trong app | Tài khoản ChatGPT trả phí |
| Tải ở | [Release có tag `app`](https://github.com/leocapitalgroup/chatgpt-api-releases/releases/tag/app) | [Release mới nhất](https://github.com/leocapitalgroup/chatgpt-api-releases/releases/latest) |
| Tệp cần tải | `ChatGPT-API-App-Setup-<phiên bản>.exe`, chọn số lớn nhất | `ChatGPT-API-Service-Setup-<phiên bản>.exe` |

Mỗi máy nên cài một bản, vì hai bản mặc định dùng chung cổng.

Các tệp `latest.json`, `latest-app.json` và **Source code** không cần tải.

## Cài

Cần Windows 10 (bản 1809 trở lên) hoặc Windows 11, 64-bit.

1. Chạy tệp vừa tải. Bộ cài chưa có chữ ký số nên Windows có thể hiện **Windows protected your PC**: bấm **More info**, rồi **Run anyway**. Chỉ làm vậy với tệp tải từ trang này.
2. Để nguyên các mục đã chọn, bấm **Tiếp**, rồi **Cài đặt**.
3. Phần mềm tự mở và hướng dẫn các bước còn lại: đăng nhập ChatGPT, chọn địa chỉ, tạo token cho backend.

Muốn kiểm tệp tải về: so mã `sha256` hiện cạnh tệp ở trang release với kết quả lệnh này (sửa tên tệp cho đúng):

```powershell
Get-FileHash "$env:USERPROFILE\Downloads\<tên tệp>.exe"
```

## Hướng dẫn

| Tài liệu | Nội dung |
|---|---|
| [Cài và dùng app](docs/CAI_DAT_APP.md) | Thiết lập lần đầu, dùng hằng ngày, xử lý lỗi |
| [Cài và dùng dịch vụ](docs/CAI_DAT_DICH_VU.md) | Như trên, thêm khôi phục từ bản sao lưu và chuyển sang máy khác |
| [Cấu hình mạng](docs/CAU_HINH_MANG.md) | Cho backend trong mạng nội bộ, qua VPN hoặc tên miền gọi vào |
| [Tích hợp backend](docs/TICH_HOP_BACKEND.md) | Cho lập trình viên: cách gọi API, mã lỗi, mã mẫu |

Hướng dẫn viết theo bản mới nhất. Bản cũ hơn có thể thiếu vài nút hoặc tính năng.

## Cập nhật

Phần mềm tự kiểm bản mới mỗi 6 giờ và báo khi có. Bấm nút cập nhật trong phần mềm, hoặc tải bộ cài mới và chạy đè lên. **Không gỡ bản cũ**: tài khoản, token và lịch sử giữ nguyên. Không chạy bộ cài cũ đè lên bản mới.
