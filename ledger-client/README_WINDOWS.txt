Windows 起動手順
================

1. ZIP を右クリックして「すべて展開」を実行してください。
   圧縮フォルダの中から直接 run.py を開かないでください。

2. 展開後の meshtastic_python_ui_scaffold フォルダを開いてください。

3. 初回のみ install_windows.bat を実行して依存関係を入れてください。

4. その後は start_windows.bat で起動してください。

手動起動する場合:
  cd meshtastic_python_ui_scaffold
  py -m pip install -r requirements.txt
  py run.py
