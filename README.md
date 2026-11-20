# Rin's Web Apps

歴史・資格・ゲームのWebアプリを一覧表示する、静的なリンクポータルです。
**シンプル表示のみ**に対応しています。リッチ表示、切替ボタン、Three.js/WebGLは廃止しました。
GitHub Pagesでそのまま公開でき、ビルドや外部APIは必要ありません。

## 今回の変更

- CERTIFICATIONに **💻 IPA高度試験対策** を追加  
  URL: https://eikoeigoenglish-star.github.io/rin-ipa-exam/
- 画面右上の「シンプル／リッチ」切替ボタンを削除
- 過去のリッチモード設定（`rinWebAppsViewMode`）を参照せず、常にシンプル画面を表示
- リッチ表示専用のHTML、CSS、JavaScript、Three.jsファイルを削除
- 既存のアプリへのリンク、表示順、配色、シンプル画面のレイアウトを維持

## ローカルで確認

`index.html` を直接開くこともできます。簡易HTTPサーバーで確認する場合はリポジトリ直下で次を実行します。

```bash
python3 -m http.server 8000
```

ブラウザで http://localhost:8000/ を開いてください。

## GitHub Pagesに公開

ZIPを展開して出てくる **`index.html`、`style.css`、`apps.js`、`app.js`、`README.md`** を、既存リポジトリのルートに配置してください。
GitHub の `Settings > Pages` で `Deploy from a branch`、`main`、`/(root)` を選択します。

## 新しいアプリを追加する

`apps.js` の `apps` 配列に、既存のエントリを参考に `id`、`category`、`order`、`icon`、`title`、`description`、`url` を追加します。
表示順はカテゴリの `order`、カテゴリ内ではアプリの `order` の昇順です。
リンクはすべて別タブで開きます。

## ファイル構成

- `index.html`: ページ骨格
- `style.css`: シンプル表示のデザイン
- `apps.js`: カテゴリとアプリのデータ
- `app.js`: シンプル一覧の生成
- `README.md`: この説明
