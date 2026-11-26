"""Collect manifest and source evidence without printing source values."""

import argparse
import json
import os
from pathlib import Path
import re
import sys
from typing import Iterator
from xml.parsers import expat


ANDROID = 'http://schemas.android.com/apk/res/android|'
TOOLS = 'http://schemas.android.com/tools|'
PERMISSION_ELEMENTS = {'uses-permission', 'uses-permission-sdk-23', 'uses-permission-sdk-m'}
APPLICATION_CLASS = re.compile(r'[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*')
IGNORED_DIRECTORIES = {'build', 'generated', 'test', 'tests', 'androidTest', 'testFixtures', 'node_modules'}
VARIANT_TEST_SOURCE_SET = re.compile(r'(?:androidTest|testFixtures|test)[A-Z][A-Za-z0-9_]*')
SOURCE_SUFFIXES = {'.kt', '.java', '.kts', '.gradle'}
CREDENTIAL_NAMES = {
    'apikey', 'apisecret', 'apisign', 'authtoken', 'accesstoken', 'refreshtoken',
    'clientsecret', 'password', 'secret', 'secretkey', 'privatekey', 'token',
    'storepassword', 'keypassword',
}
SIGNING_NAMES = {'storepassword', 'keypassword'}
PLACEHOLDERS = {'changeme', 'replace_me', 'placeholder', 'dummy', 'redacted', 'todo'}
APP_SOURCE_SUFFIXES = {'.kt', '.java'}
APPSFLYER_PACKAGE = ['com', '.', 'appsflyer', '.']
APPSFLYER_CALLS = {'init': 'appsflyer_init', 'start': 'appsflyer_start'}
CREDIT_TERMS = re.compile(r'risk|score|credit|assess|evalua', re.IGNORECASE)
CREDIT_INPUT_TERMS = re.compile(
    r'sms|message|contact|\bapps\b|app_?list|package_?names?|\bpackages\b|'
    r'(?:installed|visible|device)_?(?:app|application|package)', re.IGNORECASE
)
PACKAGE_OR_IMPORT = re.compile(r'\s*(?:package|import)\s')
DEVICE_ADMIN_METHODS = {
    'addUserRestriction', 'clearUserRestriction', 'getActiveAdmins', 'isAdminActive',
    'isDeviceOwnerApp', 'isProfileOwnerApp', 'isUninstallBlocked', 'removeActiveAdmin',
    'setApplicationHidden', 'setUninstallBlocked',
}
DEVICE_ADMIN_PERMISSION = 'android.permission.BIND_DEVICE_ADMIN'
DEVICE_ADMIN_METADATA = 'android.app.device_admin'
REMOVAL_DIRECTIVES = {'remove', 'removeAll'}
DYNAMIC_LOADERS = {'DexClassLoader', 'PathClassLoader', 'InMemoryDexClassLoader'}
COMMAND_RECEIVER_TYPES = {'Runtime', 'ProcessBuilder'}
PROCESS_BUILDER_CHAIN_METHODS = {
    'command', 'directory', 'inheritIO', 'redirectError', 'redirectErrorStream', 'redirectInput', 'redirectOutput',
}
SETTINGS_NAMESPACES = {'System', 'Secure', 'Global'}
SETTINGS_WRITE_METHODS = {'putString', 'putInt', 'putLong', 'putFloat'}
DEVICE_ID_TOKENS = {'ANDROID_ID', 'getAdvertisingIdInfo', 'MediaDrm', 'IMEI', 'getDeviceId'}
INSTALLED_APP_TOKENS = {'getInstalledPackages', 'getInstalledApplications', 'queryIntentActivities'}
FOREGROUND_ENTRY_POINTS = {
    'startForeground', 'startForegroundService', 'ForegroundInfo', 'setForeground', 'setForegroundAsync',
}
SENSITIVE_QUERY = re.compile(r'[?&](?:token|key|password|secret)=([^&#\s]*)', re.IGNORECASE)
BLOCK_COMMENT_DELIMITER = re.compile(r'/\*|\*/')
TOKEN = re.compile(
    r'(?P<comment>//[^\n]*|/\*)|'
    r'(?P<string>"""[\s\S]*?"""|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\')|'
    r'(?P<word>[A-Za-z_][A-Za-z_0-9]*)|(?P<punctuation>[^\s])'
)


