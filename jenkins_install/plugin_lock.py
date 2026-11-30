#!/usr/bin/env python3
"""Python-only Jenkins packaging (Python 3.9+, standard library).

From the repository checkout:
  python3 jenkins_install/plugin_lock.py refresh  # candidate lock, HTTPS access
  python3 jenkins_install/plugin_lock.py check    # input/lock consistency

Ordinary CD3 Docker builds install exact locked files, using the official Jenkins
archive and approved mirrors if the primary fails.
Refresh uses no Java or container engine. Review advisory output and validate the
normal CD3 image/Jenkins jobs before committing any regenerated lock.
"""
import argparse
import base64
from functools import lru_cache, cmp_to_key
import io
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import ssl
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse
from urllib.request import build_opener, HTTPRedirectHandler, HTTPSHandler
from http.client import IncompleteRead
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
DOWNLOADS = "https://updates.jenkins.io/download"
ARCHIVE = "https://archives.jenkins.io"
PLUGIN_METADATA = "https://updates.jenkins.io/current/plugin-versions.json"
ADVISORY_METADATA = "https://updates.jenkins.io/update-center.actual.json"
# Approved Jenkins-listed mirror hosts. Keep this list independent of plugin versions.
APPROVED_MIRRORS = (
    "https://mirror.freedif.org/jenkins",  # FreeDif, Singapore
    "https://mirrors.xmission.com/jenkins",  # XMission, US
)
APPROVED_HOSTS = {
    urlparse(source).netloc
    for source in (DOWNLOADS, "https://get.jenkins.io", ARCHIVE, *APPROVED_MIRRORS)
}
RETRYABLE_HTTP = {429, 500, 502, 503, 504}
NETWORK_ERRORS = (URLError, TimeoutError, ConnectionError, IncompleteRead)


class DownloadSourceError(ValueError):
    """A source could not provide the requested artifact."""


class DownloadIntegrityError(DownloadSourceError):
    """A response was incomplete or did not match the locked checksum."""


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def require_approved_url(url, *, metadata=False):
    parsed = urlparse(url)
    if parsed.scheme != 'https':
        raise DownloadSourceError('Artifact downloads require HTTPS: ' + url)
    host = parsed.netloc.lower()
    if metadata:
        # Jenkins routes its update catalog through regional Jenkins CDN hosts.
        if host in ('updates.jenkins.io', 'mirrors.updates.jenkins.io'):
            return
        if re.fullmatch(r'[a-z0-9-]+\.cloudflare\.jenkins\.io', host):
            return
    elif host in APPROVED_HOSTS:
        return
    raise DownloadSourceError('Unapproved Jenkins download host: ' + parsed.netloc)


class VerifiedRedirect(HTTPRedirectHandler):
    def __init__(self, source_url):
        self.metadata = source_url in (PLUGIN_METADATA, ADVISORY_METADATA)

    def redirect_request(self, request, fp, code, message, headers, newurl):
        require_approved_url(newurl, metadata=self.metadata)
        return super().redirect_request(request, fp, code, message, headers, newurl)


def tls_context():
    context = ssl.create_default_context()
    # Some python.org macOS installations have no CA bundle until a separate
    # certificate-install step. Reuse a standard OS bundle when trust is empty;
    # never disable verification or override an explicitly configured CA store.
    if not context.cert_store_stats()['x509_ca'] and not any(k in os.environ for k in ('SSL_CERT_FILE','SSL_CERT_DIR')):
        for bundle in ('/etc/ssl/cert.pem','/etc/ssl/certs/ca-certificates.crt'):
            if Path(bundle).is_file():
                context.load_verify_locations(cafile=bundle)
                break
    return context


def download(url, destination, expected=None):
    require_approved_url(url)
    destination = Path(destination)
    partial = destination.with_name(destination.name + ".part")
    retryable_errors = NETWORK_ERRORS + (DownloadIntegrityError,)
    try:
        for attempt in range(1, 4):
            try:
                opener = build_opener(VerifiedRedirect(url), HTTPSHandler(context=tls_context()))
                with opener.open(url, timeout=60) as response, partial.open("wb") as output:
                    if response.status != 200:
                        raise DownloadIntegrityError("Expected HTTP 200, got {}".format(response.status))
                    content_length = response.headers.get("Content-Length")
                    shutil.copyfileobj(response, output)
                size = partial.stat().st_size
                if content_length and content_length.isdecimal() and size != int(content_length):
                    raise DownloadIntegrityError("Incomplete response: received {} of {} bytes".format(size, content_length))
                actual = sha256(partial)
                if expected and actual != expected:
                    raise DownloadIntegrityError(
                        "SHA-256 mismatch: expected {}, got {} ({} bytes)".format(expected, actual, size)
                    )
                partial.replace(destination)
                return actual
            except retryable_errors as error:
                if isinstance(error, HTTPError) and error.code not in RETRYABLE_HTTP:
                    raise
                if isinstance(error, URLError) and isinstance(error.reason, (ConnectionRefusedError, ssl.SSLCertVerificationError)):
                    raise
                if attempt == 3:
                    raise
                partial.unlink(missing_ok=True)
                if isinstance(error, (DownloadIntegrityError, IncompleteRead)):
                    print("Jenkins integrity retry {}/3: {} ({})".format(attempt + 1, url, error),
                          file=sys.stderr, flush=True)
                time.sleep(2 ** (attempt - 1))
    finally:
        partial.unlink(missing_ok=True)


