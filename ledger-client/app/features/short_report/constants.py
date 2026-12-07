from __future__ import annotations

PRIORITY_CODES = ['SOS', 'EMG', 'ALR', 'SIT', 'ADM']
STATUS_CODES = ['NEW', 'ACK', 'WIP', 'HLD', 'COR', 'CLO', 'NEG']
ACTION_CODES = ['REQ', 'RPT', 'SEND', 'ARRV', 'EVQ', 'QSL', 'CAL', 'NIL']
CONFIDENCE_CODES = ['CFM', 'PRB', 'UNC', 'A1', 'B2', 'C3', 'D4', 'E5']

CATEGORY_CODES = {
    'Q': '地震',
    'T': '津波',
    'P': '豪雨',
    'Y': '台風',
    'F': '洪水',
    'L': '土砂',
    'I': '火災',
    'V': '火山',
    'W': '雪寒',
    'H': '暑熱',
    'M': '医療',
    'N': '原子力',
    'C': '化学',
    'B': '生物',
    'U': 'インフラ',
    'G': '物資',
    'S': '治安/武力',
    'K': '山岳遭難',
    'O': '海洋遭難',
    'R': 'RFL/安否',
}
