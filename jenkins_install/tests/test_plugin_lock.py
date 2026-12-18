r"""Run these commands from the CD3 repo root.

1. Run the fast tests with Python 3.9+.

   python3 jenkins_install/tests/test_plugin_lock.py -v

   Check that the output ends with OK.

2. Build the CD3 image from scratch.

   docker build --no-cache --platform linux/amd64 -t cd3:jenkins-test .

3. Run the Jenkins smoke test on that image.

   python3 jenkins_install/tests/test_plugin_lock.py \
     --smoke-image cd3:jenkins-test \
     --evidence ../jenkins-smoke

4. Check that the stock CD3 Jenkins job passed.

   grep -F '"result": "SUCCESS"' ../jenkins-smoke/results.json
   grep -F 'Finished: SUCCESS' ../jenkins-smoke/terraform-job.log
"""
import base64
from contextlib import contextmanager
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
from urllib.request import Request, build_opener
from zipfile import ZipFile

sys.path.insert(0, os.environ.get('JENKINS_INSTALL', str(Path(__file__).resolve().parents[1])))
import plugin_lock as packaging


def archive(name, version, core='2.516.3', dependencies=''):
    output = io.BytesIO()
    with ZipFile(output, 'w') as z:
        z.writestr('META-INF/MANIFEST.MF', 'Manifest-Version: 1.0\r\nShort-Name: {}\r\nPlugin-Version: {}\r\nJenkins-Version: {}\r\nPlugin-Dependencies: {}\r\n\r\n'.format(name,version,core,dependencies))
    return output.getvalue()


def war(core='2.516.3', split='', cycles=''):
    jar=io.BytesIO(); result=io.BytesIO()
    with ZipFile(jar,'w') as z:
        z.writestr('jenkins/split-plugins.txt',split)
        z.writestr('jenkins/split-plugin-cycles.txt',cycles)
    with ZipFile(result,'w') as z:
        z.writestr('META-INF/MANIFEST.MF','Manifest-Version: 1.0\r\nJenkins-Version: '+core+'\r\n\r\n')
        z.writestr('WEB-INF/lib/jenkins-core-'+core+'.jar',jar.getvalue())
    return result.getvalue()


def record(name, version, core='2.516.3', deps=(), data=None):
    data=data or archive(name,version,core)
    return {'name':name,'version':version,'requiredCore':core,'dependencies':list(deps),
            'url':packaging.DOWNLOADS+'/plugins/{}/{}/{}.hpi'.format(name,version,name),
            'sha256':base64.b64encode(packaging.hashlib.sha256(data).digest()).decode()}


def dep(name, version, optional=False):
    return {'name':name,'version':version,'optional':optional}


def catalog(*records):
    result={'plugins':{}}
    for r in records: result['plugins'].setdefault(r['name'],{})[r['version']]=r
    return result


@contextmanager
def artifact_server(routes):
    requests=[]
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path=self.path.split('?',1)[0]; requests.append(path)
            if path not in routes: self.send_error(404); return
            value=routes[path]
            if isinstance(value, list):
                value = value.pop(0)
            if isinstance(value, int):
                if value != 200:
                    self.send_error(value)
                    return
                value = b'recovered'
            if isinstance(value, dict) and 'redirect' in value:
                self.send_response(302)
                self.send_header('Location', value['redirect'])
                self.end_headers()
                return
            status = 200
            headers = {}
            if isinstance(value, dict):
                status = value.get('status', 200)
                headers = value.get('headers', {})
                value = value['body']
            self.send_response(status)
            for name, header in headers.items():
                self.send_header(name, header)
            self.end_headers()
            if isinstance(value,Path):
                with value.open('rb') as stream: shutil.copyfileobj(stream,self.wfile)
            else: self.wfile.write(value)
        def log_message(self,*args): pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
    try: yield 'http://127.0.0.1:'+str(server.server_port), requests
    finally: server.shutdown(); server.server_close(); thread.join()


def fixture_opener(base, *handlers):
    opener = build_opener(*handlers)
    open_url = opener.open

    def open_fixture(url, *args, **kwargs):
        if url.startswith(packaging.DOWNLOADS + '/'):
            path = url[len(packaging.DOWNLOADS):]
        else:
            source = urlsplit(url)
            path = '/' + source.netloc + source.path
        return open_url(base + path, *args, **kwargs)

    return SimpleNamespace(open=open_fixture)


@contextmanager
def jenkins_downloads(routes):
    # Route requests to the fixture at the HTTP boundary, after HTTPS URL validation.
    with artifact_server(routes) as (base, requests):
        with patch.object(packaging, 'build_opener', side_effect=partial(fixture_opener, base)):
            yield requests


class VersionTests(unittest.TestCase):
    def test_jenkins_version_number_vectors(self):
        # Published Jenkins VersionNumber tests, plus incremental numeric traps.
        chains=[['2.0.ea','2.0','2.0.0.99','2.0.1-SNAPSHOT','2.0.1','2.1-SNAPSHOT','2.1'],
                ['3.12.0.0','3.12.0-44.v1234deadbeef','3.12.0-55.v1234deadbeef','3.12.1-66.v1234deadbeef'],
                ['99.v1234deadbeef','99.5.vabcd1234abcd','99.10.vabcd1234abcd','100.vdead9876beef'],
                ['1.1','200.vabcd1234abcd','391-ve4a_38c1b_cf4b_'],
                ['2.0-alpha-1-rc9999.abc123def456','2.0-alpha-1','2.0'],
                ['2.0.ea','2.0.ea1','2.0.ea2'],['1.0-alpha1','1.0-beta1','1.0-rc1','1.0','1.0-sp1']]
        for chain in chains:
            for i,a in enumerate(chain):
                for b in chain[i+1:]:
                    with self.subTest(a=a,b=b):
                        self.assertLess(packaging.compare_versions(a,b),0)
                        self.assertGreater(packaging.compare_versions(b,a),0)
        for a,b in [('2.0.0','2.0'),('2.0.ea','2.0.ea0'),('1.0-final','1'),('1.0-ga','1'),('1.0-cr1','1.0-rc1')]:
            self.assertEqual(packaging.compare_versions(a,b),0,(a,b))

    def test_wildcards_fail_closed_instead_of_approximating_jenkins(self):
        with self.assertRaises(ValueError): packaging.compare_versions('2.0.*','2.0.1')

    def test_prerelease_candidates_are_not_selected_automatically(self):
        for value in ['latest','experimental','1.0-SNAPSHOT','1.0-rc1','1.0-20260101.010101-1','../evil','1.0 beta']:
            self.assertFalse(packaging.release_version(value),value)


