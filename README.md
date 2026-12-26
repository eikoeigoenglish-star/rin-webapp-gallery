# Rin's Web Apps

歴史・資格・ゲーム・3Dバーチャルワールドのリンクポータル。元のダーク＋ゴールドのシンプル表示を維持しています。

## 今回の更新（2026-12-26）

1. **VIRTUAL WORLD** を HISTORY より上に追加。
2. 🚄 [FOREST SCHOOL EXPRESS](https://eikoeigoenglish-star.github.io/forest-school-express/) を先頭カードに配置。
3. 既存9アプリのリンク、ジャンル内順序を維持。
4. GitHub Actions + Pythonで公開10リポジトリのコミット日を毎日収集し、`data/catalog.json` を生成。
5. 各アプリのカードにコード更新日・データ変更日を表示。`catalog.json` が未生成、404やネットワーク障害のときもリンクは正常に動作します。

## 自動収集の有効化

ファイルをGitHubにpushしたら、次の操作を行ってください。

1. GitHubの `Actions` → `Update application catalog` → `Run workflow` を1回実行。
2. ワークフローが `data/catalog.json` を生成してコミットすることを確認。
3. GitHub Pagesで新しい表示を確認。画面の更新情報は、GitHub Actionsが生成する `data/catalog.json` のGitHub Raw版を優先して読み込み、失敗時のみPages内のファイルへフォールバックします。これにより、ActionsによるコミットがPagesの再ビルドを起動しない場合でも日々の更新情報を読み出せます。

Actionsがコミットをpushするため、GitHubリポジトリの `Settings` → `Actions` → `General` → `Workflow permissions` を **Read and write permissions** にする必要があります。組織・リポジトリのポリシーによっては変更できない場合があります。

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
- **データ変更**：`data/`, `questions/`, `datasets/`, `content/` のいずれかで、最新コミットを確認できた日。存在しない場合は表示しません。保存場所が別の場合は `scripts/update_catalog.py` の `DATA_PATHS` を調整してください。
- **取得日**：PythonがGitHub APIを問い合わせた日付。教材の内容が最新であることを意味しません。

現段階では問題数・史実の正確性・教材内容の対象年度を自動評価しません。コード更新日と問題データの鮮度は独立した概念です。

## 構成

- `apps.js`：アプリ10件、カテゴリとGitHubリポジトリ名
- `app.js`：リンク一覧と更新日時の表示
- `style.css`：元のダーク＋ゴールドを継承
- `index.html`：HTML
- `scripts/update_catalog.py`：10リポジトリの更新情報をGitHub APIから取得
- `.github/workflows/update-catalog.yml`：日次/手動実行
- `data/catalog.json`：ワークフロー初回成功時に生成

## テスト

```bash
python3 -m pytest -q tests/test_gallery.py
node --check apps.js
node --check app.js
```

既存ファイルへの変更は `index.html`, `apps.js`, `app.js`, `style.css`, `README.md`。新規ファイルはPython、ワークフロー、テストです。`vendor/` はそのまま残します。

## 2026-12-26 追加：収録問題数と収録範囲の自動表示

- 各学習アプリの実際のJSON問題配列を集計し、更新情報の下に `N問収録 · 対象年度／模試回次` を表示します。
- 歴検1級／2級は `data/questions.json` の問題数と `exam` 年度の実在集合を使用します。
- 日本史4択は4分野の問題JSON、歴検1級模試は全 `mockNNN.json` と日本史コア250の記述項目を集計します。
- 国内旅行業務は過去問JSON、京都検定は過去問・公開テーマ・各模試JSONの合算です。
- IPAはA-1、SC A-2、データ・AI A-2、収録済みのSC Bおよび用語記述セットを集計します。計画上の未収録回次は含みません。
- 収録年度は連続しているとは限らないため `2008〜2025年度（15年度分）` のように実在年度数も表示します。
- ゲーム・3Dワールドには収録問題数を表示しません。
- 取得失敗やスキーマ不整合の際は未確認の問題数を表示せず、既存のアプリへのリンクは動作します。
- 追加外部依存はありません。GitHub ActionsのPython 3.12のままで実行できます。
- 更新後は `Actions → Update application catalog and deploy Pages → Run workflow` を手動実行すると、新しい `catalog.json` が即座に反映されます。更新がなければ翌日の日次処理でも反映されます。

補足：問題数はレコード数であり、重複排除や教材の正答保証を意味しません。複数の形式を収録するアプリでは記述・模試も含みます。
