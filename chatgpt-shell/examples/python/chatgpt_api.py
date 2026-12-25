"""Ví dụ backend Python gọi API của chatgpt-shell (SYSTEM_ARCHITECTURE.md mục 17.3, 17.5, 17.6).

Chỉ dùng thư viện chuẩn (Python 3.9+). Địa chỉ http:// hoặc https:// đều được, chép đúng dòng Địa chỉ trong app.

Dùng:
  python chatgpt_api.py --url http://192.168.1.10:8443 --token cgs_... health
  python chatgpt_api.py ... models
  python chatgpt_api.py ... ask "Câu hỏi" [--conversation conv_...] [--model ...] [--route web|api] [--file a.pdf]
                               [--instructions "Trả lời ngắn"] [--account tk2] [--external-id KH-001]
                               [--reasoning high] [--web-search] [--schema mau.json]
  python chatgpt_api.py ... set conv_... [--title ...] [--external-id ...] [--model ...] [--instructions ...] [--account ...] [--reasoning ...]   ("" = bỏ)
  python chatgpt_api.py ... list [--query "chữ trong tên"] [--external-id KH-001]
  python chatgpt_api.py ... retry conv_... [--text "Câu hỏi sửa"] [--model ...]
  python chatgpt_api.py ... fork conv_... [--turn 2]
  python chatgpt_api.py ... export conv_... [--format md|json] [--out cuoc.md]
  python chatgpt_api.py ... delete conv_... [conv_... ...]

Biến môi trường thay cho tham số: CHATGPT_API_URL, CHATGPT_API_TOKEN.
"""

import argparse
import json
import mimetypes
import os
import sys
import time
import uuid
import http.client
from urllib.parse import quote, urlencode, urlsplit


class ApiError(Exception):
    def __init__(self, status, code, message, body=None):
        super().__init__(f"{status} {code}: {message}")
        self.status = status
        self.code = code
        self.body = body or {}