class ResolverTests(unittest.TestCase):
    def resolve(self,*records,roots=None,**kw):
        return packaging.resolve(catalog(*records),roots or {'parent':'latest'},'2.516.3',**kw)

    def test_new_incompatible_root_uses_latest_compatible_stable(self):
        result=self.resolve(record('parent','1'),record('parent','2',core='999.0'),record('parent','3-rc1'))
        self.assertEqual(result['parent']['version'],'1')

    def test_backtracks_parent_when_dependency_needs_future_core(self):
        result=self.resolve(record('parent','2',deps=[dep('child','2')]),record('parent','1',deps=[dep('child','1')]),
                            record('child','2',core='999.0'),record('child','1'))
        self.assertEqual({n:r['version'] for n,r in result.items()},{'parent':'1','child':'1'})

    def test_unchanged_pinned_parent_ignores_incompatible_new_transitive_release(self):
        result=self.resolve(record('parent','1',deps=[dep('child','1')]),
            record('child','2',deps=[dep('grandchild','999')]),record('child','1'),
            record('grandchild','999',core='999.0'),roots={'parent':'1'})
        self.assertEqual({n:r['version'] for n,r in result.items()},{'parent':'1','child':'1'})

    def test_exact_root_pin_is_never_silently_upgraded_or_downgraded(self):
        with self.assertRaisesRegex(ValueError,'No compatible plugin set'):
            self.resolve(record('parent','2',deps=[dep('child','2')]),record('parent','1'),record('child','1'),roots={'parent':'2'})

    def test_shared_dependency_minimum_is_enforced(self):
        result=self.resolve(record('parent','1',deps=[dep('child','1'),dep('other','1')]),
            record('other','1',deps=[dep('child','2')]),record('child','1'),record('child','2'))
        self.assertEqual(result['child']['version'],'2')

    def test_absent_optional_dependency_does_not_get_installed(self):
        self.assertEqual(set(self.resolve(record('parent','1',deps=[dep('missing','999',True)]))),{'parent'})

    def test_present_optional_dependency_minimum_is_enforced(self):
        result=self.resolve(record('parent','2',deps=[dep('child','2',True)]),record('parent','1'),record('child','1'),
                            roots={'parent':'latest','child':'1'})
        self.assertEqual(result['parent']['version'],'1')

    def test_optional_dependency_cycle_is_allowed(self):
        result=self.resolve(record('parent','1',deps=[dep('child','1')]),record('child','1',deps=[dep('parent','1',True)]))
        self.assertEqual(set(result),{'parent','child'})

    def test_mandatory_cycle_backtracks_to_valid_older_parent(self):
        result=self.resolve(record('parent','2',deps=[dep('child','1')]),record('parent','1'),
                            record('child','1',deps=[dep('parent','2')]))
        self.assertEqual(set(result),{'parent'})
        self.assertEqual(result['parent']['version'],'1')

    def test_missing_dependency_fails(self):
        with self.assertRaisesRegex(ValueError,'missing'):
            self.resolve(record('parent','1',deps=[dep('missing','1')]))

    def test_war_implied_plugins_are_explicit_and_cycle_breaks_respected(self):
        result=self.resolve(record('parent','1',core='1.0'),record('child','1'),split=[['child','2.0','1']])
        self.assertIn('child',result)
        result=self.resolve(record('parent','1',core='1.0'),split=[['child','2.0','1']],cycles={('parent','child')})
        self.assertEqual(set(result),{'parent'})

    def test_unsafe_metadata_dependency_path_rejected_before_download(self):
        with self.assertRaisesRegex(ValueError,'dependency ID'):
            self.resolve(record('parent','1',deps=[dep('../escape','1')]))

    def test_search_is_bounded(self):
        with self.assertRaisesRegex(ValueError,'search limit'):
            self.resolve(record('parent','1'),max_steps=0)

    def test_metadata_identity_and_optional_flags_are_checked(self):
        r=record('parent','1'); r['name']='wrong'
        with self.assertRaisesRegex(ValueError,'identity'): packaging.resolve({'plugins':{'parent':{'1':r}}},{'parent':'latest'},'2.516.3')
        with self.assertRaisesRegex(ValueError,'optional'):
            self.resolve(record('parent','1',deps=[{'name':'child','version':'1','optional':'false'}]))


class LockTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup); self.root=Path(temp.name)
        self.roots=self.root/'plugins.txt'; self.roots.write_text('example:latest\n')
        self.war=war(); self.plugin=archive('example','1.0')
        digest=lambda data:packaging.hashlib.sha256(data).hexdigest()
        self.versions={'JENKINS_VERSION':'2.516.3','JENKINS_SHA':digest(self.war)}
        self.lock={'schema_version':2,'plugin_requests_sha256':packaging.requests_sha256(self.roots),
            'jenkins':{'version':'2.516.3','url':packaging.DOWNLOADS+'/war/2.516.3/jenkins.war','sha256':digest(self.war)},
            'plugins':[{'id':'example','version':'1.0','url':packaging.DOWNLOADS+'/plugins/example/1.0/example.hpi','sha256':digest(self.plugin)}]}
        self.routes={'/war/2.516.3/jenkins.war':self.war,'/plugins/example/1.0/example.hpi':self.plugin}
        self.metadata=self.root/'metadata.json'; self.update=self.root/'update.json'; self.update.write_text('{"warnings":[]}')
        self.output=self.root/'plugins.lock.json'; self.output.write_text('previous approved lock')
        self.metadata.write_text(json.dumps(catalog(record('example','1.0',data=self.plugin))))

    def install(self,suffix=''):
        packaging.validate(self.lock,self.roots,self.versions)
        packaging.install(self.lock,self.root/('install'+suffix),self.root/('ref'+suffix))

    def refresh(self):
        args=SimpleNamespace(roots=self.roots,lock=self.output,metadata=self.metadata,update_center=self.update)
        with patch.object(packaging,'docker_versions',return_value=self.versions),patch('subprocess.Popen',side_effect=AssertionError('No external programs allowed in refresh')):
            packaging.refresh(args)

    def test_refresh_is_python_only_and_deterministic(self):
        with jenkins_downloads(self.routes):
            self.refresh(); first=self.output.read_bytes(); self.refresh()
        self.assertEqual(first,self.output.read_bytes())
        lock=json.loads(first); self.assertEqual(lock['schema_version'],2); self.assertNotIn('plugin_manager',lock)

    def test_refresh_drift_and_incompatibility_preserve_old_lock(self):
        self.metadata.write_text(json.dumps(catalog(record('example','999',core='999.0'))))
        with jenkins_downloads(self.routes):
            with self.assertRaisesRegex(ValueError,'No compatible'): self.refresh()
        self.assertEqual(self.output.read_text(),'previous approved lock')

    def test_refresh_rejects_metadata_hash_disagreement_and_preserves_lock(self):
        self.routes['/plugins/example/1.0/example.hpi']=b'corrupted'
        with jenkins_downloads(self.routes):
            with self.assertRaisesRegex(ValueError,'SHA-256 mismatch'): self.refresh()
        self.assertEqual(self.output.read_text(),'previous approved lock')

    def test_actual_manifest_dependency_overrides_incomplete_metadata(self):
        self.plugin=archive('example','1.0',dependencies='unreported:1.0')
        self.routes['/plugins/example/1.0/example.hpi']=self.plugin
        self.metadata.write_text(json.dumps(catalog(record('example','1.0',data=self.plugin))))
        with jenkins_downloads(self.routes):
            with self.assertRaisesRegex(ValueError,'missing required'): self.refresh()
        self.assertEqual(self.output.read_text(),'previous approved lock')

    def test_changed_inputs_during_refresh_do_not_publish_lock(self):
        original=packaging.download
        def mutate(url,path,expected=None):
            result=original(url,path,expected)
            if url.endswith('example.hpi'): self.roots.write_text('changed:latest\n')
            return result
        with jenkins_downloads(self.routes),patch.object(packaging,'download',side_effect=mutate):
            with self.assertRaisesRegex(ValueError,'plugins.txt changed'): self.refresh()
        self.assertEqual(self.output.read_text(),'previous approved lock')

    def test_invalid_hash_metadata_cannot_bless_downloaded_file(self):
        r=record('example','1.0',data=self.plugin); r['sha256']='not base64'
        self.metadata.write_text(json.dumps(catalog(r)))
        with jenkins_downloads(self.routes):
            with self.assertRaisesRegex(ValueError,'SHA-256'): self.refresh()
        self.assertEqual(self.output.read_text(),'previous approved lock')

    def test_security_advisories_are_recorded_for_review(self):
        self.update.write_text(json.dumps({'warnings':[{'id':'SECURITY-TEST','name':'example','message':'fixture warning','url':'https://example.invalid/advisory','versions':[{'pattern':'1[.]0'}]}]}))
        with jenkins_downloads(self.routes): self.refresh()
        self.assertEqual(json.loads(self.output.read_text())['security_warnings'][0]['id'],'SECURITY-TEST')

    def test_fresh_installs_ignore_future_metadata(self):
        self.routes['/update-center.json']=b'{"plugins":{"example":{"version":"999","requiredCore":"999"}}}'
        with jenkins_downloads(self.routes) as requests:
            self.install('a'); self.install('b')
        self.assertEqual(requests, ['/war/2.516.3/jenkins.war', '/plugins/example/1.0/example.hpi'] * 2)
        for suffix in ['a','b']: self.assertEqual((self.root/('ref'+suffix)/'plugins/example.jpi').read_bytes(),self.plugin)

    def test_official_archive_supplies_war_and_plugin_after_both_mirrors(self):
        war_path = '/war-stable/2.516.3/jenkins.war'
        plugin_path = '/plugins/example/1.0/example.hpi'
        routes = {
            '/archives.jenkins.io' + war_path: self.war,
            '/archives.jenkins.io' + plugin_path: self.plugin,
        }
        with jenkins_downloads(routes) as requests:
            self.install()
        self.assertEqual(requests, [
            '/war/2.516.3/jenkins.war',
            '/mirror.freedif.org/jenkins' + war_path,
            '/mirrors.xmission.com/jenkins' + war_path,
            '/archives.jenkins.io' + war_path,
            plugin_path,
            '/mirror.freedif.org/jenkins' + plugin_path,
            '/mirrors.xmission.com/jenkins' + plugin_path,
            '/archives.jenkins.io' + plugin_path,
        ])
        self.assertEqual((self.root/'install/jenkins.war').read_bytes(), self.war)
        self.assertEqual((self.root/'ref/plugins/example.jpi').read_bytes(), self.plugin)

    def test_archive_retries_bad_responses_after_other_sources_fail(self):
        plugin_path = '/plugins/example/1.0/example.hpi'
        archive_path = '/archives.jenkins.io' + plugin_path
        routes = {'/archives.jenkins.io/war-stable/2.516.3/jenkins.war': self.war}
        truncated = {'body': self.plugin[:-5], 'headers': {'Content-Length': str(len(self.plugin))}}
        partial = {'body': self.plugin, 'status': 206}
        corrupt = b'x' * len(self.plugin)
        cases = [(truncated, 'Incomplete response'), (partial, 'Expected HTTP 200, got 206'),
                 (corrupt, 'SHA-256 mismatch')]
        for index, (bad_response, reason) in enumerate(cases):
            with self.subTest(reason=reason):
                suffix = str(index)
                routes[archive_path] = [bad_response, self.plugin]
                errors = io.StringIO()
                with jenkins_downloads(routes) as requests, patch.object(packaging.time, 'sleep'), \
                        patch.object(sys, 'stderr', errors):
                    self.install(suffix)
                self.assertEqual(requests[4:], [
                    plugin_path,
                    '/mirror.freedif.org/jenkins' + plugin_path,
                    '/mirrors.xmission.com/jenkins' + plugin_path,
                    archive_path,
                    archive_path,
                ])
                self.assertIn('Jenkins integrity retry 2/3:', errors.getvalue())
                self.assertIn(reason, errors.getvalue())
                self.assertEqual((self.root/('ref'+suffix)/'plugins/example.jpi').read_bytes(), self.plugin)

    def test_unrecoverable_archive_checksum_leaves_destination_untouched(self):
        plugin_path = '/plugins/example/1.0/example.hpi'
        archive_path = '/archives.jenkins.io' + plugin_path
        output = self.root/'verified.jpi'
        output.write_bytes(self.plugin)
        expected = packaging.hashlib.sha256(self.plugin).hexdigest()
        with jenkins_downloads({archive_path: b'corrupt'}) as requests, patch.object(packaging.time, 'sleep'):
            with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
                packaging.download_artifact(packaging.DOWNLOADS + plugin_path, output, expected)
        self.assertEqual(requests[-3:], [archive_path] * 3)
        self.assertEqual(output.read_bytes(), self.plugin)
        self.assertFalse(output.with_suffix('.jpi.part').exists())

    def test_primary_outage_and_bad_first_mirror_use_xmission(self):
        plugin_path = '/plugins/example/1.0/example.hpi'
        freedif_path = '/mirror.freedif.org/jenkins' + plugin_path
        xmission_path = '/mirrors.xmission.com/jenkins' + plugin_path
        routes = dict(self.routes)
        routes[plugin_path] = [503, 503, 503]
        routes[freedif_path] = b'wrong bytes'
        routes[xmission_path] = self.plugin
        with jenkins_downloads(routes) as requests, patch.object(packaging.time, 'sleep'):
            self.install()
        self.assertEqual(requests[1:], [plugin_path] * 3 + [freedif_path] * 3 + [xmission_path])
        self.assertEqual((self.root/'ref/plugins/example.jpi').read_bytes(), self.plugin)

    def test_unapproved_https_redirect_uses_freedif_without_contacting_target(self):
        plugin_path = '/plugins/example/1.0/example.hpi'
        freedif_path = '/mirror.freedif.org/jenkins' + plugin_path
        for index, host in enumerate(('mirror.freedif.org.example.invalid', 'ftp-nyc.osuosl.org')):
            with self.subTest(host=host):
                routes = dict(self.routes)
                routes[plugin_path] = {'redirect': 'https://' + host + '/jenkins' + plugin_path}
                routes[freedif_path] = self.plugin
                suffix = str(index)
                with jenkins_downloads(routes) as requests, patch.object(
                    packaging.HTTPSHandler, 'https_open',
                    side_effect=AssertionError('The rejected redirect must not open a connection'),
                ):
                    self.install(suffix)
                self.assertEqual(requests[1:], [plugin_path, freedif_path])
                self.assertEqual((self.root/('ref'+suffix)/'plugins/example.jpi').read_bytes(), self.plugin)

    def test_official_metadata_cdn_is_only_allowed_for_refresh_metadata(self):
        metadata = packaging.PLUGIN_METADATA
        cdn = 'https://westeurope.cloudflare.jenkins.io/current/plugin-versions.json'
        redirect = packaging.VerifiedRedirect(metadata)
        routing_url = 'https://mirrors.updates.jenkins.io/current/plugin-versions.json'
        request = redirect.redirect_request(Request(metadata), None, 307, 'Redirect', {}, routing_url)
        self.assertEqual(request.full_url, routing_url)
        request = redirect.redirect_request(request, None, 302, 'Found', {}, cdn)
        self.assertEqual(request.full_url, cdn)
        with self.assertRaisesRegex(ValueError, 'Unapproved Jenkins download host'):
            redirect.redirect_request(Request(metadata), None, 302, 'Found', {},
                                      'https://westeurope.cloudflare.jenkins.io.example.invalid/catalog.json')
        artifact = self.lock['plugins'][0]['url']
        with self.assertRaisesRegex(ValueError, 'Unapproved Jenkins download host'):
            packaging.VerifiedRedirect(artifact).redirect_request(
                Request(artifact), None, 302, 'Found', {}, cdn,
            )

    def test_non_lts_core_uses_archive_weekly_path(self):
        path = '/war/2.600/jenkins.war'
        expected = packaging.hashlib.sha256(self.war).hexdigest()
        with jenkins_downloads({'/archives.jenkins.io' + path: self.war}) as requests:
            packaging.download_artifact(packaging.DOWNLOADS + path, self.root/'jenkins.war', expected)
        self.assertEqual(requests, [
            path, '/mirror.freedif.org/jenkins' + path, '/mirrors.xmission.com/jenkins' + path,
            '/archives.jenkins.io' + path,
        ])

    def test_corrupt_war_plugin_and_missing_artifact_fail_closed(self):
        for path in ['/war/2.516.3/jenkins.war','/plugins/example/1.0/example.hpi']:
            original=self.routes[path]; self.routes[path]=b'corrupt'
            with jenkins_downloads(self.routes), patch.object(packaging.time, 'sleep'):
                with self.assertRaisesRegex(ValueError,'SHA-256 mismatch'): self.install()
            self.routes[path]=original
            self.assertFalse((self.root/'install/jenkins.war').exists())
            self.assertFalse((self.root/'ref/plugins').exists())
        del self.routes['/war/2.516.3/jenkins.war']
        with jenkins_downloads(self.routes):
            with self.assertRaisesRegex(ValueError, 'Unable to download locked Jenkins artifact.*Tried:'):
                self.install()
        self.assertFalse(list((self.root/'install').glob('.jenkins-install-*')))

    def test_archive_identity_core_and_required_dependencies_checked(self):
        for data,message in [(archive('wrong','1.0'),'identity'),(archive('example','1.0',core='999.0'),'requires Jenkins'),(archive('example','1.0',dependencies='missing:1'),'missing required')]:
            self.routes['/plugins/example/1.0/example.hpi']=data; self.lock['plugins'][0]['sha256']=packaging.hashlib.sha256(data).hexdigest()
            with jenkins_downloads(self.routes):
                with self.assertRaisesRegex(ValueError,message): self.install()

    def test_actual_dependency_version_and_mandatory_cycles_checked(self):
        directory=self.root/'graph'; directory.mkdir()
        (directory/'example.jpi').write_bytes(archive('example','1.0',dependencies='child:2'))
        (directory/'child.jpi').write_bytes(archive('child','1'))
        self.lock['plugins'].append({'id':'child','version':'1'})
        with self.assertRaisesRegex(ValueError,'requires child >= 2'): packaging.validate_archives(self.lock,directory)
        (directory/'example.jpi').write_bytes(archive('example','1.0',dependencies='child:1'))
        (directory/'child.jpi').write_bytes(archive('child','1',dependencies='example:1.0'))
        with self.assertRaisesRegex(ValueError,'cycle'): packaging.validate_archives(self.lock,directory)

    def test_windows_bom_crlf_and_comments_do_not_invalidate_same_requests(self):
        self.roots.write_bytes(b'\xef\xbb\xbf# Windows checkout\r\nexample:latest\r\n')
        packaging.validate(self.lock,self.roots,self.versions)

    def test_exact_pinned_request_must_match_lock(self):
        self.roots.write_text('example:2.0\n')
        self.lock['plugin_requests_sha256']=packaging.requests_sha256(self.roots)
        with self.assertRaisesRegex(ValueError,'exact requested'): packaging.validate(self.lock,self.roots,self.versions)

    def test_redirect_to_untrusted_plain_http_is_rejected(self):
        with jenkins_downloads({'/redirect':{'redirect':'http://example.invalid/unsafe'}}) as requests:
            with self.assertRaisesRegex(ValueError,'HTTPS'): packaging.download(packaging.DOWNLOADS+'/redirect',self.root/'bad')
        self.assertEqual(requests,['/redirect'])

    def test_changed_inputs_rejected(self):
        self.versions['JENKINS_VERSION']='2.999'
        with self.assertRaisesRegex(ValueError,'refresh and test'): packaging.validate(self.lock,self.roots,self.versions)
        self.versions['JENKINS_VERSION']='2.516.3'; self.roots.write_text('another:latest\n')
        with self.assertRaisesRegex(ValueError,r'python3 jenkins_install/plugin_lock\.py refresh'): packaging.validate(self.lock,self.roots,self.versions)

    def test_lock_duplicate_floating_url_and_checksum_rejected(self):
        import copy
        original=copy.deepcopy(self.lock)
        for key,value in [('id','../bad'),('version','latest'),('url','https://example.invalid/x'),('sha256','bad')]:
            self.lock=copy.deepcopy(original); self.lock['plugins'][0][key]=value
            with self.assertRaises(ValueError): packaging.validate(self.lock,self.roots,self.versions)
        self.lock=copy.deepcopy(original); self.lock['plugins'].append(self.lock['plugins'][0])
        with self.assertRaisesRegex(ValueError,'duplicate'): packaging.validate(self.lock,self.roots,self.versions)

    def test_existing_plugin_set_cannot_be_mixed(self):
        target=self.root/'ref/plugins'; target.mkdir(parents=True); (target/'extra.jpi').write_text('existing')
        with jenkins_downloads(self.routes) as requests:
            with self.assertRaisesRegex(ValueError,'empty reference'): self.install()
        self.assertEqual(requests,[])

    def test_transient_http_retry_and_permanent_404(self):
        with jenkins_downloads({'/retry':[503,429,200]}) as requests,patch.object(packaging.time,'sleep'):
            packaging.download(packaging.DOWNLOADS+'/retry',self.root/'download')
            with self.assertRaises(packaging.HTTPError): packaging.download(packaging.DOWNLOADS+'/missing',self.root/'missing')
        self.assertEqual(requests.count('/retry'),3); self.assertEqual(requests.count('/missing'),1)
        self.assertFalse((self.root/'missing.part').exists())

    def test_tls_always_verifies_certificates_and_hostnames(self):
        import ssl
        context=packaging.tls_context()
        self.assertEqual(context.verify_mode,ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)
        empty=SimpleNamespace(cert_store_stats=lambda:{'x509_ca':0},load_verify_locations=lambda **kw: (_ for _ in ()).throw(AssertionError('Explicit CA setting must not be overridden')))
        with patch.object(packaging.ssl,'create_default_context',return_value=empty),patch.dict(os.environ,{'SSL_CERT_FILE':''}):
            self.assertIs(packaging.tls_context(),empty)

    def test_non_https_remote_artifacts_rejected(self):
        with self.assertRaisesRegex(ValueError,'HTTPS'): packaging.download('http://example.invalid/a',self.root/'bad')

    def test_war_identity_checked_even_with_matching_checksum(self):
        wrong=war('2.999'); self.routes['/war/2.516.3/jenkins.war']=wrong
        self.lock['jenkins']['sha256']=packaging.hashlib.sha256(wrong).hexdigest(); self.versions['JENKINS_SHA']=self.lock['jenkins']['sha256']
        with jenkins_downloads(self.routes):
            with self.assertRaisesRegex(ValueError,'WAR identity'): self.install()

    def test_cli_refresh_with_empty_path_no_java_no_container(self):
        checkout=self.root/'checkout'; installation=checkout/'jenkins_install'; installation.mkdir(parents=True)
        shutil.copyfile(Path(packaging.__file__),installation/'plugin_lock.py')
        (checkout/'Dockerfile').write_text('ARG JENKINS_VERSION=2.516.3\nARG JENKINS_SHA='+self.versions['JENKINS_SHA']+'\n')
        shutil.copyfile(self.roots,installation/'plugins.txt')
        bootstrap = '''
import runpy
import sys
from functools import partial
from unittest.mock import patch

test_file, base = sys.argv[1:3]
sys.argv = sys.argv[3:]
fixture_opener = runpy.run_path(test_file)['fixture_opener']
with patch('urllib.request.build_opener', side_effect=partial(fixture_opener, base)):
    runpy.run_path(sys.argv[0], run_name='__main__')
'''
        with artifact_server(self.routes) as (base, requests):
            run = subprocess.run(
                [sys.executable, '-c', bootstrap, str(Path(__file__).resolve()), base,
                 str(installation/'plugin_lock.py'), 'refresh',
                 '--metadata', str(self.metadata), '--update-center', str(self.update)],
                env=dict(os.environ, PATH='', JAVA_HOME='/does-not-exist'),
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=30,
            )
        self.assertEqual(requests, ['/war/2.516.3/jenkins.war', '/plugins/example/1.0/example.hpi'])
        self.assertEqual(run.returncode,0,run.stdout)
        self.assertEqual(len(json.loads((installation/'plugins.lock.json').read_text())['plugins']),1)



