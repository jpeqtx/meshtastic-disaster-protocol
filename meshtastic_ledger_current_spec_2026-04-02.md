# Meshtastic 災害運用クライアント 現行仕様まとめ

作成日: 2026/04/02

## 1. 製品の位置づけ
本アプリは、Bluetooth / USB で Meshtastic 端末に接続し、LoRa / Meshtastic / チャネル設定の全面管理、短報の受信・送信・案件更新、地図起票、定型文編集、辞書更新、平文化、監査、外部橋渡しを一体で行うクロスプラットフォーム運用クライアントである。

台帳は今後「レジャー（Ledger）」と呼称する。

## 2. 対応プラットフォーム
- Android
- iPhone / iPad
- Windows
- macOS
- Linux
- Web は補助的利用

## 3. 接続方式
- Bluetooth
- USB

## 4. 初版の主要機能
### 4.1 通信
- 受信
- 送信
- 接続状態監視
- 再接続
- 送信履歴
- 受信履歴

### 4.2 レジャー
- 短報受信ログ
- 案件自動生成
- 案件手動生成
- 案件更新
- SEQ 管理
- COR 訂正
- TTL 管理
- 優先度管理
- 状態 / 動作管理
- 外部橋渡し平文化

### 4.3 設定管理
- LoRa 全設定 読取 / 変更
- Meshtastic 全設定 読取 / 変更
- チャネル設定 読取 / 変更
- 設定変更後の Read-back Verify
- プロトコル標準との差分監査

### 4.4 地図
- オフライン地図タイル
- オンライン時 OpenStreetMap 利用
- ノード表示
- 拠点表示
- 案件表示
- 地図上で案件新規作成
- 地図上で案件位置更新
- 位置精度概念（exact / coarse / area-only / unknown）

### 4.5 定型文
- Canned Message 一覧
- 追加 / 編集 / 削除
- カテゴリ分類
- 即送信
- 案件種別連動
- テンプレート履歴

### 4.6 辞書機能
- 辞書一覧
- 追加 / 編集 / 無効化
- 並び順変更
- カテゴリ再編
- タグ追加
- 主カテゴリ推定ルール更新
- 平文化用語更新
- 定型文辞書更新
- JSON インポート / エクスポート
- 変更履歴
- 更新後は Guided Mode 候補へ即反映
- 平文化テンプレートも辞書同様に更新可能

### 4.7 平文化（翻訳）
- コード部分は辞書変換
- 定型部分はテンプレートで文章化
- 自由記述については辞書一致する語句のみ部分変換し、未一致部分は素通し
- 原文 / 平文化 / 外部向け文面を並列表示

### 4.8 エクスポート
- CSV
- TSV
- JSON
- 将来 PDF / 印刷
- コードそのまま / 平文化併記 を選択可能

### 4.9 訓練ドリル
- サンプルデータ同梱
- 自動再生 / 手動再生 / ステップ送り
- 地図 / 受信箱 / レジャー / 外部橋渡しが連動

## 5. 位置情報
- Meshtastic 端末または paired phone 由来の位置情報を取得可能な場合、取得・表示する
- 位置ソース、位置精度、更新時刻を保持
- 表示 / 保存 / 出力はプロトコル上の位置共有規律に従って制御
- 一般画面では coarse 優先、必要に応じて hidden も扱う

## 6. 短報入力方針
### 6.1 モード
- Expert Mode（自由入力主役）
- Guided Mode（未習熟者向け補助）

### 6.2 原則
- 自由記入の邪魔をしない
- Guided Mode は別タブまたは切替で入る
- Guided Mode で組んだ短報は最終的に自由入力欄へ展開して編集可能
- 自由入力欄には不要な自動補完を押しつけない

### 6.3 Guided Mode の構造
階層型ではなくファセット型（多軸選択型）を採用。
- 主カテゴリ（案件ID CAT 用）
- 事象タグ
- 人的影響タグ
- 支援要請タグ
- 危険タグ
- 対象タグ
- 状態
- 動作
- 確度
- 補足自由入力

上位カテゴリは候補の初期表示にのみ使い、下位候補の排他制限には使わない。

### 6.4 主カテゴリ推定
- タグ群から CAT 候補を推奨表示
- 自動確定はしない
- 第1候補、第2候補を提示し、最終決定は人が行う

## 7. 送信長管理
- 文字数と UTF-8 byte 数を表示
- 送信判定は byte 数で行う
- 初版の一般テキスト送信上限は 190 bytes 固定
- 0–150 bytes: 通常
- 151–190 bytes: 警告
- 191 bytes 以上: 送信禁止

## 8. 地図タイル方針
- ハードな最小 / 最大サイズ制限は設けない
- 推奨域と警告で制御
- 判定には estimated_tile_count / estimated_storage_mb / estimated_download_time を用いる
- 配布方式は都道府県プリセット + 広域プリセット + 任意矩形追加 DL
- 任意矩形には必ず名前を付ける
- オンライン取得タイルはローカルキャッシュ保存
- 事前 DL パックは保護、オンラインキャッシュは LRU 整理

## 9. レジャー関連の用語統一
- Incident Ledger
- Device Ledger
- Audit Ledger
- Message Ledger

## 10. データ出力主列（CSV 例）
- message_id
- incident_id
- area
- category
- priority
- seq
- status
- action
- body
- confidence
- report_time
- channel
- node
- created_at
- source_mode
- is_training

## 11. 初版で保持すべき端末台帳項目
- 機種名
- 認証番号
- アンテナ構成
- ファーム版
- 所有者
- 設置場所
- 点検日

## 12. 権限階層
- 初版では必須としない
- 将来拡張に備え、 changed_by / updated_by 相当の拡張余地は確保する

## 13. 次工程
- 短報入力画面の UI 仕様固定
- 位置情報取得・添付・表示ルールの固定
- DB スキーマ詳細化
- 画面遷移固定
- ディレクトリ構成固定


## 14. DBスキーマ詳細追記
### 14.1 nodes 取得要件
アプリは、Meshtastic 端末およびメッシュ上で観測されたノードについて、取得可能な範囲で以下を保持・表示する。
- nodenum
- short_name
- long_name
- role
- firmware_version
- last_seen_at
- last_lat / last_lon / last_alt
- last_position_precision
- last_position_source
- last_position_at
- owner_label
- install_location
- is_training

### 14.2 ノード関連補助項目
- region_prefix
- region_label
- derived_location_mode（gps / prefix / manual / unknown）
- gps_available
- location_visible_mode（exact / coarse / hidden / unknown）

### 14.3 long name 解釈
long name が `活動地域_名前` 形式の場合、先頭要素を region_prefix として抽出する。GPS が利用できない、屋内で受信できない、位置共有が抑制されている場合の補助的位置推定情報として扱う。

## 15. 画面遷移詳細追記
### 15.1 グローバルナビゲーション
- 通信
- レジャー
- 地図
- Nodes
- 設定
- 辞書
- 訓練

### 15.2 Nodes 画面
メッシュ上の観測ノードを一覧表示する独立画面を持つ。

#### Nodes 一覧の表示項目
- short name
- long name
- region_prefix / region_label
- role
- 最終観測時刻
- 位置有無
- 位置精度
- 接続状態
- ファーム情報

#### Nodes 一覧で可能な操作
- フィルタ
- ソート
- ノード詳細へ遷移
- 地図表示へ遷移
- 関連案件へ遷移
- お気に入り化（将来拡張可）

### 15.3 ノード詳細画面
- basic info
- role
- firmware
- 位置情報
- 位置ソース
- 位置精度
- 最終観測時刻
- Device Ledger への導線
- 関連メッセージ
- 関連案件
- 設定読取結果

### 15.4 地図との関係
- 地図トップから Nodes レイヤ表示に遷移可能
- GPS ありノードは座標表示
- GPS なし / hidden ノードは prefix 補助表示を許容
- ノードアイコンと案件アイコンは必ず分ける

## 16. ノード情報取得仕様
### 16.1 取得対象
- 接続中のローカル端末
- メッシュ上で観測された他ノード

### 16.2 取得手段
- Meshtastic API 経由で取得可能な Node 情報
- 位置情報が存在する場合は位置情報も取得
- paired phone 由来位置または radio GPS 由来位置を区別可能なら保持

### 16.3 ノード情報の利用目的
- Nodes 画面表示
- 地図表示
- レジャー関連ノード表示
- short report 送信元識別
- long name / prefix による補助的位置推定




## 17. Flutter ディレクトリ構成（固定版）
### 17.1 方針
- feature-first を基本とする
- 共通基盤は core に集約する
- BLE / USB / Meshtastic API 接続は infrastructure 側へ隔離する
- UI は自由入力優先、Guided Mode は補助とする
- 辞書・平文化・レジャー・地図を独立 feature とする

### 17.2 ルート構成
```text
lib/
  main.dart
  app/
    app.dart
    router.dart
    theme/
    bootstrap/
  core/
    constants/
    enums/
    errors/
    utils/
    logging/
    bytes/
    time/
    csv/
    tsv/
    jsonio/
    validation/
  shared/
    widgets/
    layouts/
    formatters/
    extensions/
  infrastructure/
    storage/
      db/
      prefs/
      files/
    meshtastic/
      api/
      ble/
      usb/
      mappers/
      parsers/
    map/
      offline_tiles/
      osm/
      cache/
    export/
    dictionary_sync/
  features/
    connection/
    nodes/
    messages/
    short_report_input/
    ledger/
    map_view/
    device_config/
    channels/
    dictionaries/
    translation/
    canned_messages/
    training/
    audit/
    exports/
```

