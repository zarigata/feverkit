import importlib.util
import json
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/gameforge"
spec = importlib.util.spec_from_file_location("generate_glb", PLUGIN / "scripts/generate_glb.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

class GameForgeTest(unittest.TestCase):
    def test_manifest_and_components(self):
        marketplace = json.loads((ROOT / ".cursor-plugin/marketplace.json").read_text())
        manifest = json.loads((PLUGIN / ".cursor-plugin/plugin.json").read_text())
        self.assertEqual(marketplace["plugins"][0]["name"], manifest["name"])
        self.assertEqual((ROOT / marketplace["plugins"][0]["source"]).resolve(), PLUGIN)
        for group, pattern, count in [("skills","*/SKILL.md",4),("commands","*.md",3),("agents","*.md",3),("rules","*.mdc",1)]:
            paths=list((PLUGIN/group).glob(pattern))
            self.assertEqual(len(paths),count)
            for path in paths: self.assertTrue(path.read_text().startswith("---\n"))
        catalog=json.loads((ROOT/"manifest/tools.json").read_text())["tools"]
        ids={t["id"] for t in catalog if "game" in t["profiles"]}
        self.assertTrue({"godot-mcp-toolkit","blender-mcp","gut","gdunit4","gdscript-toolkit","terrain3d","cyclops-level-builder","godot-voxel","godot-demo-projects","gltf-validator"} <= ids)
    def test_glb_structure(self):
        recipe=json.loads((PLUGIN/"examples/crate.json").read_text())
        data=gen.generate(recipe)
        self.assertEqual(data,gen.generate(recipe))
        self.assertEqual(struct.unpack_from("<4sII",data),(b"glTF",2,len(data)))
        size,tag=struct.unpack_from("<I4s",data,12)
        self.assertEqual(tag,b"JSON")
        doc=json.loads(data[20:20+size])
        bin_size,tag=struct.unpack_from("<I4s",data,20+size)
        self.assertEqual(tag,b"BIN\x00")
        self.assertEqual(bin_size,doc["buffers"][0]["byteLength"])
        self.assertEqual(28+size+bin_size,len(data))
        self.assertEqual(len(doc["nodes"]),len(recipe["parts"]))
        self.assertEqual(doc["accessors"][0]["count"],24)
        self.assertEqual(doc["accessors"][2]["count"],36)
        for view in doc["bufferViews"]:
            self.assertEqual(view["byteOffset"]%4,0)
            self.assertLessEqual(view["byteOffset"]+view["byteLength"],bin_size)
    def test_rejects_invalid_geometry(self):
        for bad in [[],[{"size":[0,1,1]}],[{"size":[1,1,1],"color":[2,0,0,1]}],[{"size":[1,float("nan"),1]}]]:
            with self.assertRaises(ValueError): gen.generate({"parts":bad})

if __name__=="__main__": unittest.main()
