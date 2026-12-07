from __future__ import annotations

import json
import shutil
import zipfile
from datetime import datetime
from pathlib import Path


class BackupService:
    def __init__(self, *, db_path: Path, settings_path: Path) -> None:
        self.db_path = Path(db_path)
        self.settings_path = Path(settings_path)

    def create_backup(self, output_path: Path) -> Path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        manifest = {
            'created_at': datetime.now().isoformat(timespec='seconds'),
            'files': {
                'db': self.db_path.name if self.db_path.exists() else '',
                'settings': self.settings_path.name if self.settings_path.exists() else '',
            },
        }
        with zipfile.ZipFile(output_path, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr('manifest.json', json.dumps(manifest, ensure_ascii=False, indent=2))
            if self.db_path.exists():
                zf.write(self.db_path, arcname='ledger.sqlite3')
            if self.settings_path.exists():
                zf.write(self.settings_path, arcname='settings.json')
        return output_path

    def restore_backup(self, archive_path: Path) -> dict:
        archive_path = Path(archive_path)
        result = {'db_restored': False, 'settings_restored': False}
        with zipfile.ZipFile(archive_path, 'r') as zf:
            if 'ledger.sqlite3' in zf.namelist():
                self.db_path.parent.mkdir(parents=True, exist_ok=True)
                with zf.open('ledger.sqlite3') as src, self.db_path.open('wb') as dst:
                    shutil.copyfileobj(src, dst)
                result['db_restored'] = True
            if 'settings.json' in zf.namelist():
                self.settings_path.parent.mkdir(parents=True, exist_ok=True)
                with zf.open('settings.json') as src, self.settings_path.open('wb') as dst:
                    shutil.copyfileobj(src, dst)
                result['settings_restored'] = True
            if 'manifest.json' in zf.namelist():
                result['manifest'] = json.loads(zf.read('manifest.json').decode('utf-8'))
        return result