class ChatGptApi:
    def __init__(self, url, token, timeout=60):
        u = urlsplit(url)
        if u.scheme not in ("http", "https"):
            raise ValueError("Địa chỉ phải bắt đầu bằng http:// hoặc https://")
        self.secure = u.scheme == "https"
        self.host = u.hostname
        self.port = u.port or (443 if self.secure else 80)
        self.token = token
        self.timeout = timeout

    def _conn(self, timeout=None):
        cls = http.client.HTTPSConnection if self.secure else http.client.HTTPConnection
        return cls(self.host, self.port, timeout=timeout or self.timeout)

    def _request(self, method, path, body=None, headers=None, raw=None, as_text=False):
        h = {"Authorization": f"Bearer {self.token}"}
        data = raw
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            h["Content-Type"] = "application/json"
        h.update(headers or {})
        conn = self._conn()
        try:
            conn.request(method, path, body=data, headers=h)
            res = conn.getresponse()
            text = res.read().decode("utf-8")
            if as_text and res.status < 400:
                return text
            payload = json.loads(text) if text else None
            if res.status >= 400:
                err = (payload or {}).get("error", {})
                raise ApiError(res.status, err.get("code"), err.get("message"), err)
            return payload
        finally:
            conn.close()

    def health(self):
        return self._request("GET", "/v1/health")

    def models(self):
        return self._request("GET", "/v1/models")["models"]

    def upload(self, path):
        boundary = uuid.uuid4().hex
        name = os.path.basename(path)
        # Windows có Excel hay đoán .csv thành application/vnd.ms-excel.
        mime = "text/csv" if name.lower().endswith(".csv") else mimetypes.guess_type(name)[0] or "application/octet-stream"
        with open(path, "rb") as f:
            content = f.read()
        # filename*=UTF-8'' (RFC 5987): tên có dấu, ngoặc kép hay CRLF không làm hỏng header của phần.
        head = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename*=UTF-8''{quote(name, safe='')}\r\n"
                f"Content-Type: {mime}\r\n\r\n").encode("utf-8")
        raw = head + content + f"\r\n--{boundary}--\r\n".encode()
        return self._request("POST", "/v1/files", raw=raw,
                             headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})

    def send(self, text, conversation_id=None, model=None, file_ids=None, route=None, capabilities=None,
             idempotency_key=None, instructions=None, account=None, external_id=None,
             reasoning=None, web_search=False, response_format=None):
        """model, reasoning, instructions, account được cuộc nhớ cho các tin sau (đổi bằng tin sau hoặc update_conversation)."""
        body = {"text": text}
        if conversation_id:
            body["conversationId"] = conversation_id
        if model:
            body["model"] = model
        if instructions:
            body["instructions"] = instructions  # chỉ đường api
        if account:
            body["account"] = account  # tài khoản ưu tiên; hết hạn mức vẫn chuyển tài khoản khác
        if reasoning:
            body["reasoning"] = reasoning  # mức model nhận: models() -> reasoningLevels
        if web_search:
            body["webSearch"] = True  # nguồn ở result["sources"]
        if response_format:
            body["responseFormat"] = response_format  # {"type": "json_schema", "schema": {...}}; result["markdown"] là chuỗi JSON
        if external_id:
            body["externalId"] = external_id  # chỉ khi mở cuộc mới; lưu không mã hóa
        if file_ids:
            body["fileIds"] = file_ids
        if route:
            body["route"] = route
        if capabilities:
            body["capabilities"] = capabilities
        # Gửi lại cùng khóa (vd. sau khi mất kết nối) thì nhận lại đúng job cũ, không gửi lần hai.
        headers = {"Idempotency-Key": idempotency_key or uuid.uuid4().hex}
        return self._request("POST", "/v1/messages", body=body, headers=headers)

    def job(self, job_id):
        return self._request("GET", f"/v1/jobs/{job_id}")

    def cancel(self, job_id):
        return self._request("POST", f"/v1/jobs/{job_id}/cancel")

    def update_conversation(self, conversation_id, **changes):
        """Đổi title, pinned, archived, externalId, và model, reasoning, instructions, account (đường api). None = bỏ (trừ pinned, archived: True/False), không truyền = giữ."""
        return self._request("PATCH", f"/v1/conversations/{conversation_id}", body=changes)

    def conversations(self, **filters):
        """Mọi cuộc của token này khớp bộ lọc (q, externalId, archived, pinned), mới dùng trước; tự đi hết các trang."""
        before = None
        while True:
            params = {k: str(v).lower() if isinstance(v, bool) else v for k, v in {**filters, "before": before}.items() if v is not None}
            page = self._request("GET", f"/v1/conversations?{urlencode(params)}")
            yield from page["conversations"]
            before = page["next"]
            if before is None:
                return

    def retry(self, conversation_id, idempotency_key=None, **body):
        """Hỏi lại lượt cuối (đường api). turn = số lượt đang thấy (nên gửi); text = sửa câu hỏi; model, reasoning, instructions, account, webSearch, responseFormat như khi gửi tin. Trả {jobId, conversationId}."""
        return self._request("POST", f"/v1/conversations/{conversation_id}/retry", body=body,
                             headers={"Idempotency-Key": idempotency_key or uuid.uuid4().hex})

    def remove_last_turn(self, conversation_id, turn):
        return self._request("DELETE", f"/v1/conversations/{conversation_id}/turns/{turn}")

    def fork(self, conversation_id, **body):
        """Cuộc mới gồm các lượt tới turn (bỏ trống: mọi lượt). Gọi hai lần thì có hai cuộc."""
        return self._request("POST", f"/v1/conversations/{conversation_id}/fork", body=body)

    def export(self, conversation_id, fmt="md"):
        return self._request("GET", f"/v1/conversations/{conversation_id}/export?format={fmt}", as_text=True)

    def delete_conversations(self, ids):
        """Tối đa 100 cuộc. Trả {deleted, notFound}."""
        return self._request("POST", "/v1/conversations/delete", body={"ids": ids})

    def events(self, job_id, retries=5):
        """Đọc SSE; đứt kết nối thì nối lại bằng Last-Event-ID (job vẫn chạy trên app). Sinh (event, data)."""
        last_id = None
        attempt = 0
        while True:
            conn = self._conn(timeout=60)  # máy chủ gửi keepalive mỗi 15 s
            try:
                headers = {"Authorization": f"Bearer {self.token}", "Accept": "text/event-stream"}
                if last_id is not None:
                    headers["Last-Event-ID"] = str(last_id)
                conn.request("GET", f"/v1/jobs/{job_id}/events", headers=headers)
                res = conn.getresponse()
                if res.status != 200:
                    text = res.read().decode("utf-8")
                    err = (json.loads(text) if text else {}).get("error", {})
                    raise ApiError(res.status, err.get("code"), err.get("message"), err)
                attempt = 0  # nối lại được: lần đứt sau lại có đủ số lần thử
                event, data, eid = None, [], None
                while True:
                    line = res.readline()
                    if not line:
                        raise ConnectionError("SSE đóng giữa chừng")
                    line = line.decode("utf-8").rstrip("\r\n")
                    if line == "":
                        if data:
                            if eid is not None:
                                last_id = int(eid)
                            payload = json.loads("\n".join(data))
                            yield event, payload
                            if event in ("done", "error"):
                                return
                        event, data, eid = None, [], None
                    elif line.startswith(":"):
                        continue  # keepalive
                    elif line.startswith("id:"):
                        eid = line[3:].strip()
                    elif line.startswith("event:"):
                        event = line[6:].strip()
                    elif line.startswith("data:"):
                        data.append(line[5:].lstrip())
            except (ConnectionError, OSError, http.client.HTTPException):
                attempt += 1
                if attempt > retries:
                    raise
                time.sleep(min(2 ** attempt, 10))
            finally:
                conn.close()

    def ask(self, text, on_text=None, send_retries=3, **kwargs):
        """Gửi một tin, chạy chữ qua on_text(toàn văn hiện tại), trả result khi xong."""
        # Một khóa cho mọi lần gửi lại: mất kết nối sau khi app đã nhận thì lần sau nhận lại đúng job cũ,
        # câu hỏi không bị gửi lên ChatGPT hai lần.
        kwargs.setdefault("idempotency_key", uuid.uuid4().hex)
        for attempt in range(1, send_retries + 1):
            try:
                created = self.send(text, **kwargs)
                break
            except (OSError, http.client.HTTPException):
                if attempt >= send_retries:
                    raise
                time.sleep(min(2 ** attempt, 10))
        return self.follow(created["jobId"], on_text)

    def follow(self, job_id, on_text=None):
        """Đọc SSE của job tới khi xong, trả result."""
        current = ""
        for event, data in self.events(job_id):
            if event == "delta":
                current += data["text"]
            elif event == "replace":
                current = data["markdown"]  # phần cũ bị đổi: thay toàn bộ
            elif event == "done":
                return data
            elif event == "error":
                raise ApiError(None, data.get("code"), data.get("message"), data)
            if on_text and event in ("delta", "replace"):
                on_text(current)
        raise ApiError(None, "stream_ended", "luồng kết thúc không có done")


