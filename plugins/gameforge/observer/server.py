#!/usr/bin/env python3
"""GameForge Observer: project-scoped stdio MCP, no third-party Python dependencies."""
import argparse
import base64
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
AUTOLOAD = 'GameForgeObserver="*res://addons/gameforge_observer/observer.gd"'
ALLOWED = {".gd",".gdshader",".tscn",".tres",".cs",".godot",".glb",".gltf",".png",".jpg",".jpeg",".webp",".svg",".ogg",".wav",".mp3",".json",".obj",".blend",".ttf",".otf"}
TEXT = {".gd",".gdshader",".tscn",".tres",".cs",".godot"}
SKIP = {".git",".godot",".gameforge",".venv","node_modules","bin","obj"}
MAX_REPLY = 16 * 1024 * 1024

def safe(root, name):
    if not isinstance(name,str) or not name or Path(name).is_absolute():
        raise ValueError("use a project-relative path")
    path = root / name
    if any(part in ("..", "") for part in Path(name).parts) or not path.resolve().is_relative_to(root):
        raise ValueError("path outside project")
    if any((root.joinpath(*Path(name).parts[:i])).is_symlink() for i in range(1,len(Path(name).parts)+1)):
        raise ValueError("symlinks are not allowed")
    return path

def install(root):
    project = safe(root,"project.godot")
    original = project.read_text(encoding="utf-8")
    dest = safe(root,"addons/gameforge_observer/observer.gd")
    source = (HERE/"observer.gd").read_bytes()
    if dest.exists() and dest.read_bytes()!=source:
        raise ValueError("existing Observer addon differs; review and update manually")
    if re.search(r"(?m)^\s*GameForgeObserver\s*=",original) and AUTOLOAD not in original:
        raise ValueError("autoload name already occupied")
    if AUTOLOAD in original:
        updated=original
    elif re.search(r"(?m)^\[autoload\]\s*$",original):
        updated=re.sub(r"(?m)^\[autoload\][ \t]*$",lambda m:m.group(0)+"\n"+AUTOLOAD,original,count=1)
    else:
        updated=original.rstrip()+"\n\n[autoload]\n"+AUTOLOAD+"\n"
    if updated!=original:
        backup=safe(root,"project.godot.gameforge-observer.bak")
        if backup.exists(): raise ValueError("backup exists; review it before reinstalling")
        with backup.open("x",encoding="utf-8") as f: f.write(original)
    if not dest.exists():
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open("xb") as f: f.write(source)
    if updated!=original: project.write_text(updated,encoding="utf-8")
    return {"installed":True,"backup":"project.godot.gameforge-observer.bak" if updated!=original else None}

def schema(properties=None,required=()):
    return {"type":"object","properties":properties or {},"required":list(required),"additionalProperties":False}
def s(desc=""): return {"type":"string","description":desc}
def i(minimum,maximum): return {"type":"integer","minimum":minimum,"maximum":maximum}
def b(): return {"type":"boolean"}
def n(): return {"type":"number"}
TOOLS={}
def tool(name,description,properties=None,required=(),readonly=False):
    TOOLS[name]={"name":name,"description":description,"inputSchema":schema(properties,required),"annotations":{"readOnlyHint":readonly,"destructiveHint":not readonly,"openWorldHint":False}}

