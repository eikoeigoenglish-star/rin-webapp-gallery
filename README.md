# Rin's Web Apps

歴史・資格・ゲーム・3Dバーチャルワールドのリンクポータル。元のダーク＋ゴールドのシンプル表示を維持しています。

## 今回の更新（2026-12-26）

1. **VIRTUAL WORLD** を HISTORY より上に追加。
2. 🚄 [FOREST SCHOOL EXPRESS](https://eikoeigoenglish-star.github.io/forest-school-express/) を先頭カードに配置。
3. 既存9アプリのリンク、ジャンル内順序を維持。
4. GitHub Actions + Pythonで公開10リポジトリのコミット日を毎日収集し、`data/catalog.json` を生成・GitHub Pagesへ直接デプロイ。
5. 各アプリのカードにコード更新日・データ変更日を表示。`catalog.json` が未生成、404やネットワーク障害のときもリンクは正常に動作します。

## 自動収集の有効化

ファイルをGitHubにpushしたら、次の操作を行ってください。

1. リポジトリの `Settings` → `Pages` → `Build and deployment` → `Source` を **GitHub Actions** に変更します（初回のみ）。
2. リポジトリの `Settings` → `Actions` → `General` → `Workflow permissions` を **Read and write permissions** にします（初回のみ）。
3. ZIPの内容をルートへ反映してpushします。GitHubの `Actions` → `Update application catalog and deploy Pages` → `Run workflow` を1回実行します（pushでも起動します）。
4. ワークフローが `data/catalog.json` を生成し、`Deploy GitHub Pages` まで成功したことを確認してください。

この方式は**日次収集後に同じワークフローでPagesを直接デプロイ**します。`GITHUB_TOKEN` による自動コミットだけではブランチ方式のPages更新が発火しないことがあるためです。

Actionsの書き込み権限やPagesの公開元変更が許可されない場合は、管理者による設定確認が必要です。

ワークフローは毎日 `01:21 UTC（10:21 JST）` に実行されます。GitHub Actionsのスケジュールは遅延や自動無効化があり得るため、常時厳密に実行されるものではありません。

### 手元でPythonを実行

Python 3.12以上、外部パッケージは不要です。

```bash
python3 scripts/update_catalog.py --output data/catalog.json --fail-on-errors
python3 -m http.server 8000
```

公開リポジトリはREST APIで読めます。ローカルでは `GITHUB_TOKEN` 環境変数を設定するとレート制限が緩和されます。非公開リポジトリは今回の対象外です。

### 更新日時の意味

- **コード更新**：デフォルトブランチの最新コミットの committer date。リリース日・デプロイ日とは異なります。
- **データ変更**：`data/`, `questions/`, `datasets/`, `content/`, `assets/data/`, `public/data/`, `questions.json` のいずれかで、最新コミットを確認できた日。存在しない場合は表示しません。保存場所が別の場合は `scripts/update_catalog.py` の `DATA_PATHS` を調整してください。
- **取得日**：PythonがGitHub APIを問い合わせた日付。教材の内容が最新であることを意味しません。

現段階では問題数・史実の正確性・教材内容の対象年度を自動評価しません。コード更新日と問題データの鮮度は独立した概念です。

## 構成

- `apps.js`：アプリ10件、カテゴリとGitHubリポジトリ名
- `app.js`：リンク一覧と更新日時の表示
- `style.css`：元のダーク＋ゴールドを継承
- `index.html`：HTML
- `scripts/update_catalog.py`：10リポジトリの更新情報をGitHub APIから取得
- `.github/workflows/update-catalog.yml`：日次/手動実行とGitHub Pagesへの直接デプロイ
- `data/catalog.json`：ワークフロー初回成功時に生成

## テスト

```bash
python3 -m pytest -q tests/test_gallery.py
node --check apps.js
node --check app.js
```

既存ファイルへの変更は `index.html`, `apps.js`, `app.js`, `style.css`, `README.md`。新規ファイルはPython、ワークフロー、テストです。`vendor/` はそのまま残します。

## データ収集の制約

この収集処理は**GitHubコミットのメタ情報だけ**を集計します。`dataUpdatedAt` は候補パスに対する最終コミット日時であり、JSONの内容や最終確認日時ではありません。データ置き場が候補外なら「データ変更」を表示しません。取得失敗時には新しい日時を推測・捏造しません。