def download_artifact(url, destination, expected):
    """Try only approved sources for the same locked artifact and digest."""
    path = url.removeprefix(DOWNLOADS)
    if path == url or not path.startswith(('/war/', '/plugins/')):
        raise ValueError("Unexpected locked Jenkins artifact URL: " + url)
    if path.startswith('/war/'):
        # The Update Center's canonical /war/ URL redirects to /war-stable/ for LTS.
        version = path.split('/')[2]
        if version.count('.') == 2:
            path = '/war-stable/' + path.removeprefix('/war/')
    sources = (url, *(mirror + path for mirror in APPROVED_MIRRORS), ARCHIVE + path)
    failures = []
    source_errors = NETWORK_ERRORS + (DownloadSourceError,)
    for source in sources:
        try:
            digest = download(source, destination, expected)
            if source != url:
                print("Verified Jenkins fallback: " + source, flush=True)
            return digest
        except source_errors as error:
            detail = "{} ({})".format(source, error)
            failures.append(detail)
            print("Jenkins artifact source failed: " + detail, file=sys.stderr, flush=True)
    raise ValueError("Unable to download locked Jenkins artifact " + url + ". Tried: " + "; ".join(failures))


def manifest(path):
    with ZipFile(path) as archive:
        text = archive.read("META-INF/MANIFEST.MF").decode("utf-8")
    # Java manifest attributes may continue on lines beginning with one space.
    text = text.replace("\r\n", "\n").replace("\n ", "")
    return dict(line.split(": ", 1) for line in text.split("\n\n", 1)[0].splitlines() if ": " in line)


def docker_versions():
    text = (HERE.parent / "Dockerfile").read_text()
    return {name: re.search(r"^ARG " + name + r"=(\S+)$", text, re.M).group(1)
            for name in ("JENKINS_VERSION", "JENKINS_SHA")}


# Stable-release comparisons follow Jenkins' VersionNumber (Apache-2.0),
# https://github.com/jenkinsci/lib-version-number . Do not use PEP 440 or lexical
# ordering: Jenkins incremental, library-wrapper and backport versions differ.
# SNAPSHOT/wildcard candidates are deliberately excluded from release locks.
@lru_cache(maxsize=65536)
def version_items(version):
    if not isinstance(version, str) or not version or not re.fullmatch(r"[A-Za-z0-9_.+-]+", version):
        raise ValueError("Invalid Jenkins version: " + repr(version))
    text = re.sub(r"-\d{8}\.\d{6}-\d+$", "-snapshot", version.lower())
    result = []; current = result; stack = [result]; digit = False; start = 0
    aliases = {"ga":"", "final":"", "cr":"rc", "ea":"rc"}
    def item(value, numeric, followed=False):
        if numeric:
            return int(value)
        if followed:
            value = {"a":"alpha", "b":"beta", "m":"milestone"}.get(value, value)
        return aliases.get(value, value)
    def normalize(items):
        while items and items[-1] in (0, "", []):
            items.pop()
    for i, char in enumerate(text):
        if char in '.-':
            current.append(0 if i == start else item(text[start:i], digit))
            start = i + 1
            if char == '-' and digit:
                normalize(current)
                if i + 1 < len(text) and text[i+1].isdigit():
                    nested = []; current.append(nested); current = nested; stack.append(current)
        elif char == '*':
            current.append(('*',)); start = i + 1
        elif char.isdigit():
            if not digit and i > start:
                current.append(item(text[start:i], False, True)); start = i
            digit = True
        else:
            if digit and i > start:
                current.append(item(text[start:i], True)); start = i
            digit = False
    if len(text) > start:
        current.append(item(text[start:], digit))
    for items in reversed(stack):
        normalize(items)
    def freeze(items):
        return tuple(freeze(x) if isinstance(x,list) else x for x in items)
    return freeze(result)


