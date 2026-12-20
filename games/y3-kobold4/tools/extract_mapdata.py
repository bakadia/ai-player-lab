"""把狗头人战纪4 的 Y3 本地缓存数据段解成可读 JSON（只读缓存，写 runtime）。

发现：顶层配置和 maps/<entry>/<id> 的 zstd 载荷通常是 MessagePack 包装的 JSON 字符串，
或 MessagePack 对象。这里不强行解释所有二进制段：能解 JSON 的写 .json，能解 msgpack 的写
.msgpack.json，认不出的段只在 manifest 里记格式。

用法：python games/y3-kobold4/tools/extract_mapdata.py [--cache DIR] [--out DIR]

依赖：Python 3.11 + zstandard + msgpack（本机已装）。
"""
from __future__ import annotations

import argparse
import io
import json
import zlib
from pathlib import Path

import msgpack
import zstandard as zstd

DEFAULT_CACHE = Path(r"E:\GAME\kkduizhan\Games\y3\2.0\game\LocalData\etc\maps\MjA3ODY2_0")
DEFAULT_OUT = Path(__file__).resolve().parent.parent / "runtime" / "decompiled" / "mapdata"


def unzstd(data: bytes) -> bytes:
    dctx = zstd.ZstdDecompressor()
    with dctx.stream_reader(io.BytesIO(data)) as reader:
        return reader.read()


def unpack_any(data: bytes):
    """返回 (kind, value)。kind in {'json','msgpack','binary','zlib-raw','raw','bad'}."""
    orig = data
    if data[:4] == b"\x28\xb5\x2f\xfd":
        try:
            data = unzstd(data)
        except Exception as exc:
            return "bad-zstd", str(exc)
    elif data[:1] == b"x":
        try:
            data = zlib.decompress(data)
        except Exception:
            pass
    try:
        obj = msgpack.unpackb(data, raw=False, strict_map_key=False)
        kind = "msgpack"
        if isinstance(obj, str):
            try:
                obj = json.loads(obj)
                kind = "json"
            except Exception:
                pass
        return kind, obj
    except Exception:
        return ("raw" if data is orig else "zlib-raw"), None


def clean(x):
    """bytes / ExtType / 非 str key -> json 可序列化结构（不丢数据，但 bytes 变 hex）。"""
    if isinstance(x, (bytes, bytearray)):
        return {"$bytes": bytes(x).hex()}
    if isinstance(x, tuple):
        return [clean(v) for v in x]
    if isinstance(x, list):
        return [clean(v) for v in x]
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if hasattr(msgpack, "ExtType") and isinstance(x, msgpack.ExtType):
        return {"$ext": x.code, "data": x.data.hex()}
    return x


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(DEFAULT_CACHE))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()
    cache = Path(args.cache)
    out = Path(args.out)
    top_out = out / "top"
    sec_out = out / "sections"
    top_out.mkdir(parents=True, exist_ok=True)
    sec_out.mkdir(parents=True, exist_ok=True)

    manifest = {"source": str(cache), "top": {}, "sections": {}}

    for p in sorted(cache.iterdir()):
        if not p.is_file():
            continue
        kind, obj = unpack_any(p.read_bytes())
        summary = {"size": p.stat().st_size, "kind": kind}
        if kind == "json":
            f = top_out / (p.name + ".json")
            f.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
            summary["fields"] = list(obj)[:20] if isinstance(obj, dict) else None
        manifest["top"][p.name] = summary

    for maps_root in (cache / "maps").iterdir():
        if not maps_root.is_dir():
            continue
        for p in sorted(maps_root.iterdir(), key=lambda q: (not q.name.isdigit(), int(q.name) if q.name.isdigit() else 0)):
            if not p.is_file() or not p.name.isdigit():
                continue
            if p.name == "88":
                manifest["sections"][p.name] = {"size": p.stat().st_size, "kind": "SCLDVER-scripts", "note": "use extract_scripts.js"}
                continue
            kind, obj = unpack_any(p.read_bytes())
            summary = {"size": p.stat().st_size, "kind": kind}
            if kind == "json":
                f = sec_out / (p.name + ".json")
                f.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
                summary["fields"] = list(obj)[:10] if isinstance(obj, dict) else (len(obj) if hasattr(obj, "__len__") else None)
            elif kind == "msgpack":
                f = sec_out / (p.name + ".msgpack.json")
                f.write_text(json.dumps(clean(obj), ensure_ascii=False), encoding="utf-8")
                summary["fields"] = list(obj)[:10] if isinstance(obj, dict) else None
            manifest["sections"][p.name] = summary

    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    n_json = sum(1 for v in manifest["sections"].values() if v["kind"] == "json")
    n_mp = sum(1 for v in manifest["sections"].values() if v["kind"] == "msgpack")
    print(f"top files {len(manifest['top'])}, decoded sections json={n_json}, msgpack={n_mp} -> {out}")


if __name__ == "__main__":
    main()
