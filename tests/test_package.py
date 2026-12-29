"""Check the candidate ZIP against an isolated author's committed source."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile

from tools.package import build


class CandidatePackageTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.git('init', '-q')

    def git(self, *args):
        env = dict(os.environ, GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
        return subprocess.check_output(['git', *args], cwd=self.root, env=env).decode().strip()

    def commit_plugin(self, plugin_id):
        manifest = {
            'id': plugin_id, 'name': '示例', 'description': '打包测试',
            'version': '1.2', 'min_app_version': '1.1.7', 'author': 'SampleAuthor',
            'permissions': [], 'dependencies': [], 'host_capabilities': [],
            'icon': 'icon.png',
        }
        included = {
            'plugin.json': json.dumps(manifest).encode(),
            'plugin.py': b'raise AssertionError("must not import the plugin")',
            'README.md': b'Usage', 'CHANGELOG.md': b'Changes',
            'LICENSE': b'License', 'NOTICE.md': b'Credits',
            'icon.png': b'icon', 'src/controller.py': b'pass',
            'assets/faces/avatar.png': b'avatar',
        }
        excluded = ['AGENTS.md', 'CONTRIBUTING.md', 'docs/guide.md',
                    'tests/test_plugin.py', 'tools/package.py', '.github/workflows/test.yml']
        for name, data in (included | dict.fromkeys(excluded, b'development only')).items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self.git('add', '--', *included, *excluded)
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                 'commit', '-qm', 'Candidate')
        return included

    def test_only_committed_runtime_files_are_packaged(self):
        included = self.commit_plugin('my_plugin')
        (self.root / 'plugin.py').write_bytes(b'staged change')
        self.git('add', '--', 'plugin.py')
        (self.root / 'src/controller.py').write_bytes(b'unstaged change')
        (self.root / 'assets/private.txt').write_bytes(b'untracked')

        archive = build(self.root, tag='v1.2', owner='sampleauthor')
        self.assertEqual(archive.name, 'my_plugin-1.2.zip')
        with zipfile.ZipFile(archive) as package:
            self.assertCountEqual(package.namelist(), ['my_plugin/' + name for name in included])
            for name, data in included.items():
                self.assertEqual(package.read('my_plugin/' + name), data)
        notes = (archive.parent / 'release.md').read_text(encoding='utf-8')
        self.assertIn(self.git('rev-parse', 'HEAD'), notes)
        self.assertIn(hashlib.sha256(archive.read_bytes()).hexdigest(), notes)

    def test_example_id_is_for_local_builds_only(self):
        self.commit_plugin('example_plugin')
        self.assertTrue(build(self.root).is_file())
        with self.assertRaisesRegex(ValueError, 'unique plugin ID'):
            build(self.root, tag='v1.2', owner='SampleAuthor')

    def test_release_requires_matching_version_and_owner(self):
        self.commit_plugin('my_plugin')
        with self.assertRaisesRegex(ValueError, 'match the tag'):
            build(self.root, tag='v1.3', owner='SampleAuthor')
        with self.assertRaisesRegex(ValueError, 'repository owner'):
            build(self.root, tag='v1.2', owner='SomebodyElse')