def compare_versions(left, right):
    qualifiers = ['snapshot','alpha','beta','milestone','rc','','sp']
    def qualifier(text):
        return (qualifiers.index(text), '') if text in qualifiers else (len(qualifiers), text)
    def compare(a, b):
        if a is None:
            return -compare(b, None) if b is not None else 0
        if a == ('*',):
            return 0 if b == ('*',) else 1
        if isinstance(a, int):
            if b is None: return (a > 0) - (a < 0)
            if isinstance(b, int): return (a > b) - (a < b)
            return 0 if b == ('*',) else 1
        if isinstance(a, str):
            if b is None: return (qualifier(a) > qualifier('')) - (qualifier(a) < qualifier(''))
            if isinstance(b, str): return (qualifier(a) > qualifier(b)) - (qualifier(a) < qualifier(b))
            return -1
        if b is None:
            return compare(a[0], None) if a else 0
        if isinstance(b, int) or b == ('*',): return -1
        if isinstance(b, str): return 1
        for i in range(max(len(a), len(b))):
            result = compare(a[i] if i < len(a) else None, b[i] if i < len(b) else None)
            if result: return result
        return 0
    result = compare(version_items(left), version_items(right))
    # Timestamped snapshots have additional ordering in Jenkins. They are never
    # selected for releases; reject rather than approximate this case.
    if not result and left != right and re.search(r'-\d{8}\.\d{6}-\d+$', left) and re.search(r'-\d{8}\.\d{6}-\d+$', right):
        a, b = left.rsplit('-', 2)[1:], right.rsplit('-', 2)[1:]
        return ((a[0], int(a[1])) > (b[0], int(b[1]))) - ((a[0], int(a[1])) < (b[0], int(b[1])))
    return result


def read_roots(path):
    roots = {}
    for raw in path.read_text(encoding='utf-8-sig').splitlines():
        line = raw.strip()
        if not line or line.startswith('#'): continue
        parts = line.split(':')
        if len(parts) != 2 or not re.fullmatch(r'[A-Za-z0-9_.-]+', parts[0]) or parts[0] in roots:
            raise ValueError('Expected unique plugin:version in plugins.txt: ' + line)
        name, version = parts
        if version != 'latest' and not release_version(version):
            raise ValueError('Use latest or an exact stable plugin version: ' + line)
        roots[name] = version
    if not roots: raise ValueError('plugins.txt contains no requested plugins')
    return roots


def requests_sha256(path):
    # Semantic inputs, independent of CRLF/LF, BOM, comment and platform defaults.
    canonical = json.dumps(read_roots(path),sort_keys=True,separators=(',',':')).encode('utf-8')
    return hashlib.sha256(canonical).hexdigest()


def release_version(version):
    return version not in ('latest','experimental') and bool(re.fullmatch(r'[A-Za-z0-9_.+-]+', version)) and not re.search(
        r'(?i)(-\d{8}\.\d{6}-\d+$|snapshot|experimental|(?:^|[.-])(?:alpha|beta|milestone|rc|ea)(?:[.-]|[0-9]|$))', version)


def dependencies(attrs):
    result = []
    for part in filter(None, attrs.get('Plugin-Dependencies', '').split(',')):
        spec, *flags = part.strip().split(';')
        name, minimum = spec.split(':', 1)
        if not re.fullmatch(r'[A-Za-z0-9_.-]+', name): raise ValueError('Invalid dependency ID: ' + name)
        version_items(minimum)
        result.append({'name':name, 'version':minimum, 'optional':'resolution:=optional' in flags})
    return result


def war_details(path, core):
    with ZipFile(path) as war:
        attrs = manifest(path)
        actual = attrs.get('Jenkins-Version', attrs.get('Implementation-Version'))
        if actual != core: raise ValueError('WAR identity differs from configured Jenkins: ' + str(actual))
        names = [n for n in war.namelist() if re.fullmatch(r'WEB-INF/lib/jenkins-core-[^/]+\.jar', n)]
        if len(names) != 1: raise ValueError('Cannot identify Jenkins core archive')
        with ZipFile(io.BytesIO(war.read(names[0]))) as jar:
            split = [line.split() for line in jar.read('jenkins/split-plugins.txt').decode().splitlines()
                     if line.strip() and not line.lstrip().startswith('#')]
            cycles = {tuple(line.split()) for line in jar.read('jenkins/split-plugin-cycles.txt').decode().splitlines()
                      if line.strip() and not line.lstrip().startswith('#')}
    return split, cycles


def implied_dependencies(name, required_core, split, cycles):
    return [{'name':p, 'version':minimum, 'optional':True} for p, last_core, minimum in split
            if p != name and (name, p) not in cycles and compare_versions(required_core, last_core) <= 0]


