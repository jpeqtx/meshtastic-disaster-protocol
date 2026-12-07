from __future__ import annotations

import json
import zipfile
from datetime import datetime
from pathlib import Path

from app.version import APP_VERSION


class DeploymentPackService:
    def __init__(self, *, settings_state_getter, dictionary_service, training_service, db_schema_version_getter, settings_apply_callback=None) -> None:
        self.settings_state_getter = settings_state_getter
        self.dictionary_service = dictionary_service
        self.training_service = training_service
        self.db_schema_version_getter = db_schema_version_getter
        self.settings_apply_callback = settings_apply_callback

    def create_pack(self, output_path: Path) -> Path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        dictionary_entries = self.dictionary_service.list_entries('all')
        templates = self.dictionary_service.list_templates()
        canned = self.dictionary_service.list_canned_messages()
        scenarios = self.training_service.list_scenarios()
        manifest = {
            'created_at': datetime.now().isoformat(timespec='seconds'),
            'app_version': APP_VERSION,
            'db_schema_version': self.db_schema_version_getter(),
            'counts': {
                'dictionary_entries': len(dictionary_entries),
                'templates': len(templates),
                'canned_messages': len(canned),
                'drill_scenarios': len(scenarios),
            },
        }
        with zipfile.ZipFile(output_path, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr('manifest.json', json.dumps(manifest, ensure_ascii=False, indent=2))
            zf.writestr('settings_runtime.json', json.dumps(self.settings_state_getter(), ensure_ascii=False, indent=2))
            zf.writestr('dictionary_bundle.json', json.dumps({
                'dictionary_entries': dictionary_entries,
                'translation_templates': templates,
                'canned_messages': canned,
            }, ensure_ascii=False, indent=2))
            zf.writestr('drill_scenarios.json', json.dumps(scenarios, ensure_ascii=False, indent=2))
            zf.writestr('README.txt', 'Meshtastic Disaster Ops deployment pack\nContains runtime settings, dictionary bundle, drill scenarios, and manifest.\n')
        return output_path

    def load_pack(self, pack_path: Path) -> dict:
        with zipfile.ZipFile(pack_path, 'r') as zf:
            manifest = json.loads(zf.read('manifest.json').decode('utf-8'))
            settings_state = json.loads(zf.read('settings_runtime.json').decode('utf-8'))
            dictionary_bundle = json.loads(zf.read('dictionary_bundle.json').decode('utf-8'))
            drill_scenarios = json.loads(zf.read('drill_scenarios.json').decode('utf-8'))
        return {
            'manifest': manifest,
            'settings_runtime': settings_state,
            'dictionary_bundle': dictionary_bundle,
            'drill_scenarios': drill_scenarios,
        }

    def apply_pack(self, pack_path: Path) -> dict:
        payload = self.load_pack(pack_path)
        bundle = payload['dictionary_bundle']
        # dictionary service already exposes import_json(path); here import bundle directly through repository
        self.dictionary_service.repo.import_bundle(bundle)
        self.dictionary_service.changed.emit()
        self.training_service.import_scenarios(payload['drill_scenarios'])
        if callable(self.settings_apply_callback):
            self.settings_apply_callback(payload['settings_runtime'])
        return payload['manifest']