def resolve_application_class(name: str, package: str) -> str:
    if name.startswith('.'):
        name = package + name
    elif '.' not in name:
        if not package:
            return ''
        name = f'{package}.{name}'
    return name if APPLICATION_CLASS.fullmatch(name) else ''


def get_manifest_evidence(path: Path) -> list:
    parser = expat.ParserCreate(namespace_separator='|')
    stack = []
    evidence = []
    target_sdk_entries = []
    application_nodes = []
    application_removed = False
    admin_receiver_line = None
    reported_admin_receivers = set()
    package = ''

    def start_element(element: str, attributes: dict) -> None:
        nonlocal application_removed, admin_receiver_line, package
        if not stack:
            if element != 'manifest':
                raise ValueError('expected an Android <manifest> root')
            package = attributes.get('package', '')
        removed = attributes.get(TOOLS + 'node') in REMOVAL_DIRECTIVES
        if stack == ['manifest', 'application'] and element == 'receiver':
            admin_receiver_line = None
            if not application_removed and not removed:
                admin_receiver_line = parser.CurrentLineNumber
                if attributes.get(ANDROID + 'permission') == DEVICE_ADMIN_PERMISSION:
                    reported_admin_receivers.add(admin_receiver_line)
        if stack == ['manifest', 'application', 'receiver'] and element == 'meta-data':
            if admin_receiver_line is not None and not removed:
                if attributes.get(ANDROID + 'name') == DEVICE_ADMIN_METADATA:
                    reported_admin_receivers.add(admin_receiver_line)
        if stack == ['manifest'] and element == 'application':
            application_removed = removed
            if not removed:
                application_nodes.append((parser.CurrentLineNumber, attributes.get(ANDROID + 'name', '')))
                if attributes.get(ANDROID + 'debuggable') == 'true':
                    evidence.append(f'debuggable\t{parser.CurrentLineNumber}')
        if stack == ['manifest'] and element == 'uses-sdk':
            value = attributes.get(ANDROID + 'targetSdkVersion', '').lstrip('0')
            resolved = not removed and re.fullmatch(r'[1-9][0-9]{0,9}', value) and int(value) <= 2147483647
            target_sdk_entries.append((parser.CurrentLineNumber, value) if resolved else None)
        if stack == ['manifest'] and element in PERMISSION_ELEMENTS:
            permission = attributes.get(ANDROID + 'name', '')
            if re.fullmatch(r'android\.permission\.[A-Z_0-9]+', permission):
                flags = attributes.get(ANDROID + 'usesPermissionFlags', '').split('|')
                details = ' android:usesPermissionFlags="onlyForLocationButton"' if (
                    'onlyForLocationButton' in {flag.strip() for flag in flags}
                ) else ''
                kind = 'removed' if removed else 'declared'
                evidence.append(f'{kind}\t{parser.CurrentLineNumber}: {permission}{details}')
            elif attributes.get(TOOLS + 'node') == 'removeAll':
                evidence.append(f'removed\t{parser.CurrentLineNumber}: {element} (removeAll)')
        stack.append(element)

    def end_element(_element: str) -> None:
        stack.pop()

    def reject_doctype(*_arguments) -> None:
        raise ValueError('DOCTYPE is unsupported')

    parser.StartElementHandler = start_element
    parser.EndElementHandler = end_element
    parser.StartDoctypeDeclHandler = reject_doctype
    with path.open('rb') as manifest:
        parser.ParseFile(manifest)
    for line in sorted(reported_admin_receivers):
        evidence.append(f'device_admin_receiver\t{line}: device-admin receiver')
    if len(target_sdk_entries) == 1 and target_sdk_entries[0] is not None:
        line, value = target_sdk_entries[0]
        evidence.append(f'target_sdk\t{line}\t{value}')
    if len(application_nodes) > 1:
        evidence.append(f'application\t{application_nodes[0][0]}\t')
    elif application_nodes:
        line, name = application_nodes[0]
        if name and name != 'android.app.Application':
            evidence.append(f'application\t{line}\t{resolve_application_class(name, package)}')
    return evidence


def get_literal(token: str, allows_interpolation: bool) -> str:
    if token.startswith('"""') and token.endswith('"""'):
        value = token[3:-3]
    elif len(token) >= 2 and token[0] == token[-1] and token[0] in {'"', "'"}:
        value = token[1:-1]
    else:
        return ''
    if allows_interpolation and token[0] == '"' and re.search(r'(?<!\\)\$(?:\{|[A-Za-z_])', value):
        return ''
    return value.strip()