def resolve(catalog, roots, core, split=(), cycles=frozenset(), max_steps=50000):
    """Deterministic bounded search: latest stable compatible versions, exact roots honoured.

    Only mandatory dependencies introduce plugins. Optional minimums apply if the
    target is otherwise selected. Backtracking handles constraints discovered later.
    No candidate is published if any required version/core cannot be satisfied.
    """
    catalog = catalog.get('plugins', {})
    domains = {}; steps = 0; conflict = 'unknown dependency'
    def domain(name):
        if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9_.-]+',name):
            raise ValueError('Invalid metadata dependency ID: ' + repr(name))
        if name not in domains:
            options = []
            for version, record in catalog.get(name, {}).items():
                if not release_version(version): continue
                if record.get('name') != name or record.get('version') != version:
                    raise ValueError('Metadata identity mismatch for ' + name + ':' + version)
                required = record.get('requiredCore')
                if not required: raise ValueError('Metadata missing requiredCore for ' + name + ':' + version)
                if compare_versions(required, core) > 0: continue
                if roots.get(name, 'latest') not in ('latest', version): continue
                deps = record.get('dependencies')
                if not isinstance(deps, list): raise ValueError('Metadata missing dependencies for ' + name)
                for dep in deps:
                    if not isinstance(dep,dict) or not isinstance(dep.get('name'),str) or not re.fullmatch(r'[A-Za-z0-9_.-]+',dep['name']):
                        raise ValueError('Invalid metadata dependency ID for ' + name)
                    if not isinstance(dep.get('optional'), bool): raise ValueError('Invalid optional dependency flag for ' + name)
                    version_items(dep['version'])
                options.append(record)
            domains[name] = sorted(options, key=cmp_to_key(lambda a,b: compare_versions(a['version'], b['version'])), reverse=True)
        return domains[name]
    def search(chosen):
        nonlocal steps, conflict
        steps += 1
        if steps > max_steps: raise ValueError('Dependency search limit reached; narrow requested versions; old lock retained')
        required = set(roots); minimums = {}; edges = []
        for name, record in chosen.items():
            implied = implied_dependencies(name, record['requiredCore'], split, cycles)
            required.update(dep['name'] for dep in implied)
            for dep in record['dependencies'] + implied:
                edges.append((name, dep))
                if not dep['optional']: required.add(dep['name'])
        for parent, dep in edges:
            if not dep['optional'] or dep['name'] in required:
                minimums.setdefault(dep['name'], []).append((dep['version'], parent))
        choices = {}
        for name in sorted(required):
            minimum = minimums.get(name, [])
            valid = lambda r: all(compare_versions(r['version'], v) >= 0 for v,_ in minimum)
            if name in chosen:
                if not valid(chosen[name]):
                    conflict = name + ' violates ' + repr(minimum); return None
            else:
                choices[name] = [r for r in domain(name) if valid(r)]
                if not choices[name]:
                    conflict = '{} (requested {}, required by {}, Jenkins {})'.format(name, roots.get(name, 'dependency'), minimum, core)
                    return None
        if not choices:
            # Reject a mandatory cycle here so an older valid candidate can be
            # tried, rather than discovering the cycle only after downloads.
            visiting = set(); complete = set()
            def acyclic(name):
                if name in visiting: return False
                if name in complete: return True
                visiting.add(name)
                for child in chosen[name]['dependencies']:
                    if not child['optional'] and not acyclic(child['name']): return False
                visiting.remove(name); complete.add(name); return True
            if not all(acyclic(name) for name in chosen):
                conflict = 'mandatory plugin dependency cycle'; return None
            return chosen
        name = min(choices, key=lambda n:(len(choices[n]), n))
        for record in choices[name]:
            result = search(dict(chosen, **{name:record}))
            if result is not None: return result
        return None
    result = search({})
    if result is None: raise ValueError('No compatible plugin set: ' + conflict + '; old lock retained')
    return dict(sorted(result.items()))


