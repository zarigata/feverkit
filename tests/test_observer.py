import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("observer",ROOT/"plugins/gameforge/observer/server.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

class ObserverTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name).resolve()
        (self.root/"project.godot").write_text("config_version=5\n[application]\nconfig/name=\"Test\"\n")
        self.o=m.Observer(self.root)
    def tearDown(self):
        self.o.close(); self.tmp.cleanup()
    def test_install_idempotent(self):
        m.install(self.root); m.install(self.root)
        self.assertEqual((self.root/"project.godot").read_text().count(m.AUTOLOAD),1)
        self.assertTrue((self.root/"project.godot.gameforge-observer.bak").is_file())
    def test_source_and_asset(self):
        (self.root/"player.gd").write_text("extends Node\n")
        self.assertEqual(self.o.read({"path":"player.gd"})["lines"][0]["text"],"extends Node")
        recipe={"parts":[{"size":[1,1,1]}]}
        self.o.asset({"path":"assets/a.glb","recipe":recipe})
        self.assertEqual((self.root/"assets/a.glb").read_bytes()[:4],b"glTF")
        with self.assertRaises(FileExistsError): self.o.asset({"path":"assets/a.glb","recipe":recipe})
        with self.assertRaises(ValueError): self.o.read({"path":"../secret.gd"})
        self.assertIn("assets/a.glb",[x["path"] for x in self.o.inventory()["files"]])
    def test_mcp_protocol(self):
        request=lambda method,params={}:m.dispatch(self.o,{"jsonrpc":"2.0","id":1,"method":method,"params":params})
        self.assertEqual(request("initialize",{"protocolVersion":"2025-11-25"})["result"]["protocolVersion"],"2025-11-25")
        self.assertEqual(len(request("tools/list")["result"]["tools"]),19)
        self.assertFalse(request("tools/call",{"name":"observer_status"})["result"]["isError"])
        self.assertTrue(request("tools/call",{"name":"observer_input","arguments":{"kind":"unknown"}})["result"]["isError"])
        self.assertTrue(request("tools/call",{"name":"observer_snapshot"})["result"]["isError"])
        self.assertIsNone(m.dispatch(self.o,{"jsonrpc":"2.0","method":"notifications/initialized"}))
    def test_existing_autoload_preserved(self):
        (self.root/"project.godot").write_text("[autoload]\nOther=\"*res://other.gd\"\n")
        m.install(self.root)
        self.assertIn("Other=", (self.root/"project.godot").read_text())
    def test_symlink(self):
        with tempfile.TemporaryDirectory() as outside:
            (self.root/"escape").symlink_to(outside,target_is_directory=True)
            with self.assertRaises(ValueError): m.safe(self.root,"escape/file.gd")
if __name__=="__main__": unittest.main()
