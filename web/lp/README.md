# RingMouse LP（販売用ランディングページ）

RingMouse の販売用ランディングページ（LP）。静的 HTML/CSS/JS で構成し、**Firebase Hosting** 上で公開する。

## フォルダ構成

```
web/lp/
├── index.html          # LP 本体（日本語）
├── css/style.css       # スタイルシート
├── js/main.js          # スクロール連動フェードイン
├── assets/             # 最適化済み画像（concept.jpg ＋ ケースレンダリング 6 点）
├── firebase.json       # Firebase Hosting 設定（public: このフォルダ）
├── .firebaserc         # デフォルト Firebase プロジェクト（現在 default: "ringmouse" 設定済み）
└── README.md           # 本ファイル
```

## ローカルプレビュー

Firebase CLI なしで確認する場合:

```bash
cd web/lp
python3 -m http.server 8080
# http://localhost:8080 を開く
```

Firebase CLI で確認する場合（要: `npm install -g firebase-tools` と `firebase login`）:

```bash
cd web/lp
firebase serve
```

## デプロイ

### 自動（GitHub Actions）

`main` ブランチへ `web/lp/**` または `.github/workflows/deploy-lp.yml` を push すると、`.github/workflows/deploy-lp.yml` が自動で Firebase Hosting へデプロイする（GitHub Actions 画面からの `workflow_dispatch` 手動実行にも対応）。

必要な GitHub Secrets（リポジトリ設定 → Secrets and variables → Actions）は **1 つのみ**:

| Secret | 内容 |
| :--- | :--- |
| `FIREBASE_SERVICE_ACCOUNT` | Firebase サービスアカウント JSON（`xxx-firebase-adminsdk-xxxxx.json`）の内容。プロジェクト ID は JSON 内の `project_id` フィールドからワークフローが自動抽出する |

サービスアカウント JSON の作り方（Firebase コンソール → プロジェクト設定 → サービスアカウント → 「新しいキーの作成」で JSON をダウンロードし、1 行に整形）:

```bash
cat serviceAccountKey.json | tr -d '\n' | pbcopy   # クリップボードへ
```

### 手動

```bash
cd web/lp
firebase deploy --only hosting --project <プロジェクトID>
```

## Firebase プロジェクトの準備（初回のみ・手作業）

1. [Firebase Console](https://console.firebase.google.com/) でプロジェクトを新規作成する
2. プロジェクト作成時に **Hosting** を有効化する（後からでも追加可能）
3. サービスアカウントキーを発行し、上記の Secrets を GitHub に登録する
4. ローカルから手動デプロイする場合は、`.firebaserc` の `default`（現在 `"ringmouse"`）が実際のプロジェクト ID と一致していることを確認・必要に応じ更新する（GitHub Actions は `FIREBASE_SERVICE_ACCOUNT` 内の `project_id` を使用）

## 内容

- **Hero**: コンセプトイメージ＋キャッチコピー
- **特徴**: 360° アナログジョイスティック／比例速度／BLE HID ＆ 残量通知／PDM 音声録音／6 軸 IMU 配信／自動・手動 System OFF 電源管理／ネジレスケース／LiPo 常時給電／USB-C
- **使い方**: 操作マッピング（ジョイスティック・タクトスイッチ×2・左右同時押し・音声録音・電源管理・6 軸 IMU ＆ LED 表示）
- **スペック**: デバイススペック一覧表（回路 v11.0・ケース v11.1・FW v0.5.0 準拠）
- **ケースデザイン**: OpenSCAD 設計のネジレス 4 パーツ・ケース レンダリング（外観・分解図・印刷プレート・断面 3 点）
- **購入**: 販売状況（現在は「準備中」）

販売先や価格が確定したら `index.html` の `#buy` セクションを差し替えること。