### 17.3 app/
- app.dart: MaterialApp / root
- router.dart: 画面遷移定義
- theme/: 色・文字・余白・アイコン定義
- bootstrap/: 初期化順、DB起動、辞書読込、訓練データ読込

### 17.4 core/
共通ロジック。
- bytes/: UTF-8 byte count、190 bytes 制限判定
- validation/: 案件ID、SEQ、時刻、コード妥当性
- csv/tsv/jsonio: 出力共通
- logging/: 監査・デバッグ
- utils/: 汎用処理

### 17.5 shared/
共通 UI。
- widgets/: ボタン、カード、バッジ、一覧セル
- layouts/: 2ペイン、モバイル / タブレット切替
- formatters/: 時刻・位置・コード表示整形
- extensions/: Dart 拡張

### 17.6 infrastructure/
外部依存。
#### storage/
- db/: SQLite / Drift / Isar 等の永続層
- prefs/: 軽量設定
- files/: 仕様書、エクスポート、地図タイル管理

#### meshtastic/
- api/: Meshtastic クライアント抽象
- ble/: Bluetooth 実装
- usb/: USB 実装
- mappers/: protobuf / API → domain 変換
- parsers/: 生データ解釈

#### map/
- offline_tiles/: 地図パック管理
- osm/: オンラインタイル取得
- cache/: ハイブリッドキャッシュ

#### export/
- CSV / TSV / JSON 生成

#### dictionary_sync/
- 辞書 JSON インポート / エクスポート
- 差分適用

## 18. feature module 分割
### 18.1 connection/
- 接続一覧
- 接続状態監視
- 再接続
- 接続先詳細

### 18.2 nodes/
- Nodes 一覧
- Node 詳細
- region_prefix 解釈
- GPS / prefix 位置補助表示

### 18.3 messages/
- 受信箱
- 送信履歴
- ACK 状態
- 構文解析状態

### 18.4 short_report_input/
- Expert Mode
- Guided Mode
- byte count
- 構文検証
- 主カテゴリ推定
- 位置添付
- 平文化プレビュー
- 定型文挿入

### 18.5 ledger/
- Incident Ledger
- Message Ledger
- Device Ledger 導線
- 案件一覧
- 案件詳細
- 案件更新
- 外部連携文

### 18.6 map_view/
- ノード地図
- 案件地図
- 拠点地図
- 地図上起票
- 地図パック管理

### 18.7 device_config/
- LoRa 設定
- Meshtastic 設定
- 設定読取
- 設定書込
- Read-back Verify
- 差分表示

### 18.8 channels/
- チャネル一覧
- チャネル編集
- 位置共有規律設定

### 18.9 dictionaries/
- 辞書一覧
- 辞書編集
- 並び替え
- 主カテゴリ推定辞書
- 変更履歴

### 18.10 translation/
- 平文化
- 外部機関向け文面生成
- テンプレート編集
- 未変換語句表示

### 18.11 canned_messages/
- 定型文一覧
- 定型文編集
- カテゴリ分け
- 即送信

### 18.12 training/
- ドリル一覧
- 再生
- ステップ送り
- 模擬イベント投入

### 18.13 audit/
- Audit Ledger
- 設定変更ログ
- 辞書変更ログ
- 出力履歴

### 18.14 exports/
- CSV / TSV / JSON 出力
- コードそのまま / 平文化併記切替
- 期間 / チャネル / 案件 / ノード条件指定

## 19. 各 feature 内の推奨構造
各 feature は以下の形を基本とする。
```text
feature_name/
  presentation/
    pages/
    widgets/
    controllers/
    state/
  application/
    services/
    usecases/
  domain/
    models/
    repositories/
    policies/
  data/
    datasources/
    dto/
    repository_impl/
```

## 20. 特に重要な repository 抽象
- NodeRepository
- MessageRepository
- IncidentRepository
- IncidentUpdateRepository
- ChannelRepository
- DeviceConfigRepository
- DictionaryRepository
- TranslationRepository
- CannedMessageRepository
- MapPackageRepository
- AuditRepository
- DrillRepository

## 21. モジュール間依存ルール
- presentation -> application -> domain -> data の一方向を基本
- feature 同士の直接参照は禁止
- 他 feature のデータが必要な場合は repository / service 経由
- Meshtastic 接続実装は feature から直接触らず infrastructure を経由
- 辞書更新は dictionaries feature が責務を持ち、他 feature は購読 / 参照のみ行う

## 22. 重要 service
- ShortReportBuilderService
- ShortReportValidatorService
- ByteCountService
- TranslationService
- ExternalMessageComposerService
- NodePrefixResolverService
- PositionAttachService
- MapPackageEstimatorService
- ConfigDiffService
- DrillPlaybackService
- CsvExportService

## 23. state 管理方針
- 画面単位 state と永続 state を分ける
- 接続状態、辞書、地図パック、現在案件などは共有 state とする
- 短報入力途中データは画面ローカル state を基本とする
- 送信後に必要なものだけ repository へ保存する

## 24. 実装優先順（Flutter 側）
### Phase A
- app/router/theme
- core/bytes/validation
- infrastructure/storage/db
- connection
- messages
- short_report_input Expert
- ledger 基本

### Phase B
- Guided Mode
- translation
- canned_messages
- exports

### Phase C
- nodes
- map_view
- position attach
- 地図パック管理

### Phase D
- device_config
- channels
- dictionaries
- audit
- training



## 25. 短報入力画面 コンポーネント仕様（固定版）
### 25.1 画面全体構成
短報入力画面は以下のコンポーネントで構成する。
1. InputScreenHeader
2. ModeSwitcher
3. ContextBar
4. InputBody（Expert / Guided 切替）
5. AssistBar
6. PreviewTabs
7. ActionBar

### 25.2 InputScreenHeader
#### 表示
- 接続状態
- 接続方式（BLE / USB）
- 接続先ノード名
- 選択中チャネル
- 現在案件ID（ある場合）
- 位置状態

#### 操作
- 接続詳細
- チャネル選択
- 案件切替
- 位置情報詳細

### 25.3 ModeSwitcher
- Expert
- Guided
- 前回使用モード記憶
- Guided 生成文を Expert へ展開可
- Expert 文の Guided 逆変換は補助のみ

### 25.4 ContextBar
#### 表示項目
- 新規 / 既存案件
- 案件ID
- SEQ 候補
- 報告時刻
- 主カテゴリ推奨

#### 操作
- 案件検索
- 新規案件化
- SEQ 自動採番
- 時刻リセット

### 25.5 ExpertInputPanel
#### 構成
- RawTextEditor
- InlineValidationBanner
- QuickInsertToolbar

#### RawTextEditor
- 複数行入力
- 貼り付け可
- IME 可
- 改行可
- 下書き保持

#### InlineValidationBanner
- 案件ID 形式警告
- SEQ 形式警告
- byte 超過警告
- 辞書未一致コード通知

#### QuickInsertToolbar
- 定型文挿入
- コード辞書挿入
- 現在時刻挿入
- 現在案件挿入
- 位置添付
- 平文化プレビュー

### 25.6 GuidedInputPanel
Guided Mode はファセット型。

#### サブコンポーネント
- CategorySelector
- EventTagSelector
- HumanImpactSelector
- SupportRequestSelector
- RiskTagSelector
- TargetSelector
- StatusSelector
- ActionSelector
- ConfidenceSelector
- FreeTextField
- ReportTimeField
- GuidedBuildResult

#### 共通仕様
- 各 selector は辞書更新を即時反映
- 複数選択可否は selector ごとに定義
- 主カテゴリ以外は上位カテゴリで排他制限しない

### 25.7 CategorySelector
- 主カテゴリを 1 件選択
- 自動推定候補を上位表示
- 手動変更可
- CAT コードと表示名を併記

### 25.8 EventTagSelector
- 複数選択可
- 高頻度タグ優先表示
- 検索可
- 辞書未登録語は即登録導線（将来拡張）

### 25.9 HumanImpactSelector
- 複数選択可
- 人数補助入力可
- RED / YLW 等を補助入力可

### 25.10 SupportRequestSelector
- 複数選択可
- `REQ CAL` 系候補を含む
- 外部機関向けタグと内部要請タグを併記

### 25.11 RiskTagSelector
- 複数選択可
- 余震 / 再浸水 / 危険物 / 延焼 等

### 25.12 TargetSelector
- 複数選択可
- 避難所 / 病院 / 学校 / 道路 / 河川等

### 25.13 StatusSelector
- 単一選択
- NEW / ACK / WIP / HLD / COR / CLO

### 25.14 ActionSelector
- 単一選択
- REQ / RPT / SEND / ARRV / EVQ / QSL / CAL

### 25.15 ConfidenceSelector
- 初期は CFM / PRB / UNC
- 詳細モードで A1〜E5 を展開
- 地図起票時の初期値は PRB