def validate(lock, roots, versions):
    if not re.fullmatch(r'[0-9]+\.[0-9]+(?:\.[0-9]+)?', versions['JENKINS_VERSION']):
        raise ValueError('Use an exact stable Jenkins core version')
    if not re.fullmatch(r'[0-9a-f]{64}',versions['JENKINS_SHA']):
        raise ValueError('Configured Jenkins SHA-256 is invalid')
    if lock.get("schema_version") not in (1, 2):
        raise ValueError("Unsupported plugin lock format")
    if ((lock["plugins_txt_sha256"] != sha256(roots)) if lock["schema_version"] == 1 else
            (lock["plugin_requests_sha256"] != requests_sha256(roots))):
        raise ValueError("plugins.txt changed; run python3 jenkins_install/plugin_lock.py refresh and test the new lock")
    if (lock["jenkins"]["version"] != versions["JENKINS_VERSION"] or
            lock["jenkins"]["sha256"] != versions["JENKINS_SHA"]):
        raise ValueError("Dockerfile Jenkins settings differ from the lock; refresh and test the lock together")
    ids = set()
    for plugin in lock["plugins"]:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", plugin["id"]) or plugin["id"] in ids:
            raise ValueError("Invalid or duplicate plugin ID: " + plugin["id"])
        ids.add(plugin["id"])
        if not re.fullmatch(r"[A-Za-z0-9_.+-]+", plugin["version"]) or plugin["version"] in ("latest", "experimental"):
            raise ValueError("Every locked plugin needs an exact version")
        if not re.fullmatch(r"[0-9a-f]{64}", plugin["sha256"]):
            raise ValueError("Invalid SHA-256 for " + plugin["id"])
        expected_url = DOWNLOADS + "/plugins/{}/{}/{}.hpi".format(
            plugin["id"], quote(plugin["version"], safe=""), plugin["id"])
        if plugin["url"] != expected_url:
            raise ValueError("Unexpected artifact URL for " + plugin["id"])
    requested = read_roots(roots)
    if not requested.keys() <= ids:
        raise ValueError("Lock is missing requested plugins: " + ", ".join(sorted(requested.keys() - ids)))
    by_id = {p['id']:p['version'] for p in lock['plugins']}
    for name, version in requested.items():
        if version != 'latest' and by_id[name] != version:
            raise ValueError('Lock disagrees with exact requested version: ' + name)
    if lock["jenkins"]["url"] != DOWNLOADS + "/war/{}/jenkins.war".format(versions["JENKINS_VERSION"]):
        raise ValueError("Unexpected Jenkins WAR URL")


def validate_archives(lock, directory, split=(), cycles=frozenset()):
    """Validate actual archive identities, minimum core AND dependency versions."""
    selected = {p['id']:p['version'] for p in lock['plugins']}; graph = {}
    for plugin in lock['plugins']:
        name = plugin['id']; attrs = manifest(directory / (name + '.jpi'))
        if attrs.get('Short-Name') != name or attrs.get('Plugin-Version') != plugin['version']:
            raise ValueError('Plugin archive identity differs from lock: ' + name)
        required = attrs.get('Jenkins-Version', attrs.get('Hudson-Version'))
        if not required or compare_versions(required, lock['jenkins']['version']) > 0:
            raise ValueError(name + ' requires Jenkins ' + str(required))
        graph[name] = []
        implied = implied_dependencies(name, required, split, cycles)
        for dep in dependencies(attrs) + implied:
            other = dep['name']
            if other not in selected:
                if dep['optional'] and dep not in implied: continue
                raise ValueError(name + ' is missing required dependency ' + other)
            if compare_versions(selected[other], dep['version']) < 0:
                raise ValueError('{} requires {} >= {}, locked {}'.format(name, other, dep['version'], selected[other]))
            if not dep['optional']: graph[name].append(other)
    visiting = set(); done = set()
    def visit(name):
        if name in visiting: raise ValueError('Mandatory plugin dependency cycle at ' + name)
        if name in done: return
        visiting.add(name)
        for child in graph[name]: visit(child)
        visiting.remove(name); done.add(name)
    for name in graph: visit(name)


def install(lock, install_dir, ref_dir):
    install_dir.mkdir(parents=True, exist_ok=True)
    ref_dir.mkdir(parents=True, exist_ok=True)
    target = ref_dir / "plugins"
    if target.exists() and any(target.iterdir()):
        raise ValueError("Install into an empty reference plugin directory to avoid mixing plugin sets")
    # Publish the WAR and plugin directory only after all downloads pass verification.
    with tempfile.TemporaryDirectory(prefix=".jenkins-install-", dir=install_dir) as temp:
        stage = Path(temp)
        plugins = stage / "plugins"
        plugins.mkdir()
        download_artifact(lock["jenkins"]["url"], stage / "jenkins.war", lock["jenkins"]["sha256"])
        for plugin in lock["plugins"]:
            print("Downloading {}:{}".format(plugin["id"], plugin["version"]), flush=True)
            download_artifact(plugin["url"], plugins / (plugin["id"] + ".jpi"), plugin["sha256"])
        split, cycles = war_details(stage / "jenkins.war", lock["jenkins"]["version"])
        validate_archives(lock, plugins, split, cycles)
        if target.exists():
            target.rmdir()
        plugins.replace(target)
        (stage / "jenkins.war").replace(install_dir / "jenkins.war")
        (ref_dir / "plugins.txt").write_text("".join(
            "{}:{}\n".format(p["id"], p["version"]) for p in lock["plugins"]))
    print("Installed {} locked plugins for Jenkins {}".format(len(lock["plugins"]), lock["jenkins"]["version"]))


