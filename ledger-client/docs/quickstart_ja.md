# Meshtastic 災害運用クライアント クイックスタート

## 1. 起動直後に見る場所
- 台帳
- 短報/橋渡し
- RFL
- 監査

## 2. 最初に行うこと
1. 設定 → 運用者IDを設定
2. 設定 → オフライン健全性を確認
3. 設定 → DB健全性確認を実行
4. 接続で Meshtastic 端末へ接続
5. 台帳を開いて現在案件を確認

## 3. 短報の基本
- 新規案件は incident_id を確認して起票
- duplicate 検出時は「ID変更を送信しますか？」を確認
- 外部へは plain / external preview を確認してから共有

## 4. RFL の基本
- public と private を分ける
- 管理モード以外では private を扱わない
- public summary を優先する

## 5. 訓練の基本
- 訓練タブで scenario を選択
- step / autoplay / inject を使用
- expected outcomes と after action を確認

## 6. 保全
- 設定 → 台帳バックアップ
- 設定 → 配備パック出力
- 設定 → 監査パック出力
- 設定 → 運用前点検レポート出力

## 7. 注意
- 外部共有前に private 情報が混入していないか確認する
- RFL inquiry export は管理モードでのみ実施する
- 更新前に必ずバックアップを取る