### 25.16 FreeTextField
- 補足自由入力欄
- 辞書一致語句のみ部分変換対象
- 未一致部分は素通し
- byte 数は全体カウントに反映

### 25.17 ReportTimeField
- 現在時刻自動入力
- 手動変更可
- J 表記など出力規則に対応

### 25.18 GuidedBuildResult
- 現在の選択結果から短報を生成
- Expert へ展開可
- 平文化タブへ反映

### 25.19 AssistBar
#### 常時表示項目
- 文字数
- UTF-8 bytes
- 送信可否
- 構文整合
- 位置添付状態
- 平文化生成状態

#### 表示ルール
- OK
- Warning
- Blocked

### 25.20 PreviewTabs
- ShortReportPreview
- PlainTextPreview
- ExternalMessagePreview

#### ShortReportPreview
送信される短報原文。

#### PlainTextPreview
- コード辞書変換
- テンプレート文生成
- 自由記述は辞書一致語句のみ部分変換

#### ExternalMessagePreview
- 行政向け
- 消防向け
- 医療向け
- 避難所向け
切替表示可能

### 25.21 ActionBar
#### ボタン
- DraftSaveButton
- LedgerOnlyButton
- SendButton
- SendAndLedgerButton
- CancelButton

#### 動作
- 未接続時でも DraftSave / LedgerOnly は可
- byte 超過時は Send 系を無効化
- 構文重大エラー時は Send 系を無効化
- Warning は送信可

## 26. 短報入力画面 バリデーション詳細
### 26.1 Hard Error
- 191 bytes 以上
- 案件ID 形式不正
- SEQ 形式不正
- 状態未選択
- 動作未選択
- 確度未選択
- 報告時刻未設定

### 26.2 Warning
- 151–190 bytes
- 主カテゴリ未確定だが推定候補あり
- 事象タグ未選択
- 自由記述のみで構造不足
- COR なのに訂正元未指定
- CLO なのに完了確認未実施

### 26.3 Informational
- 辞書未一致語あり
- 外部連携文に未変換語あり
- 位置添付なし

## 27. 位置情報関連 UI コンポーネント
### 27.1 PositionStatusChip
- 位置あり
- coarse
- hidden
- unknown
- 更新時刻表示可

### 27.2 PositionAttachMenu
#### 項目
- 添付しない
- 現在ノード位置を coarse で添付
- 現在ノード位置を exact で添付
- 地図から位置指定
- レジャーのみ保存

#### 初期値
- 添付しない

### 27.3 NodeLocationInfoCard
- source: radio_gps / paired_phone / unknown
- precision
- updated_at
- map open action
- hidden 時は抑制表示

### 27.4 MapPickDialog
- 地図上タップで位置指定
- precision_mode 選択
- 案件代表点への採用可否

## 28. 入力画面からのユースケース
### 28.1 新規短報送信
通信トップ → 短報入力 → Expert / Guided → byte 判定 → 平文化確認 → 送信

### 28.2 受信短報の案件化
受信箱 → 短報詳細 → 案件化 → Guided / Expert 補正 → Ledger 登録

### 28.3 地図上起票
地図 → 地図上長押し → 起票ダイアログ → 短報入力画面へ遷移 → 位置添付状態で送信 / Ledger 登録

### 28.4 既存案件更新
Incident Ledger → 案件詳細 → 更新 → 既存案件ID / SEQ 自動補完 → 送信

## 29. 短報入力画面で参照する主要サービス
- ShortReportBuilderService
- ShortReportValidatorService
- ByteCountService
- TranslationService
- ExternalMessageComposerService
- PositionAttachService
- DictionaryLookupService
- CategorySuggestionService
- IncidentContextService



## 30. 辞書機能・平文化テンプレート仕様（固定版）
### 30.1 基本方針
- 辞書は入力支援だけでなく、平文化、外部連携文生成、CSV 表示名変換、主カテゴリ推定に共通利用する
- 辞書更新後は Guided Mode 候補、Expert 補助、平文化、CSV 出力へ即反映する
- 平文化テンプレートも辞書同様に更新可能とする

### 30.2 辞書種別
- category_dictionary
- priority_dictionary
- status_dictionary
- action_dictionary
- confidence_dictionary
- event_tag_dictionary
- human_impact_dictionary
- support_request_dictionary
- risk_tag_dictionary
- target_dictionary
- region_prefix_dictionary
- plain_translation_dictionary
- external_template_dictionary
- category_suggestion_rule_dictionary
- canned_message_dictionary

### 30.3 dictionary_entries の詳細属性
- dict_type
- code
- label
- plain_label
- external_label
- aliases
- description
- parent_code
- sort_order
- is_enabled
- color_hint
- icon_hint
- tags_json
- metadata_json
- updated_at

### 30.4 translation_templates の詳細属性
- template_type
- target_org_type
- locale
- key_code
- template_text
- required_slots_json
- optional_slots_json
- priority
- is_enabled
- updated_at

### 30.5 辞書更新フロー
1. 辞書一覧を開く
2. 対象辞書種別を選ぶ
3. 項目追加 / 編集 / 無効化 / 並び替え
4. 保存
5. 差分確認
6. 変更履歴へ記録
7. 使用中 feature に即反映

### 30.6 インポート / エクスポート
#### 形式
- JSON
- CSV（簡易）

#### 用途
- 現場ごとの辞書差し替え
- 訓練用辞書配布
- コードブック更新反映
- バックアップ

### 30.7 バージョン管理
各辞書セットに以下を持つ。
- dictionary_set_id
- version_label
- created_at
- source_label
- checksum
- notes

### 30.8 変更履歴
dictionary_change_logs を保持する。
- dict_type
- target_code
- action
- before_json
- after_json
- changed_at
- actor_label

### 30.9 競合方針
- 後勝ちではなく差分確認を優先
- import 時に上書き / 追加 / 無効化の選択肢を出す
- 既存コードに対して plain_label だけ変更する運用を許容

## 31. 主カテゴリ推定ルール仕様
### 31.1 基本方針
- 主カテゴリは案件ID CAT 用の推奨候補として扱う
- 自動確定しない
- 第1候補、第2候補、第3候補まで表示可

### 31.2 入力要素
- event_tag
- human_impact
- support_request
- risk_tag
- target
- free_text 中の辞書一致語

### 31.3 出力
- suggested_category_codes
- suggestion_reason_text
- confidence_score

### 31.4 例
- 倒壊 + 閉じ込め + 余震 -> Q 優先
- 冠水 + 排水不能 + 河川沿い -> F 優先
- 傷病者 + 要搬送 + 酸素 -> M 優先
- 水不足 + 毛布不足 + 避難所 -> G 優先

### 31.5 ルール更新
主カテゴリ推定ルールは辞書から更新可能にする。

## 32. 平文化生成仕様
### 32.1 変換原則
- コード辞書変換を優先
- 自由記述については辞書一致する語句のみ部分変換
- 未一致部分は素通し
- 不明語は未変換表示で残す

### 32.2 変換ステップ
1. 構文要素抽出
2. priority / status / action / confidence を辞書変換
3. タグ群を plain_label へ変換
4. free_text の部分一致語を変換
5. template_text に流し込む
6. plain_text / external_text を生成

### 32.3 生成種別
- plain_text
- external_admin_text
- external_fire_text
- external_medical_text
- external_shelter_text

### 32.4 未変換表示
- 未変換語句をハイライト可
- 辞書追加導線を将来拡張可

## 33. 外部機関向け文面生成仕様
### 33.1 対象
- 行政
- 消防
- 医療
- 避難所
- 警察
- 救急
- 海保
- 自衛隊

### 33.2 文面要素
- 時刻
- 場所
- 何が起きているか
- 人数
- 危険継続性
- 必要支援
- 情報源評価
- 案件ID
- 第何報か

### 33.3 自由記述
自由記述は無理に自然文へ変換せず、必要な部分のみ辞書変換後に素通しする。

## 34. CSV / TSV / JSON 出力仕様 詳細
### 34.1 出力モード
- raw_only
- plain_only
- raw_plus_plain
- raw_plus_external

### 34.2 対象データ
- messages
- incidents
- incident_updates
- nodes
- config_change_logs
- dictionary_change_logs
- canned_messages

### 34.3 フィルタ
- 期間
- 案件ID
- チャネル
- ノード
- 本番 / 訓練
- 状態
- 動作
- カテゴリ

### 34.4 位置出力オプション
- none
- coarse_only
- exact_if_allowed
- masked

## 35. 辞書・平文化関連の主要サービス
- DictionaryLookupService
- DictionaryMutationService
- DictionaryImportExportService
- CategorySuggestionService
- FreeTextPartialTranslationService
- PlainTextComposerService
- ExternalTemplateComposerService
- ExportFieldMappingService



## 36. LoRa / Meshtastic / チャネル設定画面仕様（固定版）
### 36.1 基本方針
- 設定画面は「現在値の読取」「編集」「書込」「再読込検証」を一体で扱う
- 書きっぱなしを禁止し、Write -> Read-back Verify を必須とする
- プロトコル標準との差分を常時表示する

### 36.2 設定画面の大分類
- Node Settings
- LoRa Settings
- Meshtastic Settings
- Channel Settings
- Position / Telemetry Settings
- Config Diff Review

