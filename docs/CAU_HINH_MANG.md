# Cấu hình mạng: kết nối hệ thống với backend trong LAN và ngoài LAN

Tài liệu cho **người vận hành** máy chạy hệ thống. Nội dung áp dụng cho cả hai bản:

- **App** `chatgpt-shell` (hồ sơ api, Electron). Cấu hình nằm trong `config.json`, khóa `api`; sửa ở trang **Cài đặt** của app. Bản cài `.exe`: tệp ở `%LOCALAPPDATA%\Programs\ChatGPT API App\config.json`.
- **Dịch vụ** `chatgpt-api-service` (Node + PostgreSQL). Cấu hình nằm trong `DATA_DIR\service.env`; sửa ở trang **Cài đặt** của giao diện quản trị hoặc sửa thẳng tệp.

Mỗi máy nên chạy một bản: hai bản mặc định dùng chung cổng 8443 (API) và 1455 (đăng nhập tài khoản). Cần cả hai trên một máy thì đổi cổng API ở một bên, và không đăng nhập tài khoản ở hai bản cùng lúc.

Cách cài đặt: bản `.exe` xem [CAI_DAT_APP.md](CAI_DAT_APP.md) và [CAI_DAT_DICH_VU.md](CAI_DAT_DICH_VU.md); chạy từ mã nguồn xem `chatgpt-shell/HUONG_DAN_THU.md` và `chatgpt-api-service/HUONG_DAN.md`. Cách backend gọi API xem [TICH_HOP_BACKEND.md](TICH_HOP_BACKEND.md).

## Mục lục