tool("observer_status","Check project, engine and owned game process.",readonly=True)
tool("observer_install","Explicitly install the debug-only Godot autoload; backups preserved.")
tool("observer_import","Run Godot headless editor import; return actual exit and console.")
tool("observer_launch","Launch an owned Godot debug game, optionally headless.",{"headless":b(),"scene":s("Project-relative .tscn")})
tool("observer_stop","Stop only the game process started by Observer.")
tool("observer_logs","Tail owned game stdout/stderr and classify probable errors.",{"lines":i(1,300)},readonly=True)
tool("observer_files","List project game files with size, paths and pagination.",{"offset":i(0,100000),"limit":i(1,300)},readonly=True)
tool("observer_read","Read a bounded range of project source/scene lines.",{"path":s(),"start":i(1,100000),"count":i(1,300)},["path"],True)
tool("observer_snapshot","Inspect scene tree, UI, projected world objects, focus and engine metrics without vision.",{"limit":i(1,350)},readonly=True)
tool("observer_xray","Diagnose a screen point: overlapping Control and projected mesh candidates, source paths and likely clipping; not proof of pixel occlusion.",{"x":n(),"y":n(),"limit":i(1,350)},["x","y"],True)
tool("observer_screenshot","Capture the actual game viewport PNG; image or saved file only.",{"image":b(),"max_width":i(320,1920)},readonly=True)
tool("observer_input","Simulate a key, input action, mouse click or pointer movement in the owned game.",{"kind":{"type":"string","enum":["key","action","click","move"]},"name":s("Key or InputMap action"),"x":n(),"y":n(),"hold_ms":i(0,2000),"button":i(1,3)},["kind"])
tool("observer_profile","Sample FPS, frame interval, memory and render counters over time.",{"samples":i(2,30),"interval_ms":i(100,1000)},readonly=True)
tool("observer_inspect","Read a live node by absolute scene path, including safe engine properties.",{"path":s()},["path"],True)
tool("observer_asset","Generate a real original modular GLB in assets/ without overwriting.",{"path":s(),"recipe":{"type":"object"}},["path","recipe"])
tool("observer_diagnose","Gather non-visual evidence, error tail, focus, clipped/hidden controls and slow-frame indicators.",{"limit":i(1,350)},readonly=True)
tool("observer_checkpoint","Capture a named bounded structured baseline in memory.",{"name":s(),"limit":i(1,350)},["name"],True)
tool("observer_compare","Compare current runtime state with a named baseline; show changed nodes, focus and metrics.",{"name":s()},["name"],True)
tool("observer_assert","Check explicit runtime node existence, visibility, text, or FPS threshold.",{"path":s(),"visible":b(),"text":s(),"min_fps":n()},readonly=True)

