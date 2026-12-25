# Cài đặt và sử dụng ChatGPT API App (bản .exe)

Dành cho người dùng, không cần mã nguồn hay kiến thức lập trình. App dùng tài khoản ChatGPT của bạn để trả lời, và mở một địa chỉ API trong mạng riêng cho backend của bạn gọi.

## 1. Chọn app hay dịch vụ

| | **App** (tài liệu này) | **Dịch vụ** ([CAI_DAT_DICH_VU.md](CAI_DAT_DICH_VU.md)) |
|---|---|---|
| Hợp với | Máy bạn đang dùng hằng ngày | Máy để chạy 24/7 |
| Khi nào chạy | Sau khi bạn đăng nhập Windows | Ngay khi bật máy, chưa cần đăng nhập Windows |
| Quyền quản trị khi cài | Không cần | Cần |
| Trả lời bằng | Tài khoản API, hoặc trang ChatGPT mở sẵn trong app (đăng nhập hay làm khách đều được) | Chỉ tài khoản API |
| Lưu lịch sử | Tệp mã hóa trên máy | Cơ sở dữ liệu có mã hóa, tự sao lưu mỗi ngày |

Mỗi máy nên cài một bản, vì hai bản mặc định dùng chung cổng. Cần cả hai trên một máy: ở một bản, mở **Cài đặt** → **Nâng cao** và đổi ô **Cổng** (bản dịch vụ ghi là **Cổng API**), ví dụ 9443, rồi sửa địa chỉ ở backend của bản đó. Đừng đăng nhập tài khoản ở hai bản cùng lúc.

"Tài khoản API" trong app là tài khoản ChatGPT trả phí của bạn, đăng nhập qua trang của OpenAI. Không phải khóa API trả tiền theo lượt.

## 2. Cài

Cần Windows 10 (bản 1809 trở lên) hoặc Windows 11, 64-bit.

