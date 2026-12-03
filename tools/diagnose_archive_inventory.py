"""CI-only audit of archived native inventories against current description checks."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
from tools.refresh_satisfactory_archive import ARCHIVE, ROOT, digest

if __name__ == '__main__':
    archive = ROOT/ARCHIVE
    index = json.loads((archive/'index.json').read_text(encoding='utf-8'))
    failures = []
    for case in index['cases']:
        svg = archive/case['svg']
        if digest(svg) != case['svg_sha256']:
            raise ValueError('Archive byte hash changed: '+case['variant'])
        assertions = None
        try:
            assertions = description_assertions(case['description'])
            validate_svg_assertions(svg.read_text(encoding='utf-8'), assertions)
        except ValueError as error:
            failures.append(dict(variant=case['variant'], description=case['description'],
                assertions=assertions, error=str(error), svg=case['svg']))
    output = Path('ci-suite/archive-inventory.json')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(dict(total=len(index['cases']), failures=failures), indent=2), encoding='utf-8')
    print('Archived inventories:', len(index['cases']), 'rejected:', len(failures))
