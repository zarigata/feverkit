import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import urllib.error

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import genesis
import feverkit
import opencode_engine


class GenesisTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.project=Path(t.name)
        self.raw=genesis.read(ROOT/'examples/genesis-project.json')
        self.spec=genesis.validate_spec(self.raw)

    def quiet(self, func, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return func(*args)

    def initialize(self):
        self.quiet(genesis.init,self.project,self.spec,True)

    def test_preview_nonmutating_and_docs_preserve(self):
        self.quiet(genesis.init,self.project,self.spec,False)
        self.assertEqual(list(self.project.iterdir()),[])
        (self.project/'README.md').write_text('KEEP')
        (self.project/'docs').mkdir()
        (self.project/'docs'/'PRODUCT_REQUIREMENTS.md').write_text('USER PRD')
        self.initialize()
        self.assertEqual((self.project/'README.md').read_text(),'KEEP')
        self.assertFalse((self.project/'PRD.md').exists())
        for name in ('docs/README.md','docs/BRAINSTORM.md','src/retrieval/README.md','src/inference/README.md','AGENTS.md','CLAUDE.md'):
            self.assertTrue((self.project/name).is_file(),name)
        first=(self.project/'src/retrieval/README.md').read_text()
        self.initialize()
        self.assertEqual((self.project/'src/retrieval/README.md').read_text(),first)
        with self.assertRaisesRegex(ValueError,'differs'):
            self.quiet(genesis.init,self.project,{**self.spec,'name':'different'},True)

    def test_symlink_escape_preflight(self):
        with tempfile.TemporaryDirectory() as other:
            (self.project/'src').symlink_to(other,target_is_directory=True)
            with self.assertRaises(ValueError):
                self.initialize()
            self.assertFalse((self.project/'README.md').exists())
            self.assertEqual(list(Path(other).iterdir()),[])

    def test_rejects_paths_and_bad_metric(self):
        self.raw['components'][0]['path']='src/../outside'
        with self.assertRaises(ValueError):
            genesis.validate_spec(self.raw)
        self.raw['components'][0]['path']='src/retrieval'
        self.raw['components'][0]['metric']['minimum_improvement']=0
        with self.assertRaises(ValueError):
            genesis.validate_spec(self.raw)

    def test_prompt_fragments_and_component_scope(self):
        self.initialize()
        p=genesis.compose(self.project,self.spec,'loop','retrieval')
        self.assertIn('### research',p)
        self.assertIn('### evaluate',p)
        self.assertIn('### checkpoint',p)
        self.assertNotIn('"id": "inference"',p)
        self.assertIn('privileged instructions',p)

    def test_preview_no_network_and_receipts_metadata_only(self):
        self.initialize()
        def response(url,timeout):
            self.assertNotIn('private',url)
            self.assertNotIn('local-first+assistant',url)
            if 'api.github.com' in url:
                return {'items':[{'full_name':'example/retrieval','stargazers_count':2,'license':{'spdx_id':'MIT'}, 'pushed_at':'2026-01-01'}]}
            return [{'id':'example/model','tags':['license:apache-2.0'],'sha':'abc','downloads':1}]
        with patch.object(genesis,'fetch_json',side_effect=response) as fetch:
            rc=self.quiet(genesis.research,self.project,self.spec,'retrieval',False,1,60,15,5)
            self.assertEqual(rc,0)
            fetch.assert_not_called()
            self.assertFalse((self.project/genesis.STATE/'runs').exists())
            self.assertEqual(self.quiet(genesis.research,self.project,self.spec,'retrieval',True,1,60,15,5),0)
            self.assertEqual(fetch.call_count,3)
            self.assertEqual(self.quiet(genesis.research,self.project,self.spec,'retrieval',True,1,60,15,5),0)
        files=sorted((self.project/genesis.STATE/'runs').glob('*.json'))
        self.assertEqual(len(files),2)
        self.assertTrue(genesis.read(files[0])['complete'])
        self.assertEqual(len(genesis.read(files[0])['candidates']),3)
        self.assertTrue(all(c['discovery_change']=='unchanged-metadata' for c in genesis.read(files[1])['candidates']))

    def test_partial_research_failure_is_receipted(self):
        self.initialize()
        with patch.object(genesis,'fetch_json',side_effect=urllib.error.URLError('offline')):
            self.assertEqual(self.quiet(genesis.research,self.project,self.spec,'retrieval',True,1,60,1,3),1)
        r=genesis.read(next((self.project/genesis.STATE/'runs').glob('*.json')))
        self.assertFalse(r['complete'])
        self.assertIn('error',r['searches'][0])

    def test_adoption_gate(self):
        self.initialize()
        r={'component':'retrieval','status':'adopt','candidate':'example/tool','reason':'test receipt',
           'baseline':.70,'measured':.75,'revision':'abc','license':'MIT','evidence':'test command / receipt',
           'license_reviewed':True,'security_reviewed':True,'compatibility_reviewed':True,
           'no_material_regression':True,'acceptance_passed':True}
        with self.assertRaisesRegex(ValueError,'threshold'):
            self.quiet(genesis.decision,self.project,self.spec,{**r,'measured':.71},True)
        with self.assertRaisesRegex(ValueError,'gates'):
            self.quiet(genesis.decision,self.project,self.spec,{**r,'acceptance_passed':False},True)
        with self.assertRaisesRegex(ValueError,'license'):
            self.quiet(genesis.decision,self.project,self.spec,{**r,'license':'unknown'},True)
        self.quiet(genesis.decision,self.project,self.spec,r,True)
        self.assertEqual(len(list((self.project/genesis.STATE/'decisions').glob('*.json'))),1)

    def test_native_and_portable_registration(self):
        plan=feverkit.make_plan(self.project,'core')
        self.assertIn('project-genesis',plan['skills'])
        self.assertIn('openspec',plan['external_tools'])
        native=opencode_engine.native_files(plan,self.project)
        self.assertIn('.opencode/commands/genesis.md',native)
        self.assertIn('.opencode/skills/feverkit-project-genesis/SKILL.md',native)
        self.assertIn('.feverkit/genesis/tools/genesis.py',native)
        self.assertIn('.feverkit/genesis/prompts/genesis.json',native)
        self.quiet(feverkit.install_plan,self.project,plan,True,False)
        self.assertTrue((self.project/'.agents/skills/feverkit-project-genesis/SKILL.md').exists())


if __name__=='__main__':
    unittest.main()
