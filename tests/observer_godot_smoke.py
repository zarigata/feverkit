"""Headless engine smoke; explicitly run with a Godot 4 executable."""
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("observer",ROOT/"plugins/gameforge/observer/server.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def main():
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder).resolve()
        (root/"project.godot").write_text("""config_version=5
[application]
config/name="Observer smoke"
run/main_scene="res://main.tscn"
[display]
window/size/viewport_width=640
window/size/viewport_height=480
[rendering]
renderer/rendering_method="gl_compatibility"
""")
        (root/"main.tscn").write_text("""[gd_scene load_steps=2 format=3]
[ext_resource type="Script" path="res://main.gd" id="1"]
[node name="Main" type="Node"]
script = ExtResource("1")
[node name="Status" type="Label" parent="."]
offset_left = 10.0
offset_top = 10.0
offset_right = 200.0
offset_bottom = 50.0
text = "ready"
""")
        (root/"main.gd").write_text("""extends Node
func _ready():
    InputMap.add_action("smoke_action")
func _input(event):
    if event is InputEventKey and event.pressed and event.keycode == KEY_A:
        $Status.text = "key-ok"
    if event is InputEventAction and event.pressed and event.action == "smoke_action":
        $Status.text = "action-ok"
""")
        o=m.Observer(root,sys.argv[1] if len(sys.argv)>1 else None)
        try:
            m.install(root)
            imp=o.call("observer_import",{})
            assert imp["exit_code"]==0 and not imp["errors_detected"],imp
            gui="--gui" in sys.argv
            o.call("observer_launch",{"headless":not gui})
            snap=o.call("observer_snapshot",{})
            assert any(n["path"]=="/root/Main/Status" for n in snap["nodes"]),snap
            x=o.call("observer_xray",{"x":20,"y":20})
            assert any(n["path"]=="/root/Main/Status" for n in x["candidates"]),x
            o.call("observer_checkpoint",{"name":"before"})
            o.call("observer_input",{"kind":"key","name":"A","hold_ms":80})
            assert o.call("observer_assert",{"path":"/root/Main/Status","text":"key-ok"})["passed"]
            diff=o.call("observer_compare",{"name":"before"})
            assert any(n["path"]=="/root/Main/Status" and "text" in n["changes"] for n in diff["changed"]),diff
            o.call("observer_input",{"kind":"action","name":"smoke_action","hold_ms":80})
            assert o.call("observer_assert",{"path":"/root/Main/Status","text":"action-ok"})["passed"]
            assert len(o.call("observer_profile",{"samples":3,"interval_ms":100})["samples"])==3
            o.call("observer_asset",{"path":"assets/test.glb","recipe":{"parts":[{"size":[1,1,1]}]}})
            assert (root/"assets/test.glb").read_bytes()[:4]==b"glTF"
            if gui:
                data,raw=o.call("observer_screenshot",{"image":True})
                assert raw.startswith(b"\x89PNG\r\n\x1a\n") and data["width"]>0 and (root/data["path"]).is_file(),data
            else:
                try: o.call("observer_screenshot",{})
                except ValueError as e: assert "headless" in str(e)
                else: raise AssertionError("headless screenshot should fail")
            print("Observer Godot smoke PASS")
        finally:
            print(json.dumps(o.logs(100),indent=2))
            o.close()
if __name__=="__main__": main()