### 36.3 共通コンポーネント
#### ConfigHeader
- 対象ノード名
- nodenum
- 接続方式
- 最終読取時刻
- 差分件数

#### ConfigReadBar
- Read Current
- Refresh
- Last Read Source
- Read Status

#### ConfigWriteBar
- Save Draft
- Apply Changes
- Apply and Verify
- Revert Local Changes

#### ConfigDiffPanel
- 標準値との差分
- 変更前 / 変更後
- 危険設定警告

## 37. LoRa Settings 画面
### 37.1 表示対象
- region
- modem_preset
- max_hops
- tx_power
- bandwidth
- spread_factor
- coding_rate
- frequency_offset
- transmit_enabled
- frequency_slot
- ignore_mqtt
- override_duty_cycle_limit
- override_frequency
- sx126x_rx_boosted_gain
- その他取得可能な LoRa 項目全て

### 37.2 画面構成
- 基本通信設定カード
- 詳細 LoRa 設定カード
- 危険設定カード
- 差分表示パネル

### 37.3 UX 原則
- 高頻度設定を上部表示
- 危険設定は折りたたみ + 警告色
- 標準推奨値を各項目横に表示

## 38. Meshtastic Settings 画面
### 38.1 対象例
- role
- node info
- long name / short name
- mqtt
- telemetry
- display 関連
- bluetooth 関連
- power 関連
- module 設定
- 利用可能な device config 全て

### 38.2 long name 編集
- `活動地域_名前` 形式の入力補助
- prefix 候補辞書連動
- GPS 不在時の補助的位置推定に利用する旨を注記

### 38.3 role 設定
- CLIENT
- CLIENT_MUTE
- CLIENT_BASE
- そのほか利用可能 role
- プロトコル推奨 role を注記

## 39. Channel Settings 画面
### 39.1 一覧
- slot_no
- channel_name
- purpose_code
- is_primary
- 暗号状態
- position_policy

### 39.2 編集項目
- channel_name
- purpose_code
- PSK / 暗号設定
- uplink / downlink
- position_precision
- telemetry policy
- notes

### 39.3 Position Policy
- off
- coarse
- exact
- hidden

### 39.4 プロトコル整合チェック
- PRIMARY で位置共有 ON なら警告
- MQTT 有効なら警告
- public MQTT / map reporting 相当なら強警告

## 40. Position / Telemetry Settings 画面
### 40.1 対象
- GPS Mode
- GPS Update Interval
- position_precision
- telemetry send interval
- device/env/health telemetry
- paired phone 由来位置の扱い（取得可能なら表示）

### 40.2 運用ルール表示
- PRIMARY では OFF 推奨
- 必要時のみ private secondary + coarse precision
- telemetry 常時送出抑制の注記

## 41. Config Diff Review 画面
### 41.1 表示内容
- 標準値
- 現在値
- 変更予定値
- 差分理由欄（将来拡張）

### 41.2 差分の種別
- compliant
- warning
- critical

### 41.3 例
- Role が推奨外
- Max Hops が 3 以外
- PRIMARY で位置共有 ON
- MQTT ON
- Telemetry 過多

## 42. Read-back Verify フロー（固定版）
### 42.1 手順
1. 現在値を read
2. ローカル編集
3. diff 表示
4. write 実行
5. 自動再読込
6. before / intended / actual を比較
7. 成功 / 部分成功 / 失敗 を表示
8. config_change_logs に記録

### 42.2 判定
- success: intended == actual
- partial: 一部のみ一致
- failed: intended と actual が一致しない

### 42.3 UI 表示
- 緑: success
- 黄: partial
- 赤: failed

### 42.4 保存
- before_json
- intended_json
- actual_json
- verify_readback_ok
- verified_at

## 43. 設定画面の主要バリデーション
### 43.1 Hard Block
- 必須値欠落
- 範囲外数値
- 無効な enum
- 危険な組み合わせでプロトコル違反が明白かつ禁止対象

### 43.2 Warning
- 推奨外だが設定可能
- 電池消費増加見込み
- 位置共有精度が高すぎる
- duty cycle リスク

### 43.3 Informational
- 標準値と異なる
- 既存構成と比較して変化が大きい

## 44. 設定関連の主要サービス
- ConfigReadService
- ConfigWriteService
- ConfigReadbackVerifyService
- ConfigDiffService
- PolicyComplianceService
- LongNamePrefixAssistService
- PositionPolicyGuardService

## 45. 設定変更の監査出力
### 出力対象
- ノードごとの差分一覧
- LoRa 設定変更履歴
- Channel 設定変更履歴
- 失敗した write / verify 履歴

### 出力形式
- CSV
- JSON
- 画面内監査テーブル



## 129. Flutter 実装着手用 雛形コード仕様・依存パッケージ方針・環境変数設計（固定版）
### 129.1 基本方針
- 依存パッケージは最小限から始める
- transport・DB・state 管理は入れ替え可能な抽象を前提とする
- platform 固有実装は plugins / channels 経由で隔離する

## 130. 推奨依存パッケージ方針
### 130.1 必須候補
- state 管理: Riverpod 系または Bloc 系のいずれか 1 系統に統一
- local DB: Drift / SQLite 系を第一候補
- path / file access: path_provider 等
- JSON: Dart 標準 + json_serializable 系（必要時）
- logging: 軽量 logger

### 130.2 地図系候補
- Flutter 地図表示 package
- offline tile 読み込み対応
- custom tile provider 対応

### 130.3 BLE / USB 候補
- BLE 対応 package
- USB / serial 対応 package
- 必要なら platform channel 併用

### 130.4 方針
依存パッケージ名は実装着手時に最終決定するが、以下を満たすものを選ぶ。
- Android / iOS / Windows / macOS / Linux への適合性
- 保守状況
- platform 固有依存の漏れの少なさ
- mock / test のしやすさ

## 131. アプリ設定・環境変数設計
### 131.1 build-time 設定
- app_flavor
- default_dictionary_set
- enable_training_mode
- enable_mock_transport
- enable_verbose_log

### 131.2 run-time 設定
- current_dictionary_set_id
- current_theme
- last_transport_type
- last_connected_node
- map_cache_limit_mb
- export_default_mode
- default_position_export_policy
- training_guard_enabled

### 131.3 保存先
- app_preferences
- local db
- file storage
に適切に分散する

## 132. 初期シード仕様
### 132.1 初回起動時に入れるもの
- default dictionary set
- default translation templates
- default canned messages
- basic drill scenarios
- basic region prefix dictionary

### 132.2 初期化順
1. DB migration
2. schema seed
3. dictionary seed
4. canned message seed
5. drill seed
6. app settings seed

## 133. 雛形コードで最初に実装する抽象
### 133.1 interface
- MeshtasticClient
- MessageRepository
- IncidentRepository
- NodeRepository
- DictionaryRepository
- ConfigRepository
- ExportRepository

### 133.2 service
- ByteCountService
- ShortReportValidatorService
- ShortReportBuilderService
- CategorySuggestionService
- TranslationService
- PositionMaskingService
- DraftAutosaveService

### 133.3 state notifier / controller
- connectionController
- messageListController
- incidentLedgerController
- shortReportDraftController
- nodeListController
- dictionaryController

## 134. 雛形コードの最低実装内容
### 134.1 app 起動
- main.dart
- bootstrap 実行
- router 起動
- 初期タブ表示

### 134.2 モック通信
- mock Meshtastic client 起動
- fake node list
- fake incoming messages
- send action の疑似 ACK

### 134.3 画面雛形
- 通信トップ
- Message Ledger 一覧
- Incident Ledger 一覧
- Expert 入力画面
- Nodes 一覧
- 辞書一覧

## 135. feature flag 方針
### 135.1 初版で有効化可能にするもの
- useMockTransport
- enableGuidedMode
- enableTrainingModule
- enableMapModule
- enableConfigModule
- enableExportModule

### 135.2 目的
- 実装途中でも機能単位で有効 / 無効切替可能にする
- デバッグしやすくする

## 136. mock / fixture 方針
### 136.1 mock transport
- deterministic なノード一覧
- deterministic な短報サンプル
- ACK 状態再現
- stale node 再現

### 136.2 fixture data
- short_report_samples.json
- dictionary_seed.json
- drill_seed.json
- node_seed.json
- channel_seed.json

## 137. 開発ビルドのルール
- 開発ビルドでは training mode と mock transport を切替可能
- production build では mock transport を無効化
- verbose log は既定 OFF

## 138. 雛形コード実装後の確認項目
- 起動できる
- routing が通る
- DB が作成される
- seed が入る
- mock transport でメッセージ表示できる
- Expert 入力の byte 判定が動く
- Incident Ledger が作成される

## 139. 実装着手関連の主要補助物
- app_config.dart
- feature_flags.dart
- seed_loader.dart
- mock_fixture_loader.dart
- bootstrap_report.dart



## 140. 初期 JSON シード例・mock データ例（固定版）
### 140.1 基本方針
- 開発初期から deterministic な seed / fixture を持つ
- Message Ledger、Incident Ledger、Nodes、辞書、訓練、地図パックを一通り再現できるようにする
- mock データは本番と混同しないよう、必ず training / mock の印を持つ