def refresh(args):
    """Host-only refresh. Uses Python stdlib, HTTPS metadata and actual archives."""
    versions = docker_versions(); core = versions['JENKINS_VERSION']
    roots_hash = requests_sha256(args.roots); roots = read_roots(args.roots)
    with tempfile.TemporaryDirectory(prefix='cd3-jenkins-refresh-') as temp:
        work = Path(temp); plugins = work / 'plugins'; plugins.mkdir()
        # Explicit local snapshots support offline repeatability and fault tests.
        # Normal refresh always fetches current metadata over verified HTTPS.
        metadata_path = args.metadata or work / 'plugin-versions.json'
        warnings_path = args.update_center or work / 'update-center.json'
        if not args.metadata: download(PLUGIN_METADATA, metadata_path)
        if not args.update_center: download(ADVISORY_METADATA, warnings_path)
        metadata = json.loads(metadata_path.read_text(encoding='utf-8'))
        warnings = json.loads(warnings_path.read_text(encoding='utf-8')).get('warnings', [])
        war_url = DOWNLOADS + '/war/' + core + '/jenkins.war'
        download_artifact(war_url, work / 'jenkins.war', versions['JENKINS_SHA'])
        split, cycles = war_details(work / 'jenkins.war', core)
        chosen = resolve(metadata, roots, core, split, cycles)
        locked = []
        for name, record in chosen.items():
            version = record['version']
            url = DOWNLOADS + '/plugins/{}/{}/{}.hpi'.format(name, quote(version, safe=''), name)
            if record.get('url') != url: raise ValueError('Unexpected metadata URL for ' + name)
            try:
                checksum = base64.b64decode(record['sha256'], validate=True).hex()
            except (KeyError, ValueError) as error:
                raise ValueError('Metadata missing valid SHA-256 for ' + name) from error
            if len(checksum) != 64: raise ValueError('Metadata missing valid SHA-256 for ' + name)
            print('Verifying {}:{}'.format(name, version), flush=True)
            download_artifact(url, plugins / (name+'.jpi'), checksum)
            locked.append({'id':name,'version':version,'url':url,'sha256':checksum})
        advisories = []
        selected = dict({name:r['version'] for name,r in chosen.items()}, core=core)
        for warning in warnings:
            name = warning.get('name')
            if name not in selected: continue
            for rule in warning.get('versions', []):
                try:
                    affected = re.fullmatch(rule['pattern'], selected[name])
                except re.error as error:
                    raise ValueError('Unsupported security advisory pattern; old lock retained: ' + warning['id']) from error
                if affected:
                    advisories.append({k:warning.get(k) for k in ('id','name','message','url')}); break
        lock = {'schema_version':2,'jenkins':{'version':core,'url':war_url,'sha256':versions['JENKINS_SHA']},
                'generator':{'name':'cd3-python','version':1,'metadata_timestamp':metadata.get('generationTimestamp'),'metadata_sha256':sha256(metadata_path),
                             'update_center_sha256':sha256(warnings_path)},
                'plugin_requests_sha256':roots_hash,'plugins':locked,
                'security_warnings':sorted(advisories,key=lambda w:(w['name'],w['id']))}
        validate(lock,args.roots,versions); validate_archives(lock,plugins,split,cycles)
        if roots_hash != requests_sha256(args.roots) or versions != docker_versions():
            raise ValueError('Inputs changed during refresh; old lock retained')
        payload = json.dumps(lock,indent=2)+'\n'
        for warning in lock['security_warnings']:
            print('SECURITY REVIEW: {} {}: {} ({})'.format(warning['name'],warning['id'],warning['message'],warning['url']),file=sys.stderr)
        # A lock is a candidate until the normal image/Jenkins release tests pass.
        args.lock.parent.mkdir(parents=True,exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=args.lock.name+'.',suffix='.tmp',dir=args.lock.parent)
        try:
            with os.fdopen(fd,'w',encoding='utf-8',newline='\n') as f:
                f.write(payload); f.flush(); os.fsync(f.fileno())
            os.replace(temporary,args.lock)
        finally:
            Path(temporary).unlink(missing_ok=True)
        print('Generated candidate lock: {} plugins for Jenkins {}. Review advisories and run normal image/Jenkins tests before committing.'.format(len(locked),core))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("refresh", "install", "check"))
    parser.add_argument("--lock", type=Path, default=HERE / "plugins.lock.json")
    parser.add_argument("--roots", type=Path, default=HERE / "plugins.txt")
    parser.add_argument("--metadata", type=Path, help="Explicit local official metadata snapshot for reproducible/offline refresh")
    parser.add_argument("--update-center", type=Path, help="Matching local update-center snapshot for advisory review")
    parser.add_argument("--install-dir", type=Path, default=Path("/usr/share/jenkins"))
    parser.add_argument("--ref-dir", type=Path, default=Path("/usr/share/jenkins/ref"))
    parser.add_argument("--jenkins-version")
    parser.add_argument("--jenkins-sha")
    args = parser.parse_args()
    if args.command == "refresh":
        refresh(args)
        return
    if args.command == 'install' and (not args.jenkins_version or not args.jenkins_sha):
        parser.error('install requires --jenkins-version and --jenkins-sha')
    versions = ({"JENKINS_VERSION": args.jenkins_version, "JENKINS_SHA": args.jenkins_sha}
                if args.command == "install" else docker_versions())
    lock = json.loads(args.lock.read_text(encoding='utf-8'))
    validate(lock, args.roots, versions)
    if args.command == "install":
        install(lock, args.install_dir, args.ref_dir)
    else:
        print("Lock matches Dockerfile and plugins.txt: {} plugins".format(len(lock["plugins"])))