# Release testing only; never executed by refresh or ordinary host unit tests.
SMOKE_START = r"""#!/usr/bin/env bash
set -euo pipefail
mkdir -p "$JENKINS_HOME" /home/cd3user/.ssh /tmp/cd3-smoke-seed
python3 - <<'SECRET'
import os, secrets
p='/run/cd3-jenkins-smoke/password'
fd=os.open(p, os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600)
with os.fdopen(fd,'w') as f:
    f.write(secrets.token_urlsafe(32))
SECRET
# Exercise unchanged SCM pipelines using only a disposable local bare origin.
git config --global user.name 'CD3 smoke test'
git config --global user.email 'smoke@example.invalid'
cp "$JENKINS_INSTALL"/{setUpOCI,apply,destroy}.groovy /tmp/cd3-smoke-seed/
for region in phoenix london; do
    for service in network compute; do
        mkdir -p "/tmp/cd3-smoke-seed/$region/$service"
        # A real Terraform configuration with no providers/resources: plan must
        # report no changes, so the stock approval/apply stages must be skipped.
        printf 'terraform { required_version = ">= 1.5.0" }\n' > "/tmp/cd3-smoke-seed/$region/$service/main.tf"
    done
done
git -C /tmp/cd3-smoke-seed init -b develop
git -C /tmp/cd3-smoke-seed add .
git -C /tmp/cd3-smoke-seed commit -m 'Local smoke fixture'
git -C /tmp/cd3-smoke-seed branch main
git clone --bare /tmp/cd3-smoke-seed /tmp/cd3-smoke-repo
# These are the same input files generated by connectCloud for the dynamic form.
# No connector/pipeline source is changed and no tenancy credentials are used.
mkdir -p /cd3user/tenancies/cd3smoke/.config_files
printf 'Phoenix\nLondon\n' > /cd3user/tenancies/cd3smoke/.config_files/regions_file
printf 'Local-Smoke-Compartment\n' > /cd3user/tenancies/cd3smoke/.config_files/compartments_file
cat > "$JENKINS_HOME/jenkins.properties" <<'PROPERTIES'
[cd3smoke]
git_url="file:///tmp/cd3-smoke-repo"
regions=['phoenix', 'london']
services=['network', 'compute']
outdir_structure="Multiple_Outdir"
tf_or_tofu="terraform"
PROPERTIES
touch "$JENKINS_HOME/git_config"
cat > "$REF/init.groovy.d/99-smoke-admin.groovy" <<'ADMIN'
import jenkins.model.Jenkins
import hudson.security.HudsonPrivateSecurityRealm
def realm = Jenkins.get().getSecurityRealm()
assert realm instanceof HudsonPrivateSecurityRealm
realm.createAccount('cd3smoke', new File('/run/cd3-jenkins-smoke/password').text.trim())
Jenkins.get().save()
ADMIN
# This local-checkout permission is limited to this network-isolated smoke container.
export JAVA_OPTS="$JAVA_OPTS -Xmx768m -Dhudson.plugins.git.GitSCM.ALLOW_LOCAL_CHECKOUT=true"
exec bash "$JENKINS_INSTALL/jenkins.sh"
"""


