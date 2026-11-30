#!/usr/bin/env python3
"""
名刺ビューワー PC側 Wi-Fi転送サーバー (v0 試作)

やさしく名刺ファイリング PRO v.15 の公式エクスポート追加プログラムが出力した
  - CSVファイル（文字データ）
  - Fore/ フォルダ（表面画像）
  - Back/ フォルダ（裏面画像）
を読み込み、同一LAN内の Android ビューワーアプリへ転送するためのサーバー。

依存: Python 3.9+ 標準ライブラリのみ（QR表示は任意で qrcode ライブラリ）

使い方:
  python3 app.py --data /path/to/export_folder --port 8765

エンドポイント:
  GET /              状態ページ（接続先URL・QR・件数）
  GET /package.json  名刺マニフェスト（JSON配列）
  GET /images/fore/<name>  表面画像 / GET /images/back/<name>  裏面画像
    （表裏で同名ファイルがあり得るため、必ず fore/back を分ける）
  GET /qr.png        接続先URLのQRコード（qrcode未導入時は404）
"""
import argparse
import csv
import io
import json
import os
import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

# CSVの日本語見出し -> 正規フィールド名 の対応表（表記ゆれ吸収）
HEADER_MAP = {
    "氏名": "name", "名前": "name", "姓名": "name",
    "氏名（姓）": "family_name", "姓": "family_name",
    "氏名（名）": "given_name", "名": "given_name",
    "ふりがな": "name_kana", "フリガナ": "name_kana", "よみがな": "name_kana",
    "会社名": "company", "会社": "company", "企業名": "company",
    "部署名": "department", "部署": "department",
    "役職名": "title", "役職": "title", "肩書": "title",
    "電話番号": "tel", "電話": "tel", "TEL": "tel", "会社電話番号": "tel",
    "携帯番号": "mobile", "携帯電話": "mobile", "携帯": "mobile",
    "FAX番号": "fax", "FAX": "fax", "ファックス": "fax",
    "メールアドレス": "email", "Eメール": "email", "メール": "email", "Email": "email",
    "郵便番号": "zip", "〒": "zip",
    "住所": "address", "会社住所": "address",
    "URL": "url", "ホームページ": "url", "Webサイト": "url",
    "メモ": "memo", "備考": "memo", "面会メモ": "memo",
    "画像（表）": "front_image", "画像(表)": "front_image", "表面画像": "front_image",
    "画像（裏）": "back_image", "画像(裏)": "back_image", "裏面画像": "back_image",
}

TEXT_FIELDS = ["name", "family_name", "given_name", "name_kana", "company",
               "department", "title", "tel", "mobile", "fax", "email",
               "zip", "address", "url", "memo"]


