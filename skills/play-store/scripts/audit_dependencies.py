"""Check the AppsFlyer and Install Referrer pairing in Gradle dependencies."""

from pathlib import Path
import re
import sys

from audit_evidence import iter_project_files, iter_source_tokens


APPSFLYER = {'com.appsflyer:af-android-sdk', 'com.appsflyer:af-android-sdk-lite'}
REFERRER = 'com.android.installreferrer:installreferrer'
RUNTIME_CONFIGURATION = re.compile(r'(?:implementation|api|runtimeOnly|\w+(?:Implementation|Api|RuntimeOnly))$')
CLASSPATH_HEADER = re.compile(r'^\s*(\w*[Rr]untimeClasspath)(?:\s+-.*)?\s*$')
DEPENDENCY_ROW = re.compile(r'^\s*(?:(?:\|    |     )*)[+\\]---\s+(.+)$')
COORDINATE = re.compile(r'^([\w.-]+:[\w.-]+)(?=[:\s@]|$)')
CATALOG_SECTION = re.compile(r'^\s*\[([\w.-]+)\]\s*(?:#.*)?$')
CATALOG_ENTRY = re.compile(r'''^\s*["']?([\w.-]+)["']?\s*=\s*(.*)$''')
CATALOG_STRING = re.compile(r'''["']([^"']+)["']''')


def normalize_alias(name: str) -> str:
    return re.sub(r'[-_.]', '.', name)


def module_coordinate(value: str) -> str:
    match = COORDINATE.match(value)
    return match.group(1) if match else ''


def read_catalog(root: Path) -> dict:
    catalog = root / 'gradle/libs.versions.toml'
    if not catalog.is_file():
        return {}
    section = ''
    libraries = {}
    bundles = {}
    lines = iter(catalog.read_text(encoding='utf-8').splitlines())
    for line in lines:
        header = CATALOG_SECTION.match(line)
        if header:
            section = header.group(1)
        entry = CATALOG_ENTRY.match(line)
        if not entry:
            continue
        name, value = entry.groups()
        if section == 'bundles' and value.startswith('['):
            value = value.partition('#')[0]
            while ']' not in value:
                continuation = next(lines, None)
                if continuation is None:
                    raise ValueError('Unterminated bundle in gradle/libs.versions.toml.')
                value += continuation.partition('#')[0]
        bits = CATALOG_STRING.findall(value)
        alias = normalize_alias(name)
        if section == 'libraries':
            fields = dict(re.findall(r'''\b(module|group|name)\s*=\s*["']([^"']+)["']''', value))
            coordinate = fields.get('module') or f"{fields.get('group', '')}:{fields.get('name', '')}"
            if bits and value.startswith(('"', "'")):
                coordinate = bits[0]
            libraries[alias] = {module_coordinate(coordinate)}
        elif section == 'bundles':
            bundles[f'bundles.{alias}'] = bits
    for name, aliases in bundles.items():
        libraries[name] = set().union(*(libraries.get(normalize_alias(alias), set()) for alias in aliases))
    return libraries


def is_shipping_configuration(configuration: str) -> bool:
    if not RUNTIME_CONFIGURATION.fullmatch(configuration):
        return False
    return re.search(r'debug|androidTest|testFixtures|unitTest|^test', configuration, re.IGNORECASE) is None


def read_source_dependencies(path: Path, catalog: dict) -> list:
    text = path.read_text(encoding='utf-8')
    matches = list(iter_source_tokens(text, nested_comments=path.suffix == '.kts'))
    tokens = [match.group() for match in matches] + [''] * 6
    scopes = []
    dependencies = []
    for index, token in enumerate(tokens[:-6]):
        if token == '{':
            scopes.append(tokens[index - 1] if index else '')
        elif token == '}' and scopes:
            scopes.pop()
        if scopes != ['dependencies']:
            continue
        argument = index + (2 if tokens[index + 1] == '(' else 1)
        configuration = token
        if token == 'add' and tokens[argument + 1] == ',':
            configuration = tokens[argument].strip('"\'')
            argument += 2
        if not is_shipping_configuration(configuration):
            continue
        notation = tokens[argument]
        if notation.startswith(('"', "'")):
            coordinates = {module_coordinate(notation[1:-1])}
        elif notation == 'libs':
            accessors = []
            while tokens[argument + 1] == '.' and tokens[argument + 2].isidentifier():
                if tokens[argument + 2] in {'get', 'asProvider'} and tokens[argument + 3] == '(':
                    break
                argument += 2
                accessors.append(tokens[argument])
            coordinates = catalog.get('.'.join(accessors), set())
        else:
            continue
        line = text.count('\n', 0, matches[index].start()) + 1
        dependencies.extend((coordinate, configuration, f'{path}:{line}') for coordinate in sorted(coordinates))
    return dependencies


def scan_source(root: Path) -> None:
    catalog = read_catalog(root)
    sources = {}
    for path in iter_project_files(root):
        if path.name in {'build.gradle', 'build.gradle.kts'} and not {'buildSrc', 'build-logic'}.intersection(path.relative_to(root).parts):
            sources[path] = read_source_dependencies(path, catalog)
    has_referrer = any(row[0] == REFERRER for rows in sources.values() for row in rows)
    for rows in sources.values():
        normal_configs = {'api', 'implementation', 'runtimeOnly'}
        referrer_configs = {configuration for coordinate, configuration, _ in rows if coordinate == REFERRER}
        for coordinate, configuration, location in rows:
            if coordinate not in APPSFLYER:
                continue
            if referrer_configs & (normal_configs | {configuration}):
                continue
            if has_referrer:
                print(f'unresolved\t{location} ({coordinate}, {configuration})')
            else:
                print(f'missing\t{location} ({coordinate}, {configuration})')


def scan_resolved(path: Path) -> None:
    headers = 0
    active = False
    readable = False
    failed = False
    appsflyer = []
    referrer = False
    for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if CLASSPATH_HEADER.fullmatch(line):
            headers += 1
            active = True
        elif active and not line.strip():
            active = not readable
        elif active and line.strip() == 'No dependencies':
            readable = True
        elif active and (row := DEPENDENCY_ROW.match(line)):
            readable = True
            entry = row.group(1)
            if '(c)' in entry:
                continue
            failed = failed or 'FAILED' in entry or '(n)' in entry
            requested, separator, selected = entry.partition(' -> ')
            coordinate = module_coordinate(selected) if separator else ''
            if not coordinate and not selected.startswith('project '):
                coordinate = module_coordinate(requested)
            if coordinate in APPSFLYER:
                appsflyer.append(f'{path}:{number} ({coordinate})')
            elif coordinate == REFERRER and 'FAILED' not in entry and '(n)' not in entry:
                referrer = True
    if headers != 1 or not readable:
        raise ValueError('Expected one Gradle runtimeClasspath dependency tree.')
    if not referrer:
        for entry in appsflyer:
            print(f'{"unresolved" if failed else "missing"}\t{entry}')


if __name__ == '__main__':
    mode, evidence_path = sys.argv[1:]
    try:
        if mode == 'resolved':
            scan_resolved(Path(evidence_path))
        else:
            scan_source(Path(evidence_path))
    except (OSError, ValueError) as error:
        print(f'ERROR: Cannot read dependency evidence: {error}', file=sys.stderr)
        sys.exit(2)
