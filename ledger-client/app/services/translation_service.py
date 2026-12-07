from __future__ import annotations

import re

from app.features.short_report.constants import CATEGORY_CODES
from app.features.short_report.parser import parse_short_report
from app.storage import DatabaseManager


class TranslationService:
    TRIAGE_LABELS = {
        'RED': '重症',
        'YLW': '中等症',
        'GRN': '軽症',
        'BLK': '死亡・心肺停止',
    }
    DIRECTION_LABELS = {
        'N': '北', 'S': '南', 'E': '東', 'W': '西',
        'NE': '北東', 'NW': '北西', 'SE': '南東', 'SW': '南西',
    }

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def _get_template(self, template_type: str, audience: str) -> str | None:
        with self.db.connect() as conn:
            row = conn.execute(
                'SELECT body_template FROM translation_templates WHERE template_type = ? AND audience = ? AND is_enabled = 1 ORDER BY template_id ASC LIMIT 1',
                (template_type, audience),
            ).fetchone()
        return str(row['body_template']) if row else None

    def _dictionary_map(self) -> dict[str, dict]:
        with self.db.connect() as conn:
            rows = conn.execute(
                'SELECT entry_type, code, label, description FROM dictionary_entries WHERE is_enabled = 1 ORDER BY sort_order ASC, code ASC'
            ).fetchall()
        mapping: dict[str, dict] = {}
        for row in rows:
            mapping[str(row['code']).upper()] = {
                'entry_type': str(row['entry_type']),
                'label': str(row['label']),
                'description': str(row['description'] or ''),
            }
        return mapping

    def compose_plain(self, raw_text: str) -> str:
        payload = parse_short_report(raw_text)
        if not payload:
            return raw_text
        template = self._get_template('plain', 'internal') or '{timestamp} {incident_id} / {priority_label} / {category_label} / {seq} / {status_label}・{action_label} / {body_human} / 人数: {people} / 評価: {confidence_label}'
        return self._fill_template(template, payload, audience='internal')

    def compose_external(self, raw_text: str, audience: str) -> str:
        payload = parse_short_report(raw_text)
        if not payload:
            return raw_text
        template = self._get_template('external', audience)
        if not template:
            template = '{timestamp}、{area}エリア案件 {incident_id}。優先度 {priority_label}。内容: {body_human}。人数・属性: {people}。必要支援: {need}。危険継続性: {danger}。情報源評価: {source_eval}。'
        rendered = self._fill_template(template, payload, audience=audience)
        return self._redact_external(rendered)

    def _fill_template(self, template: str, payload: dict, audience: str = '') -> str:
        dictionary = self._dictionary_map()
        timestamp = self._format_timestamp(payload.get('incident_id', ''), payload.get('report_time', ''))
        category = payload.get('category', '')
        body = payload.get('body', '')
        mapping = {
            '{timestamp}': timestamp,
            '{area}': payload.get('area', ''),
            '{incident_id}': payload.get('incident_id', ''),
            '{seq}': payload.get('seq', ''),
            '{status}': payload.get('status', ''),
            '{status_label}': self._label_for(payload.get('status', ''), dictionary),
            '{action}': payload.get('action', ''),
            '{action_label}': self._label_for(payload.get('action', ''), dictionary),
            '{priority}': payload.get('priority', ''),
            '{priority_label}': self._label_for(payload.get('priority', ''), dictionary),
            '{category}': category,
            '{category_label}': self._label_for(category, dictionary, fallback=CATEGORY_CODES.get(category, category)),
            '{body}': body,
            '{body_human}': self._translate_body(body, dictionary),
            '{confidence}': payload.get('confidence', ''),
            '{confidence_label}': self._label_for(payload.get('confidence', ''), dictionary),
            '{report_time}': payload.get('report_time', ''),
            '{what}': self._translate_body(body, dictionary),
            '{people}': self._people_hint(body),
            '{danger}': self._danger_hint(payload.get('status', ''), body),
            '{need}': self._need_hint(payload.get('action', ''), body, audience),
            '{source_eval}': self._source_eval(payload.get('confidence', '')),
        }
        for src, dst in mapping.items():
            template = template.replace(src, dst)
        legacy = {
            '[場所]': payload.get('area', ''),
            '[時刻]': timestamp,
            '[何が起きているか]': mapping['{body_human}'],
            '[人数]': mapping['{people}'],
            '[危険の継続性]': mapping['{danger}'],
            '[必要な支援]': mapping['{need}'],
            '[情報源評価]': mapping['{source_eval}'],
            'YYYY/MM/DD hh:mm': timestamp,
        }
        for src, dst in legacy.items():
            template = template.replace(src, dst)
        return re.sub(r'\s+', ' ', template).replace(' 。', '。').strip()

    def _label_for(self, code: str, dictionary: dict[str, dict], fallback: str | None = None) -> str:
        if not code:
            return fallback or ''
        row = dictionary.get(code.upper())
        if row:
            return row['label']
        return fallback if fallback is not None else code

    @staticmethod
    def _format_timestamp(incident_id: str, report_time: str) -> str:
        try:
            parts = incident_id.split('-')
            date_token = parts[2]
            hhmm = report_time.replace('J', '')
            return f"{date_token[0:4]}/{date_token[4:6]}/{date_token[6:8]} {hhmm[0:2]}:{hhmm[2:4]}"
        except Exception:
            return report_time

    def _translate_body(self, body: str, dictionary: dict[str, dict]) -> str:
        cleaned = body.replace('.', ' ').replace(',', ' ').replace(':', ' ').replace(';', ' ')
        tokens = [tok for tok in cleaned.split() if tok]
        parts: list[str] = []
        for token in tokens:
            upper = token.upper()
            if re.fullmatch(r'\d+PAX', upper):
                parts.append(f"{upper[:-3]}名")
                continue
            if re.fullmatch(r'\d+POB', upper):
                parts.append(f"乗船者{upper[:-3]}人")
                continue
            m = re.fullmatch(r'(\d+)(RED|YLW|GRN|BLK)', upper)
            if m:
                n, code = m.groups()
                parts.append(f"{self.TRIAGE_LABELS[code]}{n}名")
                continue
            if re.fullmatch(r'\d{4}J', upper):
                parts.append(f"{upper[:2]}:{upper[2:4]}J")
                continue
            if upper in self.DIRECTION_LABELS:
                parts.append(self.DIRECTION_LABELS[upper])
                continue
            row = dictionary.get(upper)
            if row:
                parts.append(row['label'])
                continue
            parts.append(token)
        return ' '.join(parts).strip() or body

    def _people_hint(self, body: str) -> str:
        upper = body.upper()
        items: list[str] = []
        pax = re.findall(r'(\d+)PAX', upper)
        if pax:
            items.append('、'.join(f'{n}名' for n in pax))
        pob = re.findall(r'(\d+)POB', upper)
        if pob:
            items.append('、'.join(f'乗船者{n}人' for n in pob))
        triage_parts = []
        for code, label in self.TRIAGE_LABELS.items():
            for n in re.findall(rf'(\d+){code}', upper):
                triage_parts.append(f'{label}{n}名')
        if triage_parts:
            items.append('、'.join(triage_parts))
        return ' / '.join(items) if items else '人数・属性不詳'

    def _danger_hint(self, status: str, body: str) -> str:
        upper = body.upper()
        if status == 'CLO':
            return '完了・解除報。危険継続情報なし'
        danger_codes = ['FIRE', 'RAD', 'CHEM', 'BIO', 'BOOM', 'COL', 'TRP', 'CAPS', 'MOB', 'AVAL', 'WHTO']
        found = [code for code in danger_codes if code in upper]
        if found:
            return '危険継続の可能性あり（' + ' / '.join(found) + '）'
        return '危険継続の可能性あり'

    def _need_hint(self, action: str, body: str, audience: str) -> str:
        upper = body.upper()
        audience = audience or ''
        needs: list[str] = []
        if action == 'REQ':
            needs.append('支援要請あり')
        if any(code in upper for code in ['TRP', 'COL', 'FIRE', 'MOB', 'MISS']):
            needs.append('救助対応')
        if any(code in upper for code in ['RED', 'YLW', 'MED', 'OXY', 'HYPOTH', 'ALT']):
            needs.append('医療対応')
        if any(code in upper for code in ['EVQ', 'SEAL', 'RAD', 'CHEM', 'BIO']):
            needs.append('防護・避難誘導')
        if any(code in upper for code in ['WAT', 'FOO', 'BAT', 'GAS', 'PWR', 'DRK', 'DRY']):
            needs.append('物資・ライフライン対応')
        if '消防' in audience and '消防確認' not in needs:
            needs.append('消防確認')
        if '医療' in audience and '医療確認' not in needs:
            needs.append('医療確認')
        if not needs:
            return '継続監視'
        return ' / '.join(dict.fromkeys(needs))

    def _source_eval(self, confidence: str) -> str:
        if confidence in {'CFM', 'A1', 'A2', 'B2'}:
            return '高め'
        if confidence in {'PRB', 'B3', 'C3'}:
            return '中程度'
        if confidence in {'UNC', 'D4', 'E4', 'E5'}:
            return '未確認または低め'
        return confidence


    @staticmethod
    def _redact_external(text: str) -> str:
        text = re.sub(r'@[A-Za-z0-9_.-]+', '[REDACTED]', text)
        text = re.sub(r'\d{2,4}-\d{2,4}-\d{3,4}', '[REDACTED]', text)
        text = re.sub(r'\d{7,}', '[REDACTED]', text)
        return text