def get_value_index(tokens: list, index: int, gradle: bool) -> int:
    if tokens[index + 1] == ':':
        index += 2
        if tokens[index + 1] == '?':
            index += 1
    if tokens[index + 1] == '=':
        return index + 2
    if gradle and tokens[index + 1] == '(' and tokens[index + 3] == ')':
        return index + 2
    if gradle:
        return index + 1
    return -1


def get_embedded_literal(tokens: list, index: int) -> tuple:
    if tokens[index + 1:index + 4] != ['(', '"String"', ','] or tokens[index + 5] != ',':
        return '', ''
    name = get_literal(tokens[index + 4], False).replace('_', '').lower()
    expression = tokens[index + 6]
    if tokens[index + 7] != ')' or not get_literal(expression, True):
        return '', ''
    try:
        java_literal = json.loads(expression)
    except ValueError:
        return '', ''
    return name, get_literal(java_literal, False)


def has_sensitive_query(token: str, is_concatenated: bool) -> bool:
    # Preserve interpolation for evidence. A runtime value can appear in a URL template.
    value = get_literal(token, False).split('#', 1)[0]
    return any(
        match.group(1).lower() not in PLACEHOLDERS and (match.group(1) or is_concatenated)
        for match in SENSITIVE_QUERY.finditer(value)
    )


def get_source_lead(token: str, previous_token: str, next_token: str, kind: str) -> str:
    if token in FOREGROUND_ENTRY_POINTS and next_token == '(' and previous_token != 'fun':
        return 'foreground_call'
    if kind == 'string' and token.startswith('"') and has_sensitive_query(token, next_token == '+'):
        return 'sensitive_url'
    return ''


def get_settings_receivers(tokens: list) -> tuple:
    settings = {'Settings'}
    namespaces = set()
    for index, token in enumerate(tokens):
        if token != 'import' or tokens[index + 1:index + 6] != ['android', '.', 'provider', '.', 'Settings']:
            continue
        separator, name = tokens[index + 6:index + 8]
        if separator == 'as':
            settings.add(name)
        elif separator == '.' and name in SETTINGS_NAMESPACES:
            alias_index = index + 8
            namespaces.add(tokens[alias_index + 1] if tokens[alias_index] == 'as' else name)
    return settings, namespaces


def get_dynamic_loader_names(tokens: list) -> set:
    names = DYNAMIC_LOADERS.copy()
    for index, token in enumerate(tokens):
        if token != 'import' or tokens[index + 1:index + 5] != ['dalvik', '.', 'system', '.']:
            continue
        loader, keyword, alias = tokens[index + 5:index + 8]
        if loader in DYNAMIC_LOADERS and keyword == 'as' and alias:
            names.add(alias)
    return names


def find_call_end(tokens: list, opening_index: int) -> int:
    depth = 0
    for index in range(opening_index, len(tokens)):
        if tokens[index] == '(':
            depth += 1
        elif tokens[index] == ')':
            depth -= 1
            if depth == 0:
                return index
    return -1


def get_appsflyer_import_names(tokens: list) -> set:
    names = set()
    for index, token in enumerate(tokens):
        if token != 'import' or tokens[index + 1:index + 5] != APPSFLYER_PACKAGE:
            continue
        name, alias_keyword, alias = tokens[index + 5:index + 8]
        if name == '*':
            names.add('AppsFlyerLib')
        elif name == 'AppsFlyerLib':
            names.add(alias if alias_keyword == 'as' else name)
    return names


def is_appsflyer_type(tokens: list, index: int, names: set) -> bool:
    if index > 0 and tokens[index - 1] == '.':
        return tokens[max(0, index - 4):index + 1] == APPSFLYER_PACKAGE + ['AppsFlyerLib']
    return tokens[index] in names


def get_appsflyer_instance_end(tokens: list, index: int, names: set) -> int:
    if tokens[index:index + 4] == APPSFLYER_PACKAGE:
        index += 4
    if is_appsflyer_type(tokens, index, names) and tokens[index + 1:index + 5] == ['.', 'getInstance', '(', ')']:
        return index + 4
    return -1


