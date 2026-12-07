from __future__ import annotations

from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class CodebookTab(QWidget):
    TYPE_LABELS = {
        'priority': '優先度・管理',
        'status': '状態',
        'action': '動作',
        'confidence': '確度',
        'category': '案件カテゴリ',
        'code': '事象・被害・防護',
        'rfl': 'RFL/安否',
        'contact': '連携先',
        'prefix': '地域・区画補助',
    }

    USAGE_MAP = {
        ('priority', 'SOS'): '命の危機・最優先。救命、閉じ込め、溺水、急変時に文頭へ置きます。',
        ('priority', 'EMG'): '緊急。火災、重傷、進行中災害、爆発時に文頭へ置きます。',
        ('priority', 'ALR'): '警戒・事前警報。危険接近や化学/放射線/津波の注意喚起に使います。',
        ('priority', 'SIT'): '状況報告。現況、被害概況、観測結果の共有に使います。',
        ('priority', 'ADM'): '管理。点呼、統制、チャネル管理、訓練、重複ID案内などに使います。',
        ('status', 'NEW'): '最初の登録。案件の第1報で使います。',
        ('status', 'ACK'): '受信・台帳反映済を示します。',
        ('status', 'WIP'): '担当割当済・進行中を示します。',
        ('status', 'HLD'): '条件待ち・確認待ちの保留状態を示します。',
        ('status', 'COR'): '前報修正。訂正報に使います。',
        ('status', 'CLO'): '終了・解除・閉鎖。完了報で使います。',
        ('status', 'NEG'): '当該事象なし・否定結果の通知に使います。',
        ('action', 'REQ'): '資源・出動・照会の要求に使います。',
        ('action', 'RPT'): '現況・変化・観測の報告に使います。',
        ('action', 'SEND'): '物資・人員等が出発済の共有に使います。',
        ('action', 'ARRV'): '現地到達の共有に使います。',
        ('action', 'EVQ'): '避難実施・避難誘導の共有に使います。',
        ('action', 'QSL'): '受信・了解・復唱完了の共有に使います。',
        ('action', 'CAL'): '外部機関への通報、出動要請、橋渡し要請に使います。',
        ('action', 'NIL'): '追加情報なし・異常なしの状況なし報告に使います。',
        ('confidence', 'CFM'): '初期フィルターの確実。直接目撃や公的発表で裏づけがあるとき。',
        ('confidence', 'PRB'): '初期フィルターのおそらく。複数証言一致など高い蓋然性。',
        ('confidence', 'UNC'): '初期フィルターの未確認。単発伝聞やSNS情報。',
        ('category', 'Q'): '地震案件のカテゴリ。案件IDの第2要素に使います。',
        ('category', 'T'): '津波案件のカテゴリ。案件IDの第2要素に使います。',
        ('category', 'P'): '豪雨・線状降水帯案件のカテゴリ。',
        ('category', 'F'): '洪水・河川氾濫案件のカテゴリ。',
        ('category', 'L'): '土砂案件のカテゴリ。',
        ('category', 'I'): '火災・爆発案件のカテゴリ。',
        ('category', 'N'): '原子力・放射線案件のカテゴリ。',
        ('category', 'C'): '化学案件のカテゴリ。',
        ('category', 'B'): '生物案件のカテゴリ。',
        ('category', 'K'): '山岳遭難案件のカテゴリ。',
        ('category', 'O'): '海洋遭難案件のカテゴリ。',
        ('category', 'R'): 'RFL/安否案件のカテゴリ。',
        ('code', 'COL'): '建物倒壊、構造損壊。救助要請や被害概況で使います。',
        ('code', 'TRP'): '閉じ込め。救助要請とセットで使います。',
        ('code', 'ISO'): '道路寸断等による孤立に使います。',
        ('code', 'BLK'): '道路や経路の閉塞に使います。',
        ('code', 'SINK'): '床上/床下浸水、冠水に使います。',
        ('code', 'DRK'): '停電に使います。',
        ('code', 'DRY'): '断水に使います。',
        ('code', 'OUT'): '通信断に使います。',
        ('code', 'BOOM'): '着弾・爆発の第一報に使います。',
        ('code', 'RAD'): '放射線量上昇や放出疑い時に使います。',
        ('code', 'CHEM'): '異臭、散布、刺激症状など化学災害疑いで使います。',
        ('code', 'BIO'): '集団発熱、異常感染など生物災害疑いで使います。',
        ('code', 'SEAL'): '屋内退避・密閉。窓閉鎖、換気停止に使います。',
        ('code', 'MASK'): '呼吸防護開始に使います。',
        ('code', 'LOST'): '山岳遭難で道迷い・行方不明に使います。',
        ('code', 'FALL'): '山岳遭難で滑落に使います。',
        ('code', 'RIDG'): '尾根など山岳の地形位置に使います。',
        ('code', 'GULLY'): '沢・ガリーなど山岳の地形位置に使います。',
        ('code', 'WHTO'): 'ホワイトアウト時に使います。',
        ('code', 'AVAL'): '雪崩危険に使います。',
        ('code', 'HYPOTH'): '低体温の共有に使います。',
        ('code', 'ALT'): '高度障害疑いに使います。',
        ('code', 'LZ'): 'ヘリ着陸可能地候補の共有に使います。',
        ('code', 'TH'): '登山口など基点共有に使います。',
        ('code', 'POB'): '海洋遭難で乗船人数に使います。',
        ('code', 'MOB'): '海洋遭難で落水に使います。',
        ('code', 'TAKW'): '浸水ありに使います。',
        ('code', 'ADRF'): '漂流中に使います。',
        ('code', 'CAPS'): '転覆疑いに使います。',
        ('code', 'GND'): '座礁に使います。',
        ('code', 'ENGF'): '機関故障・推進喪失に使います。',
        ('rfl', 'MISS'): '一般運用では属性のみで行方不明を共有します。',
        ('rfl', 'SAFE'): '本人確認・避難所確認の無事報告に使います。',
        ('rfl', 'FND'): '発見済み・所在確認に使います。',
        ('rfl', 'RCO'): '再確認・名簿照合に使います。',
        ('rfl', 'EYE'): '直接目撃情報に使います。',
        ('rfl', 'HRD'): '伝聞情報に使います。',
        ('contact', 'PFIRE'): '消防への公式連携・橋渡し先の明示に使います。',
        ('contact', 'PEMS'): '救急への連携・橋渡し先に使います。',
        ('contact', 'PCG'): '海上保安庁への連携に使います。',
        ('prefix', 'SEC-A'): 'GPS不可時の区画補助や現場識別に使います。',
    }

    EXAMPLE_MAP = {
        ('priority', 'SOS'): '[[SOS]] MAI-Q-20260329-1430 S01 NEW REQ: COL TRP 2PAX 1RED. B2 1438J',
        ('priority', 'EMG'): '[[EMG]] OSA-I-20260329-1940 S01 NEW RPT: FIRE MOV E. C3 1943J',
        ('priority', 'ALR'): '[[ALR]] FKS-N-20260329-0910 S01 NEW RPT: RAD ALR SEAL. C3 0912J',
        ('priority', 'SIT'): '[[SIT]] KOB-L-20260329-1500 S01 NEW RPT: ROD BLK BY LND. C3 1505J',
        ('priority', 'ADM'): '[[ADM]] DUP-Q-20260407-1812 S01 NEW RPT: DUP ID FUK-P-20260407-1800. USE CANONICAL FUK-P-20260407-1800-A. C3 1812J',
        ('status', 'NEW'): '[[SIT]] KOB-L-20260329-1500 S01 NEW RPT: ROD BLK BY LND. C3 1505J',
        ('status', 'ACK'): '[[ADM]] MAI-Q-20260329-1430 S02 ACK QSL: RCV BY NETCTL. CFM 1440J',
        ('status', 'WIP'): '[[SOS]] MAI-Q-20260329-1430 S03 WIP SEND: RESC TEAM MOV. CFM 1446J',
        ('status', 'HLD'): '[[SIT]] KOB-L-20260329-1500 S02 HLD RPT: ROAD CHECK PEND. PRB 1510J',
        ('status', 'COR'): '[[SIT]] KOB-L-20260329-1500 S03 COR RPT: ROD BLK BY LND NORTH. CFM 1516J',
        ('status', 'CLO'): '[[ADM]] MAI-Q-20260329-1430 S05 CLO RPT: RESC DONE. CFM 1525J',
        ('action', 'REQ'): '[[SOS]] MAI-Q-20260329-1430 S01 NEW REQ: COL TRP 2PAX 1RED. B2 1438J',
        ('action', 'RPT'): '[[SIT]] KOB-L-20260329-1500 S01 NEW RPT: ROD BLK BY LND. C3 1505J',
        ('action', 'SEND'): '[[ADM]] KOB-G-20260329-1600 S02 WIP SEND: WAT FOO MOV. CFM 1607J',
        ('action', 'ARRV'): '[[ADM]] KOB-G-20260329-1600 S03 WIP ARRV: WAT FOO EVQ-01. CFM 1622J',
        ('action', 'EVQ'): '[[ALR]] OSA-T-20260329-1010 S01 NEW EVQ: COAST SEC-C. CFM 1012J',
        ('action', 'QSL'): '[[ADM]] KOB-L-20260329-1500 S02 ACK QSL: RCVD ROAD BLOCK. CFM 1507J',
        ('action', 'CAL'): '[[ADM]] KOB-O-20260708-0635 S02 WIP CAL: PCG. CFM 0640J',
        ('confidence', 'CFM'): '[[SIT]] KOB-L-20260329-1500 S01 NEW RPT: ROD BLK BY LND. CFM 1505J',
        ('confidence', 'PRB'): '[[SIT]] HAK-K-20260420-1510 S02 WIP RPT: AVAL RISK. PRB 1518J',
        ('confidence', 'UNC'): '[[SIT]] OSA-S-20260401-2000 S01 NEW RPT: BOOM HEARD NW. UNC 2003J',
        ('category', 'Q'): '[[SOS]] MAI-Q-20260329-1430 S01 NEW REQ: COL TRP 2PAX 1RED. B2 1438J',
        ('category', 'T'): '[[ALR]] OSA-T-20260329-1010 S01 NEW RPT: EVQ COAST NOW. CFM 1012J',
        ('category', 'P'): '[[ALR]] FUK-P-20260407-1800 S01 NEW RPT: RAIN BAND STAY HIGH. CFM 1802J',
        ('category', 'F'): '[[SIT]] KOB-F-20260329-1510 S02 WIP RPT: ROD BLK BY FLD. C3 1515J',
        ('category', 'L'): '[[SIT]] KOB-L-20260329-1500 S01 NEW RPT: ROD BLK BY LND. C3 1505J',
        ('category', 'I'): '[[EMG]] OSA-I-20260329-1940 S01 NEW RPT: FIRE MOV E. C3 1943J',
        ('category', 'N'): '[[ALR]] FKS-N-20260329-0910 S01 NEW RPT: RAD ALR SEAL. C3 0912J',
        ('category', 'C'): '[[ALR]] NGO-C-20260402-1130 S01 NEW RPT: CHEM ODR MASK. PRB 1132J',
        ('category', 'B'): '[[ALR]] TKO-B-20260403-0845 S01 NEW RPT: BIO FEV CLU ISO. PRB 0848J',
        ('category', 'K'): '[[SOS]] HAK-K-20260420-1510 S01 NEW REQ: LOST 2PAX LAST RIDG-3. PRB 1514J',
        ('category', 'O'): '[[SOS]] KOB-O-20260708-0635 S01 NEW REQ: TAKW ADRF 3PAX 1CHILD. CFM 0638J',
        ('category', 'R'): '[[ADM]] RFL-MAI-20260329-001 S03 NEW RPT: MISS M70 LAST SEC-B 1410J. C3 1519J',
        ('code', 'COL'): '[[SOS]] MAI-Q-20260329-1430 S01 NEW REQ: COL TRP 2PAX 1RED. B2 1438J',
        ('code', 'TRP'): '[[SOS]] MAI-Q-20260329-1430 S01 NEW REQ: TRP 1RED. B2 1438J',
        ('code', 'ISO'): '[[SIT]] SEN-F-20260401-0700 S01 NEW RPT: ISO VLG. PRB 0704J',
        ('code', 'BLK'): '[[SIT]] KOB-L-20260329-1500 S01 NEW RPT: ROD BLK BY LND. C3 1505J',
        ('code', 'SINK'): '[[SIT]] SEN-F-20260401-0700 S02 WIP RPT: SINK 2F. CFM 0710J',
        ('code', 'DRK'): '[[SIT]] FKS-U-20260402-0500 S01 NEW RPT: PWR DRK. CFM 0505J',
        ('code', 'DRY'): '[[SIT]] FKS-U-20260402-0500 S02 WIP RPT: WTR DRY. CFM 0510J',
        ('code', 'OUT'): '[[SIT]] FKS-U-20260402-0500 S03 WIP RPT: NET OUT. PRB 0515J',
        ('code', 'BOOM'): '[[EMG]] OSA-S-20260401-2000 S01 NEW RPT: BOOM HEARD NW. UNC 2003J',
        ('code', 'RAD'): '[[ALR]] FKS-N-20260329-0910 S01 NEW RPT: RAD ALR SEAL. C3 0912J',
        ('code', 'CHEM'): '[[ALR]] NGO-C-20260402-1130 S01 NEW RPT: CHEM ODR MASK. PRB 1132J',
        ('code', 'BIO'): '[[ALR]] TKO-B-20260403-0845 S01 NEW RPT: BIO FEV CLU ISO. PRB 0848J',
        ('code', 'SEAL'): '[[ALR]] FKS-N-20260329-0910 S01 NEW RPT: RAD ALR SEAL. C3 0912J',
        ('code', 'MASK'): '[[ALR]] NGO-C-20260402-1130 S01 NEW RPT: CHEM ODR MASK. PRB 1132J',
        ('code', 'LOST'): '[[SOS]] HAK-K-20260420-1510 S01 NEW REQ: LOST 2PAX. PRB 1514J',
        ('code', 'FALL'): '[[EMG]] HAK-K-20260420-1510 S02 NEW RPT: 1PAX FALL. CFM 1517J',
        ('code', 'CLIF'): '[[SIT]] HAK-K-20260420-1510 S03 WIP RPT: CLIF WEST. CFM 1520J',
        ('code', 'RIDG'): '[[SIT]] HAK-K-20260420-1510 S04 WIP RPT: LAST RIDG-3. PRB 1523J',
        ('code', 'GULLY'): '[[SIT]] HAK-K-20260420-1510 S05 WIP RPT: GULLY NORTH. PRB 1526J',
        ('code', 'WHTO'): '[[EMG]] HAK-K-20260420-1510 S06 WIP RPT: MOVE NIL WHTO. CFM 1530J',
        ('code', 'AVAL'): '[[ALR]] HAK-K-20260420-1510 S07 WIP RPT: AVAL RISK. PRB 1534J',
        ('code', 'HYPOTH'): '[[SOS]] HAK-K-20260420-1510 S08 WIP REQ: 1RED HYPOTH. CFM 1538J',
        ('code', 'ALT'): '[[SIT]] HAK-K-20260420-1510 S09 WIP RPT: ALT PRB. PRB 1542J',
        ('code', 'LZ'): '[[ADM]] HAK-K-20260420-1510 S10 WIP RPT: LZ PRB. PRB 1548J',
        ('code', 'TH'): '[[SIT]] HAK-K-20260420-1510 S11 WIP RPT: TH SOUTH. CFM 1552J',
        ('code', 'POB'): '[[SOS]] KOB-O-20260708-0635 S01 NEW REQ: 3POB TAKW ADRF. CFM 0638J',
        ('code', 'MOB'): '[[EMG]] KOB-O-20260708-0635 S02 WIP RPT: MOB 1. CFM 0640J',
        ('code', 'TAKW'): '[[SOS]] KOB-O-20260708-0635 S01 NEW REQ: TAKW ADRF 3PAX 1CHILD. CFM 0638J',
        ('code', 'ADRF'): '[[SOS]] KOB-O-20260708-0635 S01 NEW REQ: TAKW ADRF 3PAX 1CHILD. CFM 0638J',
        ('code', 'CAPS'): '[[EMG]] KOB-O-20260708-0635 S03 WIP RPT: CAPS PRB. PRB 0643J',
        ('code', 'GND'): '[[EMG]] KOB-O-20260708-0635 S04 WIP RPT: GND. CFM 0646J',
        ('code', 'ENGF'): '[[SIT]] KOB-O-20260708-0635 S05 WIP RPT: ENGF. CFM 0649J',
        ('rfl', 'MISS'): '[[ADM]] RFL-MAI-20260329-001 S03 NEW RPT: MISS M70 LAST SEC-B 1410J. C3 1519J',
        ('rfl', 'SAFE'): '[[ADM]] RFL-MAI-20260329-001 S04 WIP RPT: SAFE EVQ-01. CFM 1525J',
        ('rfl', 'FND'): '[[ADM]] RFL-MAI-20260329-001 S05 WIP RPT: FND HSP-02. CFM 1530J',
        ('rfl', 'RCO'): '[[ADM]] RFL-MAI-20260329-001 S06 WIP RPT: RCO LIST-03. PRB 1535J',
        ('rfl', 'EYE'): '[[ADM]] RFL-MAI-20260329-001 S07 WIP RPT: EYE 1410J. CFM 1540J',
        ('rfl', 'HRD'): '[[ADM]] RFL-MAI-20260329-001 S08 WIP RPT: HRD ONLY. UNC 1545J',
        ('contact', 'PFIRE'): '[[ADM]] MAI-Q-20260329-1430 S04 WIP CAL: PFIRE. CFM 1450J',
        ('contact', 'PEMS'): '[[ADM]] MAI-M-20260329-1440 S01 NEW CAL: PEMS. CFM 1442J',
        ('contact', 'PCG'): '[[ADM]] KOB-O-20260708-0635 S02 WIP CAL: PCG. CFM 0640J',
        ('prefix', 'SEC-A'): '[[SIT]] MAI-Q-20260329-1430 S02 WIP RPT: SEC-A COL TRP. C3 1442J',
    }

    def __init__(self, dictionary_service, translation_service) -> None:
        super().__init__()
        self.dictionary_service = dictionary_service
        self.translation_service = translation_service
        self._rows = []

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(14)

        filter_box = QGroupBox('コードブック')
        filter_layout = QHBoxLayout(filter_box)
        self.type_combo = QComboBox()
        self.type_combo.addItems(['all', 'priority', 'status', 'action', 'confidence', 'category', 'code', 'rfl', 'contact', 'prefix'])
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText('code / 意味 / 説明')
        self.type_combo.currentIndexChanged.connect(self.refresh)
        self.search_edit.textChanged.connect(self.refresh)
        filter_layout.addWidget(QLabel('種別'))
        filter_layout.addWidget(self.type_combo)
        filter_layout.addWidget(QLabel('検索'))
        filter_layout.addWidget(self.search_edit, 1)
        root.addWidget(filter_box)

        self.status_label = QLabel('読込中...')
        root.addWidget(self.status_label)

        splitter = QSplitter()
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(['区分', 'コード', '意味'])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._show_selected)
        self.empty_label = QLabel('コードブック項目なし')
        left_wrap = QWidget()
        left_wrap_layout = QVBoxLayout(left_wrap)
        left_wrap_layout.setContentsMargins(0, 0, 0, 0)
        left_wrap_layout.addWidget(self.table)
        left_wrap_layout.addWidget(self.empty_label)
        splitter.addWidget(left_wrap)

        detail_box = QGroupBox('詳細')
        detail_layout = QVBoxLayout(detail_box)
        self.detail = QTextEdit()
        self.detail.setReadOnly(True)
        self.detail.setMinimumWidth(360)
        detail_layout.addWidget(self.detail)
        splitter.addWidget(detail_box)
        splitter.setSizes([420, 640])
        root.addWidget(splitter, 1)

        self.dictionary_service.changed.connect(self.refresh)
        self.refresh()

    def _type_label(self, entry_type: str) -> str:
        return self.TYPE_LABELS.get(entry_type, entry_type)

    def _usage_text(self, entry_type: str, code: str, description: str = '') -> str:
        code = (code or '').upper()
        specific = self.USAGE_MAP.get((entry_type, code))
        if specific:
            return specific
        generic = {
            'priority': '文頭の [[...]] に置き、報の優先度を示します。',
            'status': 'incident_id と seq の後ろに置き、案件の状態を示します。',
            'action': 'status の後ろに置き、要請・報告・到着などの動作を示します。',
            'confidence': '本文末尾、報告時刻の直前に置き、確度を示します。',
            'category': 'incident_id の第2要素に使う案件カテゴリです。',
            'prefix': 'body や地域識別の補助に使います。',
            'contact': 'body 内で連携先や外部機関を示します。',
            'rfl': 'body 内で RFL / 安否関連の状態を示します。',
        }.get(entry_type, 'body 内で空白区切りコードとして使います。')
        return f'{generic} {description}'.strip()

    def _example_raw(self, entry_type: str, code: str) -> str:
        code = (code or '').upper()
        specific = self.EXAMPLE_MAP.get((entry_type, code))
        if specific:
            return specific
        if entry_type == 'priority':
            return f'[[{code}]] EXM-Q-20260409-0900 S01 NEW RPT: COL 2PAX C3 0905J'
        if entry_type == 'status':
            return f'[[SIT]] EXM-Q-20260409-0900 S01 {code} RPT: COL 2PAX C3 0905J'
        if entry_type == 'action':
            return f'[[SIT]] EXM-Q-20260409-0900 S01 NEW {code}: COL 2PAX C3 0905J'
        if entry_type == 'confidence':
            return f'[[SIT]] EXM-Q-20260409-0900 S01 NEW RPT: COL 2PAX {code} 0905J'
        if entry_type == 'category':
            return f'[[SIT]] EXM-{code}-20260409-0900 S01 NEW RPT: COL 2PAX C3 0905J'
        if entry_type == 'rfl':
            return f'[[ADM]] RFL-EXM-20260409-001 S01 NEW RPT: {code}. C3 0905J'
        return f'[[SIT]] EXM-Q-20260409-0900 S01 NEW RPT: {code}. C3 0905J'

    def _example_plain(self, entry_type: str, code: str) -> str:
        raw = self._example_raw(entry_type, code)
        return self.translation_service.compose_plain(raw)

    def refresh(self) -> None:
        self.status_label.setText('読込中...')
        try:
            rows = self.dictionary_service.list_entries(self.type_combo.currentText(), text=self.search_edit.text().strip())
        except Exception as exc:
            self._rows = []
            self.table.setRowCount(0)
            self.empty_label.setVisible(False)
            self.detail.setPlainText('読込失敗')
            self.status_label.setText(f'読込失敗: {exc}')
            return
        self._rows = rows
        self.table.setRowCount(len(rows))
        for row, item in enumerate(rows):
            values = [
                self._type_label(item['entry_type']),
                item['code'],
                item['label'],
            ]
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))
        self.empty_label.setVisible(not rows)
        if rows:
            self.table.selectRow(0)
            self.table.setCurrentCell(0, 0)
            self._show_selected()
            self.status_label.setText(f'読込件数: {len(rows)}')
        else:
            self.detail.setPlainText('コードブック項目なし')
            self.status_label.setText('コードブック項目なし')

    def _show_selected(self) -> None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self._rows):
            self.detail.clear()
            return
        item = self._rows[row]
        usage = self._usage_text(item['entry_type'], item['code'], item.get('description', '') or '')
        raw_example = self._example_raw(item['entry_type'], item['code'])
        plain_example = self._example_plain(item['entry_type'], item['code'])
        lines = [
            f"区分      : {self._type_label(item['entry_type'])}",
            f"コード    : {item['code']}",
            f"意味      : {item['label']}",
            f"説明      : {item.get('description', '')}",
            '',
            '[用法]',
            usage,
            '',
            '[用例]',
            raw_example,
            '',
            '[平文化例]',
            plain_example,
        ]
        self.detail.setPlainText('\n'.join(lines))
