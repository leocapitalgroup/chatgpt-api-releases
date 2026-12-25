# Hướng dẫn cho backend: kết nối và gọi hệ thống ChatGPT API

Tài liệu cho **lập trình viên backend**. Hệ thống có hai bản, cùng một hợp đồng API:

- **App** `chatgpt-shell`: có hai đường, `web` (trang chatgpt.com) và `api` (OpenAI qua tài khoản ChatGPT).
- **Dịch vụ** `chatgpt-api-service`: chỉ có đường `api`, dữ liệu trong PostgreSQL.

Backend chỉ cần đổi địa chỉ và token khi chuyển giữa hai bản. Chỗ khác nhau nằm ở mục 12.

Đây là **nơi duy nhất** mô tả hợp đồng API. Tài liệu khác chỉ trỏ về đây; đổi API thì sửa tệp này.

Cấu hình mạng phía hệ thống (LAN, VPN, Internet) xem [CAU_HINH_MANG.md](CAU_HINH_MANG.md).

## Mục lục

1. [Cần nhận từ người vận hành](#1-cần-nhận-từ-người-vận-hành)
2. [Quy tắc kết nối](#2-quy-tắc-kết-nối)
3. [Luồng gọi chuẩn](#3-luồng-gọi-chuẩn)
4. [Danh sách endpoint](#4-danh-sách-endpoint)
5. [Gửi tin](#5-gửi-tin)
6. [Lấy kết quả](#6-lấy-kết-quả)
7. [Webhook](#7-webhook)
8. [Tệp, gửi theo lô, hủy, hội thoại](#8-tệp-gửi-theo-lô-hủy-hội-thoại)
9. [Lớp tương thích OpenAI](#9-lớp-tương-thích-openai)
10. [Mã lỗi và cách xử lý](#10-mã-lỗi-và-cách-xử-lý)
11. [Giới hạn](#11-giới-hạn)
12. [Khác nhau giữa app và dịch vụ](#12-khác-nhau-giữa-app-và-dịch-vụ)
13. [Mã mẫu Python](#13-mã-mẫu-python)
14. [Danh sách kiểm trước khi chạy thật](#14-danh-sách-kiểm-trước-khi-chạy-thật)

---

## 1. Cần nhận từ người vận hành

| Thứ | Ví dụ | Ghi chú |
|---|---|---|
| URL gốc | `http://192.168.1.10:8443` | Dùng nguyên như vậy, có cổng. Không thay bằng `localhost` hay tên khác. Người vận hành có tên miền thì là `https://api.vidu.com` |
| Token | `cgs_...` | Một token cho mỗi backend. Hiện một lần lúc tạo. Giữ như mật khẩu |
| Bản đang chạy | App hay dịch vụ | Ảnh hưởng tới đường `web`, tạo ảnh, loại tệp (mục 12) |
| IP backend đã được cho phép | `192.168.1.20` | Nếu dùng webhook: cổng backend nhận webhook đã mở cho máy hệ thống |

---

## 2. Quy tắc kết nối

- **`http://` hay `https://` tùy URL gốc**, không cần tệp chứng chỉ nào. `https://` thì để thư viện tự kiểm chứng chỉ, không tắt (`verify=False`, `rejectUnauthorized: false`, `-k`).
- **Gọi đúng URL gốc.** Hệ thống kiểm header `Host` phải đúng `IP:cổng` hoặc tên miền đã cấu hình. Thư viện HTTP tự đặt `Host` theo URL, nên chỉ cần dùng đúng URL gốc.
- **Mọi request có header** `Authorization: Bearer cgs_...`.
- **Không gửi header `Origin`**: không gọi API từ trang web trong trình duyệt (bị `403 forbidden`). Token chỉ nằm ở backend.
- **Body là JSON UTF-8** (trừ tải tệp). Đặt `Content-Type: application/json`.
- **Lỗi luôn có dạng** `{"error": {"code": "...", "message": "..."}}`. Xử lý theo `error.code`, không theo `message` (mục 10).
- **Gửi tin là bất đồng bộ.** `POST /v1/messages` trả ngay `jobId`. Câu trả lời lấy sau (mục 6).
- **Timeout phía backend:** request thường đặt 30–60 giây. Luồng SSE không đặt timeout đọc ngắn hơn 30 giây (hệ thống gửi nhịp giữ kết nối mỗi 15 giây). `/v1/chat/completions` không stream có thể chờ tới hết thời gian của job (mặc định 10 phút tính từ lúc bắt đầu chạy, chưa kể thời gian chờ trong hàng).
- **Sai token 5 lần trong 10 phút** thì IP backend bị khóa 15 phút với các request sai token. Sau khi đổi token, cập nhật mọi tiến trình backend cùng lúc.

---

## 3. Luồng gọi chuẩn

```
1. (tùy chọn) POST /v1/files                 -> fileId
2. POST /v1/messages  + Idempotency-Key      -> 202 { jobId, conversationId }
3. Lấy kết quả bằng một trong ba cách:
     a. GET /v1/jobs/{jobId} mỗi 1–2 giây tới khi xong
     b. GET /v1/jobs/{jobId}/events (SSE), chữ chạy dần
     c. webhook báo xong, rồi GET /v1/jobs/{jobId}
4. Đọc result.markdown
5. Hỏi tiếp: POST /v1/messages với conversationId đã lưu
```

Lưu `conversationId` theo người dùng hay phiên làm việc phía backend. Hệ thống giữ lịch sử hội thoại; backend không cần gửi lại các tin trước.

---

## 4. Danh sách endpoint

| Method, đường dẫn | Việc | Trả về |
|---|---|---|
| `GET /v1/health` | Trạng thái hệ thống | `200`; thêm `?strict=1` thì `503` khi không trả lời được tin |
| `GET /v1/models` | Danh sách model | `200 {models: [{id, label, route, accounts, reasoningLevels}]}`, kèm `object: "list"` và `data: [{id, object, created, owned_by}]` theo dạng của OpenAI để `client.models.list()` dùng được (`accounts`: các tài khoản có model đó, chỉ ở model đường api; `reasoningLevels`: các mức suy luận, chỉ có khi OpenAI công bố) |
| `POST /v1/files` | Tải một tệp lên (multipart, field `file`) | `201 {fileId, name, size, mime}` |
| `POST /v1/messages` | Gửi một tin | `202 {jobId, conversationId}` |
| `POST /v1/messages/batch` | Gửi 1–20 tin | `202 {results: [...]}` |
| `GET /v1/jobs/{jobId}` | Trạng thái và kết quả job | `200` |
| `GET /v1/jobs/{jobId}/events` | Luồng sự kiện SSE | `text/event-stream` |
| `POST /v1/jobs/{jobId}/cancel` | Hủy job | `200 {state}` |
| `GET /v1/conversations` | Hội thoại do token này tạo | `200 {conversations, next}` |
| `GET /v1/conversations/{id}` | Chi tiết một hội thoại | `200` |
| `PATCH /v1/conversations/{id}` | Đổi tên, ghim, lưu trữ, mã tham chiếu, model, chỉ dẫn, tài khoản ưu tiên | `200` |
| `DELETE /v1/conversations/{id}` | Xóa hội thoại khỏi hệ thống | `204` |
| `POST /v1/conversations/delete` | Xóa nhiều hội thoại một lần (tối đa 100) | `200 {deleted, notFound}` |
| `GET /v1/conversations/{id}/export` | Xuất cuộc đường api ra Markdown hoặc JSON | `200`, tệp |
| `POST /v1/conversations/{id}/retry` | Hỏi lại lượt cuối, hoặc sửa câu hỏi cuối | `202 {jobId, conversationId}` |
| `DELETE /v1/conversations/{id}/turns/{n}` | Bỏ lượt cuối | `200 {conversationId, turns}` |
| `POST /v1/conversations/{id}/fork` | Tách nhánh thành cuộc mới | `201` |
| `POST /v1/chat/completions` | Tương thích thư viện `openai` | Như OpenAI |

**`GET /v1/health`** luôn trả HTTP 200: đọc body để biết tình trạng.

**`GET /v1/health?strict=1`** dành cho công cụ giám sát chỉ xem mã HTTP: body như trên, nhưng trả `503` khi `serving` là `false`. Giám sát phải đặt ở **máy khác** mới biết được khi máy này tắt, ngủ hoặc mất mạng (lúc đó không gọi được); IP của máy giám sát phải nằm trong danh sách được phép gọi, và nên có token riêng.

| Trường | App | Dịch vụ |
|---|---|---|
| `serving` | `true` khi nhận và trả lời được tin mới: API đang bật, và có tài khoản đường api dùng được hoặc trang ChatGPT sẵn sàng | `true` khi `engine` là `OK` và có tài khoản dùng được |
| `engine` | Trang chatgpt.com của đường web: `OK`, `DEGRADED`, `NEEDS_USER`, `BROKEN`, `STARTING` | Dịch vụ xử lý được tin không: `OK`, `STARTING`, `STOPPING`, `BROKEN` (mất cơ sở dữ liệu, hoặc cơ sở dữ liệu không ghi được: khi đó `database` vẫn là `OK`) |
| `reason` | Lý do khi `engine` khác `OK`, hoặc `null` | Như app; có cả khi `engine` là `OK` mà không tài khoản nào dùng được |
| `mode` | `account`, `guest` (trang chưa đăng nhập) hoặc `null` (chưa biết) | Luôn `account` |
| `queue` | Số job đang chờ và đang chạy | Như app |
| `accounts` | Danh sách tài khoản đường api và trạng thái từng tài khoản | Như app |
| `usableAccounts` | Số tài khoản đường api đang dùng được. `0`: tin đường api sẽ lỗi (cuộc mới chuyển sang web nếu được, mục 12) | `0`: mọi tin đều lỗi, dù `engine` vẫn `OK` |
| `selfCheck` | Kết quả tự kiểm giao diện ChatGPT gần nhất, hoặc `null` | Luôn `null` |
| `apiVersion` | Phiên bản hợp đồng API | Như app |
| `database` | Không có | `OK` hoặc `DOWN` |
| `startedAt` | Không có | Đổi giữa hai lần hỏi: dịch vụ vừa khởi động lại |

---

## 5. Gửi tin

`POST /v1/messages`

```json
{
  "text": "Câu hỏi của bạn",
  "conversationId": "conv_...",
  "model": "id lấy từ GET /v1/models",
  "instructions": "Trả lời ngắn, giọng chăm sóc khách hàng",
  "account": "tk2",
  "fileIds": ["file_..."],
  "route": "api",
  "webhookUrl": "http://192.168.1.20:9000/hook"
}
```

| Trường | Bắt buộc | Ý nghĩa |
|---|---|---|
| `text` | Có | 1–32000 ký tự |
| `conversationId` | Không | Bỏ trống: mở cuộc mới. Có: hỏi tiếp trong cuộc đó |
| `model` | Không | `id` có trong `GET /v1/models`. Bỏ trống: model cuộc đang nhớ, chưa có thì model mặc định. App: model chỉ có ở đường web thì ghi thêm `route: "web"`, vì app chỉ tự nhận ra sau khi đã có lần gọi `GET /v1/models` |
| `instructions` | Không | Chỉ dẫn cho model (vai trò, giọng, độ dài), 1–32000 ký tự. Chỉ đường api. Cuộc nhớ cho các tin sau |
| `reasoning` | Không | Mức suy luận: một trong `reasoningLevels` của model đó ở `GET /v1/models` (vd. `"low"`, `"high"`). Cao hơn thì kỹ hơn, chậm hơn, tốn hạn mức hơn. Chỉ đường api. Cuộc nhớ |
| `webSearch` | Không | `true`: cho model tìm web trước khi trả lời, nguồn ở `result.sources`. Chỉ đường api, chỉ cho tin này |
| `responseFormat` | Không | Bắt câu trả lời là JSON theo mẫu (xem dưới). Chỉ đường api, chỉ cho tin này |
| `account` | Không | Tên tài khoản đường api muốn dùng trước. Hết hạn mức hay lỗi thì vẫn chuyển tài khoản khác. Cuộc nhớ |
| `externalId` | Không | Mã của backend cho cuộc mới (ví dụ mã khách hàng), để tìm lại cuộc. Chỉ khi không có `conversationId`. Lưu không mã hóa |
| `fileIds` | Không | Các tệp đã tải lên, tối đa 10, không trùng nhau (mục 8.1) |
| `route` | Không | `"web"` hoặc `"api"` để ép đường cho cuộc mới. Bỏ trống: hệ thống tự chọn. Cuộc đã bắt đầu ở đường nào thì luôn đi đường đó |
| `capabilities` | Không | `["image_generation"]` khi cần tạo ảnh (chỉ app, đi đường web) |
| `webhookUrl` | Không | Địa chỉ nhận báo xong (mục 7) |

Trả về `202 {"jobId": "job_...", "conversationId": "conv_..."}`.

**Cuộc nhớ thiết lập (đường api).** `model`, `reasoning`, `instructions`, `account` ghi trong một tin được nhớ khi tin đó xong; các tin sau không cần gửi lại. Gửi giá trị khác thì đổi từ tin đó. Bỏ hẳn một thiết lập: `PATCH` hội thoại (mục 8.4).

- Thứ tự chọn model: tin → cuộc đang nhớ → model mặc định người vận hành đặt → model đầu tiên của tài khoản. Chỉ `model` ghi trong tin là bắt buộc: không tài khoản nào có thì lỗi `model_unavailable`. Model cuộc nhớ mà không còn tài khoản dùng được nào có thì tin vẫn chạy bằng mức kế tiếp; `result.model` luôn là model đã trả lời.
- Token khác với token tạo cuộc hỏi tiếp: các trường này chỉ áp cho tin đó, không đổi thiết lập cuộc.
- Tin có `instructions`, `reasoning`, `webSearch` hoặc `responseFormat` không đi đường web: ép `route: "web"` hoặc gửi vào cuộc web thì lỗi `unsupported_content` (dịch vụ: ép `route: "web"` luôn là `route_unavailable`). Đường web cũng bỏ qua `account`.
- `reasoning` ghi trong tin mà model không nhận: job lỗi `bad_request` kèm các mức nhận được. Mức cuộc đang nhớ mà model mới không nhận thì được bỏ qua. Model không có `reasoningLevels` trong danh sách: OpenAI tự kiểm mức gửi lên. Mức đã dùng ở `result.reasoning` (`null` = mặc định của model).
- **JSON theo mẫu:** `"responseFormat": {"type": "json_schema", "schema": {...}, "name": "don_hang", "strict": true}`. `name` (mặc định `answer`) và `strict` (mặc định `true`) không bắt buộc. `result.markdown` là chuỗi JSON: backend tự phân tích và vẫn nên kiểm lại. Với `strict`, OpenAI đòi mọi object trong mẫu có `"additionalProperties": false` và liệt kê đủ trường trong `required`; mẫu sai thì job lỗi `bad_request`.
- Body JSON tối đa 512 KB mỗi tin (`/v1/messages`, hỏi lại), 4 MB cho `/v1/messages/batch` và `/v1/chat/completions`, 512 KB cho `PATCH /v1/conversations/{id}`, 64 KB cho các lệnh khác; tính chung `text`, `instructions` và mẫu JSON.

**Luôn gửi header `Idempotency-Key`** với một khóa mới cho mỗi câu hỏi (ví dụ UUID). Gửi lại cùng khóa trong 24 giờ thì hệ thống trả lại job cũ, không hỏi ChatGPT lần hai. Nhờ vậy backend gửi lại an toàn khi mất kết nối hay hết giờ chờ phản hồi.

- Khóa: ký tự ASCII in được, không dấu cách, 1–200 ký tự.
- Hệ thống **không so nội dung**: cùng khóa khác `text` vẫn nhận job cũ. Câu hỏi mới phải có khóa mới.
- Khóa tính riêng cho từng token.
- Job cũ đã bị dọn (app sau 30 phút, dịch vụ sau 24 giờ) mà khóa vẫn còn hiệu lực: trả lại đúng `jobId` cũ nhưng `GET` job đó trả `404`.
- App hoặc dịch vụ khởi động lại thì khóa vẫn còn tác dụng. Job **đang chạy** lúc đó báo `failed`, mã `interrupted`: ChatGPT có thể đã nhận câu hỏi, muốn hỏi lại thì dùng khóa mới. Job **còn chờ**: dịch vụ tự chạy tiếp; app thì mất job, gửi lại cùng khóa là được nhận như tin mới.

---

## 6. Lấy kết quả

### 6.1 Trạng thái job

`queued` → `opening` → `preparing` → `sending` → `streaming` → một trong `done`, `failed`, `cancelled`.

Ba trạng thái cuối là kết thúc. Không phải job nào cũng đi qua đủ các trạng thái giữa: chỉ dựa vào ba trạng thái kết thúc.

### 6.2 Hỏi lại

`GET /v1/jobs/{jobId}` mỗi 1–2 giây tới khi trạng thái kết thúc.

Khi `done`:

```json
{
  "jobId": "job_...",
  "conversationId": "conv_...",
  "state": "done",
  "route": "api",
  "result": {
    "markdown": "Câu trả lời dạng markdown",
    "images": [{ "mime": "image/png", "base64": "..." }],
    "model": "...",
    "route": "api",
    "mode": "account",
    "account": "tk1",
    "reasoning": "high",
    "sources": [{ "url": "https://...", "title": "..." }],
    "contextTurns": 4,
    "droppedTurns": 0,
    "usage": { "inputTokens": 11359, "cachedInputTokens": 0, "outputTokens": 182, "reasoningTokens": 118 },
    "unsupported": 0
  }
}
```

- Câu trả lời ở `result.markdown`. Ảnh (nếu có) ở `result.images`.
- `result.sources` (đường api): nguồn của tin có `webSearch`, chỉ địa chỉ http(s), tối đa 50; rỗng khi không tìm web hoặc OpenAI không cho biết nguồn. Đường web không có `reasoning`, `sources`.
- `contextTurns`, `droppedTurns` (đường api): số lượt cũ đã gửi kèm và số lượt đầu cuộc **không** gửi kèm. `droppedTurns` lớn hơn 0 nghĩa là model không thấy phần đầu cuộc (quá số lượt người vận hành đặt, hoặc quá dài so với model): nhắc lại thông tin quan trọng trong tin, hoặc mở cuộc mới.
- `usage` (đường api): số token OpenAI tính cho câu này. `inputTokens` gồm cả lịch sử gửi kèm và đã gồm `cachedInputTokens`; `outputTokens` đã gồm `reasoningTokens`. OpenAI không gửi số thì `null`; đường web không có trường này. Hỏi trong cuộc càng dài thì `inputTokens` càng lớn.
- `route`: đường đã dùng. `account`: tên tài khoản đường api đã dùng (`null` ở đường web). `mode`: `account`, hoặc `guest` khi trang web chưa đăng nhập.
- `blocks`: câu trả lời đường web dưới dạng khối đã tách; đường api luôn rỗng. Dùng `markdown` là đủ.
- `unsupported` lớn hơn 0: hệ thống chưa đọc được một phần câu trả lời trên trang (đường web).
- `continued` (đường web, chỉ app): `true` khi cuộc trên trang ChatGPT đã đạt độ dài tối đa và app vừa mở cuộc mới để trả lời câu này, có gửi kèm nội dung cũ rút gọn. `conversationId` không đổi, backend không phải làm gì; ChatGPT có thể không còn nhớ chi tiết nhỏ ở phần cũ. Tin như vậy lâu hơn bình thường, có thể thêm vài phút khi phải tóm tắt.

Khi `failed` hoặc `cancelled`: có `error: {code, message}`. Job đường web `failed` còn có thể kèm `error.engine`: trạng thái trang ChatGPT lúc đó (`OK`, `DEGRADED`, `NEEDS_USER`, `BROKEN`...), để biết có nên thử lại.

### 6.3 Luồng SSE

`GET /v1/jobs/{jobId}/events`, header `Accept: text/event-stream`. Mỗi sự kiện có dạng:

```
id: 7
event: delta
data: {"text":"phần chữ mới"}

```

| Sự kiện | `data` | Backend làm gì |
|---|---|---|
| `state` | `{state}` | Cập nhật trạng thái |
| `delta` | `{text}` | Nối `text` vào cuối phần chữ đã có |
| `replace` | `{markdown}` | **Thay toàn bộ** phần chữ đã có bằng `markdown` |
| `done` | Như `result` ở mục 6.2 | Dùng `markdown` ở đây làm bản cuối. Luồng đóng |
| `error` | `{code, message}` | Job lỗi hoặc bị hủy (`cancelled`). Luồng đóng |

- Dòng bắt đầu bằng `:` là nhịp giữ kết nối (15 giây một lần): bỏ qua.
- Mất kết nối giữa chừng: gọi lại kèm header `Last-Event-ID: <id cuối đã nhận>` để nhận tiếp, không mất chữ.
- Luồng có thể bị hệ thống cắt nếu backend đọc quá chậm (đệm quá 1 MB): nối lại như trên.
- Dịch vụ: job đã xong quá 30 phút, hoặc xong trước lần khởi động lại gần nhất, thì luồng chỉ gửi trạng thái cuối, một `replace` toàn văn (nếu có kết quả) rồi `done` hoặc `error`, dù `Last-Event-ID` là gì.

---

## 7. Webhook

Gửi tin kèm `webhookUrl`. Khi job kết thúc, hệ thống `POST` tới địa chỉ đó:

```json
{ "event": "job.finished", "jobId": "job_...", "conversationId": "conv_...", "state": "done", "route": "api", "error": null }
```

Job không xong thì `error` là `{"code": "..."}`, không có `message`.

Quy tắc:

- **Payload không có câu trả lời.** Nhận webhook rồi gọi `GET /v1/jobs/{jobId}` để lấy kết quả.
- **Webhook không có chữ ký.** Chỉ coi nó là tín hiệu "hãy hỏi lại". `GET /v1/jobs/{jobId}` là nguồn sự thật.
- **Có thể đến trùng.** Khử trùng theo `jobId`. App bị tắt giữa lúc gửi thì lần mở sau gửi lại; lúc đó app không còn giữ job, `GET /v1/jobs/{jobId}` trả `not_found`, dùng `state` trong webhook và đọc câu trả lời qua `GET /v1/conversations/{conversationId}`.
- **Trả 2xx trong 10 giây.** Làm việc nặng sau khi đã trả lời. Lỗi mạng, 5xx, 429 thì hệ thống gửi lại (app: sau 2, 10, 30 giây; dịch vụ: tới khoảng 43 phút). 4xx khác thì hệ thống bỏ, không gửi lại. Trả thẳng 2xx ở đúng địa chỉ đó: hệ thống không đi theo chuyển hướng.
- **Địa chỉ phải là IPv4 viết số** của máy backend, nằm trong danh sách IP được phép của hệ thống. Không nhận tên miền, không nhận cổng của chính hệ thống. Dùng `http://`. Khi hệ thống nghe trên IP LAN thì không dùng `127.0.0.1`, kể cả khi backend chạy cùng máy. Sai thì `400 bad_request` lúc gửi tin.
- Webhook có thể không bao giờ đến (backend tắt quá lâu, mạng hỏng). Backend nên có việc định kỳ hỏi lại các job đã gửi mà chưa thấy kết thúc.

---

## 8. Tệp, gửi theo lô, hủy, hội thoại

### 8.1 Gửi tệp

1. `POST /v1/files`, body `multipart/form-data`, một field tên `file`. Trả `201 {fileId, name, size, mime}`.
2. Gửi tin kèm `"fileIds": ["<fileId>"]`.

- Tệp chưa dùng tự xóa sau 15 phút; dùng xong cũng bị xóa. Mỗi lần gửi tin cần tải lên lại.
- Mỗi token giữ tối đa 20 tệp chưa dùng; quá thì `429 rate_limited`.
- Đường api nhận ảnh (png, jpeg, webp, gif), PDF (`application/pdf`), Excel `.xlsx` (`application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`) và CSV UTF-8 (`text/csv`). Kích thước tối đa: mục 12. Phần tệp phải khai báo đúng `Content-Type`: Windows có cài Excel hay khai báo CSV thành `application/vnd.ms-excel`, loại này không được nhận.

### 8.2 Gửi theo lô

`POST /v1/messages/batch`

```json
{ "messages": [ { "text": "Câu 1" }, { "text": "Câu 2", "route": "api" } ] }
```

- 1–20 tin, mỗi tin như body của `/v1/messages`. Cả lô chung một body, tối đa 4 MB.
- Trả `202 {"results": [...]}` đúng thứ tự gửi. Mỗi mục là `{jobId, conversationId}` hoặc `{error}`. Một tin lỗi không làm hỏng các tin khác.
- Có `Idempotency-Key: K` thì mỗi tin dùng khóa `K#i`, i đếm từ 0 (tin đầu là `K#0`). K tối đa 197 ký tự.
- Giới hạn hàng đợi áp dụng cho từng tin: tin vượt nhận `queue_full`.

### 8.3 Hủy job

`POST /v1/jobs/{jobId}/cancel` trả `{state}`. Job đang chờ bị bỏ khỏi hàng; job đang chạy bị dừng. Job kết thúc với `cancelled` (có webhook nếu đã đăng ký).

### 8.4 Hội thoại

- `GET /v1/conversations?limit=50` (1–200): hội thoại **do chính token này tạo**, mới dùng trước. Có `next` thì gọi tiếp `?limit=50&before=<next>`, đưa nguyên giá trị `next`. `next` là `null` là hết. Ở app, cuộc không gắn token (tạo trước ngày 21/12/2026, hoặc app dựng lại sau khi mất tệp danh sách cuộc) không hiện trong danh sách nào, nhưng vẫn dùng được theo mã, bằng bất kỳ token nào.
- Mỗi hội thoại: `{conversationId, route, mode, createdAt, lastUsedAt, chatgptUrl, title, pinned, archived, externalId}`. Thời gian tính bằng mili giây; `chatgptUrl` chỉ có ở cuộc đường web của tài khoản.
- Lọc danh sách (ghép được với nhau, với `limit`, `before`):
  - `q=<chữ>`: tìm theo **tên cuộc**, không phân biệt hoa thường và dấu. Không tìm trong nội dung các lượt. Một trang tìm có thể ít hơn `limit` (kể cả rỗng) mà vẫn có `next`: gọi tiếp tới khi `next` là `null`.
  - `externalId=<mã>`: các cuộc có đúng mã tham chiếu đó.
  - `archived=false` (mặc định: không hiện cuộc đã lưu trữ), `true` (chỉ cuộc đã lưu trữ), `all`.
  - `pinned=true`: chỉ cuộc đã ghim (`all`, mặc định: mọi cuộc). Cuộc ghim không tự lên đầu danh sách.
- `GET /v1/conversations/{id}`: cuộc đường api có `turns` (chữ hỏi, chữ đáp, thông tin tệp, và `model`, `account`, `reasoning`, `droppedTurns`, `usage`, `at` (mili giây), `assistant.sources` của câu trả lời; lượt cũ có thể là `null`) và `settings` (`model`, `reasoning`, `instructions`, `account` cuộc đang nhớ). Cuộc đường web có `settings: null`, `turns: null` và `chatgptUrl`. Mọi cuộc có thêm `title`, `pinned`, `archived`, `externalId`.
- `PATCH /v1/conversations/{id}`: trường không gửi thì giữ, `null` thì bỏ (trừ `pinned`, `archived`: chỉ nhận `true`/`false`). Trả cuộc sau khi đổi. Chỉ token đã tạo cuộc (token khác: `403 forbidden`), trừ cuộc không gắn token nói ở trên.
  - `title` (1–200 ký tự, một dòng; `null` = về tên mặc định lấy từ câu hỏi đầu), `pinned`, `archived` (`true`/`false`), `externalId`: dùng cho mọi cuộc.
  - `model`, `reasoning`, `instructions`, `account`: thiết lập của cuộc đường api, dùng từ tin bắt đầu chạy sau đó. Cuộc đường web: `400 unsupported_content`.
- **Mã tham chiếu `externalId`** (1–200 ký tự): mã của backend, ví dụ mã khách hàng, gửi kèm tin mở cuộc mới hoặc đặt bằng `PATCH`. Nhiều cuộc được dùng chung một mã. Mã này lưu **không mã hóa**: đừng để tên, số điện thoại hay nội dung nhạy cảm ở đây.
- **Thao tác trên lượt (chỉ đường api, quyền như `PATCH`):**
  - `POST /v1/conversations/{id}/retry` với `{}`: hỏi lại câu cuối. Thêm `"text"` để sửa câu hỏi (đính kèm giữ nguyên), `"model"`, `"reasoning"`, `"instructions"`, `"account"`, `"webSearch"`, `"responseFormat"`, `"webhookUrl"` như khi gửi tin (tìm web và mẫu JSON của lần trước không tự áp lại). Trả `202 {jobId, conversationId}`, theo dõi như job thường, nên gửi kèm `Idempotency-Key`. Nên gửi `"turn"` = số lượt đang thấy (`turns.length`): cuộc đã có lượt mới hơn thì trả `409 conversation_busy`, không thay nhầm lượt đó. Câu trả lời cũ chỉ bị thay khi có câu trả lời mới; job lỗi thì cuộc giữ nguyên. Riêng job `cancelled` hoặc `interrupted` đúng lúc đang ghi: đọc lại cuộc để biết lượt đã đổi chưa.
  - `DELETE /v1/conversations/{id}/turns/{n}`: bỏ lượt `n`, phải là lượt cuối (`turns.length`): số nhỏ hơn nhận `400 bad_request`, lớn hơn nhận `404 not_found`. Không khôi phục được.
  - `POST /v1/conversations/{id}/fork` với `{"turn": 2, "title": "...", "externalId": "..."}` (đều không bắt buộc): tạo cuộc mới gồm các lượt từ đầu tới `turn` (bỏ trống: mọi lượt), kèm đính kèm và thiết lập. Cuộc gốc giữ nguyên. `turn` quá số lượt nhận `404 not_found`. Gọi hai lần thì có hai cuộc.
  - Cuộc đang có job chưa xong: `retry` và bỏ lượt trả `409 conversation_busy`.
- `GET /v1/conversations/{id}/export?format=md` (hoặc `json`): tải cả cuộc đường api thành tệp; đính kèm chỉ ghi tên hoặc loại.
- `POST /v1/conversations/delete` với `{"ids": ["conv_...", ...]}`: xóa nhiều cuộc, trả `{deleted, notFound}`.
- `DELETE /v1/conversations/{id}`: xóa khỏi hệ thống. Trả `204`. Cuộc đường web trên chatgpt.com vẫn còn.
- Đọc, hỏi tiếp và xóa theo mã **không** kiểm token: biết mã là làm được. Không để lộ `conversationId` ra ngoài backend (ví dụ không đưa lên URL phía trình duyệt người dùng).
- Hội thoại không dùng quá 90 ngày bị hệ thống tự xóa (mặc định, người vận hành đổi được), kể cả cuộc đã lưu trữ. Cuộc **đã ghim** không bị tự xóa; bỏ ghim một cuộc đã quá hạn thì cuộc đó bị xóa ở lần dọn kế tiếp. Hỏi tiếp cuộc đã bị xóa nhận `404 conversation_not_found`: mở cuộc mới.

---

## 9. Lớp tương thích OpenAI

`POST /v1/chat/completions` cho phép dùng thư viện `openai` có sẵn.

```python
import os
from openai import OpenAI

client = OpenAI(
    base_url="http://192.168.1.10:8443/v1",
    api_key=os.environ["CHATGPT_API_TOKEN"],
    timeout=900,
    max_retries=0,  # không để thư viện tự hỏi lại lần hai
)
r = client.chat.completions.create(
    model="<id lấy từ GET /v1/models>",
    messages=[{"role": "user", "content": "Xin chào"}],
    # hỏi tiếp: extra_body={"conversation_id": "conv_..."},
)
print(r.choices[0].message.content)
conversation_id = r.model_extra.get("conversation_id")
```

- Tin `user` **cuối cùng** trong `messages` là câu hỏi. Có hai cách hỏi tiếp:
  - **Gửi `conversation_id`** (trong `extra_body`): cách nên dùng. Lịch sử nằm ở hệ thống, không cần gửi lại; các tin cũ trong `messages` bị bỏ qua.
  - **Gửi lại cả lịch sử như client OpenAI thông thường**, không có `conversation_id`: hệ thống tìm cuộc của chính token đó có đúng các lượt hỏi đáp ấy rồi hỏi tiếp cuộc đó. Không tìm thấy (lịch sử bị sửa, cuộc đã xóa, hoặc đoạn chat lấy từ nơi khác) thì tạo cuộc mới chứa sẵn các lượt đó. Việc so chỉ bỏ qua khoảng trắng ở hai đầu mỗi tin.
  - Cách thứ hai chỉ nhận lịch sử dạng xen kẽ `user` rồi `assistant`, toàn chữ, tối đa 200 lượt, và cần một tài khoản API dùng được. Lịch sử dạng khác (tin `tool`, ảnh, hai tin `user` liền nhau), quá 200 lượt, hoặc khi tin phải đi qua trang ChatGPT (app không có tài khoản API, hoặc model chỉ có trên trang ChatGPT): hệ thống bỏ qua phần lịch sử và chỉ gửi câu hỏi cuối vào một cuộc mới.
  - Mỗi yêu cầu vẫn độc lập như với OpenAI: cuộc đang có câu hỏi chưa trả lời xong không được nối vào. Gửi nhiều câu hỏi cùng một đoạn mở đầu (ví dụ mẫu few-shot) chồng nhau thì mỗi câu vào một cuộc riêng, không câu nào thấy câu kia.
  - Câu hỏi đầu của cuộc tạo từ lịch sử bị lỗi hoặc bị hủy: cuộc đó bị bỏ, như mọi cuộc mới. Gửi lại nguyên yêu cầu (kèm lịch sử) là được.
  - Hệ thống nhớ cuộc của từng đoạn chat từ lúc có câu trả lời. Sau khi hệ thống khởi động lại, cuộc cũ chỉ được tìm trong các cuộc token đó dùng gần nhất (dịch vụ: 50 cuộc, app: 20 cuộc); ngoài số đó thì thành cuộc mới chứa sẵn lịch sử.
- Response (và chunk đầu khi stream) có thêm `conversation_id`: lưu lại để hỏi tiếp.
- `model` phải là `id` có trong `GET /v1/models`, sai thì `model_unavailable`.
- Bị từ chối (`400`): `tools`, `functions`, `response_format` là `json_object`, `n` khác 1, nội dung ảnh (`image_url`). Bị bỏ qua không báo: `temperature`, `max_tokens`, `top_p`. Tin `assistant` chỉ được dùng làm lịch sử theo cách thứ hai ở trên. `usage` có số token theo tên trường của OpenAI (`prompt_tokens`, `completion_tokens`, `total_tokens` và hai mục chi tiết) khi câu trả lời đi đường api; đường web là `null`. Khi stream, gửi `stream_options={"include_usage": True}` thì trước `[DONE]` có thêm một chunk `choices` rỗng mang `usage`, như OpenAI; đường web, hoặc OpenAI không báo số token, thì không có chunk đó.
- Tin `system` (và `developer`) thành `instructions` của cuộc ở đường api, cuộc nhớ cho các tin sau (mục 5). Đường web không có chỗ đặt chỉ dẫn nên bỏ qua.
- `reasoning_effort` thành `reasoning` (cuộc nhớ; đường web bỏ qua), `response_format` kiểu `json_schema` thành `responseFormat` (`strict` bỏ trống là `false`, như OpenAI), `web_search_options={}` thành `webSearch`. Hai trường sau chỉ chạy đường api. Nguồn ở `sources` ngoài chuẩn: `r.model_extra.get("sources")`, khi stream nằm ở chunk cuối.
- `stream=True` dùng được. Phần chữ đã gửi có thể bị bỏ giữa chừng: đường web khi trang sửa lại chữ, đường api khi hệ thống phải trả lời lại từ đầu (tài khoản hết hạn mức, lỗi mạng). Khi đó, nếu câu trả lời cuối không nối tiếp được phần đã gửi, luồng kết thúc bằng lỗi `stream_replaced` (thư viện ném `APIError`) kèm `job_id`: bỏ phần chữ đã nhận, lấy bản đúng bằng `GET /v1/jobs/{job_id}`.
- Khóa `Idempotency-Key` của một job đã bị dọn nhận `404 not_found` ngay.
- Muốn gửi lại an toàn: `extra_headers={"Idempotency-Key": "<khóa mới>"}`.
- Không stream thì kết nối im lặng tới khi có câu trả lời. Gọi qua VPN hay Internet nên dùng `stream=True` hoặc API gốc ở mục 5–6.

---

## 10. Mã lỗi và cách xử lý

Hai nhóm quan trọng nhất: lỗi lúc **gửi request** (HTTP trả về ngay) và lỗi của **job** (`state: failed`, `error.code`). Mã giống nhau ở cả hai chỗ.

| Mã | HTTP | Nghĩa | Gửi lại? | Backend nên làm |
|---|---|---|---|---|
| `bad_request` | 400 | Request sai dạng, `fileIds` không còn dùng được (hết hạn, đã dùng, của token khác), model không nhận mức `reasoning` này, hoặc OpenAI từ chối nội dung tin (ảnh hỏng, nội dung bị chặn, mẫu JSON sai) | Không | Sửa request; tải tệp lên lại |
| `unsupported_content` | 400 | Loại tệp hay nội dung không hỗ trợ, hoặc `instructions`, `reasoning`, `webSearch`, `responseFormat` ở đường web | Không | Đổi tệp, hoặc bỏ `route` (app) |
| `model_unavailable` | 400 | Không có model này; `error.models` có danh sách đúng | Không | Chọn model trong danh sách |
| `context_too_long` | 400 | Riêng tin hiện tại đã quá dài | Không | Rút ngắn |
| `conversation_full` | 409 | Cuộc trên trang ChatGPT đã đạt độ dài tối đa và app không tự nối tiếp được: người vận hành tắt tính năng này, cuộc khách, hoặc app chưa giữ lượt nào của cuộc (đường web) | Không | Mở cuộc mới, tự nhắc lại ngữ cảnh cần thiết |
| `unauthorized` | 401 | Thiếu hoặc sai token | Không | Kiểm token |
| `forbidden_ip` | 403 | IP không được phép, hoặc đang bị khóa vì sai token | Không | Báo người vận hành; sửa token |
| `forbidden` | 403 | Có header `Origin`, `Host` sai, hoặc đổi, hỏi lại, bỏ lượt, tách nhánh cuộc của token khác | Không | Gọi từ backend, đúng URL gốc; dùng token đã tạo cuộc |
| `not_found` | 404 | Không có job hoặc lượt (job đã bị dọn), hoặc sai đường dẫn | Không | — |
| `conversation_not_found` | 404 | Hội thoại không có, đã bị xóa, hoặc tin mở cuộc đó bị lỗi | Không | Mở cuộc mới |
| `payload_too_large` | 413 | Tệp hoặc body quá lớn | Không | Giảm kích thước |
| `queue_full` | 429 | Hàng đợi đầy | Có, sau vài giây | Giảm số tin gửi dồn |
| `rate_limited` | 429 | Vượt giới hạn tin mỗi giờ, quá 20 tệp chưa dùng, hoặc token đang mở quá nhiều request cùng lúc | Có, sau | Giãn nhịp gửi; đóng luồng SSE không dùng nữa |
| `quota_exceeded` | 429 | Mọi tài khoản đường api hết hạn mức, tạm dừng hoặc cần đăng nhập lại | Có, sau lâu | Báo người vận hành |
| `route_unavailable` | 409 | Ép đường khác đường của cuộc, hoặc đường đó không dùng được (app: ép `web` mà trang ChatGPT chưa sẵn sàng thì là `503 engine_unavailable`) | Không, trừ khi có header `Retry-After` (ép `api` lúc mọi tài khoản hết hạn mức) | Bỏ `route`; có header thì chờ rồi gửi lại |
| `not_available_in_guest` | 409 | Việc cần đăng nhập (app, chế độ khách) | Không | Báo người vận hành |
| `cancelled` | 409 | Job đã bị hủy | — | — |
| `conversation_busy` | 409 | Cuộc đang có job chưa xong, hoặc lượt cuối vừa đổi (`turn` của `retry` không còn là lượt cuối, hoặc lượt đổi đúng lúc đang bỏ) | Có, sau | Chờ job của cuộc kết thúc rồi gọi lại |
| `engine_unavailable`, `needs_user`, `engine_broken`, `api_disabled`, `no_route_available` | 503 | Hệ thống chưa sẵn sàng hoặc cần người vận hành. Riêng `engine_broken` của đường web cũng báo khi trang ChatGPT sập hoặc tải lại lúc đang trả lời: tin có thể đã tới ChatGPT, gửi lại thì câu hỏi có thể lặp trong cuộc | Có, sau | Báo người vận hành nếu kéo dài |
| `interrupted` | 503 | App hoặc dịch vụ dừng giữa lúc chạy job | Có | Gửi lại với khóa mới |
| `upload_failed`, `insert_failed`, `send_button_unavailable`, `no_user_turn` | 502 | Lỗi thao tác trên trang (đường web) | Có, một lần | Lỗi tiếp thì báo người vận hành |
| `upstream_error` | 502 | Lỗi mạng hoặc máy chủ OpenAI; hệ thống đã tự thử lại | Có, sau | — |
| `stream_replaced` | 502 | Chỉ ở `/v1/chat/completions` stream (mục 9). Job vẫn xong | Không | `GET /v1/jobs/{job_id}` |
| `no_response`, `timeout` | 504 | Không có câu trả lời, hoặc quá thời gian | Có | — |
| `internal` | 500 | Lỗi trong hệ thống | Có, một lần | Báo người vận hành kèm `jobId` |

**Gửi lại thế nào:**

- **Có header `Retry-After`** (số giây) thì chờ ít nhất chừng đó rồi mới gửi lại: `rate_limited` do vượt số tin mỗi giờ (tới lúc nhận thêm được một tin), `quota_exceeded` (tới lúc tài khoản đầu tiên hết thời gian nghỉ; khi đó hệ thống mới thử lại, chưa chắc hạn mức đã có), `queue_full` và quá nhiều kết nối (5 giây). Tin mở cuộc mới chỉ đi được đường api mà mọi tài khoản hết hạn mức cũng có header như `quota_exceeded`: tin ép `route: "api"` (`409 route_unavailable`), và ở app tin có `instructions`, `reasoning`, `webSearch`, `responseFormat` (`503 no_route_available`). Không có header nghĩa là hệ thống không biết trước, ví dụ mọi tài khoản đều cần đăng nhập lại, hoặc đang chờ trang ChatGPT. Header chỉ có ở phản hồi HTTP từ chối nhận tin, không có trong lỗi của job hay lỗi từng tin của lô.
- **Request gửi tin không nhận được phản hồi** (mất mạng, hết giờ): gửi lại với **cùng** `Idempotency-Key`. Hệ thống trả job cũ nếu đã nhận.
- **Job đã kết thúc `failed`** với mã "có" ở trên: gửi một tin mới với **khóa mới**. Giãn thời gian giữa các lần (ví dụ 5 s, 30 s, 2 phút), tối đa vài lần.
- Hỏi tiếp trong một cuộc: chờ tin trước kết thúc rồi mới gửi tin sau. Tin cùng cuộc được chạy theo thứ tự gửi.

---

## 11. Giới hạn

| Giới hạn | Mặc định |
|---|---|
| Độ dài `text` | 32000 ký tự |
| Thời gian tối đa của một job | 10 phút từ lúc bắt đầu chạy, chưa kể thời gian chờ trong hàng |
| Tin chưa xong của một token | App: 5 mỗi đường. Dịch vụ: 20 |
| Tin chưa xong của cả hệ thống | App: 10 mỗi đường. Dịch vụ: 50 |
| Tệp chưa dùng của một token | 20 |
| Request đang mở cùng lúc của một token | App: 32. Dịch vụ: 58. Mỗi luồng SSE hay lời gọi `/v1/chat/completions` chưa xong tính là một; quá thì `429 rate_limited` |
| Tin mỗi giờ | Không giới hạn trừ khi người vận hành đặt, chung hoặc riêng cho token (`rate_limited`). Khởi động lại app hay dịch vụ không xóa số đã đếm |
| Model được dùng | Mọi model, trừ khi người vận hành giới hạn token: `GET /v1/models` chỉ trả model được dùng, model khác nhận `model_unavailable`. Ở app, token bị giới hạn thì mọi tin đi đường web (ép, hệ thống tự chọn, hay hỏi tiếp cuộc web) phải ghi `model`, thiếu thì `400 bad_request` |
| Đường web (app) | Một tin một lúc, cách nhau tối thiểu 3 giây, mặc định 60 tin mỗi giờ |

Các con số do người vận hành cấu hình; hỏi khi cần gửi nhiều.

Khi nhiều backend dùng chung hệ thống, hệ thống xoay vòng giữa các token: backend gửi dồn không bắt backend khác chờ hết.

---

## 12. Khác nhau giữa app và dịch vụ

| Trường hợp | App | Dịch vụ |
|---|---|---|
| `route: "web"` | Chạy trên chatgpt.com | `409 route_unavailable` |
| `capabilities: ["image_generation"]` | Đi đường web | `400 unsupported_content` |
| Hết tài khoản đường api (không ghi `route`) | Cuộc mới chuyển sang web, trừ tin có `instructions`, `reasoning`, `webSearch`, `responseFormat` (`503 no_route_available`). Cuộc đường api đang có: `429 quota_exceeded` | `429 quota_exceeded` |
| Tệp ngoài ảnh, PDF, `.xlsx`, CSV | Đi đường web | `400 unsupported_content` khi tải lên |
| Kích thước tệp tối đa | 512 MB (đường api: 20 MB) | 20 MB; tổng tệp một tin khoảng 37 MB (50 MB sau khi mã hóa base64) |
| Webhook về `127.0.0.1` | Chỉ khi app nghe trên `127.x` và danh sách IP có `127.0.0.1` | Như app (nghe trên `127.x`, danh sách IP có `127.0.0.1`) |
| Tên miền trong URL gốc | Khi người vận hành đã khai báo | Như app |
| Giữ job đã xong | 30 phút, mất khi thoát app (khóa `Idempotency-Key` vẫn giữ 24 giờ) | 24 giờ, trong DB |
| Webhook hỏng | Gửi lại 3 lần (2, 10, 30 giây) | Gửi lại tới khoảng 43 phút |
| Hệ thống dừng khi job đang chạy | Job `failed` mã `interrupted` nếu có gửi `Idempotency-Key`; không có khóa thì mất job. Không gửi webhook | Job `failed` mã `interrupted` |
| Hệ thống dừng khi job còn chờ | Mất job: gửi lại cùng khóa | Tự chạy tiếp |

Lịch sử hội thoại không chuyển giữa app và dịch vụ: `conversationId` của bản này không dùng được ở bản kia.

---

## 13. Mã mẫu Python

### 13.1 Gửi tin và chờ kết quả (thư viện `requests`)

```python
import os, time, uuid
import requests

BASE = os.environ["CHATGPT_API_URL"]          # http://192.168.1.10:8443
S = requests.Session()
S.headers["Authorization"] = f"Bearer {os.environ['CHATGPT_API_TOKEN']}"

class ApiError(Exception):
    def __init__(self, status, code, message):
        super().__init__(f"{status} {code}: {message}")
        self.status, self.code = status, code

def call(method, path, **kw):
    r = S.request(method, BASE + path, timeout=60, **kw)
    if r.status_code >= 400:
        e = r.json().get("error", {})
        raise ApiError(r.status_code, e.get("code"), e.get("message"))
    return r.json() if r.content else None

def ask(text, conversation_id=None, model=None, key=None):
    """Gửi một tin, chờ xong, trả (markdown, conversation_id)."""
    key = key or str(uuid.uuid4())            # giữ nguyên khóa nếu phải gửi lại request này
    body = {"text": text}
    if conversation_id:
        body["conversationId"] = conversation_id
    if model:
        body["model"] = model
    sent = call("POST", "/v1/messages", json=body, headers={"Idempotency-Key": key})
    while True:
        job = call("GET", f"/v1/jobs/{sent['jobId']}")
        if job["state"] == "done":
            return job["result"]["markdown"], job["conversationId"]
        if job["state"] in ("failed", "cancelled"):
            e = job["error"]
            raise ApiError(None, e["code"], e.get("message"))
        time.sleep(1.5)

answer, conv = ask("Xin chào")
print(answer)
answer, conv = ask("Hỏi tiếp câu trước", conversation_id=conv)
```

### 13.2 Đọc luồng SSE

```python
import json

def stream(job_id, on_text):
    """Đọc SSE tới khi xong, tự nối lại bằng Last-Event-ID. Trả result."""
    text, last_id = "", None
    for _ in range(5):
        headers = {"Accept": "text/event-stream"}
        if last_id is not None:
            headers["Last-Event-ID"] = last_id
        try:
            with S.get(f"{BASE}/v1/jobs/{job_id}/events", headers=headers, stream=True, timeout=(10, 60)) as r:
                r.raise_for_status()
                event, data, event_id = None, None, None
                for raw in r.iter_lines():             # tách dòng theo byte rồi mới giải mã
                    line = raw.decode("utf-8")
                    if line.startswith("id: "):
                        event_id = line[4:]
                    elif line.startswith("event: "):
                        event = line[7:]
                    elif line.startswith("data: "):
                        data = json.loads(line[6:])
                    elif line == "" and event:
                        last_id = event_id             # chỉ ghi nhận khi đã nhận đủ sự kiện
                        if event == "delta":
                            text += data["text"]
                        elif event == "replace":
                            text = data["markdown"]
                        elif event == "done":
                            return data
                        elif event == "error":
                            raise ApiError(None, data["code"], data.get("message"))
                        on_text(text)
                        event, data, event_id = None, None, None
        except (requests.ConnectionError, requests.exceptions.ChunkedEncodingError):
            pass                                       # đứt giữa chừng: nối lại từ last_id
        time.sleep(2)
    raise RuntimeError("mất kết nối SSE quá nhiều lần: hỏi lại GET /v1/jobs/{id}")
```

### 13.3 Nhận webhook (thư viện chuẩn)

```python
import json, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

seen = set()  # thực tế: lưu DB, khử trùng theo jobId

class Hook(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        self.send_response(204)                    # trả lời ngay, xử lý sau
        self.end_headers()
        evt = json.loads(body)
        if evt.get("event") == "job.finished" and evt["jobId"] not in seen:
            seen.add(evt["jobId"])
            threading.Thread(target=handle, args=(evt["jobId"],), daemon=True).start()

def handle(job_id):
    job = call("GET", f"/v1/jobs/{job_id}")       # nguồn sự thật
    print(job_id, job["state"])

ThreadingHTTPServer(("0.0.0.0", 9000), Hook).serve_forever()
```

Gửi tin kèm `"webhookUrl": "http://<IP LAN của máy backend>:9000/hook"`.

### 13.4 Ví dụ có sẵn

`chatgpt-shell/examples/python/chatgpt_api.py` chỉ dùng thư viện chuẩn: tải tệp, gửi tin, đọc SSE, tự nối lại. Chạy thử:

```powershell
$env:CHATGPT_API_URL = "http://192.168.1.10:8443"; $env:CHATGPT_API_TOKEN = "cgs_..."
```

```powershell
python chatgpt-shell\examples\python\chatgpt_api.py health
```

```powershell
python chatgpt-shell\examples\python\chatgpt_api.py ask "Câu hỏi" --external-id KH-001
```

```powershell
python chatgpt-shell\examples\python\chatgpt_api.py ask "Tóm tắt báo cáo" --file bao-cao.pdf --reasoning high
```

```powershell
python chatgpt-shell\examples\python\chatgpt_api.py ask "Node.js LTS mới nhất là bản nào" --web-search
```

```powershell
python chatgpt-shell\examples\python\chatgpt_api.py list --external-id KH-001
```

```powershell
python chatgpt-shell\examples\python\chatgpt_api.py retry conv_...
```

Thử bằng `curl` trên Windows: không ghi chữ có dấu thẳng trong `-d '...'` (Windows đổi thành `?`). Ghi body vào tệp UTF-8 rồi gửi `--data-binary @body.json`.

---

## 14. Danh sách kiểm trước khi chạy thật

- [ ] Gọi đúng URL gốc, đủ `http://` hoặc `https://` và cổng.
- [ ] Token nằm trong biến môi trường hoặc kho bí mật, không nằm trong mã nguồn, log, hay phía trình duyệt.
- [ ] Mỗi câu hỏi có `Idempotency-Key` riêng; gửi lại request cùng câu hỏi thì giữ nguyên khóa.
- [ ] Đọc câu trả lời ở `result.markdown`; xử lý `replace` khi đọc SSE.
- [ ] Xử lý lỗi theo `error.code` (mục 10), có giới hạn số lần gửi lại.
- [ ] Lưu `conversationId`; xử lý `conversation_not_found` bằng cách mở cuộc mới.
- [ ] Webhook (nếu dùng): trả 2xx ngay, khử trùng theo `jobId`, lấy kết quả bằng `GET /v1/jobs/{id}`, có việc định kỳ hỏi lại job chưa thấy kết thúc.
- [ ] Không để lộ `conversationId` ra ngoài backend.
- [ ] Đã thử `GET /v1/health`, `GET /v1/models` và một tin thật với người vận hành (mỗi tin là tin thật, tính vào hạn mức tài khoản ChatGPT).