def get_appsflyer_binding(tokens: list, index: int, names: set) -> bool:
    # The caller has identified a Kotlin or Java declaration, not a named argument.
    if tokens[index + 1] == ':':
        type_index = index + 2
        if tokens[type_index:type_index + 4] == APPSFLYER_PACKAGE:
            type_index += 4
        return is_appsflyer_type(tokens, type_index, names)
    if index and is_appsflyer_type(tokens, index - 1, names):
        return True
    if tokens[index + 1] == '=':
        instance_end = get_appsflyer_instance_end(tokens, index + 2, names)
        return instance_end >= 0 and tokens[instance_end + 1] not in {'.', '?'}
    return False


def get_member_call_index(tokens: list, receiver_end: int) -> int:
    operator = receiver_end + 1
    if tokens[operator:operator + 2] == ['?', '.']:
        operator += 1
    if tokens[operator] == '.' and tokens[operator + 2] == '(':
        return operator + 1
    return -1


def get_appsflyer_calls(tokens: list) -> dict:
    if 'appsflyer' not in tokens:
        return {}
    names = get_appsflyer_import_names(tokens)
    scopes = [{}]
    calls = {}
    for index, token in enumerate(tokens[:-8]):
        if token == '{':
            scopes.append({})
        elif token == '}' and len(scopes) > 1:
            scopes.pop()
        if not token.isidentifier():
            continue
        previous = tokens[index - 1] if index else ''
        following = tokens[index + 1]
        if previous in {'val', 'var'} or (previous.isidentifier() and following in {'=', ';'}):
            scopes[-1][token] = get_appsflyer_binding(tokens, index, names)
        receiver_end = get_appsflyer_instance_end(tokens, index, names)
        if receiver_end < 0:
            if previous == '.' and (index < 2 or tokens[index - 2] != 'this'):
                continue
            if not next((scope[token] for scope in reversed(scopes) if token in scope), False):
                continue
            receiver_end = index
        method = get_member_call_index(tokens, receiver_end)
        if method >= 0 and tokens[method] in APPSFLYER_CALLS:
            calls[method] = APPSFLYER_CALLS[tokens[method]]
            if tokens[method] == 'init':
                init_end = find_call_end(tokens, method + 1)
                chained = get_member_call_index(tokens, init_end) if init_end >= 0 else -1
                if chained >= 0 and tokens[chained] == 'start':
                    calls[chained] = APPSFLYER_CALLS['start']
    return calls


def find_command_call(tokens: list, receiver_end: int, execution_method: str) -> int:
    index = receiver_end + 1
    while tokens[index] in {'.', '?'}:
        if tokens[index] == '?' and tokens[index + 1] == '.':
            index += 1
        method = tokens[index + 1]
        if tokens[index] != '.' or tokens[index + 2] != '(':
            break
        if method == execution_method:
            return index + 1
        if execution_method != 'start' or method not in PROCESS_BUILDER_CHAIN_METHODS:
            break
        if method != 'inheritIO' and tokens[index + 3] == ')':
            break
        end = find_call_end(tokens, index + 2)
        if end < 0:
            break
        index = end + 1
    return -1


def get_command_receivers(tokens: list) -> dict:
    receivers = {}
    # Same-file type and initializer hints. The scanner does not resolve scopes or types.
    for index, token in enumerate(tokens):
        follow = tokens[index + 1:index + 7]
        if not token.isidentifier():
            continue
        if follow[0] == ':' and follow[1] in COMMAND_RECEIVER_TYPES:
            receivers[token] = follow[1]
        elif token in COMMAND_RECEIVER_TYPES and follow[0].isidentifier() and follow[1] in {'=', ';', ')', ','}:
            receivers[follow[0]] = token
        elif follow[0] == '=':
            if follow[1:3] == ['ProcessBuilder', '('] or follow[1:4] == ['new', 'ProcessBuilder', '(']:
                receivers[token] = 'ProcessBuilder'
            elif follow[1:] == ['Runtime', '.', 'getRuntime', '(', ')']:
                receivers[token] = 'Runtime'
    return receivers