def main(argv=None):
    p = argparse.ArgumentParser(description="Gọi API chatgpt-shell")
    p.add_argument("--url", default=os.environ.get("CHATGPT_API_URL"))
    p.add_argument("--token", default=os.environ.get("CHATGPT_API_TOKEN"))
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("health")
    sub.add_parser("models")
    a = sub.add_parser("ask")
    a.add_argument("text")
    a.add_argument("--conversation")
    a.add_argument("--model")
    a.add_argument("--route", choices=["web", "api"])
    a.add_argument("--file", action="append", default=[])
    a.add_argument("--instructions")
    a.add_argument("--account")
    a.add_argument("--external-id")
    a.add_argument("--reasoning")
    a.add_argument("--web-search", action="store_true")
    a.add_argument("--schema", help="tệp JSON Schema: câu trả lời là JSON theo mẫu này")
    s = sub.add_parser("set")
    s.add_argument("conversation")
    for name in ("title", "model", "reasoning", "instructions", "account"):
        s.add_argument(f"--{name}")
    s.add_argument("--external-id", dest="externalId")
    li = sub.add_parser("list")
    li.add_argument("--query")
    li.add_argument("--external-id")
    r = sub.add_parser("retry")
    r.add_argument("conversation")
    r.add_argument("--text")
    r.add_argument("--model")
    fo = sub.add_parser("fork")
    fo.add_argument("conversation")
    fo.add_argument("--turn", type=int)
    ex = sub.add_parser("export")
    ex.add_argument("conversation")
    ex.add_argument("--format", choices=["md", "json"], default="md")
    ex.add_argument("--out")
    d = sub.add_parser("delete")
    d.add_argument("conversations", nargs="+")
    args = p.parse_args(argv)
    if not (args.url and args.token):
        p.error("cần --url, --token (hoặc biến môi trường)")
    api = ChatGptApi(args.url, args.token)
    try:
        if args.cmd == "health":
            print(json.dumps(api.health(), ensure_ascii=False, indent=2))
        elif args.cmd == "models":
            print(json.dumps(api.models(), ensure_ascii=False, indent=2))
        elif args.cmd == "set":
            changes = {k: getattr(args, k) or None for k in ("title", "externalId", "model", "reasoning", "instructions", "account") if getattr(args, k) is not None}
            c = api.update_conversation(args.conversation, **changes)
            print(json.dumps({k: c[k] for k in ("title", "externalId", "settings")}, ensure_ascii=False, indent=2))
        elif args.cmd == "list":
            for c in api.conversations(q=args.query, externalId=args.external_id):
                print(c["conversationId"], c["externalId"] or "-", c["title"] or "", sep="\t")
        elif args.cmd == "fork":
            c = api.fork(args.conversation, **({"turn": args.turn} if args.turn else {}))
            print(f"cuộc mới {c['conversationId']}, {c['turns']} lượt")
        elif args.cmd == "export":
            text = api.export(args.conversation, args.format)
            if args.out:
                with open(args.out, "w", encoding="utf-8", newline="") as f:
                    f.write(text)
            else:
                print(text)
        elif args.cmd == "delete":
            print(json.dumps(api.delete_conversations(args.conversations), ensure_ascii=False))
        else:
            printed = [0]

            def show(text):
                # Chỉ in phần mới; khi bị replace thì in lại từ đầu.
                if len(text) >= printed[0]:
                    sys.stdout.write(text[printed[0]:])
                else:
                    sys.stdout.write("\n[thay toàn văn]\n" + text)
                printed[0] = len(text)
                sys.stdout.flush()

            if args.cmd == "retry":
                body = {k: v for k, v in (("text", args.text), ("model", args.model)) if v}
                result = api.follow(api.retry(args.conversation, **body)["jobId"], show)
            else:
                file_ids = [api.upload(f)["fileId"] for f in args.file]
                response_format = None
                if args.schema:
                    with open(args.schema, encoding="utf-8") as f:
                        response_format = {"type": "json_schema", "schema": json.load(f)}
                result = api.ask(args.text, on_text=show, conversation_id=args.conversation, model=args.model,
                                 route=args.route, file_ids=file_ids or None, instructions=args.instructions,
                                 account=args.account, external_id=args.external_id,
                                 reasoning=args.reasoning, web_search=args.web_search, response_format=response_format)
            if len(result["markdown"]) != printed[0]:
                sys.stdout.write("\n[toàn văn]\n" + result["markdown"])
            for src in result.get("sources") or []:
                print(f"\nNguồn: {src['title'] or src['url']} <{src['url']}>", end="")
            print(f"\n\nconversationId={result['conversationId']} route={result['route']} mode={result['mode']}"
                  f" ảnh={len(result['images'])}")
    except ApiError as e:
        print(f"Lỗi: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    # Windows: ghi ra tệp hay qua ống thì Python dùng bảng mã của máy, gặp chữ tiếng Việt là lỗi.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    sys.exit(main())
