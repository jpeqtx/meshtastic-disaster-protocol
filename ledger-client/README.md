# Meshtastic Python UI Scaffold

PySide6 日本語UI付きの Meshtastic デスクトップクライアント骨格です。

## 含むもの

- Serial / TCP / BLE 接続UI
- BLE 自動検出
- Meshtastic 受信イベント購読
- ノード一覧表示 / 検索 / 詳細表示 / DM選択
- メッセージ送受信UI
- 地図表示（位置情報付きノード）
- ログ表示 / フィルタ / 検索 / 保存 / コピー
- 接続先とUI状態の保存
- MQTT 設定タブ / 接続 / Subscribe / Publish test
- LoRa 設定プレースホルダと保存基盤
- `--mock` 起動による実機なしテスト
- 最小テスト

## インストール

```bash
python -m pip install -r requirements.txt
```

## 起動

```bash
python run.py
```

## モックモード

```bash
python run.py --mock
```

## テスト

```bash
python -m unittest discover -s tests -v
```