## 141. seed ディレクトリ想定
```text
assets/seeds/
  dictionaries/
    default_dictionary_set.json
    default_translation_templates.json
    default_canned_messages.json
    default_region_prefixes.json
  drills/
    drill_earthquake_001.json
    drill_flood_001.json
    drill_medical_001.json
  mock/
    node_seed.json
    channel_seed.json
    message_seed.json
    incident_seed.json
    config_seed.json
    map_package_seed.json
```

## 142. node_seed.json 例
```json
[
  {
    "node_num": "1001",
    "short_name": "OPS1",
    "long_name": "SENDAI_OPS1",
    "role": "CLIENT",
    "firmware_version": "2.6.x",
    "last_seen_at": "2026-04-02T10:00:00+09:00",
    "last_lat": 38.2682,
    "last_lon": 140.8694,
    "last_position_precision": "coarse",
    "last_position_source": "radio_gps",
    "is_training": true
  },
  {
    "node_num": "1002",
    "short_name": "LOG1",
    "long_name": "SENDAI_LOG1",
    "role": "CLIENT_MUTE",
    "firmware_version": "2.6.x",
    "last_seen_at": "2026-04-02T10:02:00+09:00",
    "last_lat": null,
    "last_lon": null,
    "last_position_precision": "unknown",
    "last_position_source": "unknown",
    "is_training": true
  }
]
```

## 143. channel_seed.json 例
```json
[
  {
    "slot_no": 0,
    "channel_name": "Interop / Monitor",
    "purpose_code": "INTEROP",
    "is_primary": true,
    "position_policy": "off"
  },
  {
    "slot_no": 1,
    "channel_name": "OPS-ENC",
    "purpose_code": "OPS",
    "is_primary": false,
    "position_policy": "coarse"
  }
]
```

## 144. message_seed.json 例
```json
[
  {
    "direction": "inbound",
    "channel": "Ch1",
    "node": "1001",
    "raw_text": "[[SOS]] SEN-Q-20260402-1000 S01 NEW REQ: COL TRP 2PAX 1RED 1YLW. B2 1002J",
    "byte_count": 78,
    "char_count": 78,
    "ack_status": "acked",
    "received_at": "2026-04-02T10:02:00+09:00",
    "is_training": true
  },
  {
    "direction": "outbound",
    "channel": "Ch1",
    "node": "1002",
    "raw_text": "[[SIT]] SEN-U-20260402-1010 S01 NEW RPT: PWR OUT. C3 1011J",
    "byte_count": 58,
    "char_count": 58,
    "ack_status": "sent",
    "sent_at": "2026-04-02T10:11:00+09:00",
    "is_training": true
  }
]
```

## 145. incident_seed.json 例
```json
[
  {
    "incident_code": "SEN-Q-20260402-1000",
    "area_code": "SEN",
    "category_code": "Q",
    "priority_code": "[[SOS]]",
    "current_status": "NEW",
    "latest_seq": 1,
    "confidence_code": "B2",
    "summary": "建物倒壊・2名閉じ込め",
    "lat": 38.2682,
    "lon": 140.8694,
    "location_precision": "coarse",
    "location_source": "node",
    "linked_node_id": "1001",
    "opened_at": "2026-04-02T10:00:00+09:00",
    "updated_at": "2026-04-02T10:02:00+09:00",
    "is_training": true
  }
]
```

## 146. config_seed.json 例
```json
[
  {
    "node_num": "1001",
    "config_type": "lora",
    "read_at": "2026-04-02T10:00:00+09:00",
    "config": {
      "region": "JP",
      "max_hops": 3,
      "tx_power": 13,
      "bandwidth": 125,
      "spread_factor": 12,
      "coding_rate": "4/8"
    }
  }
]
```

## 147. map_package_seed.json 例
```json
[
  {
    "package_name": "sendai-urban-core",
    "package_type": "rectangle",
    "bounds": {
      "north": 38.35,
      "south": 38.20,
      "east": 140.98,
      "west": 140.75
    },
    "estimated_storage_mb": 120,
    "tile_count": 5400,
    "is_protected": true,
    "created_at": "2026-04-02T00:00:00+09:00"
  }
]
```

## 148. default_canned_messages.json 例
```json
{
  "set_id": "default-canned-ja-v1",
  "version_label": "1.0.0",
  "messages": [
    {
      "category": "ops",
      "label": "ACK",
      "body_template": "[[ADM]] {incident_code} {seq} ACK QSL: NIL {confidence} {report_time}",
      "channel_hint": "Ch1",
      "incident_type_hint": "U",
      "sort_order": 10,
      "is_enabled": true
    },
    {
      "category": "ops",
      "label": "WIP",
      "body_template": "[[SIT]] {incident_code} {seq} WIP RPT: NIL {confidence} {report_time}",
      "channel_hint": "Ch1",
      "incident_type_hint": "U",
      "sort_order": 20,
      "is_enabled": true
    }
  ]
}
```

## 149. default_translation_templates.json 例
```json
[
  {
    "template_type": "plain_text",
    "target_org_type": "plain",
    "locale": "ja-JP",
    "key_code": "DEFAULT_SHORT_REPORT",
    "template_text": "[priority] [incident_code] 第[seq]報。[event_summary]。[support_summary]。[confidence]。",
    "required_slots": ["priority", "incident_code", "seq"],
    "optional_slots": ["risk_summary", "free_text_plain"],
    "priority": 100,
    "is_enabled": true
  }
]
```

## 150. drill_earthquake_001.json 例
```json
{
  "scenario_id": "drill-earthquake-001",
  "scenario_name": "地震初動訓練",
  "scenario_type": "earthquake",
  "description": "倒壊・閉じ込め・搬送要請の初動訓練",
  "initial_nodes": ["1001", "1002"],
  "initial_channels": [0, 1],
  "initial_incidents": [],
  "event_timeline": [
    {
      "event_id": "ev1",
      "at_offset_ms": 0,
      "event_type": "message_receive",
      "payload_json": {
        "raw_text": "[[SOS]] SEN-Q-20260402-1000 S01 NEW REQ: COL TRP 2PAX 1RED 1YLW. B2 1002J"
      },
      "related_node_id": "1001",
      "is_expected_user_action": false
    },
    {
      "event_id": "ev2",
      "at_offset_ms": 5000,
      "event_type": "operator_prompt",
      "payload_json": {
        "prompt_title": "案件更新を入力",
        "prompt_text": "受信内容を確認し、Incident Ledger へ登録してください。",
        "suggested_mode": "guided",
        "expected_category": "Q"
      },
      "is_expected_user_action": true
    }
  ],
  "expected_outcomes": [
    {
      "type": "incident_created",
      "incident_code": "SEN-Q-20260402-1000"
    }
  ],
  "map_region": {
    "package_name": "sendai-urban-core"
  },
  "notes": ""
}
```

## 151. mock fixture 利用ルール
### 151.1 deterministic
- seed を固定
- 乱数依存を避ける
- テストが毎回同じ結果を返すようにする

### 151.2 training / mock 印
- is_training = true
- transport = mock
- UI には TRAINING 表示

### 151.3 初期件数目安
- node_seed: 5〜20件
- message_seed: 10〜50件
- incident_seed: 3〜10件
- canned_messages: 10〜30件
- dictionaries: 高頻度のみ

## 152. fixture 拡張方針
- heavy_message_seed.json
- stale_node_seed.json
- privacy_test_seed.json
- multi_prefecture_map_seed.json
- verify_failure_config_seed.json
など、検証観点別 fixture を追加可能にする

## 153. seed / fixture 関連の主要サービス
- SeedLoaderService
- FixtureLoaderService
- TrainingSeedInstallerService
- MockTransportSeedAdapter
- DeterministicClockService



## 154. 実装開始前提の開発手順書レベル仕様（固定版）
### 154.1 目的
- 新規開発者が仕様を読んだ後、迷わず着手できる状態にする
- 実装順、確認順、mock を使った進め方を固定する

## 155. 開発開始手順
### Step 1: プロジェクト作成
- Flutter project 作成
- ルート構造作成
- 基本 package 設定
- lint 設定

### Step 2: app skeleton
- app.dart
- router.dart
- app_theme.dart
- feature shell page 群作成

### Step 3: DB 基盤
- app_database.dart
- table_definitions
- migration
- seed loader 雛形

### Step 4: mock transport
- MeshtasticClient interface
- MockMeshtasticClient
- fake node list
- fake message stream
- fake ack stream

### Step 5: 最小画面起動
- 通信トップ
- Message Ledger 一覧
- Incident Ledger 一覧
- Expert 入力画面
- Nodes 一覧

### Step 6: core service 実装
- ByteCountService
- ShortReportValidatorService
- ShortReportBuilderService
- CategorySuggestionService
- TranslationService 雛形

### Step 7: Message -> Incident パイプライン
- raw 保存
- parse
- Incident 自動生成
- Incident 更新

### Step 8: CSV / JSON 出力最小版
- Message Ledger 出力
- Incident Ledger 出力

## 156. 日々の実装ループ
1. feature を 1 つ選ぶ
2. domain model を定義
3. repository interface を定義
4. mock data を用意
5. widget 実装
6. repository_impl 接続
7. audit / export / training への影響確認
8. fixture テスト追加