def get_command_call_indices(tokens: list) -> set:
    receivers = get_command_receivers(tokens)
    calls = set()
    for index, token in enumerate(tokens):
        next_tokens = tokens[index + 1:index + 5]
        call = -1
        if token == 'Runtime' and next_tokens == ['.', 'getRuntime', '(', ')']:
            call = find_command_call(tokens, index + 4, 'exec')
        elif token == 'ProcessBuilder' and next_tokens[0] == '(':
            end = find_call_end(tokens, index + 1)
            if end >= 0:
                call = find_command_call(tokens, end, 'start')
        elif token == 'ProcessBuilder' and next_tokens[:3] == ['.', 'startPipeline', '(']:
            call = index + 2
        elif token in receivers and next_tokens[0] in {'.', '?'}:
            method = 'exec' if receivers[token] == 'Runtime' else 'start'
            call = find_command_call(tokens, index, method)
        if call >= 0:
            calls.add(call)
    return calls


def is_settings_write(tokens: list, index: int, receivers: tuple) -> bool:
    settings, namespaces = receivers
    if tokens[index] in settings and tokens[index + 1] == '.' and tokens[index + 2] in SETTINGS_NAMESPACES:
        index += 2
    elif tokens[index] not in namespaces or (index > 0 and tokens[index - 1] == '.'):
        return False
    return tokens[index + 1] == '.' and tokens[index + 2] in SETTINGS_WRITE_METHODS and tokens[index + 3] == '('


def get_module_source_lead(tokens: list, index: int) -> str:
    token = tokens[index]
    if token == 'Log' and tokens[index + 1] == '.' and tokens[index + 2] in {'d', 'v', 'i'}:
        if tokens[index + 3] == '(':
            return 'debug_logging'
    if token == 'printStackTrace' and tokens[index + 1] == '(' and (index == 0 or tokens[index - 1] != 'fun'):
        return 'stack_trace'
    if token == 'clearFlags' and index > 0 and tokens[index - 1] == '.' and tokens[index + 1] == '(':
        end = find_call_end(tokens, index + 1)
        if end >= 0 and 'FLAG_SECURE' in tokens[index + 2:end]:
            return 'secure_flag_clear_call'
    if token in DEVICE_ID_TOKENS:
        return 'device_identifier'
    if token in INSTALLED_APP_TOKENS:
        return 'installed_apps'
    if token in DEVICE_ADMIN_METHODS and index > 0 and tokens[index - 1] == '.' and tokens[index + 1] == '(':
        return 'device_admin_call'
    return ''


def skip_block_comment(text: str, offset: int, nested: bool) -> int:
    depth = 1
    for delimiter in BLOCK_COMMENT_DELIMITER.finditer(text, offset):
        if delimiter.group() == '*/':
            depth -= 1
            if depth == 0:
                return delimiter.end()
        elif nested:
            depth += 1
    return len(text)


def iter_source_tokens(text: str, nested_comments: bool) -> Iterator[re.Match]:
    offset = 0
    while offset < len(text):
        match = TOKEN.search(text, offset)
        if match is None:
            return
        offset = match.end()
        if match.lastgroup != 'comment':
            yield match
        elif match.group() == '/*':
            offset = skip_block_comment(text, offset, nested_comments)


def get_source_package(tokens: list) -> str:
    if 'package' not in tokens:
        return ''
    index = tokens.index('package') + 1
    parts = [tokens[index]]
    while tokens[index + 1] == '.':
        index += 2
        parts.append(tokens[index])
    return '.'.join(parts)


def find_application_class(tokens: list, qualified_name: str) -> int:
    package, _, class_name = qualified_name.rpartition('.')
    if class_name not in tokens or get_source_package(tokens) != package:
        return -1
    depth = 0
    for index, token in enumerate(tokens):
        if token == 'class' and depth == 0 and tokens[index + 1] == class_name:
            return index
        if token == '{':
            depth += 1
        elif token == '}':
            depth -= 1
    return -1


def get_credit_input_lines(text: str, matches: list) -> list:
    credit_lines = set()
    input_lines = set()
    for match in matches:
        token = match.group()
        if '\n' in token:
            continue
        is_credit_term = CREDIT_TERMS.search(token)
        is_input_term = CREDIT_INPUT_TERMS.search(token)
        if not (is_credit_term or is_input_term):
            continue
        line = text.count('\n', 0, match.start()) + 1
        if is_credit_term:
            credit_lines.add(line)
        if is_input_term:
            input_lines.add(line)
    lines = text.split('\n')
    return [line for line in sorted(credit_lines & input_lines) if not PACKAGE_OR_IMPORT.match(lines[line - 1])]