class Observer:
    def __init__(self,root,godot=None):
        self.root=Path(root).expanduser().resolve()
        if not (self.root/"project.godot").is_file(): raise ValueError("project.godot not found")
        self.godot=godot or shutil.which("godot") or shutil.which("godot4") or ("/Applications/Godot.app/Contents/MacOS/Godot" if Path("/Applications/Godot.app/Contents/MacOS/Godot").is_file() else None)
        self.proc=None; self.session=None; self.log=None; self.headless=False; self.checkpoints={}
    def running(self):
        return self.proc is not None and self.proc.poll() is None
    def stop(self):
        if self.running():
            self.proc.terminate()
            try: self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired: self.proc.kill(); self.proc.wait(timeout=5)
        if self.log: self.log.close(); self.log=None
        return {"running":False,"exit_code":self.proc.poll() if self.proc else None}
    def close(self):
        self.stop()
        if self.session: self.session.cleanup()
    def launch(self,a):
        if self.running(): raise ValueError("game already running")
        if not self.godot: raise ValueError("Godot executable missing; use --godot")
        if AUTOLOAD not in (self.root/"project.godot").read_text(encoding="utf-8"): raise ValueError("install Observer first")
        if self.session: self.session.cleanup()
        if self.log: self.log.close()
        self.session=tempfile.TemporaryDirectory(prefix="gameforge-observer-")
        self.log=open(Path(self.session.name)/"console.log","wb")
        self.headless=a.get("headless",False)
        cmd=[self.godot,"--path",str(self.root)]
        if self.headless: cmd.append("--headless")
        if a.get("scene"):
            path=safe(self.root,a["scene"])
            if path.suffix!=".tscn" or not path.is_file(): raise ValueError("invalid scene")
            cmd.append("res://"+path.relative_to(self.root).as_posix())
        env=dict(os.environ,GAMEFORGE_OBSERVER_DIR=self.session.name)
        self.proc=subprocess.Popen(cmd,cwd=self.root,env=env,stdout=self.log,stderr=subprocess.STDOUT)
        return {"pid":self.proc.pid,"headless":self.headless,"message":"Process started; use snapshot to verify runtime readiness."}
    def rpc(self,op,a=None,timeout=12):
        if not self.running(): raise ValueError("no owned game running")
        folder=Path(self.session.name); ident=secrets.token_hex(12)
        req=folder/(ident+".request"); tmp=folder/(ident+".tmp"); reply=folder/(ident+".response")
        tmp.write_text(json.dumps({"op":op,"args":a or {}},allow_nan=False),encoding="utf-8")
        tmp.replace(req)
        deadline=time.monotonic()+timeout
        try:
            while time.monotonic()<deadline:
                if reply.exists():
                    if reply.stat().st_size>MAX_REPLY: raise ValueError("runtime reply too large")
                    result=json.loads(reply.read_text(encoding="utf-8"))
                    if "error" in result: raise ValueError(result["error"])
                    return result
                if not self.running(): raise ValueError("game exited; inspect observer_logs")
                time.sleep(.04)
            raise TimeoutError("runtime did not respond; inspect logs, import and addon readiness")
        finally:
            req.unlink(missing_ok=True); reply.unlink(missing_ok=True)
    def logs(self,lines=100):
        if not self.session: return {"lines":[],"errors":[]}
        path=Path(self.session.name)/"console.log"
        if not path.exists(): return {"lines":[],"errors":[]}
        with path.open("rb") as f:
            f.seek(max(0,path.stat().st_size-256000)); tail=f.read().decode("utf-8","replace").splitlines()[-lines:]
        return {"lines":tail,"errors":[l for l in tail if re.search(r"ERROR|SCRIPT ERROR|Parse Error|WARNING|Invalid (call|access)",l,re.I)]}
    def inventory(self,offset=0,limit=100):
        result=[]
        for directory,dirs,names in os.walk(self.root,followlinks=False):
            dirs[:]=sorted(d for d in dirs if d not in SKIP and not d.startswith(".") and not (Path(directory)/d).is_symlink())
            for name in sorted(names):
                f=Path(directory)/name
                if f.is_symlink() or name.startswith(".") or f.suffix.lower() not in ALLOWED: continue
                try: result.append({"path":f.relative_to(self.root).as_posix(),"bytes":f.stat().st_size})
                except OSError: continue
                if len(result)>=100001: break
            if len(result)>=100001: break
        return {"files":result[offset:offset+limit],"next_offset":offset+limit if offset+limit<len(result) else None,"scanned":len(result)}
    def read(self,a):
        f=safe(self.root,a["path"])
        if f.suffix.lower() not in TEXT or any(x.startswith(".") for x in f.relative_to(self.root).parts): raise ValueError("not an allowed project source file")
        if f.stat().st_size>2_000_000: raise ValueError("file exceeds 2 MB")
        lines=f.read_text(encoding="utf-8").splitlines(); start=a.get("start",1); count=a.get("count",100)
        return {"path":a["path"],"total":len(lines),"lines":[{"line":j+1,"text":lines[j][:2000]} for j in range(start-1,min(len(lines),start-1+count))]}
    def asset(self,a):
        f=safe(self.root,a["path"])
        if not f.relative_to(self.root).parts[0]=="assets" or f.suffix.lower()!=".glb": raise ValueError("asset path must be assets/.../*.glb")
        spec=importlib.util.spec_from_file_location("gameforge_glb",HERE.parent/"scripts/generate_glb.py")
        mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        data=mod.generate(a["recipe"])
        f.parent.mkdir(parents=True,exist_ok=True)
        with f.open("xb") as stream: stream.write(data)
        return {"path":a["path"],"bytes":len(data),"origin":"original procedural box geometry","import_verified":False}
    def call(self,name,a):
        if name=="observer_status": return {"project":str(self.root),"godot":self.godot,"running":self.running(),"headless":self.headless,"installed":AUTOLOAD in (self.root/"project.godot").read_text(encoding="utf-8")}
        if name=="observer_install": return install(self.root)
        if name=="observer_launch": return self.launch(a)
        if name=="observer_stop": return self.stop()
        if name=="observer_logs": return self.logs(a.get("lines",100))
        if name=="observer_files": return self.inventory(a.get("offset",0),a.get("limit",100))
        if name=="observer_read": return self.read(a)
        if name=="observer_asset": return self.asset(a)
        if name=="observer_import":
            if not self.godot: raise ValueError("Godot executable missing")
            if self.running(): raise ValueError("stop owned game before importing")
            with tempfile.TemporaryFile() as log:
                result=subprocess.run([self.godot,"--headless","--path",str(self.root),"--editor","--import"],cwd=self.root,stdout=log,stderr=subprocess.STDOUT,timeout=120)
                log.seek(max(0,log.tell()-64000)); output=log.read().decode("utf-8","replace")
            return {"exit_code":result.returncode,"output":output,"errors_detected":bool(re.search(r"SCRIPT ERROR|Parse Error|ERROR:",output))}
        if name=="observer_screenshot":
            if self.headless: raise ValueError("headless mode has no rendered screenshot")
            data=self.rpc("screenshot",a)
            raw=base64.b64decode(data.pop("png"),validate=True)
            if not raw.startswith(b"\x89PNG\r\n\x1a\n"): raise ValueError("invalid PNG")
            folder=safe(self.root,".gameforge/evidence"); folder.mkdir(parents=True,exist_ok=True)
            path=folder/("shot-"+secrets.token_hex(8)+".png")
            with path.open("xb") as f: f.write(raw)
            data["path"]=str(path.relative_to(self.root))
            return data,raw if a.get("image",True) else None
        if name=="observer_profile":
            frames=[]
            for idx in range(a.get("samples",10)):
                frames.append(self.rpc("metrics"))
                if idx+1<a.get("samples",10): time.sleep(a.get("interval_ms",250)/1000)
            ms=sorted(x["frame_ms"] for x in frames)
            return {"samples":frames,"mean_fps":statistics.mean(x["fps"] for x in frames),"sampled_frame_ms_p95":ms[max(0,(95*len(ms)+99)//100-1)],"note":"Sampled process frame intervals, not GPU timing or full frame trace."}
        if name=="observer_diagnose":
            snap=self.rpc("snapshot",a); controls=[x for x in snap["nodes"] if "ui_rect" in x]
            warnings=[{"path":x["path"],"reason":"hidden" if not x.get("visible",True) else "outside viewport or zero area"} for x in controls if not x.get("visible",True) or not x.get("in_viewport",True)]
            return {"snapshot":snap,"suspect_controls":warnings[:50],"logs":self.logs(80),"note":"Heuristics, not pixel proof; use xray at a failing coordinate and inspect source."}
        if name=="observer_checkpoint":
            label=a["name"]
            if not label or len(label)>80: raise ValueError("checkpoint name must be 1..80 characters")
            if label not in self.checkpoints and len(self.checkpoints)>=12: raise ValueError("12 checkpoint limit; reuse a name")
            snap=self.rpc("snapshot",{"limit":a.get("limit",350)})
            self.checkpoints[label]=(a.get("limit",350),snap)
            return {"name":label,"nodes":len(snap["nodes"]),"possibly_truncated":snap["possibly_truncated"]}
        if name=="observer_compare":
            if a["name"] not in self.checkpoints: raise ValueError("unknown checkpoint")
            limit,before=self.checkpoints[a["name"]]; after=self.rpc("snapshot",{"limit":limit})
            old={x["path"]:x for x in before["nodes"]}; new={x["path"]:x for x in after["nodes"]}
            changed=[]
            for path in sorted(old.keys() & new.keys()):
                diff={k:{"before":old[path].get(k),"after":new[path].get(k)} for k in old[path].keys() | new[path].keys() if old[path].get(k)!=new[path].get(k)}
                if diff: changed.append({"path":path,"changes":diff})
            return {"added":sorted(new.keys()-old.keys()),"removed":sorted(old.keys()-new.keys()),"changed":changed[:100],"changed_count":len(changed),"focus_before":before["focus"],"focus_after":after["focus"],"metrics_before":before["metrics"],"metrics_after":after["metrics"],"possibly_truncated":before["possibly_truncated"] or after["possibly_truncated"],"note":"Added/removed are observed paths, not proof of creation/deletion if snapshots truncate."}
        if name=="observer_assert":
            checks=[]
            if "path" in a:
                try: node=self.rpc("inspect",{"path":a["path"]}); checks.append({"check":"exists","pass":True})
                except ValueError as exc:
                    if str(exc)!="node not found": raise
                    node={}; checks.append({"check":"exists","pass":False})
                for key in ("visible","text"):
                    if key in a: checks.append({"check":key,"pass":node.get(key)==a[key],"actual":node.get(key)})
            elif "visible" in a or "text" in a: raise ValueError("visible/text require path")
            if "min_fps" in a:
                fps=self.rpc("metrics")["fps"]; checks.append({"check":"min_fps","pass":fps>=a["min_fps"],"actual":fps})
            if not checks: raise ValueError("provide an assertion")
            return {"passed":all(c["pass"] for c in checks),"checks":checks}
        mapping={"observer_snapshot":"snapshot","observer_xray":"xray","observer_input":"input","observer_inspect":"inspect"}
        if name in mapping: return self.rpc(mapping[name],a)
        raise ValueError("unknown tool")

def validate_args(name,args):
    spec=TOOLS[name]["inputSchema"]; props=spec["properties"]
    if not isinstance(args,dict) or set(args)-set(props) or set(spec["required"])-set(args): raise ValueError("invalid arguments")
    for key,val in args.items():
        p=props[key]; t=p["type"]
        valid={"string":lambda:isinstance(val,str) and len(val)<=4096,"boolean":lambda:type(val)is bool,"integer":lambda:type(val)is int,"number":lambda:type(val) in (int,float) and abs(val)<1e9,"object":lambda:isinstance(val,dict)}[t]()
        if not valid or ("enum" in p and val not in p["enum"]) or ("minimum" in p and not p["minimum"]<=val<=p["maximum"]): raise ValueError("invalid argument: "+key)

def dispatch(server,msg):
    if not isinstance(msg,dict) or msg.get("jsonrpc")!="2.0": return {"jsonrpc":"2.0","id":None,"error":{"code":-32600,"message":"Invalid Request"}}
    if "id" not in msg: return None
    ident=msg["id"]; method=msg.get("method"); params=msg.get("params",{})
    def result(value): return {"jsonrpc":"2.0","id":ident,"result":value}
    if method=="initialize":
        requested=params.get("protocolVersion")
        version=requested if requested in ("2024-11-05","2025-03-26","2025-06-18","2025-11-25") else "2025-11-25"
        return result({"protocolVersion":version,"capabilities":{"tools":{}},"serverInfo":{"name":"gameforge-observer","version":"0.1.0"},"instructions":"Use snapshot/xray for non-visual debugging; inspect real source; use screenshots only with a rendered game. All mutations scoped to the selected project."})
    if method=="ping": return result({})
    if method=="tools/list": return result({"tools":list(TOOLS.values())})
    if method=="tools/call":
        try:
            name=params["name"]; args=params.get("arguments",{}); validate_args(name,args)
            data=server.call(name,args); raw=None
            if isinstance(data,tuple): data,raw=data
            content=[{"type":"text","text":json.dumps(data,ensure_ascii=False,allow_nan=False)}]
            if raw: content.append({"type":"image","mimeType":"image/png","data":base64.b64encode(raw).decode("ascii")})
            return result({"content":content,"isError":False})
        except Exception as exc: return result({"content":[{"type":"text","text":str(exc)}],"isError":True})
    return {"jsonrpc":"2.0","id":ident,"error":{"code":-32601,"message":"Method not found"}}

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument("--project",required=True); ap.add_argument("--godot"); ap.add_argument("--install",action="store_true")
    args=ap.parse_args(); server=Observer(args.project,args.godot)
    try:
        if args.install: print(json.dumps(install(server.root))); return
        for line in sys.stdin:
            try: reply=dispatch(server,json.loads(line))
            except Exception: reply={"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Invalid message"}}
            if reply is not None: print(json.dumps(reply,ensure_ascii=True),flush=True)
    finally: server.close()
if __name__=="__main__": main()