## 157. 初回動作確認手順
### 157.1 アプリ起動後
- seed 読込成功
- mock transport 接続可能
- Message Ledger に mock message 表示
- Incident Ledger に自動案件化が反映
- Expert 入力画面で byte 数判定が動作

### 157.2 最初の end-to-end
- mock node 接続
- 短報入力
- send
- Message Ledger 保存
- Incident Ledger 更新
- plain_text 生成
- CSV export

## 158. feature 実装順の詳細
### 158.1 先に作るべきもの
- Message Ledger
- Incident Ledger
- Expert Input
- Nodes 一覧

### 158.2 次に作るべきもの
- Guided Input
- Dictionaries
- Translation
- Export

### 158.3 後からでよいもの
- 設定画面全量
- Drill replay UI 完成版
- 地図パック高度管理
- 運用レポート高度化

## 159. 開発環境での mock 運用ルール
### 159.1 既定値
- useMockTransport = true
- enableTrainingMode = true
- enableVerboseLog = false

### 159.2 切替
- 実機接続試験時のみ useMockTransport = false
- 本番風テストでも TRAINING バナーは残す

## 160. 実機接続に進む前の条件
- mock で短報送受信フローが安定
- raw 保存に欠落なし
- Incident Ledger 化に欠落なし
- byte 判定が安定
- app 再起動後に復元できる

## 161. 実機接続の進め方
### 161.1 第一段階
- BLE か USB のどちらか一方でよい
- node info 読取
- short name / long name / role 表示
- 受信ログ確認

### 161.2 第二段階
- sendTextMessage
- ACK 状態確認
- Message Ledger 反映

### 161.3 第三段階
- config read
- LoRa current value 表示
- node list / position 表示

## 162. バグ修正優先順位
### 最高優先
- raw message が消える
- draft が消える
- Incident Ledger 更新が壊れる
- config write verify 不整合を見逃す

### 高優先
- byte 判定誤り
- plain_text 崩れ
- Nodes 一覧更新不良
- stale 表示不良

### 中優先
- UI レイアウト崩れ
- sort / filter 微不具合
- map cache 表示差異

## 163. コミット粒度ルール
- 1 機能 1 コミットを基本
- transport / repository / UI を無秩序に混ぜない
- seed 更新と schema 更新は同時に入れる
- 仕様更新がある場合は仕様ファイルも同時更新する

## 164. ブランチ方針（推奨）
- main
- develop
- feature/message-ledger
- feature/incident-ledger
- feature/expert-input
- feature/nodes
- feature/guided-input
- feature/config-ui
- feature/map
- feature/drill

## 165. 実装完了判定（各 feature）
### Message Ledger
- 一覧
- 詳細
- send / receive 表示
- ack 状態更新
- export 可

### Incident Ledger
- 一覧
- 詳細
- update
- COR
- CLO
- plain_text 表示

### Nodes
- 一覧
- 詳細
- prefix 補助
- stale 表示
- map 遷移

### Expert Input
- raw 入力
- byte 判定
- validation
- preview
- send / ledger

## 166. 開発手順書関連の主要補助物
- developer_onboarding.md
- setup_checklist.md
- first_run_checklist.md
- mock_transport_guide.md
- feature_completion_checklist.md



## 167. 画面一覧表・画面ID定義（固定版）
### 167.1 基本方針
- 画面ごとに一意の screen_id を付与する
- router 定義、監査ログ、将来の操作分析で同じ ID を用いる
- page, panel, dialog, tab を区別する

## 168. グローバル画面ID規則
### 168.1 命名規則
- page: `pg_<domain>_<name>`
- dialog: `dlg_<domain>_<name>`
- tab: `tab_<domain>_<name>`
- panel: `pnl_<domain>_<name>`

### 168.2 例
- `pg_messages_home`
- `pg_ledger_list`
- `dlg_map_pick_location`
- `tab_short_report_plain`

## 169. 主要 page 一覧
### 169.1 app shell
- pg_app_home
- pg_navigation_shell

### 169.2 通信系
- pg_messages_home
- pg_messages_list
- pg_message_detail
- pg_short_report_input
- pg_send_history
- pg_connection_status

### 169.3 Ledger 系
- pg_ledger_list
- pg_ledger_detail
- pg_ledger_update
- pg_ledger_external_message
- pg_ledger_filters

### 169.4 Nodes 系
- pg_nodes_list
- pg_node_detail
- pg_nodes_filters

### 169.5 地図系
- pg_map_home
- pg_map_nodes
- pg_map_incidents
- pg_map_sites
- pg_map_package_manager

### 169.6 設定系
- pg_settings_home
- pg_config_lora
- pg_config_meshtastic
- pg_config_channels
- pg_config_position_telemetry
- pg_config_diff_review
- pg_device_ledger
- pg_audit_ledger

### 169.7 辞書系
- pg_dictionaries_home
- pg_dictionary_list
- pg_dictionary_detail
- pg_translation_templates
- pg_canned_messages
- pg_dictionary_change_logs

### 169.8 訓練系
- pg_training_home
- pg_training_scenario_detail
- pg_training_playback
- pg_training_results

### 169.9 Export 系
- pg_export_launcher
- pg_export_preview
- pg_export_history

## 170. dialog 一覧
### 170.1 入力関連
- dlg_short_report_insert_code
- dlg_short_report_attach_position
- dlg_short_report_select_incident
- dlg_short_report_select_channel
- dlg_short_report_validation_detail

### 170.2 地図関連
- dlg_map_pick_location
- dlg_map_create_incident
- dlg_map_package_create_rectangle
- dlg_map_package_warning

### 170.3 設定関連
- dlg_config_apply_confirm
- dlg_config_verify_result
- dlg_config_danger_warning
- dlg_channel_psk_edit

### 170.4 辞書関連
- dlg_dictionary_edit_entry
- dlg_dictionary_import
- dlg_dictionary_conflict_resolve
- dlg_translation_template_edit

### 170.5 訓練関連
- dlg_training_prompt
- dlg_training_restart_confirm
- dlg_training_step_result

### 170.6 Export 関連
- dlg_export_policy_select
- dlg_export_success
- dlg_export_failure

## 171. 短報入力画面の tab / panel ID
### 171.1 page
- pg_short_report_input

### 171.2 tabs
- tab_short_report_raw
- tab_short_report_plain
- tab_short_report_external

### 171.3 panels
- pnl_short_report_header
- pnl_short_report_mode_switcher
- pnl_short_report_context_bar
- pnl_expert_input
- pnl_guided_input
- pnl_short_report_assist_bar
- pnl_short_report_action_bar

### 171.4 guided selectors
- pnl_guided_category_selector
- pnl_guided_event_selector
- pnl_guided_human_selector
- pnl_guided_support_selector
- pnl_guided_risk_selector
- pnl_guided_target_selector
- pnl_guided_status_selector
- pnl_guided_action_selector
- pnl_guided_confidence_selector
- pnl_guided_free_text
- pnl_guided_report_time

## 172. Nodes 画面の panel ID
- pnl_nodes_header
- pnl_nodes_filters
- pnl_nodes_list
- pnl_node_summary_card
- pnl_node_location_card
- pnl_node_related_incidents
- pnl_node_related_messages

## 173. 地図画面の panel ID
- pnl_map_layer_switch
- pnl_map_filters
- pnl_map_canvas
- pnl_map_info_sheet
- pnl_map_package_status
- pnl_map_quick_actions

## 174. 設定画面の panel ID
### LoRa
- pnl_config_lora_basic
- pnl_config_lora_advanced
- pnl_config_lora_danger_zone
- pnl_config_lora_diff

### Meshtastic
- pnl_config_meshtastic_identity
- pnl_config_meshtastic_role
- pnl_config_meshtastic_modules
- pnl_config_meshtastic_diff

### Channels
- pnl_config_channels_list
- pnl_config_channel_detail
- pnl_config_channel_position_policy
- pnl_config_channel_diff

### Verify
- pnl_config_verify_summary
- pnl_config_verify_diff
- pnl_config_verify_result

## 175. 辞書 / 平文化画面の panel ID
- pnl_dictionary_type_switcher
- pnl_dictionary_entry_list
- pnl_dictionary_entry_detail
- pnl_dictionary_change_log
- pnl_translation_template_list
- pnl_translation_template_preview
- pnl_canned_message_list
- pnl_canned_message_preview

## 176. 訓練画面の panel ID
- pnl_training_header
- pnl_training_timeline_control
- pnl_training_event_list
- pnl_training_preview
- pnl_training_linked_views
- pnl_training_expected_outcomes

## 177. 画面ごとの主責務（要約）
### pg_messages_home
- 通信トップ
- 最新送受信
- 新規短報導線

### pg_short_report_input
- Expert / Guided 入力
- 平文化
- 位置添付
- 送信 / Ledger 登録

### pg_ledger_list
- Incident Ledger 一覧
- フィルタ
- 要再確認案件の可視化

### pg_nodes_list
- 観測ノード一覧
- prefix 補助表示
- stale 可視化

### pg_map_home
- ノード / 案件 / 拠点の地図表示
- 地図上起票導線