# The VersionNumber comparison algorithm above is adapted from Jenkins
# lib-version-number, originally ASF/Mercury contributors. Modified to Python;
# stable production versions only, no wildcard constraints. That adaptation is
# licensed under Apache-2.0; its full license is included below for redistribution.
VERSION_COMPARISON_LICENSE = r"""

                                 Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/licenses/

   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

   1. Definitions.

      "License" shall mean the terms and conditions for use, reproduction,
      and distribution as defined by Sections 1 through 9 of this document.

      "Licensor" shall mean the copyright owner or entity authorized by
      the copyright owner that is granting the License.

      "Legal Entity" shall mean the union of the acting entity and all
      other entities that control, are controlled by, or are under common
      control with that entity. For the purposes of this definition,
      "control" means (i) the power, direct or indirect, to cause the
      direction or management of such entity, whether by contract or
      otherwise, or (ii) ownership of fifty percent (50%) or more of the
      outstanding shares, or (iii) beneficial ownership of such entity.

      "You" (or "Your") shall mean an individual or Legal Entity
      exercising permissions granted by this License.

      "Source" form shall mean the preferred form for making modifications,
      including but not limited to software source code, documentation
      source, and configuration files.

      "Object" form shall mean any form resulting from mechanical
      transformation or translation of a Source form, including but
      not limited to compiled object code, generated documentation,
      and conversions to other media types.

      "Work" shall mean the work of authorship, whether in Source or
      Object form, made available under the License, as indicated by a
      copyright notice that is included in or attached to the work
      (an example is provided in the Appendix below).

      "Derivative Works" shall mean any work, whether in Source or Object
      form, that is based on (or derived from) the Work and for which the
      editorial revisions, annotations, elaborations, or other modifications
      represent, as a whole, an original work of authorship. For the purposes
      of this License, Derivative Works shall not include works that remain
      separable from, or merely link (or bind by name) to the interfaces of,
      the Work and Derivative Works thereof.

      "Contribution" shall mean any work of authorship, including
      the original version of the Work and any modifications or additions
      to that Work or Derivative Works thereof, that is intentionally
      submitted to Licensor for inclusion in the Work by the copyright owner
      or by an individual or Legal Entity authorized to submit on behalf of
      the copyright owner. For the purposes of this definition, "submitted"
      means any form of electronic, verbal, or written communication sent
      to the Licensor or its representatives, including but not limited to
      communication on electronic mailing lists, source code control systems,
      and issue tracking systems that are managed by, or on behalf of, the
      Licensor for the purpose of discussing and improving the Work, but
      excluding communication that is conspicuously marked or otherwise
      designated in writing by the copyright owner as "Not a Contribution."

      "Contributor" shall mean Licensor and any individual or Legal Entity
      on behalf of whom a Contribution has been received by Licensor and
      subsequently incorporated within the Work.

   2. Grant of Copyright License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      copyright license to reproduce, prepare Derivative Works of,
      publicly display, publicly perform, sublicense, and distribute the
      Work and such Derivative Works in Source or Object form.

   3. Grant of Patent License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      (except as stated in this section) patent license to make, have made,
      use, offer to sell, sell, import, and otherwise transfer the Work,
      where such license applies only to those patent claims licensable
      by such Contributor that are necessarily infringed by their
      Contribution(s) alone or by combination of their Contribution(s)
      with the Work to which such Contribution(s) was submitted. If You
      institute patent litigation against any entity (including a
      cross-claim or counterclaim in a lawsuit) alleging that the Work
      or a Contribution incorporated within the Work constitutes direct
      or contributory patent infringement, then any patent licenses
      granted to You under this License for that Work shall terminate
      as of the date such litigation is filed.

   4. Redistribution. You may reproduce and distribute copies of the
      Work or Derivative Works thereof in any medium, with or without
      modifications, and in Source or Object form, provided that You
      meet the following conditions:

      (a) You must give any other recipients of the Work or
          Derivative Works a copy of this License; and

      (b) You must cause any modified files to carry prominent notices
          stating that You changed the files; and

      (c) You must retain, in the Source form of any Derivative Works
          that You distribute, all copyright, patent, trademark, and
          attribution notices from the Source form of the Work,
          excluding those notices that do not pertain to any part of
          the Derivative Works; and

      (d) If the Work includes a "NOTICE" text file as part of its
          distribution, then any Derivative Works that You distribute must
          include a readable copy of the attribution notices contained
          within such NOTICE file, excluding those notices that do not
          pertain to any part of the Derivative Works, in at least one
          of the following places: within a NOTICE text file distributed
          as part of the Derivative Works; within the Source form or
          documentation, if provided along with the Derivative Works; or,
          within a display generated by the Derivative Works, if and
          wherever such third-party notices normally appear. The contents
          of the NOTICE file are for informational purposes only and
          do not modify the License. You may add Your own attribution
          notices within Derivative Works that You distribute, alongside
          or as an addendum to the NOTICE text from the Work, provided
          that such additional attribution notices cannot be construed
          as modifying the License.

      You may add Your own copyright statement to Your modifications and
      may provide additional or different license terms and conditions
      for use, reproduction, or distribution of Your modifications, or
      for any such Derivative Works as a whole, provided Your use,
      reproduction, and distribution of the Work otherwise complies with
      the conditions stated in this License.

   5. Submission of Contributions. Unless You explicitly state otherwise,
      any Contribution intentionally submitted for inclusion in the Work
      by You to the Licensor shall be under the terms and conditions of
      this License, without any additional terms or conditions.
      Notwithstanding the above, nothing herein shall supersede or modify
      the terms of any separate license agreement you may have executed
      with Licensor regarding such Contributions.

   6. Trademarks. This License does not grant permission to use the trade
      names, trademarks, service marks, or product names of the Licensor,
      except as required for reasonable and customary use in describing the
      origin of the Work and reproducing the content of the NOTICE file.

   7. Disclaimer of Warranty. Unless required by applicable law or
      agreed to in writing, Licensor provides the Work (and each
      Contributor provides its Contributions) on an "AS IS" BASIS,
      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
      implied, including, without limitation, any warranties or conditions
      of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A
      PARTICULAR PURPOSE. You are solely responsible for determining the
      appropriateness of using or redistributing the Work and assume any
      risks associated with Your exercise of permissions under this License.

   8. Limitation of Liability. In no event and under no legal theory,
      whether in tort (including negligence), contract, or otherwise,
      unless required by applicable law (such as deliberate and grossly
      negligent acts) or agreed to in writing, shall any Contributor be
      liable to You for damages, including any direct, indirect, special,
      incidental, or consequential damages of any character arising as a
      result of this License or out of the use or inability to use the
      Work (including but not limited to damages for loss of goodwill,
      work stoppage, computer failure or malfunction, or any and all
      other commercial damages or losses), even if such Contributor
      has been advised of the possibility of such damages.

   9. Accepting Warranty or Additional Liability. While redistributing
      the Work or Derivative Works thereof, You may choose to offer,
      and charge a fee for, acceptance of support, warranty, indemnity,
      or other liability obligations and/or rights consistent with this
      License. However, in accepting such obligations, You may act only
      on Your own behalf and on Your sole responsibility, not on behalf
      of any other Contributor, and only if You agree to indemnify,
      defend, and hold each Contributor harmless for any liability
      incurred by, or claims asserted against, such Contributor by reason
      of your accepting any such warranty or additional liability.

   END OF TERMS AND CONDITIONS

   APPENDIX: How to apply the Apache License to your work.

      To apply the Apache License to your work, attach the following
      boilerplate notice, with the fields enclosed by brackets "[]"
      replaced with your own identifying information. (Don't include
      the brackets!)  The text should be enclosed in the appropriate
      comment syntax for the file format. We also recommend that a
      file or class name and description of purpose be included on the
      same "printed page" as the copyright notice for easier
      identification within third-party archives.

   Copyright [yyyy] [name of copyright owner]

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.

"""

if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError) as error:
        print("Jenkins packaging error: " + str(error), file=sys.stderr)
        sys.exit(1)