def inside_jenkins_check():
    """Check a real fresh Jenkins boot, login, plugins, stock views and job parameters."""
    import base64
    import json
    import http.cookiejar
    from html.parser import HTMLParser
    from urllib.parse import urljoin, urlencode
    import os
    from pathlib import Path
    import ssl
    import sys
    import time
    from urllib.error import HTTPError, URLError
    from urllib.request import Request, build_opener, HTTPCookieProcessor, HTTPSHandler

    home = Path(os.environ['JENKINS_HOME'])
    lock = json.loads((Path(os.environ['JENKINS_INSTALL']) / 'plugins.lock.json').read_text())
    # The stock launcher uses a self-signed certificate. Trust it only on loopback here.
    context = ssl._create_unverified_context()
    opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()), HTTPSHandler(context=context))
    def get(path, allowed_status=(200,), data=None, extra_headers=None):
        password = Path('/run/cd3-jenkins-smoke/password').read_text().strip()
        auth = base64.b64encode(('cd3smoke:' + password).encode()).decode()
        request_headers = {'Authorization': 'Basic ' + auth, 'Accept': 'text/html'}
        request_headers.update(extra_headers or {})
        request = Request('https://127.0.0.1:8443' + path, data=data, headers=request_headers)
        try:
            response = opener.open(request, timeout=30)
        except HTTPError as error:
            if error.code not in allowed_status:
                raise
            response = error
        with response:
            return response.read(), response.headers, response.code

    deadline = time.monotonic() + 300
    while True:
        try:
            data, headers, status = get('/api/json')
            assert headers['X-Jenkins'] == lock['jenkins']['version']
            break
        except (OSError, URLError, HTTPError):
            if time.monotonic() > deadline:
                raise
            time.sleep(3)

    def api(path):
        return json.loads(get(path)[0])
    plugins = api('/pluginManager/api/json?tree=plugins[shortName,version,active,enabled]')['plugins']
    actual = {p['shortName']: p['version'] for p in plugins}
    expected = {p['id']: p['version'] for p in lock['plugins']}
    assert actual == expected, {'missing': sorted(expected.keys()-actual.keys()), 'unexpected': sorted(actual.keys()-expected.keys())}
    assert all(p['active'] and p['enabled'] for p in plugins), 'Inactive or disabled plugins'
    prefix = api('/job/cd3smoke/api/json?tree=jobs[name],views[name,jobs[fullName]]')
    assert {'setUpOCI', 'terraform_files'} <= {j['name'] for j in prefix['jobs']}
    views = {v['name']: v for v in prefix['views']}
    assert {'phoenix', 'london'} <= views.keys(), views.keys()
    for region in ('phoenix', 'london'):
        assert len(views[region]['jobs']) == 4, views[region]
        assert all('/' + region + '/' in j['fullName'] for j in views[region]['jobs'])
    computers = api('/computer/api/json?tree=computer[offline,temporarilyOffline]')['computer']
    assert len(computers) == 1 and not computers[0]['offline'], 'Built-in node is offline'
    job = api('/job/cd3smoke/job/setUpOCI/api/json?tree=property[parameterDefinitions[name]],nextBuildNumber')
    parameters = {p['name'] for prop in job['property'] for p in prop.get('parameterDefinitions', [])}
    assert parameters == {'Excel_Template', 'Workflow', 'MainOptions', 'SubOptions', 'SubChildOptions', 'AdditionalFilters'}, parameters
    class Links(HTMLParser):
        def __init__(self):
            super().__init__()
            self.links = []
            self.current = None
        def handle_starttag(self, tag, attrs):
            if tag == 'a':
                self.current = [dict(attrs).get('href', ''), '']
        def handle_data(self, data):
            if self.current is not None:
                self.current[1] += data
        def handle_endtag(self, tag):
            if tag == 'a' and self.current is not None:
                self.links.append(self.current)
                self.current = None
    job_path = '/job/cd3smoke/job/setUpOCI/'
    links = Links()
    links.feed(get(job_path)[0].decode())
    forms = [href for href, label in links.links if 'Build with Parameters' in ' '.join(label.split())]
    assert len(forms) == 1, links.links
    form_path = urljoin(job_path, forms[0])
    print('Checking Jenkins parameter form link: ' + form_path, file=sys.stderr)
    # Jenkins' ParametersDefinitionProperty/index.jelly deliberately sets HTTP 405
    # when showing the parameter form: actual build submission requires POST.
    form, _, form_status = get(form_path, allowed_status=(200, 405))
    html = form.decode()
    assert all(name in html for name in parameters)
    assert 'Create New Resources in OCI' in html and 'Export Existing Resources from OCI' in html
    assert not api('/queue/api/json')['items'], 'Bootstrap queue did not drain'
    assert api(job_path + 'api/json?tree=nextBuildNumber')['nextBuildNumber'] == job['nextBuildNumber'], 'Form check scheduled a build'
    crumb = api('/crumbIssuer/api/json')
    post_headers = {crumb['crumbRequestField']: crumb['crumb'], 'Content-Type': 'application/x-www-form-urlencoded'}
    # Exercise the real Scriptler filter with valid connector-generated file shapes.
    # This read-only evaluation covers both workflow branches of the dynamic form.
    script = """
    import groovy.json.JsonOutput
    def file = new File(System.getenv('JENKINS_HOME') + '/scriptler/scripts/AdditionalFilters.groovy')
    def checks = [:]
    for (workflow in ['Create New Resources in OCI', 'Export Existing Resources from OCI']) {
        def binding = new Binding([Prefix:'cd3smoke', Workflow:workflow,
            MainOptions:workflow.startsWith('Export') ? 'Export Network' : 'Network',
            SubOptions:workflow.startsWith('Export') ? 'Export all Network Components' : 'Create Network', SubChildOptions:''])
        def html = new GroovyShell(binding).evaluate(file).toString()
        assert html.contains('<table>')
        if (workflow.startsWith('Export')) {
            assert html.contains('Phoenix') && html.contains('London') && html.contains('Local-Smoke-Compartment')
        }
        checks[workflow] = true
    }
    println(JsonOutput.toJson(checks))
    """
    filters = json.loads(get('/scriptText', data=urlencode({'script': script}).encode(), extra_headers=post_headers)[0])
    assert len(filters) == 2 and all(filters.values()), filters

    # Run an unchanged CD3 job from its stock SCM definition, not a test pipeline.
    apply_path = '/job/cd3smoke/job/terraform_files/job/phoenix/job/network/job/apply/'
    number = api(apply_path + 'api/json?tree=nextBuildNumber')['nextBuildNumber']
    _, build_headers, _ = get(apply_path + 'build', allowed_status=(200, 201, 302), data=b'', extra_headers=post_headers)
    deadline = time.monotonic() + 300
    while True:
        try:
            build = api(apply_path + str(number) + '/api/json?tree=number,building,result')
            if not build['building']:
                break
        except HTTPError as error:
            if error.code != 404:
                raise
        if time.monotonic() > deadline:
            raise TimeoutError('Stock CD3 Terraform pipeline did not finish')
        time.sleep(3)
    console = get(apply_path + str(number) + '/consoleText')[0].decode()
    Path('/run/cd3-jenkins-smoke/terraform-job.log').write_text(console)
    assert build['result'] == 'SUCCESS', console[-12000:]
    assert 'No changes in Plan. Skipping further stages.' in console, console[-12000:]
    assert 'Terraform has been successfully initialized!' in console
    assert 'Finished: SUCCESS' in console
    assert 'Approval for the Apply Granted!' not in console
    # A successful stock pipeline must have promoted its generated plan to local main.
    import subprocess
    promoted = subprocess.check_output(['git', '--git-dir=/tmp/cd3-smoke-repo', 'log', '-1', '--format=%s', 'main'], text=True).strip()
    assert promoted == 'commit for apply build - {} for phoenix/network'.format(number), promoted
    subprocess.run(['git', '--git-dir=/tmp/cd3-smoke-repo', 'cat-file', '-e', 'main:phoenix/network/tfplan.out'], check=True)
    print(json.dumps({'jenkins': headers['X-Jenkins'], 'authenticated': True, 'built_in_node_online': True,
        'active_locked_plugins': len(plugins), 'stock_prefix': 'cd3smoke', 'views': {'phoenix': 4, 'london': 4},
        'setUpOCI_parameters': sorted(parameters), 'build_form_rendered': True, 'form_http_status': form_status,
        'form_view_did_not_schedule_build': True, 'dynamic_filter_workflows': filters,
        'representative_job': {'name':'cd3smoke/terraform_files/phoenix/network/apply', 'number':number,
            'result':build['result'], 'pipeline':'unmodified stock apply.groovy', 'terraform_plan':'no changes',
            'local_git_promotion':promoted, 'cloud_apply':'skipped by stock pipeline'}, 'cloud_access': 'none'}, indent=2))

