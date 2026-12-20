# アクセス週報（GA4・サーチコンソール・Bing を API で読む）

毎週月曜 13:30（日本時間）ごろに `.github/workflows/access.yml` が動き、先週（月〜日）のアクセスを読んで、
4〜5行の週報を「アクセス週報」の Issue に書き足します（GitHub からメールで届きます）。
数字の元は `data/access/weekly/<先週の月曜>.json` と `.md` に残ります。

読むだけで、GA4・サーチコンソール・Bing の設定は何も変えません。ログインも要りません。

## 週報に出るもの

1. 先週の人数と前の週からの増減、直近28日の人数
2. 10/1からの累計と、目標（2027年3月末までに累計1万人）までの残り、1日あたり何人必要か
3. Google・Bing・AI から来た回数と前の週からの増減（Yahoo・直接・その他も添える）
4. Googleの表示回数（直近7日と前の7日）と、落ちる前（11/1〜11/14の1日平均）と比べてどこまで戻ったか
5. 目立った変化を1つ（前の週から一番大きく動いたもの。差が5回未満は数えない）

`.md` には、Googleのクリックの多い言葉の上位5つ、Bingの直近7日と言葉の上位7つ、参照元ごとの表も入ります。
サーチコンソールの数字は2〜3日遅れて出るので、「直近7日」は数字が出ている最後の日までの7日です。
Bing の言葉・ページの数字は API が週ごとのまとまりで返すので、その週の範囲を書き添えます。

## 日付の決まった確認の回（12/14・12/22・1/12）

Actions →「access」→「Run workflow」で、mode を `check`、name を `1214`・`1222`・`0112` のどれかにして動かします。
結果は実行のまとめ（Summary）と `data/access/checks/<name>.json`・`.md` に出ます。
1/12 の回は、新しい方から6レースの平均が3回未満なら「やめる基準に当たる」と出して、ONLY を空にする案を書くだけです（ファイルは変えません）。

手元で動かすときは `python scripts/access_report.py check 1214` です（鍵を環境変数に入れて）。

## はじめに1回だけ：鍵の用意（約15分）

### Google（GA4 とサーチコンソールで共通の鍵）

1. [Google Cloud コンソール](https://console.cloud.google.com/) でプロジェクトを1つ作る（名前は何でもよい）。
2. 「APIとサービス」→「ライブラリ」で **Google Analytics Data API** と **Google Search Console API** を探して、それぞれ「有効にする」。
3. 「IAMと管理」→「サービスアカウント」→「サービスアカウントを作成」。名前は `keiba-access-report` など。ロールは付けずに「完了」。
4. 作ったサービスアカウントを開き、「キー」→「鍵を追加」→「新しい鍵を作成」→「JSON」。JSON ファイルが1つダウンロードされる。
   サービスアカウントのメールアドレス（`…@….iam.gserviceaccount.com`）を控えておく。
5. GA4：「管理」→ プロパティの「プロパティのアクセス管理」→「＋」→「ユーザーを追加」。4 のメールアドレスを入れ、役割は **閲覧者**。
6. サーチコンソール：`ai-keiba-log.com` のプロパティで「設定」→「ユーザーと権限」→「ユーザーを追加」。4 のメールアドレスを入れ、権限は **制限付き**。

鍵の作成が組織のポリシーで止められていると出たら、そこで止めて知らせてください。

### Bing Webmaster Tools

7. Bing Webmaster Tools の右上の歯車（設定）→「API アクセス」→「API キー」→ 生成して、キーをコピーする。

### GitHub に登録する

8. GitHub の keiba-ai →「Settings」→「Secrets and variables」→「Actions」→「New repository secret」で2つ登録する。
   - `GA_SA_KEY`：4 の JSON ファイルの中身を全部そのまま貼る
   - `BING_API_KEY`：7 のキー
9. Actions →「access」→「Run workflow」（mode は weekly のまま）で一度動かし、Issue「アクセス週報」に数字が出るか確かめる。

鍵はチャットに貼らず、GitHub の Secrets にだけ入れてください。JSON ファイルは登録が済んだら消してかまいません。

### 名前が違うとき（ふつうは不要）

読めなかった理由に「HTTP 403」や「サイトが見つからない」が出たら、登録しているサイトの名前が既定と違うかもしれません。
「Secrets and variables」→「Actions」→「Variables」で次を足すと変えられます。

- `GSC_SITE`（既定 `sc-domain:ai-keiba-log.com`。URL で登録したプロパティなら `https://www.ai-keiba-log.com/`）
- `BING_SITE`（既定 `https://www.ai-keiba-log.com/`）
- `GA4_PROPERTY`（既定 `561810302`）
