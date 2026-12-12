"""Assemble an audit-friendly evidence index; the team brief is separately edited."""
import json
from pathlib import Path

import yaml

root = Path(__file__).resolve().parent
outline = yaml.safe_load((root / 'outline.yaml').read_text(encoding='utf-8'))
fields = yaml.safe_load((root / 'fields.yaml').read_text(encoding='utf-8'))['fields']
folder = root / outline['execution']['output_dir']
lines = ['# Карта свидетельств', '', 'Рабочее приложение к отчёту. Структурные заметки приведены на языке извлечения.', '']
for item in outline['items']:
    record = json.loads((folder / f'{item["slug"]}.json').read_text(encoding='utf-8'))
    lines.extend([f'## {record["name"]}', ''])
    for group in fields.values():
        for field in group:
            key = field['name']
            value = record.get(key)
            if key == 'name' or not value or key in record['uncertain'] or '[uncertain]' in str(value):
                continue
            if key == 'findings':
                for entry in value:
                    source = entry['source']
                    label = f'<{source}>' if source.startswith('https://') else source
                    lines.append(f'- {entry["finding"]} — {label}')
                lines.append('')
            else:
                lines.extend([f'**{key.replace("_", " ").capitalize()}:** {value}', ''])
(root / 'evidence.md').write_text('\n'.join(lines), encoding='utf-8')
