# Cài đặt và sử dụng ChatGPT API Service (bản .exe)

Dành cho người dùng, không cần mã nguồn hay kiến thức lập trình. Dịch vụ chạy nền trên một máy Windows bật liên tục, dùng tài khoản ChatGPT trả phí của bạn để trả lời backend của bạn. Bộ cài có sẵn mọi thứ, kể cả cơ sở dữ liệu.

Máy dùng hằng ngày, hoặc muốn dùng ChatGPT không cần gói trả phí, thì xem bản app: [CAI_DAT_APP.md](CAI_DAT_APP.md) (có bảng so sánh ở mục 1). Mỗi máy nên cài một bản, vì hai bản mặc định dùng chung cổng; cần cả hai trên một máy thì xem mục 1 của tài liệu đó.

## 1. Cài

Cần Windows 10 (bản 1809 trở lên) hoặc Windows 11, 64-bit, và tài khoản Windows có quyền quản trị.

1. Tải bộ cài ở [trang phát hành](https://github.com/leocapitalgroup/chatgpt-api-releases/releases/latest): tệp `ChatGPT-API-Service-Setup-<phiên bản>.exe`. Chỉ tải từ trang này.
2. Chạy tệp vừa tải. Bộ cài chưa có chữ ký số nên Windows có thể hiện **Windows protected your PC**: bấm **More info**, rồi **Run anyway**. Windows hỏi quyền quản trị thì chọn **Yes**.
3. Ở bước **Chọn thêm**, nên để nguyên cả ba mục rồi bấm **Tiếp**:

| Mục | Tác dụng |
|---|---|
| Mở tường lửa cho backend trong mạng riêng và VPN | Backend ở máy khác gọi được. Internet bên ngoài vẫn không vào được |
| Không để máy tự ngủ khi cắm điện | Máy ngủ thì backend không gọi được |
| Tạo lối tắt trên màn hình | Mở app quản lý |

4. Bấm **Cài đặt**, chờ một đến ba phút, rồi bấm **Hoàn tất**. App quản lý tự mở.

Dịch vụ từ lúc này tự chạy mỗi khi bật máy, chưa cần đăng nhập Windows.

## 2. Thiết lập lần đầu

App mở sẵn trang **Bắt đầu**. Làm lần lượt; xong bước 1 đến 3 là backend gọi được.

1. **Đăng nhập tài khoản ChatGPT:** giữ tên gợi ý, bấm **Thêm tài khoản**, đăng nhập ở trang vừa mở trong trình duyệt. Cần gói ChatGPT trả phí. Mỗi tài khoản ChatGPT chỉ thêm được một lần; muốn thêm tài khoản khác thì đổi tài khoản ChatGPT trong trình duyệt trước.
2. **Chọn địa chỉ để backend gọi tới:** chọn dòng **VPN** hoặc **Mạng nội bộ**, chọn máy được phép gọi, rồi bấm **Lưu và khởi động lại**. Backend ở ngoài mạng nhà hoặc văn phòng (ví dụ VPS) thì cài VPN, chẳng hạn Tailscale, trên cả hai máy trước, rồi bấm **Tìm lại địa chỉ**. Không mở cổng trên router.
3. **Tạo token và gói kết nối cho backend:** bấm **Tạo token**, rồi **Tải gói kết nối**. Token chỉ hiện một lần. Gói là tệp zip có địa chỉ, token, hướng dẫn và mã ví dụ: chép sang máy backend rồi làm theo `HUONG_DAN.txt` trong đó. Gói chứa token nên đừng gửi qua nơi công khai.
4. **Cảnh báo Telegram (nên có):** báo khi tài khoản cần đăng nhập lại, mất VPN, ổ đĩa sắp đầy hay dịch vụ không chạy được.
5. **Sao lưu tự động:** đã bật sẵn, 02:30 mỗi ngày. Nên đổi thư mục sang ổ đĩa khác nếu có.

Xong thì mở **Kiểm tra kết nối**: không mục nào nên là **Cần sửa**; mục chưa đạt có ghi cách sửa. **Backend gọi tới** là **Chưa rõ** cho tới khi backend gọi lần đầu.

### Cất khóa dữ liệu

Tệp `master.key` là chìa khóa mở lịch sử chat và bản sao lưu. Mất tệp này là không đọc lại được, dù còn bản sao lưu. Chép ra USB hoặc nơi an toàn ngay sau khi cài: bấm Start, gõ `PowerShell`, chọn **Run as administrator**, rồi chạy lệnh dưới, thay `E:\` bằng ổ USB của bạn:

```powershell
Copy-Item C:\ProgramData\chatgpt-api-service\master.key E:\
```

Cất riêng, không để chung chỗ với bản sao lưu.

## 3. Dùng hằng ngày

- **Mở app quản lý:** lối tắt **ChatGPT API Service**, hoặc biểu tượng ở khay hệ thống, cạnh đồng hồ (có thể nằm sau mũi tên **^**).
- **Đóng cửa sổ hay thoát app** đều không ảnh hưởng dịch vụ: backend vẫn gọi được.
- **Màu biểu tượng:** xanh là tốt, vàng là cần xem, đỏ là đang hỏng.
- **Dịch vụ dừng:** chuột phải biểu tượng, chọn **Khởi động dịch vụ**.

| Trang | Dùng để |
|---|---|
| **Tổng quan** | Tình trạng, địa chỉ cho backend, việc cần xử lý, cảnh báo |
| **Chat** | Hỏi ngay trong app: gửi tệp, hỏi lại hoặc sửa câu cuối, tách nhánh, đặt chỉ dẫn cho cuộc, mở lại cuộc cũ ở danh sách bên trái |
| **Tài khoản** | Thêm tài khoản, xem token đã dùng 5 giờ qua; nút **Khác…** để đặt **Mức cảnh báo**, đăng nhập lại, tạm dừng, gỡ |
| **Kết nối backend** | Token và giới hạn từng token, kiểm tra kết nối, webhook |
| **Nhật ký** | Yêu cầu, hội thoại, thống kê số tin và số token |
| **Cài đặt** | Địa chỉ, model mặc định, giới hạn, sao lưu, Telegram, cập nhật |

Cách viết mã gọi API: [TICH_HOP_BACKEND.md](TICH_HOP_BACKEND.md).

### Xem IP và cài VPN

**Xem IP của một máy Windows:** mở PowerShell, chạy `ipconfig`. Dòng **IPv4 Address** của card đang dùng là IP mạng nội bộ (thường `192.168.x.x`).

**Cài Tailscale (khi hai máy không cùng mạng):**

1. Trên **cả hai máy**, tải ở https://tailscale.com/download, cài rồi đăng nhập **cùng một tài khoản** Tailscale.
2. Bấm biểu tượng Tailscale cạnh đồng hồ để xem IP của từng máy, dạng `100.x.x.x`. Trên Linux: `tailscale ip -4`.
3. Mở lại trang **Cài đặt** của app quản lý: ô **Địa chỉ của máy này** có thêm dòng **VPN**.

## 4. Cập nhật

Phần mềm tự kiểm bản mới mỗi 6 giờ. Có bản mới thì hiện nhãn **Có bản mới …** ở góc trái dưới: bấm vào, rồi bấm **Cập nhật lên …**. Thường mất hai đến năm phút, backend không gọi được trong lúc đó. Phần mềm giữ lại bản đang dùng trước khi cài, và sao lưu dữ liệu nếu bản mới đổi cấu trúc dữ liệu; bản mới không chạy được thì tự quay về bản cũ. Ổ đĩa cần còn trống ít nhất 2 GB.

Cập nhật tay: tải bộ cài mới và chạy đè lên, **không gỡ bản cũ**. Dữ liệu giữ nguyên. Phải làm cách này khi bản mới đăng lại cùng số phiên bản, vì phần mềm không báo. Đừng chạy bộ cài cũ đè lên bản mới: bộ cài từ 0.1.3 tự dừng khi gặp bản mới hơn, còn bộ cài 0.1.0 đến 0.1.2 thì không. Lỡ chạy mà dịch vụ không lên thì chạy lại bộ cài mới nhất, dữ liệu vẫn còn.

**Backend đang dùng `cert.pem` (bản cài cũ):** sau khi cập nhật, đổi địa chỉ ở backend từ `https://` thành `http://` và bỏ `cert.pem`. Token giữ nguyên.

## 5. Gỡ cài đặt

Settings → Apps → **ChatGPT API Service** → Uninstall. Bộ gỡ hỏi có xóa luôn dữ liệu không:

- **Không** (mặc định): giữ tài khoản, lịch sử, khóa và bản sao lưu, cài lại là dùng tiếp.
- **Có**: xóa hết dữ liệu trong `C:\ProgramData`, không khôi phục được. Bản sao lưu ở thư mục bạn tự chọn (ổ khác) vẫn còn, muốn bỏ thì xóa tay.

## 6. Khôi phục từ bản sao lưu, chuyển sang máy khác

Cần đủ **hai thứ**: tệp sao lưu `chatgpt_api-….dump` và tệp `master.key` của máy đã làm bản sao lưu đó (`C:\ProgramData\chatgpt-api-service\master.key`). Thiếu `master.key` thì không đọc được dữ liệu: chép nó ra nơi an toàn ngay sau khi cài.

Tài khoản, token, hội thoại nằm trong bản sao lưu. Phần ở trang **Cài đặt** thì không: ở máy mới phải đặt lại. Chuyển sang máy khác thì sao lưu xong phải tắt hẳn dịch vụ ở máy cũ, vì hai máy không nên cùng dùng một bộ đăng nhập ChatGPT. Ở máy cũ, mở PowerShell bằng **Run as administrator** rồi chạy (lệnh đầu để dịch vụ không tự chạy lại khi bật máy):

```powershell
Set-Service chatgpt-api-service -StartupType Disabled; Stop-Service chatgpt-api-service
```

1. Máy mới: cài bằng `Setup.exe`, phiên bản bằng hoặc mới hơn máy cũ.
2. Bấm Start, gõ `PowerShell`, chọn **Run as administrator**. Chạy lần lượt trong **cùng một cửa sổ**, không đóng cửa sổ đó tới khi xong. Sửa hai đường dẫn ở lệnh đầu:

```powershell
$dump = "D:\SaoLuu\chatgpt_api-20261223-023000.dump"; $key = "D:\SaoLuu\master.key"; $cu = "truoc_" + (Get-Date -Format yyyyMMddHHmm)
```

```powershell
$app = "$env:ProgramFiles\ChatGPT API Service"; $data = "$env:ProgramData\chatgpt-api-service"; $pg = Get-Content "$env:ProgramData\chatgpt-api-postgres\install.json" -Raw | ConvertFrom-Json; $env:PGPASSWORD = $pg.superPassword
```

```powershell
Stop-Service chatgpt-api-service
```

Giữ dữ liệu và khóa đang có dưới tên khác (thêm đuôi `truoc_<giờ>`), rồi tạo cơ sở dữ liệu trống:

```powershell
& "$app\pgsql\bin\psql.exe" -h 127.0.0.1 -p $pg.pgPort -U postgres -c "ALTER DATABASE chatgpt_api RENAME TO chatgpt_api_$cu" -c "CREATE DATABASE chatgpt_api OWNER chatgpt_api"
```

```powershell
if (!(Test-Path "$data\master.key.$cu")) { Copy-Item "$data\master.key" "$data\master.key.$cu" }; Copy-Item $key "$data\master.key"
```

```powershell
& "$app\node\node.exe" "$app\app\chatgpt-api-service\src\cli.js" restore $dump
```

Phải thấy dòng **Đã khôi phục; master.key hiện tại mở được dữ liệu**. Rồi:

```powershell
& "$app\node\node.exe" "$app\app\chatgpt-api-service\src\cli.js" migrate
```

```powershell
Start-Service chatgpt-api-service; Remove-Item Env:PGPASSWORD
```

3. Mở app quản lý, đặt lại **Địa chỉ của máy này** và **Máy được phép gọi**, rồi đổi địa chỉ ở backend. Token giữ nguyên.

**Có bước báo lỗi** thì dừng lại, đừng chạy bước sau. Trở về như trước khi khôi phục, vẫn trong cửa sổ đó:

```powershell
Stop-Service chatgpt-api-service
```

```powershell
& "$app\pgsql\bin\psql.exe" -h 127.0.0.1 -p $pg.pgPort -U postgres -c "ALTER DATABASE chatgpt_api RENAME TO chatgpt_api_hong_$cu; ALTER DATABASE chatgpt_api_$cu RENAME TO chatgpt_api"
```

```powershell
if (Test-Path "$data\master.key.$cu") { Copy-Item "$data\master.key.$cu" "$data\master.key" }
```

```powershell
Start-Service chatgpt-api-service; Remove-Item Env:PGPASSWORD
```

Lệnh `ALTER DATABASE` báo `database "chatgpt_api_truoc_…" does not exist` nghĩa là dữ liệu chưa bị đổi: chạy tiếp hai lệnh sau. Muốn khôi phục lại từ đầu thì mở cửa sổ mới và làm từ lệnh đầu tiên.

## 7. Khi có lỗi

| Hiện tượng | Cách xử lý |
|---|---|
| Bộ cài báo **Máy đã có dữ liệu … không do bộ cài này tạo** | Máy đang có bản chạy từ mã nguồn. Bộ cài không ghi đè; cài trên máy khác, hoặc nhờ người quản lý bản đó chuyển dữ liệu. Không xóa thư mục, trong đó có `master.key` |
| Bộ cài báo **Chưa cài xong** | Sửa theo lý do ghi trên màn hình rồi chạy lại bộ cài, dữ liệu cũ không mất |
| Backend báo hết giờ kết nối (timeout) | Mở **Kiểm tra kết nối**. Lúc cài đã bỏ chọn mục tường lửa thì chạy lại bộ cài và chọn mục đó |
| Backend báo lỗi SSL | Backend đang gọi `https://`: đổi thành `http://` và bỏ `cert.pem` nếu còn |
| Backend nhận lỗi `403` | IP của backend chưa được phép: trang **Kiểm tra kết nối**, bấm **Cho phép IP này** nếu đúng là máy của bạn. Không thấy nút đó thì backend đang gửi sai token nhiều lần: sửa token là gọi lại được ngay |
| Backend nhận lỗi `401` | Token sai hoặc đã thu hồi: tạo token mới |
| Tài khoản cần đăng nhập lại | Trang **Tài khoản** → **Đăng nhập lại** |
| Tài khoản hết hạn mức | Chờ: hệ thống tự thử lại vào giờ ghi bên cạnh, vẫn hết thì lại nghỉ. Cần dùng ngay thì thêm tài khoản khác |
| Nhãn **Trùng với …** | Hai tên là cùng một tài khoản ChatGPT: gỡ bớt một |
| App báo **Dịch vụ chưa chạy** | Bấm **Khởi động dịch vụ**, chọn **Yes** khi Windows hỏi. Vẫn không được thì khởi động lại máy |

Cần gửi log cho người hỗ trợ: **Cài đặt** → **Cập nhật và sao lưu** → **Nhật ký kỹ thuật (log)**. Lỗi lúc cài nằm ở `C:\ProgramData\chatgpt-api-service\logs\install.log`; không có tệp đó thì chụp màn hình thông báo lỗi. Log không có nội dung chat hay token.
