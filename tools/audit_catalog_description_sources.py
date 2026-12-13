"""Read frozen text evidence only; never load images, converters or test runners."""
from pathlib import Path
import hashlib
import json
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def audit():
    evidence = ROOT/'docs/diagnostics_40_2026-12-13'
    review = json.loads((ROOT/'docs/diagnostics_40_run_review_2026-12-13.json').read_text(encoding='utf-8'))
    table = evidence/'catalog-0.xml'
    entries = ET.parse(table).getroot().findall('.//entry')
    mapping = {}
    for entry in entries:
        family = (entry.findtext('beschreibung') or '').strip()
        metadata = dict(table=str(table.relative_to(ROOT)), key=entry.get('key'), family_text=family)
        for key in (entry.get('key'), entry.findtext('wurzelform')):
            if key:
                mapping[key.casefold()] = dict(metadata, effective=family)
        for image in entry.findall('./bilder/bild'):
            name = (image.text or '').strip()
            override = image.get('beschreibung') or image.findtext('beschreibung') or ''
            if not override:
                override = next((''.join(d.itertext()).strip() for d in entry.findall('./bildbeschreibungen/bildbeschreibung')
                                 if d.get('bild', d.get('image')) == name), '')
            effective = override if override and image.get('beschreibung_modus') == 'ersetzen' else ' '.join(
                p for p in (family, override) if p)
            value = dict(metadata, variant=name, override=override,
                         override_mode=image.get('beschreibung_modus', 'ergänzen'), effective=effective)
            mapping[name.casefold()] = mapping[Path(name).stem.casefold()] = value

    def chain(text, seen=()):
        match = re.match(r'\s*Wie\s+([\w-]+)', text, re.I)
        if not match:
            return []
        key = match[1]
        if key.casefold() in seen:
            return [dict(requested=key, issue='cycle')]
        donor = mapping.get(key.casefold())
        if donor is None:
            return [dict(requested=key, issue='missing_target')]
        return [dict(requested=key, **donor), *chain(donor['effective'], (*seen, key.casefold()))]

    rows = []
    for record in review['records']:
        if not record['description_errors']:
            continue
        text = (evidence/record['case']/'description.txt').read_text(encoding='utf-8')
        if 'Unzugeordnete Wurzelform' in text:
            category = 'source_placeholder'
        elif record['case'].startswith(('31-', '34-')):
            category = 'ambiguous_or_unsupported_relation'
        elif record['case'].startswith(('18-', '32-')):
            category = 'unsupported_or_incomplete_wording'
        elif 'missing_described_object_inventory' in record['description_errors'] and text.startswith('Wie '):
            category = 'unresolved_reference'
        else:
            category = 'possible_svg_or_checker_error'
        rows.append(dict(case=record['case'], category=category, category_is_provisional=True,
                         historical_worker_text=text,
                         historical_worker_sha256=hashlib.sha256(text.encode('utf-8')).hexdigest(),
                         source=mapping.get(record['filename'].casefold()),
                         inline_reference_mentions=re.findall(r'\bWie\s+([\w-]+)', text, re.I),
                         references=chain(text), errors=record['description_errors']))
    output = ROOT/'docs/katalog_02_source_findings_2026-12-13.json'
    output.write_text(json.dumps(dict(
        scope='Textaudit eingefrorener Belege; keine neue Konvertierung oder SVG-/Bildabnahme',
        table_sha256=hashlib.sha256(table.read_bytes()).hexdigest(), records=rows),
        ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    lines = ['# KATALOG-02: Textbefunde der 30 Beschreibungskonflikte', '',
             'Vorläufige Ursachenaufteilung aus gespeicherten Texten und Fehlermeldungen. '
             'Eine Verweiskette beweist weder die Geometrie noch einen Prüferfehler. '
             'Originaltexte, Variantenüberschreibungen, Quelltabelle, historische Workertexte und SHA-256 stehen in '
             '[der Befunddatei](katalog_02_source_findings_2026-12-13.json).', '',
             '| Fall | erste belegte Textstufe / Prüfverdacht | Referenzkette |', '|---|---|---|']
    for row in rows:
        refs = ' → '.join(r['requested']+(' ('+r['issue']+')' if 'issue' in r else '') for r in row['references']) or '–'
        lines.append(f'| {row["case"]} | {row["category"]} | {refs} |')
    (ROOT/'docs/katalog_02_source_findings_2026-12-13.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')


if __name__ == '__main__':
    audit()
