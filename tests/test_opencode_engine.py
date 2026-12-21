import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import feverkit
import opencode_engine as engine


class OpenCodeEngineTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.project = Path(d.name).resolve()

    def execute(self, *args):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return engine.main(['--project', str(self.project), *args])

    def test_preview_does_not_write_or_download(self):
        with patch.object(engine, 'checkout') as checkout:
            self.assertEqual(self.execute(), 0)
            checkout.assert_not_called()
        self.assertEqual(list(self.project.iterdir()), [])

    def test_game_specific_downloads(self):
        (self.project / 'project.godot').write_text('')
        plan = feverkit.make_plan(self.project, 'auto')
        ids = {t['id'] for t in engine.choose(self.project, plan, 'recommended')}
        self.assertIn('gut', ids)
        self.assertIn('godot-mcp-toolkit', ids)
        self.assertNotIn('omniroute', ids)
        self.assertNotIn('godot-mcp-toolkit', {t['id'] for t in engine.choose(self.project, feverkit.make_plan(self.project,'core'), 'recommended')})

    def test_gameforge_copy_includes_generator(self):
        (self.project / 'project.godot').write_text('')
        self.assertEqual(self.execute('--yes','--download','none','--no-rentless'), 0)
        self.assertTrue((self.project / '.feverkit/gameforge/observer/server.py').is_file())
        self.assertTrue((self.project / '.feverkit/gameforge/scripts/generate_glb.py').is_file())

    def test_native_install_offline_and_update(self):
        self.assertEqual(self.execute('--yes','--download','none','--no-rentless'), 0)
        path = self.project / '.opencode/agents/feverkit-architect.md'
        self.assertIn('mode: subagent', path.read_text())
        self.assertTrue((self.project / '.opencode/skills/feverkit-plan-first/SKILL.md').exists())
        self.assertTrue((self.project / '.opencode/skills/feverkit-project-contract/SKILL.md').exists())
        security = (self.project / '.opencode/skills/feverkit-security-gate/SKILL.md').read_text()
        self.assertIn('| S20 |', security)
        self.assertEqual(self.execute('--yes','--download','none','--no-rentless'), 0)
        path.write_text('my customized agent')
        self.assertEqual(self.execute('--yes','--download','none','--no-rentless'), 2)
        self.assertEqual(path.read_text(), 'my customized agent')

    def test_native_refuses_symlink_escape(self):
        with tempfile.TemporaryDirectory() as outside:
            (self.project / '.opencode').symlink_to(outside, target_is_directory=True)
            self.assertEqual(self.execute('--yes','--download','none','--no-rentless'), 2)

    def test_download_receipt_and_rentless_install(self):
        def checkout(project, url, path, refresh=False):
            return {'status':'downloaded','path':path,'url':url,'commit':'mock'}
        with patch.object(engine, 'checkout', side_effect=checkout) as check, patch.object(engine.subprocess, 'run') as run, patch.object(engine, 'exclude_cache'):
            self.assertEqual(self.execute('--yes','--download','none','--tool','ponytail'), 0)
            self.assertEqual(check.call_count, 2)
            self.assertIn('rentless.py', str(run.call_args))
        receipt=json.loads((self.project / '.feverkit/opencode-receipt.json').read_text())
        self.assertEqual(receipt['rentless']['status'],'installed')
        self.assertEqual(receipt['vendor']['ponytail']['status'],'downloaded')

    def test_partial_failure_is_nonzero_and_receipted(self):
        with patch.object(engine, 'checkout', side_effect=ValueError('missing access')):
            self.assertEqual(self.execute('--yes','--download','none','--tool','ponytail'), 2)
        data=json.loads((self.project / '.feverkit/opencode-receipt.json').read_text())
        self.assertEqual(data['rentless']['status'],'failed')
        self.assertEqual(data['vendor']['ponytail']['status'],'failed')

if __name__ == '__main__':
    unittest.main()