### pg_config_diff_review
- 標準値 / intended / actual 比較
- verify 結果確認

### pg_training_playback
- drill 再生
- linked views 起動
- expected outcomes 確認

## 178. router 定義時の注意
- screen_id と route name を一致または容易に対応付け可能にする
- deep link を将来拡張しやすいよう、incident_id / node_id / scenario_id を path parameter にできる構造を推奨する
- dialog は route としても modal としても扱える抽象を持つ

## 179. 画面一覧・ID関連の主要補助物
- screen_registry.dart
- route_names.dart
- screen_id_constants.dart
- navigation_guard.dart


## 187. Build ver.1 再確認（本チャット後半の確定事項）
### 187.1 Build ver.1 の意味
Build ver.1 は、完成版に向けた本実装フェーズの最初の成立版である。
単なる雛形ではなく、少なくとも以下が繋がっていることを目標とする。
- app shell
- Message Ledger
- Incident Ledger
- Nodes
- 地図
- 設定
- 訓練
- export
- SQLite

### 187.2 役割分担
- 実装・設計・差し替えコード作成は原則こちらが担う
- ユーザーはファイルを受け取り、macOS 上で Flutter を実行する
- エラー、ログ、実機挙動はユーザーが返却する
- 実機疎通の最終確認はユーザー環境で行う

### 187.3 絶対原則
- 仕様書は正本であり、コードを仕様書へ合わせる
- 仕様書の勝手な改変で整合を取らない
- 仕様書は厚い版を維持し、削除ではなく追記で育てる

## 188. Build ver.1 実行前提
### 188.1 既定モード
初回起動成功を優先するため、Build ver.1 の既定 transport は mock とする。

### 188.2 dart-define
- `TRANSPORT_MODE=mock`
- `TRANSPORT_MODE=ble`
- `TRANSPORT_MODE=usb`
- `ENABLE_TRAINING_SEED=true|false`

### 188.3 初回起動コマンド
```bash
flutter pub get
flutter run -d macos --dart-define=TRANSPORT_MODE=mock
```

### 188.4 運用方針
- Flutter 初学者でも最初に起動できることを優先
- BLE / USB 実機検証は mock 起動成功後に進む

## 189. Build ver.1 同梱文書
- `docs/builds/BUILD_VER1.md`
- `docs/builds/MACOS_FIRST_RUN.md`
- `docs/native_contracts/ble_contract.md`
- `docs/native_contracts/usb_contract.md`
- `platform_stubs/README.md`

## 190. Build ver.1 コード構成の現況
### 190.1 app 基盤
- `lib/main.dart`
- `lib/app/app.dart`
- `lib/app/router.dart`
- `lib/app/theme/app_theme.dart`
- `lib/app/bootstrap/app_services.dart`
- `lib/app/bootstrap/bootstrap.dart`
- `lib/app/bootstrap/message_pipeline.dart`
- `lib/app/config/build_config.dart`

### 190.2 core
- `lib/core/bytes/byte_count_service.dart`
- `lib/core/logging/app_logger.dart`
- `lib/core/validation/incident_code_validator.dart`
- `lib/core/validation/seq_validator.dart`
- `lib/core/validation/short_report_validator_service.dart`

### 190.3 Meshtastic transport
- `lib/infrastructure/meshtastic/api/meshtastic_client.dart`
- `lib/infrastructure/meshtastic/api/connection_state.dart`
- `lib/infrastructure/meshtastic/api/native_contracts.dart`
- `lib/infrastructure/meshtastic/mock/mock_meshtastic_client.dart`
- `lib/infrastructure/meshtastic/ble/ble_meshtastic_client.dart`
- `lib/infrastructure/meshtastic/usb/usb_meshtastic_client.dart`

### 190.4 永続化
- `lib/infrastructure/storage/db/app_database.dart`
- `lib/infrastructure/storage/files/seed_loader.dart`

## 191. Build ver.1 で存在する feature 一覧（現況）
- audit
- canned_messages
- device_ledger
- dictionaries
- exports
- ledger
- map_view
- messages
- nodes
- rfl
- settings
- short_report_input
- training

## 192. audit feature 実装詳細
### 192.1 目的
- export 保存
- config verify
- canned message 送信
等の主要操作を監査ログへ残す。

### 192.2 実装済み要素
- `AuditLogEntry`
- `AuditLogRepository`
- `SqliteAuditLogRepository`
- `AuditLedgerPage`
- `audit_logs` テーブル

### 192.3 現在監査対象としてコードに接続済みの操作
- export save
- config verify
- canned message send

### 192.4 今後追加すべき監査対象
- Incident 更新
- Dictionary 更新
- Device Ledger 更新
- RFL 操作
- node 設定操作全体

## 193. canned_messages feature 実装詳細
### 193.1 目的
- 極小画面端末・未習熟者向けの定型送信
- QSL / ACK / WIP / ARRV / SOS 等の即時送信

### 193.2 実装済み要素
- `CannedMessageEntry`
- `CannedMessageRepository`
- `SqliteCannedMessageRepository`
- `CannedMessagesPage`
- `canned_messages` テーブル
- seed 読込
- 即送信導線

### 193.3 seed
`assets/seeds/dictionaries/default_canned_messages.json`

### 193.4 現時点の到達点
- 一覧表示
- seed 流し込み
- 送信ボタンから `meshtasticClient.sendTextMessage()` 実行
- 送信時の Audit 記録

### 193.5 未完
- 編集 UI 本格化
- カテゴリ運用本格化
- 案件種別連動
- 履歴画面
- 長押し / 二度押し等の端末別マクロ連動

## 194. device_ledger feature 実装詳細
### 194.1 目的
プロトコルが要求する端末台帳を保持する。

### 194.2 実装済み要素
- `DeviceLedgerEntry`
- `DeviceLedgerRepository`
- `SqliteDeviceLedgerRepository`
- `DeviceLedgerPage`
- `device_ledger` テーブル

### 194.3 Build ver.1 の保持項目
- id
- modelName
- certificationNo
- antennaConfig
- firmwareVersion
- ownerLabel
- installLocation
- inspectionDate

### 194.4 現時点の到達点
- list 表示
- add の最小導線

### 194.5 未完
- 編集
- 削除
- Node 連動
- Device Ledger と config snapshot の連動
- inspection history

## 195. incident_updates / TTL / COR 実装詳細
### 195.1 実装済み要素
- `IncidentUpdate`
- `IncidentUpdateRepository`
- `SqliteIncidentUpdateRepository`
- `incident_updates` テーブル
- `IncidentUpdateParserService`
- `TtlStatusService`
- `IncidentDetailPage` の update 一覧
- `TTL overdue` 表示

### 195.2 parser の現状
`MessagePipeline` が raw message から incident code を抽出し、parser を通して以下を incident update として保存する。
- incidentCode
- seqLabel
- status
- action
- rawText
- reportedAt
- correctionOfId（暫定）
- ttlMinutes

### 195.3 TTL の現状
- update 単位で ttlMinutes を持つ
- `reportedAt + ttlMinutes` を過ぎると overdue と判定
- Build ver.1 では UI 表示に留まる

### 195.4 COR の現状
- status として COR を扱う
- correctionOfId の保持余地を持つ
- 旧報との厳密リンク、FIX / CANCEL の完全実装は未完

## 196. dictionaries / translation 実装詳細
### 196.1 辞書データ
- `default_dictionary_set.json`
- `default_region_prefixes.json`
- `default_translation_templates.json`

### 196.2 実装済み要素
- `DictionaryEntry`
- `DictionaryRepository`
- `InMemoryDictionaryRepository`
- `DictionariesPage`
- `DictionaryEditDialog`
- `TranslationService`

### 196.3 平文化ルール
- 辞書一致コードを変換
- 自由記述内の辞書一致語句のみ部分変換
- 未一致部分は素通し
- raw / plain / external に反映

### 196.4 未完
- translation template の本格 UI
- external 機関別テンプレートの本格実装
- 辞書変更監査

## 197. exports feature 実装詳細
### 197.1 実装済み要素
- `CsvExportService`
- `JsonExportService`
- `ExportFileService`
- `ExportHistoryPage`
- `ExportLauncherPage`
- `ExportHistoryRepository`
- `SqliteExportHistoryRepository`
- `export_history` テーブル

### 197.2 出力モード
- raw
- plain
- external

### 197.3 現時点の到達点
- Message / Incident の CSV / JSON プレビュー
- CSV 実ファイル保存
- 保存履歴表示

### 197.4 未完
- TSV
- PDF / 印刷
- Node / Config / Audit / Device Ledger 出力
- 位置マスキングの export UI 完全実装

## 198. map_view feature 実装詳細
### 198.1 実装済み要素
- `MapHomePage`
- `MapPackageManagerPage`
- `MapCanvasPlaceholder`（flutter_map ベースへ移行済み）
- `MapPickLocationDialog`
- `MapTilePolicyService`
- `MapPackageEstimatorService`
- `OfflineTilePathService`
- `OfflineTileInstallService`
- `OsmTileDownloadService`
- `OsmTileUrlService`
- `MapCoordinateResolverService`

### 198.2 source
- OSM
- Offline Package

### 198.3 marker
- Node marker
- Incident marker
- marker tap で detail 遷移

