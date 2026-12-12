#!/usr/bin/env python3
"""Build report.md from the edited Russian narrative and schema-checked source cards."""
from pathlib import Path
import json
from collections.abc import Mapping

import yaml

ROOT = Path(__file__).resolve().parent
BODY = ROOT / 'support' / 'report_body.md'
OUTPUT = ROOT / 'report.md'
ALIASES = [
    ('basic_info', 'Basic Info'),
    ('technical_features', 'technical_characteristics', 'Technical Features'),
    ('performance_metrics', 'performance', 'Performance Metrics'),
    ('milestone_significance', 'milestones', 'Milestone Significance'),
    ('business_info', 'commercial_info', 'Business Info'),
    ('competition_ecosystem', 'competition', 'Competition & Ecosystem', 'Competition Ecosystem'),
    ('history', 'History'),
    ('market_positioning', 'market', 'Market Positioning'),
]
NAMES = {
    'id': 'Идентификатор', 'name': 'Объект', 'stream': 'Направление',
    'scope': 'Контекст и выборка', 'design': 'Дизайн', 'comparator': 'База сравнения',
    'findings': 'Что обнаружено', 'provenance': 'Происхождение данных',
    'status': 'Стадия и доступ', 'applicability': 'Применимость', 'limitations': 'Ограничения',
    'evidence_decision': 'Вывод для защиты', 'sources': 'Источники и точные места',
}
GROUPS = {
    'passport': 'Паспорт и правила', 'A': 'А. Аналоги', 'B': 'Б. Масштаб и экономика',
    'C': 'В. Научные основания', 'tech': 'Технические кандидаты',
}
IGNORE = {'_source_file', 'uncertain'}


def load_yaml(path):
    return yaml.safe_load(path.read_text(encoding='utf-8'))


def category_aliases(cat):
    return next((a for a in ALIASES if cat in a), (cat,))


def get_value(record, field, category=None):
    if field in record:
        return record[field]
    for key in category_aliases(category) if category else ():
        value = record.get(key)
        if isinstance(value, Mapping) and field in value:
            return value[field]
    for value in record.values():
        if isinstance(value, Mapping):
            v = get_value(value, field)
            if v is not None:
                return v
    return None


def is_known(value):
    if value is None or value == '' or value == [] or value == {}:
        return False
    if isinstance(value, str):
        return '[uncertain]' not in value.lower()
    return True


def format_value(value):
    if isinstance(value, Mapping):
        return '; '.join(f'{k}: {format_value(v)}' for k, v in value.items() if is_known(v))
    if isinstance(value, list):
        values = [format_value(v) for v in value if is_known(v)]
        return ('<br>\n' if len(values) > 3 or any(isinstance(v, Mapping) for v in value) else ', ').join(values)
    return str(value)


def extras(record, declared, categories):
    definitions = set(declared) | IGNORE
    aliases = {a for cat in categories for a in category_aliases(cat)}
    for key, value in record.items():
        if key in aliases and isinstance(value, Mapping):
            yield from extras(value, declared, ())
        elif key not in definitions:
            yield key, value


def render_sources(items):
    if not isinstance(items, list):
        return [format_value(items)]
    return [f'- [{x["title"]}](<{x["url"]}>) — {x["locator"]}' if x.get('url') else
            f'- {x["title"]} — {x["locator"]}' for x in items if isinstance(x, Mapping)
            and is_known(x.get('title')) and is_known(x.get('locator')) and '[uncertain]' not in str(x).lower()]


def main():
    outline = load_yaml(ROOT / 'outline.yaml')
    defs = load_yaml(ROOT / 'fields.yaml')['fields']
    definitions = [(f['name'], category) for category, fields in defs.items() for f in fields]
    declared = {name for name, _ in definitions}
    result_dir = ROOT / outline['execution']['output_dir']
    ids = [row['id'] for row in outline['items']]
    expected_paths = {i: result_dir / outline['execution']['file_pattern'].format(id=i) for i in ids}
    actual_paths = set(result_dir.glob('*.json'))
    if not ids or len(ids) != len(set(ids)) or actual_paths != set(expected_paths.values()):
        raise ValueError(f'Outline/results mismatch: missing {set(expected_paths.values()) - actual_paths}; '
                         f'extra {actual_paths - set(expected_paths.values())}')
    records = {}
    for id_, path in expected_paths.items():
        record = json.loads(path.read_text(encoding='utf-8'))
        if get_value(record, 'id', 'basic_info') != id_:
            raise ValueError(f'Unexpected record ID in {path}')
        records[id_] = record

    body = BODY.read_text(encoding='utf-8').rstrip()
    lines = [body, '', '<div class="page-break"></div>', '',
             '## Приложение / Реестр источников {#evidence-index}', '',
             'Идентификаторы в тексте ведут к карточкам; в карточке есть прямая ссылка и место для быстрой проверки.', '']
    for group, label in GROUPS.items():
        links = []
        for item in outline['items']:
            if item['stream'] == group:
                id_ = item['id']
                links.append(f'[{id_} {item["name"]}](#{id_.lower()})')
        if links:
            lines += [f'**{label}:** ' + ' · '.join(links), '']
    for id_ in ids:
        record = records[id_]
        uncertain = set(record.get('uncertain') or [])
        name = get_value(record, 'name', 'basic_info')
        stream = get_value(record, 'stream', 'basic_info')
        lines += ['::: {.evidence-card}', '', f'### {id_} / {name} {{#{id_.lower()}}}', '',
                  f'**Направление:** {stream}', '']
        ordered = [f for f in definitions if f[0] != 'sources'] + [f for f in definitions if f[0] == 'sources']
        for field, category in ordered:
            if field in uncertain or field in {'id', 'name', 'stream'}:
                continue
            value = get_value(record, field, category)
            if not is_known(value):
                continue
            label = NAMES.get(field, field)
            if field == 'sources':
                lines += [f'**{label}:**', '', *render_sources(value), '']
            else:
                lines += [f'**{label}.** {format_value(value)}', '']
        other = [(k, v) for k, v in extras(record, declared, defs) if k not in uncertain and is_known(v)]
        if other:
            lines += ['**Прочее:**', '', *(f'- {k}: {format_value(v)}' for k, v in other), '']
        if uncertain:
            lines += ['**Не подтверждённые поля (значения опущены):**', '',
                      *(f'- {NAMES.get(k, k)}' for k in sorted(uncertain)), '']
        lines += [':::', '']
    OUTPUT.write_text('\n'.join(lines), encoding='utf-8')
    print(f'{OUTPUT}: {len(records)} карточек источников')


if __name__ == '__main__':
    main()