1. [Hai chiều kết nối](#1-hai-chiều-kết-nối)
2. [Các khóa cấu hình mạng](#2-các-khóa-cấu-hình-mạng)
3. [Hệ thống kiểm những gì](#3-hệ-thống-kiểm-những-gì)
4. [Kịch bản A: backend cùng máy](#4-kịch-bản-a-backend-cùng-máy)
5. [Kịch bản B: backend cùng LAN](#5-kịch-bản-b-backend-cùng-lan)
6. [Kịch bản C: backend ngoài LAN](#6-kịch-bản-c-backend-ngoài-lan)
7. [Đổi IP, đổi cổng; tên miền và HTTPS](#7-đổi-ip-đổi-cổng-tên-miền-và-https)
8. [Kiểm tra từng bước](#8-kiểm-tra-từng-bước)
9. [Lỗi mạng thường gặp](#9-lỗi-mạng-thường-gặp)
10. [Danh sách kiểm bảo mật](#10-danh-sách-kiểm-bảo-mật)

---

## 1. Hai chiều kết nối

```
                 (1) HTTP, cổng 8443, token Bearer
  Backend  ─────────────────────────────────────────►  Hệ thống (app hoặc dịch vụ)
           ◄─────────────────────────────────────────
                 (2) Webhook HTTP POST khi job xong (tùy chọn)
```

| Chiều | Ai mở kết nối | Giao thức | Bắt buộc |
|---|---|---|---|
| (1) Backend gọi API | Backend | `http://<IP hệ thống>:8443`, hoặc `https://<tên miền>` nếu bạn tự thêm (mục 7) | Có |
| (2) Hệ thống báo job xong | Hệ thống | HTTP POST tới `webhookUrl` backend gửi kèm tin | Không. Backend có thể hỏi lại `GET /v1/jobs/{id}` hoặc nghe SSE thay cho webhook |

Nếu chỉ dùng chiều (1) thì chỉ cần mở **một cổng vào** trên máy hệ thống. Chiều (2) cần máy backend mở cổng nhận webhook, và hệ thống phải đi tới được IP của backend.

Các cổng khác của hệ thống **không** mở ra mạng:

| Cổng | Dùng cho | Nghe ở |
|---|---|---|
| 8443 (`port` / `PORT`) | API cho backend | IP đặt trong `host` / `LISTEN_HOST` |
| 1455 (`oauthPort` / `OAUTH_PORT`) | Nhận kết quả đăng nhập tài khoản ChatGPT | `127.0.0.1` |
| 8444 (`ADMIN_PORT`, chỉ dịch vụ) | API và giao diện quản trị | `127.0.0.1` |
| 5432 (PostgreSQL, chỉ dịch vụ; bản cài bằng `Setup.exe` dùng 15432) | Cơ sở dữ liệu | Nên để `127.0.0.1` |

---

## 2. Các khóa cấu hình mạng

| Việc | App (`config.json` → `api`) | Dịch vụ (`service.env`) | Mặc định |
|---|---|---|---|
| IP máy hệ thống nghe | `host` | `LISTEN_HOST` | `127.0.0.1` (app: ghi sẵn trong `config.json`, không được để trống) |
| Cổng API | `port` | `PORT` | 8443 |
| IP được gọi API **và** được nhận webhook | `allowCidrs` | `ALLOW_CIDRS` (phân cách bằng dấu phẩy) | App: `config.json` ghi sẵn `127.0.0.0/8`; xóa khóa này thì là `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`. Dịch vụ: `127.0.0.0/8` khi `LISTEN_HOST` là `127.x`, còn lại là ba dải trên cộng `127.0.0.0/8` |
| Tên miền hoặc địa chỉ khác backend dùng để gọi | `publicHosts` (mảng) | `PUBLIC_HOSTS` (phân cách bằng dấu phẩy) | Không có |

Sửa xong phải khởi động lại app hoặc dịch vụ.

**Nên ghi rõ `allowCidrs` / `ALLOW_CIDRS`** và thu hẹp tới đúng IP backend (`/32` là một máy). Bỏ trống khi nghe trên IP LAN là cho cả mạng nội bộ gọi vào, và mọi IP trong danh sách này đều nhận được webhook.

---

## 3. Hệ thống kiểm những gì

Khi lập cấu hình cần biết hệ thống kiểm các điều sau. Phần lớn lỗi kết nối đến từ đây.

**Với request của backend (chiều 1):**

1. **Nghe đúng một IPv4.** Hệ thống chỉ nghe trên IP đặt trong `host` / `LISTEN_HOST`, không nghe `0.0.0.0`. Gọi tới IP khác của cùng máy (IP Wi-Fi, IP VPN, `127.0.0.1` khi đã đặt IP LAN) đều không kết nối được.
2. **IP nguồn phải nằm trong `allowCidrs`.** Là IP mà hệ thống **nhìn thấy**, tức sau mọi NAT. Ngoài danh sách thì `403 forbidden_ip`. IP ngoài danh sách chỉ giữ được 4 kết nối cùng lúc và phải gửi dữ liệu đầu tiên trong 10–30 giây.
3. **Header `Host` phải khớp đúng.** Hệ thống nhận `Host: <host>:<port>`, ví dụ `192.168.1.10:8443`, và các tên trong `publicHosts` / `PUBLIC_HOSTS` (có hoặc không có cổng). Sai thì `403 forbidden` ("Host không khớp"). Vì vậy backend phải gọi đúng **Địa chỉ cho backend** hiện ở trang **Tổng quan**.
4. **Không có header `Origin`.** Request từ trang web trong trình duyệt bị từ chối (`403 forbidden`).
5. **Token đúng.** Sai token 5 lần trong 10 phút thì IP đó bị khóa 15 phút với các request sai token. Request có token đúng vẫn qua.
6. **`http://` luôn dùng được; `https://` là tùy chọn** (mục 7, do phần mềm đứng trước lo). `http://` không mã hóa: qua VPN thì VPN đã mã hóa thay; trong LAN không VPN hoặc qua Internet thì người chen được vào đường truyền đọc được token và nội dung chat.

**Với webhook (chiều 2), `webhookUrl` phải:**

1. Là `http://` hoặc `https://` với **IPv4 viết số**, không nhận tên miền, không chứa tài khoản/mật khẩu, dài tối đa 500 ký tự.
2. Có IP nằm trong `allowCidrs` / `ALLOW_CIDRS`.
3. Không trỏ tới cổng API, cổng OAuth (và cổng quản trị của dịch vụ) của chính hệ thống.
4. Không trỏ tới `127.x` khi hệ thống nghe trên IP LAN. Backend cùng máy dùng IP LAN của máy.

Sai thì `400 bad_request` ngay lúc gửi tin. Hệ thống gửi webhook với hạn 10 giây mỗi lần. `https://` với chứng chỉ tự ký bị từ chối, nên trong LAN dùng `http://`.

---

## 4. Kịch bản A: backend cùng máy

Đơn giản và an toàn nhất: không mở cổng nào ra mạng.

**App:**

```json
"api": {
  "enabled": true,
  "host": "127.0.0.1",
  "port": 8443,
  "allowCidrs": ["127.0.0.0/8"]
}
```

**Dịch vụ:** giữ mặc định `LISTEN_HOST=127.0.0.1`, không cần đặt `ALLOW_CIDRS`.

- Backend gọi `http://127.0.0.1:8443`.
- Backend nhận webhook ở `http://127.0.0.1:<cổng backend>/...`.

---

## 5. Kịch bản B: backend cùng LAN

Ví dụ trong phần này: máy hệ thống `192.168.1.10`, máy backend `192.168.1.20`, backend nhận webhook ở cổng `9000`.

### 5.1 Cố định IP

Đặt IP cố định cho **cả hai máy**: tốt nhất là giữ chỗ IP (DHCP reservation) trên router theo địa chỉ MAC. Nếu IP máy hệ thống đổi, hệ thống không mở được cổng cho tới khi đặt lại IP. Nếu IP máy backend đổi, request bị `403 forbidden_ip`.

Xem IP của máy bằng `ipconfig` (dòng IPv4 Address của card mạng đang dùng).

### 5.2 Cấu hình hệ thống

**App** (`config.json`):

```json
"api": {
  "enabled": true,
  "host": "192.168.1.10",
  "port": 8443,
  "allowCidrs": ["192.168.1.20/32"]
}
```

**Dịch vụ** (`service.env`):

```ini
LISTEN_HOST=192.168.1.10
PORT=8443
ALLOW_CIDRS=192.168.1.20/32
```

Nhiều máy backend thì liệt kê từng máy, ví dụ `ALLOW_CIDRS=192.168.1.20/32,192.168.1.21/32`, hoặc trong app `"allowCidrs": ["192.168.1.20/32", "192.168.1.21/32"]`.

Khởi động lại. Backend gọi `http://192.168.1.10:8443`, chỉ cần thêm token.

### 5.3 Mở tường lửa trên máy hệ thống

Dịch vụ cài bằng `Setup.exe` và để nguyên mục tường lửa: luật cho mạng riêng và VPN đã có sẵn, bỏ qua bước này. Bộ cài của app không tạo luật nào.

Mạng phải đặt là **Private**: Settings → Network & internet → chọn mạng đang dùng → Private network.

PowerShell **Run as administrator**, chỉ cho máy backend vào:

```powershell
New-NetFirewallRule -DisplayName "ChatGPT API App" -Direction Inbound -Protocol TCP -LocalPort 8443 -RemoteAddress 192.168.1.20 -Profile Private -Action Allow
```

Dịch vụ chạy từ mã nguồn: đổi tên luật thành `chatgpt-api-service 8443`, như lệnh có sẵn ở trang **Kiểm tra kết nối**.

`-RemoteAddress` là lớp chặn thứ hai, ngoài `allowCidrs`. Nhiều máy backend thì ghi `-RemoteAddress 192.168.1.20,192.168.1.21`.

### 5.4 Webhook (nếu dùng)

1. Backend chạy máy chủ HTTP nghe trên IP LAN của nó, ví dụ `0.0.0.0:9000` hoặc `192.168.1.20:9000`.
2. Mở tường lửa **trên máy backend**, chỉ cho máy hệ thống vào:

   ```powershell
   New-NetFirewallRule -DisplayName "webhook tu chatgpt" -Direction Inbound -Protocol TCP -LocalPort 9000 -RemoteAddress 192.168.1.10 -Profile Private -Action Allow
   ```

3. Backend gửi tin kèm `"webhookUrl": "http://192.168.1.20:9000/hook"`. IP `192.168.1.20` phải nằm trong `allowCidrs`.

### 5.5 Backend chạy trên chính máy hệ thống nhưng hệ thống nghe IP LAN

Ví dụ một backend ở máy khác và một backend chạy ngay trên máy hệ thống:

- Backend cùng máy cũng gọi `http://192.168.1.10:8443`, không gọi `127.0.0.1` (sai IP nghe và sai `Host`).
- IP nguồn khi đó là `192.168.1.10`: thêm `192.168.1.10/32` vào `allowCidrs`.
- Webhook về backend cùng máy dùng `http://192.168.1.10:<cổng>/...`, không dùng `127.0.0.1`.

---

## 6. Kịch bản C: backend ngoài LAN

Backend ở văn phòng khác, máy chủ thuê, hay đám mây. Có hai cách:

| Cách | Bảo mật | App | Dịch vụ | Khuyên dùng |
|---|---|---|---|---|
| C1. VPN | Cao: cổng 8443 không lộ ra Internet | Được | Được | **Có** |
| C2. Mở cổng ra Internet (port forwarding) | Thấp: ai cũng chạm được cổng | Được, cần cấu hình thêm | Được, cần cấu hình thêm | Chỉ khi không dùng được VPN |

### 6.1 C1: VPN (khuyên dùng)

VPN tạo một mạng riêng giữa máy backend và mạng LAN của hệ thống. Ví dụ: WireGuard, Tailscale, ZeroTier, hoặc VPN site-to-site trên router. Phần dưới không phụ thuộc phần mềm VPN cụ thể.

**Cách C1a: hệ thống nghe trên IP VPN của máy.** Cài VPN lên cả máy hệ thống và máy backend.

- `host` / `LISTEN_HOST` = IP VPN của máy hệ thống (ví dụ `100.64.0.10`). VPN lên chậm hoặc rớt: hệ thống tự mở lại cổng trong vài giây sau khi có lại IP, không cần khởi động lại. Cả hai bản chọn IP ở trang **Cài đặt**; dịch vụ có thêm trang **Kiểm tra kết nối** để kiểm.
- `allowCidrs` / `ALLOW_CIDRS` = IP VPN của máy backend (ví dụ `100.64.0.20/32`).
- Webhook: `http://100.64.0.20:9000/hook`.
- Tường lửa máy hệ thống: cho cổng 8443 trên giao diện VPN, `-RemoteAddress 100.64.0.20`. Card mạng của VPN có thể thuộc profile Public: khi đó dùng `-Profile Any` hoặc đổi profile của card đó.

Giới hạn: hệ thống chỉ nghe **một** IP. Đặt IP VPN thì backend trong LAN cũng phải đi qua VPN (cài VPN cho máy backend LAN, dùng IP VPN).

**Cách C1b: VPN định tuyến vào LAN (site-to-site, subnet router).** Máy backend đi tới được IP LAN của máy hệ thống, nên giữ cấu hình như kịch bản B (`host` là IP LAN).

- **Quan trọng:** đưa vào `allowCidrs` đúng IP nguồn mà hệ thống nhìn thấy. Nếu thiết bị VPN NAT lưu lượng (nhiều router và subnet router làm mặc định), hệ thống thấy IP LAN của thiết bị VPN chứ không phải IP backend. Khi đó mọi máy đi qua VPN đều mang chung IP đó: token là lớp phân biệt duy nhất. Nếu tắt được NAT trên thiết bị VPN thì nên tắt, để `allowCidrs` ghi được đúng IP từng backend.
- Webhook: hệ thống phải đi tới được IP của backend qua VPN (máy hệ thống có tuyến đường về mạng của backend), và IP đó phải nằm trong `allowCidrs`. Nếu VPN chỉ đi một chiều thì bỏ webhook, dùng hỏi lại hoặc SSE.

**Cả hai cách:** đường dài có thể cắt kết nối im lặng lâu. Backend nên dùng SSE (`GET /v1/jobs/{id}/events`, có nhịp giữ kết nối 15 giây) hoặc hỏi lại `GET /v1/jobs/{id}`. Tránh `/v1/chat/completions` không stream: kết nối im lặng tới lúc có câu trả lời (có thể vài phút) nên dễ bị VPN hoặc NAT cắt giữa chừng.

### 6.2 C2: Mở cổng ra Internet

Cổng lộ ra Internet: bị quét và dò liên tục. Nên dùng VPN nếu được; nếu mở thì nên đi qua phần mềm lo HTTPS đứng trước (mục 7) và backend nên có **IP công cộng cố định** để chỉ cho đúng IP đó vào. `http://` vẫn chạy, nhưng token và nội dung chat đi trên Internet không mã hóa.

Các bước với dịch vụ; app làm giống hệt ở trang **Cài đặt** (ví dụ IP công cộng của văn phòng `203.0.113.5`, tên miền trỏ về đó `api.congty.vn`, IP công cộng của backend `198.51.100.7`):

1. **Router:** chuyển tiếp cổng TCP `8443` bên ngoài tới `192.168.1.10:8443`. Giữ cùng số cổng để đỡ nhầm.
2. **`service.env`:**

   ```ini
   LISTEN_HOST=192.168.1.10
   PORT=8443
   ALLOW_CIDRS=198.51.100.7/32
   PUBLIC_HOSTS=api.congty.vn:8443
   ```

   - `ALLOW_CIDRS` chỉ ghi IP công cộng của backend. Router chuyển tiếp cổng thường giữ nguyên IP nguồn. Nếu router lại đổi IP nguồn thành IP của nó thì **không** dùng được cách này (mọi IP Internet sẽ thành một IP được phép).
   - `PUBLIC_HOSTS` là tên backend dùng trong URL (backend gọi bằng IP công cộng thì ghi `203.0.113.5:8443`). Backend gọi `http://api.congty.vn:8443`. Muốn `https://` thì không mở thẳng cổng này: đặt phần mềm lo https đứng trước (mục 7) và mở cổng của phần mềm đó.
3. **Tường lửa máy dịch vụ:** cho cổng 8443, `-RemoteAddress 198.51.100.7`. Luật do bộ cài tạo chỉ nhận từ mạng riêng và VPN, nên phải thêm luật này.
4. **Khởi động lại dịch vụ.**
5. **Webhook qua Internet:** backend phải mở cổng nhận trên IP công cộng của nó, và IP đó phải nằm trong `ALLOW_CIDRS` (đã có ở bước 2). Webhook đi bằng `http://` không mã hóa. Payload chỉ có mã job và trạng thái, không có nội dung chat, nhưng vẫn nên bỏ webhook và dùng hỏi lại hoặc SSE.

Cách C2 **chưa được thử trên môi trường thật**: thử kỹ theo mục 8 trước khi dùng.

---

## 7. Đổi IP, đổi cổng; tên miền và HTTPS

- **Đổi địa chỉ hoặc cổng:** sửa URL ở backend, và luật tường lửa nếu đổi cổng. Token giữ nguyên.
- **Đổi `allowCidrs` / `ALLOW_CIDRS`:** khởi động lại là xong. Webhook đang gửi tới IP vừa bị bỏ khỏi danh sách sẽ không được nhận nữa.

**Gọi bằng tên miền có `https://` (không bắt buộc).** Cần một phần mềm lo https đứng trước (Caddy, Nginx, Cloudflare Tunnel): trỏ nó về `http://<IP>:8443`, rồi điền tên miền ở **Cài đặt → Tên miền và HTTPS**. Chứng chỉ do phần mềm đó tự lấy và gia hạn; app và dịch vụ không giữ tệp chứng chỉ nào. Hệ thống nhìn thấy IP của máy chạy phần mềm đó, nên IP này phải nằm trong danh sách được phép gọi; việc chặn theo IP từng backend và khóa IP khi sai token phải làm ở phần mềm đó.

Cách ghi tên miền:

| Ghi | Địa chỉ đưa cho backend |
|---|---|
| `api.vidu.com` hoặc `api.vidu.com:443` | `https://api.vidu.com` (phần mềm đứng trước lo https) |
| `may.lan:8443` | `http://may.lan:8443` (gọi thẳng vào API) |
| `http://…` hoặc `https://…` | Đúng như đã ghi |

**Từ bản 0.1.2 trở về trước:** hai ô tệp chứng chỉ và khóa riêng đã bỏ (24/12/2026). `tlsCertFile`, `tlsKeyFile`, `TLS_CERT_FILE`, `TLS_KEY_FILE` còn trong tệp cấu hình thì bị bỏ qua, xóa được. Backend đang gọi thẳng `https://` vào cổng API thì đổi thành `http://`, hoặc đặt phần mềm lo https đứng trước.

**Từ bản trước 23/12/2026:** khi đó hệ thống dùng `https://` với `cert.pem` tự ký. Nay bỏ hẳn: đổi `https://` thành `http://` ở backend và xóa phần `cert.pem`. Backend chưa đổi sẽ lỗi SSL; app và trang **Kiểm tra kết nối** chỉ ra máy nào còn gọi `https://`. Thư mục `tls` cũ không còn dùng, xóa được.

---

## 8. Kiểm tra từng bước

Làm theo thứ tự, bước trước đạt mới sang bước sau.

**Bước 1, trên máy hệ thống:** hệ thống có nghe đúng IP và cổng không.

```powershell
Get-NetTCPConnection -State Listen -LocalPort 8443
```

`LocalAddress` phải là IP đặt trong `host` / `LISTEN_HOST`.

**Bước 2, trên máy backend:** mạng có tới được cổng không.

```powershell
Test-NetConnection 192.168.1.10 -Port 8443
```

`TcpTestSucceeded : True` là đạt. `False`: kiểm tường lửa, profile mạng, IP, tuyến VPN, chuyển tiếp cổng.

**Bước 3, trên máy backend:** `Host`, IP và token.

```powershell
curl.exe -H "Authorization: Bearer <token>" http://192.168.1.10:8443/v1/health
```

Trả JSON có `"engine"` là đạt. Lỗi: xem mục 9.

**Bước 4, webhook (nếu dùng):** trên máy hệ thống, kiểm hệ thống tới được cổng webhook của backend:

```powershell
Test-NetConnection 192.168.1.20 -Port 9000
```

Rồi gửi một tin có `webhookUrl` và xem backend có nhận POST `job.finished` không. Mỗi tin là tin thật, tính vào hạn mức tài khoản ChatGPT.

---

## 9. Lỗi mạng thường gặp

| Hiện tượng | Nguyên nhân | Cách xử lý |
|---|---|---|
| `Test-NetConnection` thất bại, hoặc backend báo hết giờ kết nối | Tường lửa chặn; mạng đang là Public; sai IP; hệ thống không chạy; VPN hoặc chuyển tiếp cổng chưa đúng | Làm lại mục 5.3 hoặc 6; kiểm bước 1 của mục 8 |
| Kết nối bị từ chối ngay (connection refused) | Hệ thống không nghe IP đó (đang nghe IP khác, hoặc `127.0.0.1`), hoặc cổng chưa mở được (cổng bị chiếm) | Gọi đúng IP trong `host` / `LISTEN_HOST`. Xem lý do: dịch vụ ở trang **Kiểm tra kết nối**, app ở khung **Việc cần làm** của trang **Tổng quan** |
| Lỗi SSL (`wrong version number`, `EPROTO`, `packet length too long`) | Backend gọi `https://` thẳng vào cổng API, cổng này chỉ có `http://` | Đổi `https://` thành `http://` ở backend, hoặc gọi qua phần mềm lo https (mục 7) |
| `certificate verify failed` | Chứng chỉ của phần mềm lo https không cấp cho tên backend gọi, đã hết hạn, hoặc thiếu chuỗi trung gian | Gọi đúng tên miền; sửa chứng chỉ ở phần mềm đó |
| `403 forbidden_ip`, "IP không được phép" | IP nguồn hệ thống nhìn thấy không nằm trong `allowCidrs` (hay gặp khi qua NAT hoặc VPN) | Thêm đúng IP nguồn đó vào `allowCidrs`, khởi động lại |
| `403 forbidden_ip`, "IP đang bị khóa tạm thời" | Gửi sai token 5 lần trong 10 phút | Sửa token ở backend là gọi lại được ngay; chỉ request sai token bị chặn trong 15 phút |
| `403 forbidden`, "Host không khớp" | URL backend khác `<host>:<port>`: gọi bằng `localhost`, `127.0.0.1` khi hệ thống nghe IP LAN, bằng tên miền hay IP công cộng chưa khai | Gọi đúng `http://<host>:<port>`, hoặc thêm tên đó ở **Cài đặt → Tên miền và HTTPS** |
| `403 forbidden`, "Không nhận request có header Origin" | Gọi từ trang web trong trình duyệt | Gọi từ backend |
| `400 bad_request` khi gửi tin có `webhookUrl` | Dùng tên miền; IP ngoài `allowCidrs`; trỏ về cổng của hệ thống; trỏ `127.x` khi hệ thống nghe IP LAN | Sửa theo mục 3 |
| Webhook không đến | Tường lửa máy backend; backend nghe sai IP; hệ thống không có đường tới backend (VPN một chiều) | Bước 4 của mục 8. App: khung **Sự cố gần đây** ở trang **Nhật ký**. Dịch vụ: trang **Webhook** của giao diện quản trị (cột Lỗi gần nhất) |
| `/v1/chat/completions` không stream bị đứt giữa chừng khi đi qua VPN hoặc Internet | Thiết bị mạng cắt kết nối im lặng lâu | Dùng `stream: true`, SSE, hoặc `POST /v1/messages` rồi hỏi lại |

---

## 10. Danh sách kiểm bảo mật

- [ ] `allowCidrs` / `ALLOW_CIDRS` ghi rõ từng IP backend (`/32`), không để mặc định cả mạng nội bộ.
- [ ] Luật tường lửa có `-RemoteAddress` là IP backend; mạng LAN đặt profile Private.
- [ ] Chỉ mở cổng API (8443). Cổng 1455, 8444, 5432 (hoặc 15432) không mở ra mạng.
- [ ] Từ ngoài LAN dùng VPN. Nếu mở cổng ra Internet: có HTTPS, `ALLOW_CIDRS` là IP công cộng cố định của backend, và đã kiểm router không đổi IP nguồn.
- [ ] `http://` chỉ dùng qua VPN hoặc trong mạng tin cậy. Dùng `https://` thì backend không tắt kiểm chứng chỉ.
- [ ] Mỗi backend một token riêng. Token lưu như mật khẩu (biến môi trường, kho bí mật), không ghi vào mã nguồn hay log. Backend thôi dùng thì thu hồi token.
- [ ] Không để lộ mã hội thoại (`conversationId`) ra ngoài backend: biết mã là đọc, hỏi tiếp và xóa được cuộc đó, với bất kỳ token nào.