def smoke_image(image, evidence):
    """Validate the normal CD3 image with an empty home and isolated local Git."""
    import uuid
    evidence=Path(evidence).resolve(); evidence.mkdir(parents=True,exist_ok=True)
    engine=os.environ.get('CONTAINER_ENGINE','docker'); name='cd3-jenkins-smoke-'+uuid.uuid4().hex[:10]
    def run(*args, **kwargs):
        return subprocess.run([engine,*args],check=True,**kwargs)
    with tempfile.TemporaryDirectory(prefix='cd3-release-smoke-') as temp:
        fixture=Path(temp); (fixture/'start.sh').write_text(SMOKE_START)
        shutil.copyfile(__file__,fixture/'test_plugin_lock.py')
        try:
            run('run','-d','--name',name,'--platform','linux/amd64','--network','none',
                '--label','cd3.test=jenkins-lock-smoke',
                '--tmpfs','/cd3user/tenancies/jenkins_home:rw,nosuid,nodev,size=3221225472,mode=0755,uid=1001,gid=1001',
                '--tmpfs','/run/cd3-jenkins-smoke:rw,noexec,nosuid,nodev,size=1048576,mode=0700,uid=1001,gid=1001',
                '-v',str(fixture)+':/smoke:ro','--entrypoint','bash',image,'/smoke/start.sh',stdout=subprocess.DEVNULL)
            with (evidence/'results.json').open('w') as output:
                run('exec',name,'python3','/smoke/test_plugin_lock.py','--inside-jenkins',stdout=output,timeout=650)
            print((evidence/'results.json').read_text())
        finally:
            for filename,args in [('startup.log',['logs',name]),('terraform-job.log',['exec',name,'cat','/run/cd3-jenkins-smoke/terraform-job.log'])]:
                with (evidence/filename).open('w') as output:
                    subprocess.run([engine,*args],stdout=output,stderr=subprocess.STDOUT)
            subprocess.run([engine,'rm','-f',name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    startup=(evidence/'startup.log').read_text()
    if 'FileNotFoundException' in startup and ('regions_file' in startup or 'compartments_file' in startup):
        raise AssertionError('Missing Scriptler fixture files; inspect startup.log')


if __name__=='__main__':
    if '--inside-jenkins' in sys.argv:
        inside_jenkins_check()
    elif '--smoke-image' in sys.argv:
        import argparse
        parser=argparse.ArgumentParser()
        parser.add_argument('--smoke-image',required=True)
        parser.add_argument('--evidence',required=True)
        args=parser.parse_args()
        smoke_image(args.smoke_image,args.evidence)
    else:
        unittest.main()
