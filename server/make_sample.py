#!/usr/bin/env python3
"""検証用ダミーデータ生成: sample-data/ に CSV + Fore/Back 画像を作る（全て架空）。"""
import csv
import os

from PIL import Image, ImageDraw

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sample-data")
ROWS = [
    {"氏名": "山田 太郎", "ふりがな": "やまだ たろう", "会社名": "サンプル商事株式会社",
     "部署名": "営業部", "役職名": "部長", "電話番号": "03-0000-0001", "携帯番号": "090-0000-0001",
     "メールアドレス": "yamada@example.invalid", "郵便番号": "100-0001",
     "住所": "東京都千代田区千代田1-1", "URL": "https://example.invalid",
     "メモ": "ダミーデータ1", "画像（表）": "Fore/0001.jpg", "画像（裏）": "Back/0001.jpg"},
    {"氏名": "佐藤 花子", "ふりがな": "さとう はなこ", "会社名": "テスト工業株式会社",
     "部署名": "総務部", "役職名": "課長", "電話番号": "06-0000-0002", "携帯番号": "",
     "メールアドレス": "sato@example.invalid", "郵便番号": "530-0001",
     "住所": "大阪府大阪市北区梅田1-1", "URL": "", "メモ": "ダミーデータ2",
     "画像（表）": "Fore/0002.jpg", "画像（裏）": ""},
    {"氏名": "John Smith", "ふりがな": "", "会社名": "Example Corp",
     "部署名": "Sales", "役職名": "Manager", "電話番号": "+1-555-0100", "携帯番号": "",
     "メールアドレス": "smith@example.invalid", "郵便番号": "", "住所": "1 Example St",
     "URL": "", "メモ": "", "画像（表）": "Fore/0003.jpg", "画像（裏）": "Back/0003.jpg"},
]


def main():
    os.makedirs(os.path.join(BASE, "Fore"), exist_ok=True)
    os.makedirs(os.path.join(BASE, "Back"), exist_ok=True)
    fields = list(ROWS[0].keys())
    with open(os.path.join(BASE, "meishi.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(ROWS)
    for i, row in enumerate(ROWS, 1):
        for side, folder in (("表面", "Fore"), ("裏面", "Back")):
            if not row[f"画像（{'表' if side == '表面' else '裏'}）"]:
                continue
            img = Image.new("RGB", (640, 400), (245, 245, 240))
            d = ImageDraw.Draw(img)
            d.rectangle([10, 10, 630, 390], outline=(80, 80, 80), width=3)
            d.text((40, 60), f"DUMMY CARD {i} ({side})", fill=(30, 30, 30))
            d.text((40, 110), row["氏名"], fill=(30, 30, 30))
            d.text((40, 160), row["会社名"], fill=(30, 30, 30))
            img.save(os.path.join(BASE, folder, f"{i:04d}.jpg"), "JPEG")
    print("sample-data generated:", os.path.abspath(BASE))


if __name__ == "__main__":
    main()