def detect_and_read_csv(path):
    """UTF-8(BOM付き含む) -> Shift_JIS の順でCSVを読み、dictのリストを返す。"""
    raw = open(path, "rb").read()
    text = None
    for enc in ("utf-8-sig", "cp932"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError("CSVの文字コードを判定できませんでした (UTF-8 / Shift_JIS 以外)")
    reader = csv.DictReader(io.StringIO(text))
    return reader.fieldnames or [], list(reader)


def normalize_cards(fieldnames, rows):
    """見出しを正規フィールドへ寄せ、画像はファイル名だけに正規化する。"""
    col_for = {}
    for col in fieldnames:
        key = (col or "").strip()
        if key in HEADER_MAP:
            col_for[HEADER_MAP[key]] = col
    cards = []
    unknown = [c for c in fieldnames if (c or "").strip() not in HEADER_MAP]
    for i, row in enumerate(rows):
        card = {"id": i + 1}
        for f in TEXT_FIELDS:
            col = col_for.get(f)
            card[f] = (row.get(col) or "").strip() if col else ""
        if not card["name"] and (card["family_name"] or card["given_name"]):
            card["name"] = (card["family_name"] + " " + card["given_name"]).strip()
        for img_field in ("front_image", "back_image"):
            col = col_for.get(img_field)
            val = (row.get(col) or "").strip() if col else ""
            # "Fore\0001.jpg" や "Fore/0001.jpg" のようなパスからファイル名だけ取る
            card[img_field] = val.replace("\\", "/").rstrip("/").split("/")[-1] if val else ""
        if any(card[f] for f in TEXT_FIELDS) or card["front_image"]:
            cards.append(card)
    return cards, unknown


class MeishiServer:
    def __init__(self, data_dir):
        self.data_dir = os.path.abspath(data_dir)
        csvs = [f for f in os.listdir(self.data_dir) if f.lower().endswith(".csv")]
        if not csvs:
            raise FileNotFoundError(f"データフォルダにCSVがありません: {self.data_dir}")
        csv_path = os.path.join(self.data_dir, sorted(csvs)[0])
        fieldnames, rows = detect_and_read_csv(csv_path)
        self.cards, self.unknown_columns = normalize_cards(fieldnames, rows)
        self.csv_name = csvs[0]
        print(f"[meishi-server] CSV: {self.csv_name} / {len(self.cards)} 件", file=sys.stderr)
        if self.unknown_columns:
            print(f"[meishi-server] 未対応の列（そのまま無視）: {self.unknown_columns}", file=sys.stderr)

    def image_path(self, side, filename):
        """side ("fore"/"back") に対応するフォルダ内の画像パスを返す（外参照は拒否）。"""
        sub = {"fore": "Fore", "back": "Back"}.get(side)
        if not sub:
            return None
        p = os.path.join(self.data_dir, sub, os.path.basename(filename))
        return p if os.path.isfile(p) else None


def lan_ips():
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ips.append(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    return ips


def make_handler(server: MeishiServer, port: int):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            print(f"[meishi-server] {self.address_string()} {fmt % args}", file=sys.stderr)

        def _send(self, code, body, ctype):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/package.json":
                body = json.dumps(server.cards, ensure_ascii=False).encode("utf-8")
                self._send(200, body, "application/json; charset=utf-8")
            elif path.startswith("/images/"):
                rest = unquote(path[len("/images/"):])
                side, _, fname = rest.partition("/")
                p = server.image_path(side, fname) if fname else None
                if not p:
                    self._send(404, b"not found", "text/plain")
                    return
                ext = os.path.splitext(p)[1].lower()
                ctype = {".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                         ".png": "image/png", ".gif": "image/gif"}.get(ext, "application/octet-stream")
                with open(p, "rb") as f:
                    self._send(200, f.read(), ctype)
            elif path == "/qr.png":
                try:
                    import qrcode
                except ImportError:
                    self._send(404, b"qrcode not installed", "text/plain")
                    return
                ips = lan_ips()
                url = f"http://{ips[0]}:{port}" if ips else f"http://127.0.0.1:{port}"
                img = qrcode.make(url)
                buf = io.BytesIO()
                img.save(buf, format="PNG")
                self._send(200, buf.getvalue(), "image/png")
            elif path == "/":
                ips = lan_ips()
                urls = "".join(f"<li><code>http://{ip}:{port}</code></li>" for ip in ips) or "<li>LAN IPを取得できませんでした</li>"
                html = f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">
<title>名刺ビューワー転送サーバー</title></head><body>
<h1>名刺ビューワー転送サーバー</h1>
<p>読み込み済み: {len(server.cards)} 件（{server.csv_name}）</p>
<p>Androidアプリの転送画面で、下記のIPアドレスとポートを入力してください（同一Wi-Fi内のみ）。</p>
<ul>{urls}</ul>
<p><img src="/qr.png" alt="QR" onerror="this.outerHTML='（QR表示には qrcode ライブラリが必要です）'"></p>
</body></html>"""
                self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")
            else:
                self._send(404, b"not found", "text/plain")
    return Handler


def main():
    ap = argparse.ArgumentParser(description="名刺ビューワー Wi-Fi転送サーバー")
    ap.add_argument("--data", required=True, help="書き出しフォルダ（CSV + Fore/ + Back/）")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--host", default="0.0.0.0")
    args = ap.parse_args()
    server = MeishiServer(args.data)
    httpd = ThreadingHTTPServer((args.host, args.port), make_handler(server, args.port))
    print(f"[meishi-server] http://0.0.0.0:{args.port} で待受中 (Ctrl+Cで終了)", file=sys.stderr)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
