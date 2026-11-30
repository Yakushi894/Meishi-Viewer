# Meishi-Viewer（名刺ビューワー自作版）

「やさしく名刺ファイリング PRO v.15.0」がなくなっても、スマホで名刺を見られるようにするための自作プログラムです。

## 仕組み

1. **書き出し（今のうちに）**
   V15 の公式「エクスポート用追加プログラム」で、名刺データを書き出します。
   - CSV ファイル（文字データ）
   - `Fore/` フォルダ（表面画像）
   - `Back/` フォルダ（裏面画像）

2. **転送（PC側サーバー）**
   `server/app.py` が書き出しフォルダを読み込み、同一 Wi-Fi（LAN）内で Android アプリへデータを配信します。
   ```bash
   python3 server/app.py --data /path/to/export_folder --port 8765
   ```
   - `GET /package.json` … 名刺データ（JSON）
   - `GET /images/fore/<ファイル名>` … 表面画像
   - `GET /images/back/<ファイル名>` … 裏面画像（表裏同名ファイルでも取り違えません）

3. **閲覧（Androidアプリ）**
   `android/` の専用アプリが Wi-Fi で受け取ったデータを端末内に保存します。
   転送後は **完全にオフライン** で一覧・検索・詳細（表面／裏面画像、タップで発信・メール・地図）が使えます。

## Androidアプリのビルド

GitHub Actions でビルドします（`.github/workflows/build-apk.yml`）。
push すると自動でビルドされ、成果物 `meishi-viewer-debug-apk`（app-debug.apk）がダウンロードできます。

## 検証用ダミーデータ

`server/make_sample.py` を実行すると `sample-data/` に架空の名刺3件（CSV＋画像）が生成されます。

## 注意

- 名刺データ（実CSV・画像）は個人情報を含むため、このリポジトリには含めません。
- 転送は同一LAN内のみです。クラウドは経由しません。