def scan_source(path: Path, application_class: str) -> None:
    text = path.read_text(encoding='utf-8', errors='replace')
    matches = list(iter_source_tokens(text, nested_comments=path.suffix in {'.kt', '.kts'}))
    tokens = [match.group() for match in matches] + [''] * 8
    is_app_source = path.suffix in APP_SOURCE_SUFFIXES
    settings_receivers = get_settings_receivers(tokens) if is_app_source else (set(), set())
    dynamic_loaders = get_dynamic_loader_names(tokens) if is_app_source else set()
    command_calls = get_command_call_indices(tokens) if is_app_source else set()
    appsflyer_calls = get_appsflyer_calls(tokens) if is_app_source else {}
    gradle = path.name.endswith(('.gradle', '.gradle.kts'))
    if is_app_source:
        for line in get_credit_input_lines(text, matches):
            print(f'credit_scoring_input\t{path}:{line}')
    if is_app_source and application_class:
        declaration = find_application_class(tokens, application_class)
        if declaration >= 0:
            line = text.count('\n', 0, matches[declaration].start()) + 1
            print(f'application_source\t{path}:{line}')
    for index, match in enumerate(matches):
        if is_app_source:
            if index in appsflyer_calls:
                line = text.count('\n', 0, match.start()) + 1
                print(f'{appsflyer_calls[index]}\t{path}:{line}')
            previous_token = tokens[index - 1] if index else ''
            lead = get_source_lead(tokens[index], previous_token, tokens[index + 1], match.lastgroup)
            lead = lead or get_module_source_lead(tokens, index)
            if (
                not lead and tokens[index] in dynamic_loaders and tokens[index + 1] == '('
                and previous_token not in {'class', 'fun', 'interface', '@'}
            ):
                lead = 'dynamic_loader_call'
            if not lead and index in command_calls:
                lead = 'command_execution_call'
            if not lead and is_settings_write(tokens, index, settings_receivers):
                lead = 'settings_write'
            if lead:
                line = text.count('\n', 0, match.start()) + 1
                print(f'{lead}\t{path}:{line}')
        name = tokens[index].replace('_', '').lower()
        if gradle and name == 'buildconfigfield':
            name, value = get_embedded_literal(tokens, index)
            kind = 'embedded'
        elif name in CREDENTIAL_NAMES:
            if path.suffix == '.kt' and index > 0 and tokens[index - 1] in {'(', ','}:
                # Named call arguments can be preview data or public parameter names.
                continue
            kind = 'signing' if gradle and name in SIGNING_NAMES else 'credential'
            value_index = get_value_index(tokens, index, gradle)
            if value_index < 0 or tokens[value_index + 1] in {'+', '.', '?', 'as'}:
                continue
            value = get_literal(tokens[value_index], path.suffix != '.java')
            if tokens[value_index].startswith("'") and path.suffix != '.gradle':
                continue
        else:
            continue
        if name in CREDENTIAL_NAMES and value and value.lower() not in PLACEHOLDERS:
            if value.replace('_', '').lower() == name:
                continue
            line = text.count('\n', 0, match.start()) + 1
            print(f'{kind}\t{path}:{line} [literal redacted]')


def iter_project_files(root: Path) -> Iterator[Path]:
    def raise_walk_error(error: OSError) -> None:
        raise error

    for directory, subdirectories, filenames in os.walk(root, onerror=raise_walk_error):
        is_source_set_parent = Path(directory).name == 'src'
        subdirectories[:] = sorted(
            name for name in subdirectories if name not in IGNORED_DIRECTORIES and not name.startswith('.')
            and not (is_source_set_parent and VARIANT_TEST_SOURCE_SET.fullmatch(name))
        )
        for filename in sorted(filenames):
            path = Path(directory) / filename
            if not path.is_symlink():
                yield path


def scan_project(root: Path, application_class: str) -> None:
    for path in iter_project_files(root):
        if path.suffix in SOURCE_SUFFIXES:
            scan_source(path, application_class)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['manifest', 'source'])
    parser.add_argument('path', type=Path)
    parser.add_argument('--application-class', default='')
    args = parser.parse_args()
    try:
        if args.mode == 'manifest':
            for row in get_manifest_evidence(args.path):
                print(row)
        else:
            scan_project(args.path, args.application_class)
    except (OSError, ValueError, expat.ExpatError) as error:
        print(f'ERROR: Cannot read {args.mode} evidence from {args.path}: {error}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