### 198.4 offline package の現状
- `offline_maps/<package>/<z>/<x>/<y>.png`
- `FileTileProvider` を前提
- demo package 展開あり
- bulk download は未完

### 198.5 long name / prefix 連動
- Node の `regionPrefix` を概略位置解決に利用
- Incident code の area も概略位置解決に利用

## 199. messages feature 実装詳細
### 199.1 実装済み要素
- `MessagesPage`
- `MessageDetailPage`
- SQLite backed messages
- ACK 状態表示

### 199.2 ACK 状態
- queued
- sent
- acked
- retrying
- failed

### 199.3 連動
- mock transport の ack stream
- MessagePipeline による反映

## 200. nodes feature 実装詳細
### 200.1 実装済み要素
- `NodesPage`
- `NodeDetailPage`
- `NodeInfo`
- `NodeRepository`
- `SqliteNodeRepository`
- `NodePrefixResolverService`

### 200.2 表示
- nodeNum
- shortName
- longName
- role
- regionPrefix

### 200.3 未完
- 実位置
- stale node 可視化
- favorite
- Node と Device Ledger の本格連動

## 201. rfl feature 実装詳細
### 201.1 実装済み要素
- `RflCase`
- `RflRepository`
- `InMemoryRflRepository`
- `RflCasesPage`

### 201.2 Build ver.1 の位置づけ
RFL は一般導線と分離した scaffold として存在する。

### 201.3 未完
- 永続化
- exact 位置との厳密分離
- export マスキングとの連動

## 202. settings feature 実装詳細
### 202.1 実装済みページ
- `SettingsHomePage`
- `LoraConfigPage`
- `MeshtasticConfigPage`
- `ChannelConfigPage`
- `PositionTelemetryPage`
- `ConfigDiffReviewPage`
- `ConfigVerifyLogPage`

### 202.2 settings から到達できる導線
- LoRa 設定
- Meshtastic 設定
- Channel 設定
- Position / Telemetry
- Config Diff Review
- Config Verify Logs
- Device Ledger
- Canned Messages
- Audit Ledger
- Export
- RFL Cases

### 202.3 Config schema 実装
- `ConfigProfileRegistry`
- `ConfigFieldDefinition`
- `ConfigSectionProfile`
- `ConfigFormSection`
- `ConfigVerifyService`
- `config_profiles.json`

## 203. short_report_input 実装詳細
### 203.1 実装済み要素
- `ShortReportInputPage`
- `ExpertInputPanel`
- `GuidedInputPanel`
- `PositionAttachMenu`
- `PreviewTabs`
- `ShortReportBuilderService`
- `CategorySuggestionService`
- `TranslationService`

### 203.2 PreviewTabs
- raw
- plain
- external

### 203.3 PositionAttachMenu
- none
- exact
- coarse
- map-selected
- ledger-only

## 204. training feature 実装詳細
### 204.1 実装済み要素
- `TrainingHomePage`
- `TrainingPlaybackPage`
- `TrainingEventDispatcherService`
- `TrainingMapFocusService`
- `TrainingMapViewportService`
- `InMemoryTrainingScenarioRepository`

### 204.2 built-in scenario
- `eq_basic`

### 204.3 event type
- message_receive
- ack_update
- node_update
- map_focus

### 204.4 map_focus の扱い
- focus label の表示
- viewport center / zoom 更新
- `MapController.move()` で反映

## 205. AppServices 現況
### 205.1 保持する主要 service / repository
- database
- buildConfig
- meshtasticClient
- messageRepository
- incidentRepository
- incidentUpdateRepository
- nodeRepository
- dictionaryRepository
- configVerifyLogRepository
- exportHistoryRepository
- deviceLedgerRepository
- cannedMessageRepository
- auditLogRepository
- rflRepository
- trainingScenarioRepository
- trainingMapFocusService
- trainingMapViewportService

### 205.2 初期化方針
- AppDatabase initialize
- buildConfig 読込
- transport 決定
- SQLite repositories load
- canned message seed ensure

## 206. platform stubs 現況
### 206.1 Android
- `platform_stubs/android/BleMethodHandler.kt`
- `platform_stubs/android/UsbMethodHandler.kt`

### 206.2 iOS
- `platform_stubs/ios/BleMethodHandler.swift`
- `platform_stubs/ios/UsbMethodHandler.swift`

### 206.3 macOS
- `platform_stubs/macos/BleMethodHandler.swift`
- `platform_stubs/macos/UsbMethodHandler.swift`
- `platform_stubs/macos/MethodChannelRegistration.swift`

### 206.4 意味
これらは実プロジェクトに自動統合される native コードではなく、Build ver.1 時点の native 側受け皿・契約の雛形である。

## 207. native contract ルール
### 207.1 BLE
- method channel: `meshtastic_ledger/ble_method`
- event channel: `meshtastic_ledger/ble_events`

### 207.2 USB
- method channel: `meshtastic_ledger/usb_method`
- event channel: `meshtastic_ledger/usb_events`

### 207.3 共通 method
- connect
- disconnect
- sendTextMessage
- readConfig
- writeConfig

### 207.4 共通 event
- connection
- message
- node_update
- ack

## 208. assets / seed 現況
### 208.1 config
- `assets/seeds/config_profiles.json`

### 208.2 dictionaries
- `assets/seeds/dictionaries/default_canned_messages.json`
- `assets/seeds/dictionaries/default_dictionary_set.json`
- `assets/seeds/dictionaries/default_region_prefixes.json`
- `assets/seeds/dictionaries/default_translation_templates.json`

### 208.3 drills
- `assets/seeds/drills/drill_earthquake_001.json`
- `assets/seeds/drills/drill_flood_001.json`

### 208.4 mock
- `assets/seeds/mock/channel_seed.json`
- `assets/seeds/mock/config_seed.json`
- `assets/seeds/mock/incident_seed.json`
- `assets/seeds/mock/map_package_seed.json`
- `assets/seeds/mock/message_seed.json`
- `assets/seeds/mock/node_seed.json`

## 209. Build ver.1 監査結果（このチャット全体反映）
### 209.1 仕様書とコードで整合している項目
- Flutter 本命
- macOS 開発前提
- Bluetooth / USB transport 抽象
- mock 初回起動方針
- Expert / Guided
- 190 bytes 管理
- Message / Incident / Node 分離
- RFL 分離
- long name prefix 補助
- export raw / plain / external
- settings read/write/verify
- training replay scaffold
- OSM / offline source scaffold

### 209.2 仕様書に対して Build ver.1 がまだ未完の項目
- 実 BLE transport
- 実 USB transport
- Device Ledger 本格 UI
- Canned Messages 本格 UI
- TTL / COR の完全運用
- external bridge template 本実装
- offline package bulk download
- Node / Device Ledger / Config snapshot 連動
- Dictionary 監査
- full Audit Ledger coverage

### 209.3 今後のコード修正ルール
- 仕様書を勝手に簡略化しない
- 仕様書を要約しない
- 既存の厚い仕様書を削らない
- 不足分のみ上積みする
- 整合性を取れという指示は、コードを仕様書へ合わせる意味で解釈する

## 210. 正本運用ルール（このチャットで確定）
### 210.1 正本
`meshtastic_ledger_current_spec_2026-04-02.md` を唯一の正本とする。

### 210.2 比較用ファイル
`-1`, `-2`, `-6`, `-7` などの比較用ファイルは参照用であり、正本ではない。

### 210.3 更新ルール
- 確定事項が出るたびに current を更新する
- 勝手な圧縮・要約は禁止
- 既存の厚い章を残したまま、不足分を追記する

## 211. このチャット全体から固定された重要事項
- ユーザーは Flutter 初学者
- 実装は原則こちらが担う
- ユーザーはファイルを受け取り Flutter にかける
- エラーと機器挙動はユーザーが返す
- 開発は macOS
- 実行対象は Android / iPhone / Windows / macOS / Linux
- 仕様書の要約は禁止
- 仕様書は開発の聖書
- プロトコル要約版 / 仕様書 / Build ver.1 の整合性が必須

## 212. Build ver.1 でユーザーが担当する作業
- ZIP を展開する
- `flutter pub get`
- `flutter run -d macos --dart-define=TRANSPORT_MODE=mock`
- ビルドエラーの返却
- ランタイムエラーの返却
- 実機接続結果の返却

## 213. Build ver.1 でこちらが担当する作業
- コード作成
- 差し替えファイル作成
- エラー原因解析
- 修正コード提示
- 仕様書との整合維持

## 214. 実機依存で最後に残るもの
- 実 BLE 接続
- 実 USB / serial / OTG 接続
- native permissions
- 実 Meshtastic packet / config 差異吸収
- exact 位置と RFL の運用確認

## 215. 完成版までの考え方
- こちらがコードを可能な限り本実装へ進める
- ユーザーが macOS でビルドして結果を返す
- 返却されたエラーをこちらが潰す
- この反復で完成版に寄せる

## 216. 本仕様書の扱い再確認
- 本仕様書は正本である
- 本仕様書は要約してはならない
- 本仕様書は削ってはならない
- 本仕様書は不足分を追記して育てる
- 本仕様書はプロトコルと Build ver.1 の間の唯一の基準である
