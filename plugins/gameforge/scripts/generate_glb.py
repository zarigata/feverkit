#!/usr/bin/env python3
"""Generate original, colored modular box props as GLB 2.0; stdlib only."""
import argparse
import json
import math
import struct
from pathlib import Path

def vec(value, n):
    if not isinstance(value, list) or len(value) != n or any(
        isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or abs(x) > 1e5 for x in value
    ):
        raise ValueError("invalid vector")
    return value

def generate(recipe):
    parts = recipe.get("parts")
    if not isinstance(parts, list) or not 1 <= len(parts) <= 512:
        raise ValueError("recipe requires 1..512 parts")
    doc = {"asset":{"version":"2.0","generator":"FeverKit GameForge"}, "scene":0,
           "scenes":[{"nodes":[]}], "nodes":[], "meshes":[], "materials":[],
           "buffers":[{}], "bufferViews":[], "accessors":[]}
    data = bytearray()
    def accessor(values, fmt, kind, target, bounds=False):
        while len(data) % 4:
            data.append(0)
        offset = len(data)
        flat = [x for v in values for x in v] if kind == "VEC3" else values
        data.extend(struct.pack("<" + fmt * len(flat), *flat))
        view = len(doc["bufferViews"])
        doc["bufferViews"].append({"buffer":0,"byteOffset":offset,"byteLength":len(data)-offset,"target":target})
        a = {"bufferView":view,"componentType":5126 if fmt=="f" else 5123,"count":len(values),"type":kind}
        if bounds:
            a["min"] = [min(v[i] for v in values) for i in range(3)]
            a["max"] = [max(v[i] for v in values) for i in range(3)]
        doc["accessors"].append(a)
        return len(doc["accessors"])-1
    # Outward CCW winding; duplicate face vertices for hard normals.
    faces = [
        ((1,0,0),[(1,-1,-1),(1,1,-1),(1,1,1),(1,-1,1)]),
        ((-1,0,0),[(-1,-1,1),(-1,1,1),(-1,1,-1),(-1,-1,-1)]),
        ((0,1,0),[(-1,1,1),(1,1,1),(1,1,-1),(-1,1,-1)]),
        ((0,-1,0),[(-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1)]),
        ((0,0,1),[(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]),
        ((0,0,-1),[(1,-1,-1),(-1,-1,-1),(-1,1,-1),(1,1,-1)])]
    for part in parts:
        size=vec(part["size"],3); center=vec(part.get("center",[0,0,0]),3); color=vec(part.get("color",[0.7,0.7,0.7,1]),4)
        if min(size)<0.0001 or any(c<0 or c>1 for c in color):
            raise ValueError("size must be >=0.0001 m and color within 0..1")
        name=part.get("name","part")
        if not isinstance(name,str) or not name or len(name)>128:
            raise ValueError("invalid part name")
        pos=[]; norm=[]; ind=[]
        for n, corners in faces:
            j=len(pos)
            pos.extend(tuple(v[i]*size[i]/2 for i in range(3)) for v in corners)
            norm.extend([n]*4); ind.extend([j,j+1,j+2,j,j+2,j+3])
        a=accessor(pos,"f","VEC3",34962,True)
        b=accessor(norm,"f","VEC3",34962)
        c=accessor(ind,"H","SCALAR",34963)
        m=len(doc["materials"])
        mat={"name":name,"pbrMetallicRoughness":{"baseColorFactor":color,"metallicFactor":0,"roughnessFactor":0.8}}
        if color[3]<1: mat["alphaMode"]="BLEND"
        doc["materials"].append(mat)
        mesh=len(doc["meshes"])
        doc["meshes"].append({"name":name,"primitives":[{"attributes":{"POSITION":a,"NORMAL":b},"indices":c,"material":m}]})
        doc["scenes"][0]["nodes"].append(len(doc["nodes"]))
        doc["nodes"].append({"name":name,"mesh":mesh,"translation":center})
    while len(data)%4: data.append(0)
    doc["buffers"][0]["byteLength"]=len(data)
    encoded=json.dumps(doc,separators=(",",":"),allow_nan=False).encode("utf-8")
    encoded+=b" "*((-len(encoded))%4)
    length=12+8+len(encoded)+8+len(data)
    return struct.pack("<4sII",b"glTF",2,length)+struct.pack("<I4s",len(encoded),b"JSON")+encoded+struct.pack("<I4s",len(data),b"BIN\x00")+data

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("recipe",type=Path); ap.add_argument("output",type=Path)
    args=ap.parse_args()
    if args.output.suffix.lower()!=".glb": ap.error("output must end in .glb")
    if args.recipe.stat().st_size>1024*1024: ap.error("recipe exceeds 1 MiB")
    payload=generate(json.loads(args.recipe.read_text(encoding="utf-8")))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open("xb") as stream: stream.write(payload)
    print(args.output)

if __name__=="__main__": main()
