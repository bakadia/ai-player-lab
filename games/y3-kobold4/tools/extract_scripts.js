#!/usr/bin/env node
/*
 * 从 KK / Y3 的本地地图缓存里解出 Lua 脚本（只读缓存，写 runtime）。
 *
 * 原版 Y3 把全部 Lua 源码放在 entry map 的 88 号数据段里：
 *   "SCLDVER:" + 6B 头 + 重复 { uint16BE 路径长, 路径, uint32BE 压缩长, zstd帧 }
 * zstd 解压后是 base64(AES-128-CBC(sha1(KEY_TEXT)[:16], iv=同 key, 源码))。
 * 参数来自 y3-editor/y3-helper 的 src/tools/gmpGenerate.ts（同一套构建格式）。
 *
 * 用法：
 *   node tools/extract_scripts.js
 *   node tools/extract_scripts.js --cache "E:\...\etc\maps\MjA3ODY2_0" --out runtime/decompiled/scripts
 */
'use strict';
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const zlib = require('zlib');

const DEFAULT_CACHE = 'E:\\GAME\\kkduizhan\\Games\\y3\\2.0\\game\\LocalData\\etc\\maps\\MjA3ODY2_0';
const KEY_TEXT = 'XzFJ9dA92CaPSYOIuhbCqdh'; // y3-helper gmpGenerate.ts 的硬编码 keyText（构建格式）

function arg(name, fallback) {
  const i = process.argv.indexOf(name);
  return i >= 0 && i + 1 < process.argv.length ? process.argv[i + 1] : fallback;
}
const cache = path.resolve(arg('--cache', DEFAULT_CACHE));
const out = path.resolve(arg('--out', path.join(__dirname, '..', 'runtime', 'decompiled', 'scripts')));

function readContainer() {
  const mapsDir = path.join(cache, 'maps');
  if (!fs.existsSync(mapsDir)) throw new Error('maps dir not found: ' + mapsDir);
  for (const ent of fs.readdirSync(mapsDir, { withFileTypes: true })) {
    if (!ent.isDirectory()) continue;
    const p = path.join(mapsDir, ent.name, '88');
    if (!fs.existsSync(p)) continue;
    const b = fs.readFileSync(p);
    if (b.subarray(0, 8).toString('ascii') === 'SCLDVER:') return b;
  }
  throw new Error('SCLDVER 88 section not found under ' + mapsDir);
}

function parseScriptBlob(b) {
  if (b.subarray(0, 8).toString('ascii') !== 'SCLDVER:') throw new Error('bad SCLDVER magic');
  let pos = 14; // magic 8B + 6B 头（此格式的 00 02 00 00 00 10）
  const entries = [];
  while (pos < b.length) {
    if (pos + 2 > b.length) throw new Error('truncated entry at ' + pos);
    const nlen = b.readUInt16BE(pos); pos += 2;
    if (nlen === 0 || nlen > 500 || pos + nlen + 4 > b.length) throw new Error('bad name length at ' + (pos - 2));
    const name = b.subarray(pos, pos + nlen).toString('utf8'); pos += nlen;
    const clen = b.readUInt32BE(pos); pos += 4;
    if (pos + clen > b.length) throw new Error('bad compressed length for ' + name);
    const comp = b.subarray(pos, pos + clen); pos += clen;
    entries.push({ name, comp });
  }
  if (pos !== b.length) throw new Error('trailing bytes');
  return entries;
}

function decryptScript(b64) {
  const key = crypto.createHash('sha1').update(KEY_TEXT, 'utf8').digest().subarray(0, 16);
  const enc = Buffer.from(b64.toString('utf8'), 'base64');
  const decipher = crypto.createDecipheriv('aes-128-cbc', key, key);
  return Buffer.concat([decipher.update(enc), decipher.final()]);
}

function main() {
  const blob = readContainer();
  const entries = parseScriptBlob(blob);
  fs.rmSync(out, { recursive: true, force: true });
  fs.mkdirSync(out, { recursive: true });
  let total = 0;
  for (const e of entries) {
    const packed = zlib.zstdDecompressSync(e.comp);
    const plain = decryptScript(packed);
    const rel = e.name.replace(/\\/g, path.sep);
    const dst = path.resolve(out, rel);
    if (!dst.startsWith(out + path.sep)) throw new Error('unsafe path: ' + e.name);
    fs.mkdirSync(path.dirname(dst), { recursive: true });
    fs.writeFileSync(dst, plain);
    total += plain.length;
  }
  const manifest = {
    source: path.join(cache, 'maps'),
    entries: entries.length,
    plaintext_bytes: total,
    files: entries.map(e => e.name),
  };
  fs.writeFileSync(path.join(out, '_manifest.json'), JSON.stringify(manifest, null, 2));
  console.log(`extracted ${entries.length} Lua scripts, ${total} bytes -> ${out}`);
}

try { main(); } catch (err) { console.error(err.stack || String(err)); process.exit(1); }