1. Tải bộ cài ở [trang phát hành](https://github.com/leocapitalgroup/chatgpt-api-releases/releases/tag/app): tệp `ChatGPT-API-App-Setup-<phiên bản>.exe`. Chỉ tải từ trang này.
2. Chạy tệp vừa tải. Bộ cài chưa có chữ ký số nên Windows có thể hiện **Windows protected your PC**: bấm **More info**, rồi **Run anyway**.
3. Mục **Tạo lối tắt trên màn hình** đã chọn sẵn, không cần thì bỏ. Bấm **Tiếp**, rồi **Cài đặt**. Thường xong dưới một phút.
4. Để nguyên ô **Mở app**, bấm **Hoàn tất**.

App cài riêng cho người dùng Windows đang đăng nhập. Mở lại bằng tên **ChatGPT API App** trong menu Start.

## 3. Thiết lập lần đầu

Trang **Tổng quan** có khung **Việc cần làm** liệt kê những gì còn thiếu, bấm nút ở mỗi dòng để tới đúng chỗ.

### 3.1 Đăng nhập ChatGPT

Vào trang **Tài khoản**. Có hai cách trả lời, làm một hoặc cả hai:

- **Tài khoản API** (nên dùng, nhanh và ổn định hơn): giữ tên gợi ý, bấm **Thêm tài khoản**, đăng nhập ở trang vừa mở trong trình duyệt. Cần gói ChatGPT trả phí. Có nhiều tài khoản thì thêm từng cái với tên khác nhau.
- **Trang ChatGPT**: bấm **Đăng nhập** ở khung **Trang ChatGPT**, đăng nhập ngay trong app. Không đăng nhập thì trang vẫn trả lời như khách: ít lượt hơn, không gửi được tệp.

App dùng tài khoản API trước, không có thì dùng trang ChatGPT. Khi đã đăng nhập, app lưu chữ của các cuộc qua trang ChatGPT trên máy này (có mã hóa) để tự nối tiếp khi cuộc bị đầy; không muốn thì tắt ở **Cài đặt**.

Mỗi tài khoản ChatGPT chỉ thêm được một lần. Muốn thêm tài khoản khác, đổi tài khoản ChatGPT trong trình duyệt trước rồi bấm **Thêm tài khoản**.

### 3.2 Hỏi thử

Vào trang **Chat**, gõ câu hỏi rồi nhấn Enter. Có câu trả lời là phần ChatGPT đã xong. Chỉ dùng app để chat thì dừng ở đây được.

Có nhiều tài khoản API thì chọn tài khoản trả lời ở ô **Tài khoản** dưới khung nhập. Để **Tài khoản: tự chọn** thì app tự chia.

### 3.3 Cho backend gọi vào

**Backend chạy trên chính máy này:** không cần đổi gì, sang mục 3.4.

**Backend ở máy khác:**

1. Backend ở ngoài mạng nhà hoặc văn phòng (ví dụ VPS) thì cài VPN, chẳng hạn Tailscale, trên cả hai máy trước. Không mở cổng trên router.
2. Vào trang **Cài đặt**, khung **Kết nối**: ô **Địa chỉ của máy này** chọn dòng **VPN** hoặc **Mạng nội bộ**.
3. Ô **Máy được phép gọi**: chọn cả mạng đó, hoặc **Chỉ các máy tôi chọn** rồi nhập IP máy backend và bấm **Thêm**. Qua VPN thì dùng IP VPN của máy đó, dạng `100.x.x.x` với Tailscale, không phải IP công cộng.
4. Bấm **Lưu và khởi động lại app**.
5. Mở tường lửa (IP xem ở cuối mục này). Bấm Start, gõ `PowerShell`, chọn **Run as administrator**, rồi chạy lệnh dưới, thay `192.168.1.20` bằng đúng IP máy backend ở bước 3 (cho cả mạng thì ghi dải, vd. `192.168.1.0/24`). Đã đổi **Cổng** của app thì thay cả `8443`:

```powershell
New-NetFirewallRule -DisplayName "ChatGPT API App" -Direction Inbound -Protocol TCP -LocalPort 8443 -RemoteAddress 192.168.1.20 -Action Allow
```

**Xem IP của một máy Windows:** mở PowerShell, chạy `ipconfig`. Dòng **IPv4 Address** của card đang dùng là IP mạng nội bộ (thường `192.168.x.x`).

**Cài Tailscale (khi hai máy không cùng mạng):**

1. Trên **cả hai máy**, tải ở https://tailscale.com/download, cài rồi đăng nhập **cùng một tài khoản** Tailscale.
2. Bấm biểu tượng Tailscale cạnh đồng hồ để xem IP của từng máy, dạng `100.x.x.x`. Trên Linux: `tailscale ip -4`.
3. Mở lại trang **Cài đặt** của app: ô **Địa chỉ của máy này** có thêm dòng **VPN**.

### 3.4 Tạo token

1. Vào trang **Kết nối backend**, khung **Token backend**: giữ tên gợi ý, bấm **Tạo token**.
2. Bấm **Tải gói kết nối** và lưu tệp zip: trong đó có sẵn địa chỉ, token và mã mẫu, đưa cả tệp sang máy backend. Hoặc bấm **Chép token**. Token chỉ hiện một lần; mất thì tạo token khác.
3. Chép **Địa chỉ** ở khung **Thông tin cho backend**.

Backend chỉ cần hai thứ này. Thử từ máy backend, thay địa chỉ (cả cổng nếu đã đổi) và token của bạn:

```powershell
curl.exe -H "Authorization: Bearer TOKEN_CUA_BAN" http://192.168.1.10:8443/v1/health
```

Hiện ra một dòng JSON có `"engine"` là đã thông. Cách viết mã gọi API: [TICH_HOP_BACKEND.md](TICH_HOP_BACKEND.md).

### 3.5 Để app luôn chạy

1. Trang **Cài đặt**, khung **Khởi động**: tích **Tự chạy khi đăng nhập Windows, ẩn ở khay hệ thống**.
2. Tắt chế độ ngủ: Settings → System → Power, đặt mục ngủ khi cắm điện là **Never**. Máy ngủ thì backend không gọi được. Chưa tắt thì khung **Việc cần làm** nhắc, có nút mở đúng trang cài đặt này.
3. Nên bật **Cảnh báo Telegram** ở trang **Cài đặt** để biết khi tài khoản cần đăng nhập lại, ổ đĩa sắp đầy hay app vừa bị tắt ngang.

App chỉ chạy khi bạn đã đăng nhập Windows. Máy phải tự chạy lại sau khi mất điện thì nên dùng bản dịch vụ.

## 4. Dùng hằng ngày

- **Đóng cửa sổ** thì app vẫn chạy ở khay hệ thống, cạnh đồng hồ (có thể nằm sau mũi tên **^**). Bấm biểu tượng để mở lại.
- **Màu biểu tượng:** xanh là tốt, vàng là cần xem, đỏ là đang hỏng, xám là API đang tắt.
- **Tắt hẳn:** chuột phải biểu tượng, chọn **Thoát hẳn**. Backend không gọi được cho tới khi mở lại.
- **Tạm ngừng nhận tin:** nút **Tắt API** ở trang **Tổng quan**.

| Trang | Dùng để |
|---|---|
| **Tổng quan** | Tình trạng, địa chỉ cho backend, việc cần làm |
| **Chat** | Hỏi ngay trong app: gửi tệp, hỏi lại hoặc sửa câu cuối, đặt chỉ dẫn cho cuộc, mở lại cuộc cũ ở danh sách bên trái |
| **Tài khoản** | Thêm tài khoản, xem token đã dùng 5 giờ qua; nút **Khác…** để đặt **Mức cảnh báo**, tạm dừng, gỡ; đăng nhập trang ChatGPT |
| **Kết nối backend** | Địa chỉ, token, giới hạn từng token, máy vừa gọi tới |
| **Hội thoại** | Xem, tìm, xóa các cuộc đã lưu |
| **Nhật ký** | 100 yêu cầu gần nhất và backend đã gửi, cảnh báo, tệp log |
| **Thống kê** | Số tin và số token theo ngày, backend, tài khoản, model |
| **Cài đặt** | Địa chỉ, model mặc định, giới hạn, tự chạy, Telegram, phiên bản |

## 5. Cập nhật

App tự kiểm bản mới mỗi 6 giờ. Có bản mới thì hiện nút **Có bản mới …** ở góc trái dưới: bấm vào, rồi bấm **Cập nhật lên …**. App đóng trong chốc lát rồi tự mở lại. Bản mới không mở được thì tự quay về bản cũ. Ổ đĩa cần còn trống ít nhất 1,5 GB.

Cập nhật tay: tải bộ cài mới và chạy đè lên, **không gỡ bản cũ**. Tài khoản, token và cài đặt giữ nguyên. Phải làm cách này khi bản mới đăng lại cùng số phiên bản, vì app không báo. Đừng chạy bộ cài cũ đè lên bản mới: bộ cài từ 0.1.3 tự dừng khi gặp bản mới hơn, còn bộ cài 0.1.0 đến 0.1.2 thì không.

Máy mất điện đúng lúc đang cập nhật mà app không mở được: tải bộ cài mới nhất và chạy đè lên, dữ liệu vẫn còn.

## 6. Gỡ cài đặt

Settings → Apps → **ChatGPT API App** → Uninstall. Bộ gỡ hỏi có xóa luôn dữ liệu không:

- **Không** (mặc định): giữ tài khoản, token và lịch sử, cài lại là dùng tiếp.
- **Có**: xóa hết, không khôi phục được.

Dữ liệu nằm ở `%APPDATA%\chatgpt-shell`. Đăng nhập và lịch sử được khóa theo tài khoản Windows của bạn, nên không chép sang máy khác dùng tiếp được: ở máy mới phải đăng nhập lại.

## 7. Khi có lỗi

| Hiện tượng | Cách xử lý |
|---|---|
| Backend báo hết giờ kết nối (timeout) | Xem app có đang chạy không, tường lửa (mục 3.3) đã mở chưa, IP và cổng trong lệnh tường lửa có đúng là IP máy backend và **Cổng** của app không. Đã làm đủ mà vẫn không được: Windows từng hỏi về tường lửa và bạn bấm **Cancel** thì có thể còn luật chặn. Mở **Windows Defender Firewall with Advanced Security** → **Inbound Rules**, xóa các luật chặn (biểu tượng đỏ) có chữ `chatgpt-shell` |
| Backend báo lỗi SSL | Backend đang gọi `https://`: đổi thành `http://` và bỏ `cert.pem` nếu còn |
| **Việc cần làm** báo máy gọi tới nhưng chưa được phép | Thêm IP đó ở **Cài đặt** → **Máy được phép gọi** |
| Backend nhận lỗi `401` | Token sai hoặc đã thu hồi: tạo token mới |
| Tài khoản **Cần đăng nhập lại** | Trang **Tài khoản** → **Đăng nhập lại** |
| Tài khoản **Hết hạn mức** | Chờ: app tự thử lại vào giờ ghi bên cạnh, vẫn hết thì lại nghỉ. Cần dùng ngay thì thêm tài khoản khác |
| Tài khoản **Gói không đủ điều kiện** | Tài khoản đó không có gói trả phí dùng được: đăng nhập tài khoản khác |
| Nhãn **Trùng với …** | Hai tên là cùng một tài khoản ChatGPT: gỡ bớt một |
| Trang ChatGPT **Cần bạn xử lý** | Bấm **Mở trang ChatGPT**, làm theo hướng dẫn trên trang, rồi **Quay lại app** |
| Báo **Cuộc trên trang ChatGPT đã đạt độ dài tối đa** | App thường tự mở cuộc mới và hỏi lại. Vẫn thấy lỗi này thì bấm **Cuộc mới**, hoặc bật lại ở **Cài đặt** → **Khi cuộc trò chuyện đạt độ dài tối đa** |
| App báo cổng đang bị chương trình khác dùng | Có thể máy đang chạy cả bản dịch vụ: đổi **Cổng** ở **Cài đặt** → **Nâng cao**, rồi sửa địa chỉ ở backend và luật tường lửa |
| App không mở, báo tệp `conversations.json` hỏng | Đổi tên tệp `%APPDATA%\chatgpt-shell\api\conversations.json` rồi mở lại app. App tự dựng lại các cuộc còn lịch sử; dấu ghim, lưu trữ và tên token đã tạo cuộc thì mất. Ghim lại các cuộc cần giữ lâu, vì cuộc không ghim bị xóa khi quá hạn giữ. Cuộc qua trang ChatGPT chỉ còn các lượt app đã lưu, và hỏi tiếp bằng tài khoản API |

Cần gửi log cho người hỗ trợ: trang **Nhật ký** → **Mở log hôm nay**. Log không có nội dung chat hay token.
