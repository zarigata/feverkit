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
import feverfilm
import feverkit
import opencode_engine


class FeverFilmTest(unittest.TestCase):
    def example(self):
        return json.loads((ROOT / 'examples/feverfilm-storyboard.json').read_text())

    def test_storyboard_and_captions(self):
        plan = feverfilm.validate(self.example())
        self.assertEqual(plan['duration'], 14)
        self.assertEqual(feverfilm.SIZES[plan['aspect']], (1920, 1080))
        self.assertIn('00:00:10,000 --> 00:00:14,000', feverfilm.captions(plan))

    def test_invalid_comparisons_timing_and_palette(self):
        for case in ('negative', 'infinite', 'bool', 'color', 'control'):
            data = self.example()
            if case == 'negative':
                data['scenes'][2]['items'][0]['value'] = -1
            elif case == 'infinite':
                data['scenes'][2]['items'][0]['value'] = float('inf')
            elif case == 'bool':
                data['scenes'][0]['seconds'] = True
            elif case == 'color':
                data['palette']['accent'] = 'drawtext=bad'
            else:
                data['scenes'][0]['title'] = 'bad\ntext'
            with self.subTest(case=case), self.assertRaises(ValueError):
                feverfilm.validate(data)

    def test_scene_text_does_not_become_filter_syntax(self):
        data = self.example()
        data['scenes'][0]['title'] = "x:y,drawtext=%{localtime}"
        plan = feverfilm.validate(data)
        with tempfile.TemporaryDirectory() as d:
            work = Path(d)
            graph = feverfilm.scene_filter(plan['scenes'][0], plan, work)
            self.assertIn('expansion=none', graph)
            self.assertNotIn('%{localtime}', graph)
            self.assertIn('%{localtime}', (work / 'text-1.txt').read_text())

    def test_render_rejects_existing_outputs_before_execution(self):
        with tempfile.TemporaryDirectory() as d:
            work = Path(d)
            mp4 = work / 'old.mp4'
            mp4.write_bytes(b'KEEP')
            with patch.object(feverfilm.shutil, 'which', return_value='ffmpeg'), patch.object(feverfilm, 'run_ffmpeg') as run:
                with self.assertRaisesRegex(ValueError, 'overwrite'):
                    feverfilm.render(feverfilm.validate(self.example()), mp4, work / 'font.ttf')
                run.assert_not_called()
            self.assertEqual(mp4.read_bytes(), b'KEEP')

    def test_marketing_installs_portable_and_native_skills(self):
        with tempfile.TemporaryDirectory() as d:
            project = Path(d)
            plan = feverkit.make_plan(project, 'marketing')
            self.assertIn('explainer-video', plan['external_tools'])
            self.assertNotIn('explainer-video', [x['id'] for x in opencode_engine.choose(project, plan, 'recommended')])
            with contextlib.redirect_stdout(io.StringIO()):
                feverkit.install_plan(project, plan, execute=True, force=False)
            native = opencode_engine.native_files(plan, project)
            self.assertIn('.feverkit/feverfilm/tools/feverfilm.py', native)
            self.assertNotIn('.feverkit/feverfilm/tools/feverfilm.py', opencode_engine.native_files(feverkit.make_plan(project, 'core'), project))
            for skill in ('video-explainer', 'documentary-director'):
                self.assertIn(skill, plan['skills'])
                for folder in ('.claude/skills', '.agents/skills'):
                    self.assertTrue((project / folder / ('feverkit-'+skill) / 'SKILL.md').is_file())
                self.assertIn(f'.opencode/skills/feverkit-{skill}/SKILL.md', native)


if __name__ == '__main__':
    unittest.main()
