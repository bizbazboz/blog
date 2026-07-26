#!/usr/bin/env python3
"""Dependency-free local post editor for this Jekyll blog."""

from __future__ import annotations

import argparse
import base64
import binascii
import datetime as dt
import json
import os
import re
import struct
import tempfile
import unicodedata
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

MAX_REQUEST = 40 * 1024 * 1024
MAX_IMAGE = 12 * 1024 * 1024
IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}
KNOWN_KEYS = {
    "layout", "title", "author", "date", "description", "keywords",
    "banner_image", "banner_width", "banner_height", "banner_image_name",
}

PAGE = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark"><title>BizBazBoz Post Editor</title>
<link rel="stylesheet" href="https://unpkg.com/tiny-markdown-editor@0.2.31/dist/tiny-mde.min.css" integrity="sha384-LTP/SkpdK1yaixtuVshqIT+hQjbjltSSOg4yYp9Rg8+Dx4ljmPqT4d8Ebu5Q5yEx" crossorigin="anonymous">
<style>
:root{color-scheme:dark;--bg:#090c0e;--panel:#101518;--raised:#182024;--line:#334047;--text:#f3f6f4;--soft:#bdc8c5;--muted:#899794;--green:#63f2aa;--cyan:#67cbe6;--amber:#f5c75b;--danger:#ff8379;--sans:Inter,"Segoe UI",sans-serif;--mono:"SFMono-Regular",Consolas,monospace}*{box-sizing:border-box}html,body{min-width:320px;min-height:100%;margin:0;background:var(--bg);color:var(--text);font-family:var(--sans)}button,input,textarea{color:inherit;font:inherit}button{cursor:pointer}[hidden]{display:none!important}:focus-visible{outline:2px solid var(--amber);outline-offset:2px}.app{display:grid;min-height:100vh;grid-template-columns:18rem minmax(0,1fr)}.side{position:sticky;top:0;display:flex;height:100vh;min-width:0;flex-direction:column;border-right:1px solid var(--line);background:#0c1113}.side-head{padding:1.2rem;border-bottom:1px solid var(--line)}.brand{display:flex;align-items:center;gap:.65rem;margin-bottom:1rem;font:700 .78rem var(--mono);text-transform:uppercase}.mark{display:grid;width:2rem;height:2rem;place-items:center;border:1px solid var(--line);border-radius:4px;color:var(--green)}.primary{min-height:2.65rem;padding:0 1rem;border:1px solid var(--green);border-radius:4px;background:var(--green);color:#07100b;font:700 .73rem var(--mono)}.primary:hover{background:#91f8c4}.side .primary{width:100%}.search{width:calc(100% - 2rem);height:2.6rem;margin:1rem;padding:0 .8rem;border:1px solid var(--line);border-radius:4px;outline:0;background:var(--panel);font: .72rem var(--mono)}.search:focus,input:focus,textarea:focus{border-color:var(--cyan)}.posts{min-height:0;margin:0;padding:0 .65rem 1rem;overflow:auto;list-style:none}.posts button{width:100%;padding:.8rem .65rem;border:1px solid transparent;border-radius:4px;background:transparent;text-align:left}.posts button:hover,.posts button[aria-current=true]{border-color:var(--line);background:var(--raised)}.posts strong{display:block;margin-bottom:.3rem;overflow:hidden;font-size:.8rem;text-overflow:ellipsis;white-space:nowrap}.posts span,.hint{color:var(--muted);font: .62rem var(--mono)}main{min-width:0}.top{position:sticky;z-index:5;top:0;display:flex;min-height:4.5rem;align-items:center;justify-content:space-between;gap:1rem;padding:.8rem 1.5rem;border-bottom:1px solid var(--line);background:rgb(9 12 14/.92);backdrop-filter:blur(14px)}.doc{min-width:0}.doc strong{display:block;overflow:hidden;font-size:.9rem;text-overflow:ellipsis;white-space:nowrap}.doc span{color:var(--muted);font:.62rem var(--mono)}.actions{display:flex;align-items:center;gap:1rem}.form{width:min(100% - 3rem,76rem);margin:auto;padding:3rem 0 6rem}.section{padding-bottom:2.5rem;margin-bottom:2.5rem;border-bottom:1px solid var(--line)}.section-head{display:flex;align-items:baseline;justify-content:space-between;gap:1rem;margin-bottom:1.3rem}.section-head h2{margin:0;font-size:1rem}.field{display:grid;gap:.4rem}.field+.field{margin-top:1rem}.field label,.upload label{color:var(--muted);font:700 .64rem var(--mono);text-transform:uppercase}.field input,.field textarea{width:100%;border:1px solid var(--line);border-radius:4px;outline:0;background:var(--panel)}.field input{min-height:2.8rem;padding:0 .8rem}.field textarea{min-height:5.5rem;padding:.8rem;resize:vertical;line-height:1.55}.title{min-height:4rem!important;background:transparent!important;font-size:clamp(1.6rem,4vw,2.8rem)!important;font-weight:700}.grid{display:grid;grid-template-columns:1fr 1fr 1fr;gap:1rem}.slug-row{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:.6rem}.secondary,.tool,.copy{min-height:2.35rem;padding:0 .75rem;border:1px solid var(--line);border-radius:4px;background:var(--panel);color:var(--soft);font:.66rem var(--mono)}.secondary:hover,.tool:hover,.copy:hover{border-color:var(--cyan);color:var(--text)}.uploads{display:grid;grid-template-columns:1fr 1fr;gap:1rem}.upload{display:grid;min-height:9rem;align-content:center;gap:.65rem;padding:1.15rem;border:1px dashed var(--line);border-radius:4px;background:var(--panel)}.upload input{max-width:100%;color:var(--muted)}.upload p{margin:0;color:var(--muted);font-size:.7
.tiny-wrap{min-height:34rem;background:#0b0f11}.tiny-wrap>textarea{min-height:34rem}.TinyMDE{min-height:34rem;padding:1.2rem;background:#0b0f11;color:#d7e0dd;font:.84rem/1.75 var(--mono);caret-color:var(--green)}.TinyMDE:focus{outline:0}.TinyMDE .TMMark{color:#74827f}.TinyMDE .TMStrong,.TinyMDE .TMH1,.TinyMDE .TMH2,.TinyMDE .TMH3{color:var(--text)}.TinyMDE .TMCode,.TinyMDE .TMFencedCode{color:var(--green)}.TinyMDE .TMLink,.TinyMDE .TMAutolink{color:var(--cyan)}.TMCommandBar{display:flex;flex-wrap:wrap;gap:.25rem;padding:.55rem;border-bottom:1px solid var(--line);background:#0d1214}.TMCommandButton{display:grid;width:2.15rem;height:2.15rem;place-items:center;border:1px solid transparent;border-radius:4px;background:transparent;color:var(--soft)}.TMCommandButton:hover{border-color:var(--cyan);background:var(--panel);color:var(--text)}.TMCommandButton_Active{border-color:var(--green);color:var(--green)}.TMCommandButton_Disabled{cursor:not-allowed;opacity:.35}.TMCommandDivider{width:1px;margin:.25rem .2rem;background:var(--line)}.editor-foot{display:grid;gap:.25rem;padding:.7rem .85rem;border-top:1px solid var(--line);background:#0d1214;color:var(--muted);font:.62rem/1.4 var(--mono)}
</style></head><body><div class="app">
<aside class="side"><div class="side-head"><div class="brand"><span class="mark">&gt;_</span>Post editor</div><button class="primary" id="new" type="button">New post</button></div><input class="search" id="search" type="search" placeholder="Filter posts" aria-label="Filter posts"><ul class="posts" id="posts"></ul></aside>
<main><header class="top"><div class="doc"><strong id="doc-title">New post</strong><span id="doc-path">Not saved yet</span></div><div class="actions"><span class="hint save-state" id="status">Ready</span><button class="primary" id="save" type="button">Save post</button></div></header>
<form class="form" id="form"><section class="section"><div class="field"><label for="title">Post title</label><input class="title" id="title" required autocomplete="off"></div><div class="field"><label for="slug">URL slug</label><div class="slug-row"><input id="slug" required autocomplete="off"><button class="secondary" id="make-slug" type="button">From title</button></div></div></section>
<section class="section"><div class="section-head"><h2>Publication details</h2><span class="hint">Front matter</span></div><div class="grid"><div class="field"><label for="date">Date</label><input id="date" type="date" required></div><div class="field"><label for="time">Time (UTC)</label><input id="time" type="time" step="1" required></div><div class="field"><label for="author">Author</label><input id="author" required></div></div><div class="field"><label for="description">Description</label><textarea id="description" required></textarea></div><div class="field"><label for="keywords">Keywords</label><input id="keywords" placeholder="cloudflare, javascript, deployment"></div></section>
<section class="section"><div class="section-head"><h2>Media</h2><span class="hint">assets/img/posts</span></div><div class="uploads"><div class="upload"><label for="banner">Banner image</label><input id="banner" type="file" accept="image/*,.svg"><p>Current: <span class="current" id="current">None</span></p><button class="secondary" id="remove-banner" type="button">Remove banner</button></div><div class="upload"><label for="images">Supporting images</label><input id="images" type="file" accept="image/*,.svg" multiple><p>Saved beside the banner. Markdown paths appear after saving.</p></div></div><div class="field"><label for="alt">Banner alt text</label><input id="alt"></div><div class="assets" id="assets" hidden></div></section>
<section class="section"><div class="section-head"><h2>Post body</h2><span class="hint" id="words">0 words</span></div><div class="editor"><div id="tiny-toolbar" aria-label="Markdown formatting"></div><div class="tiny-wrap"><textarea id="body" spellcheck="true"></textarea></div><div class="editor-foot"><span>TinyMDE / Markdown</span><span id="chars">0 characters</span></div></div></section></form></main></div><div class="notice" id="notice" role="status" aria-live="polite" hidden></div>
<script src="https://unpkg.com/tiny-markdown-editor@0.2.31/dist/tiny-mde.min.js" integrity="sha384-MPS4otIYT/2y8AZxPbravrk9rPa96/oPoZfV3H3HzbQoK0dnY4aT0wlb+nsjQNxM" crossorigin="anonymous"></script>
<script>(()=>{"use strict";const $=s=>document.querySelector(s),F={title:$("#title"),slug:$("#slug"),date:$("#date"),time:$("#time"),author:$("#author"),description:$("#description"),keywords:$("#keywords"),alt:$("#alt"),banner:$("#banner"),images:$("#images"),body:$("#body")},S={posts:[],file:"",extras:"",banner:"",width:null,height:null,remove:false,dirty:false,author:"",manualSlug:false};
const tinyMDE=window.TinyMDE?new TinyMDE.Editor({textarea:F.body,placeholder:"Write the post in Markdown..."}):null;if(tinyMDE)new TinyMDE.CommandBar({element:"tiny-toolbar",editor:tinyMDE,commands:["bold","italic","strikethrough","|","code","|","h2","ul","ol","|","blockquote","hr","|","insertLink","insertImage"]});const getBody=()=>tinyMDE?tinyMDE.getContent():F.body.value,setBody=value=>{if(tinyMDE)tinyMDE.setContent(value);else F.body.value=value};
const slug=v=>v.normalize("NFKD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"").slice(0,100),notice=(m,e=false)=>{const n=$("#notice");n.textContent=m;n.classList.toggle("error",e);n.hidden=false;clearTimeout(notice.t);notice.t=setTimeout(()=>n.hidden=true,4000)},dirty=v=>{S.dirty=v;$("#status").textContent=v?"Unsaved changes":"Saved"},counts=()=>{const t=getBody(),w=t.trim()?t.trim().split(/\s+/).length:0;$("#words").textContent=`${w} ${w===1?"word":"words"}`;$("#chars").textContent=`${t.length} characters`},discard=()=>!S.dirty||confirm("Discard your unsaved changes?");
function render(){const q=$("#search").value.toLowerCase();$("#posts").replaceChildren(...S.posts.filter(p=>`${p.title} ${p.date} ${p.description}`.toLowerCase().includes(q)).map(p=>{const li=document.createElement("li"),b=document.createElement("button"),strong=document.createElement("strong"),span=document.createElement("span");b.type="button";b.setAttribute("aria-current",String(p.filename===S.file));strong.textContent=p.title;span.textContent=p.date;b.append(strong,span);b.onclick=()=>load(p.filename);li.append(b);return li}))}
function fresh(){if(!discard())return;S.file=S.extras=S.banner="";S.width=S.height=null;S.remove=S.manualSlug=false;F.title.value=F.slug.value=F.description.value=F.keywords.value=F.alt.value="";setBody("");F.date.value=new Date().toISOString().slice(0,10);F.time.value=new Date().toISOString().slice(11,19);F.author.value=S.author;F.banner.value=F.images.value="";$("#current").textContent="None";$("#remove-banner").hidden=true;$("#assets").hidden=true;$("#doc-title").textContent="New post";$("#doc-path").textContent="Not saved yet";dirty(false);counts();render();F.title.focus()}
async function load(name){if(!discard())return;try{const r=await fetch(`api/post/${encodeURIComponent(name)}`,{cache:"no-store"}),p=await r.json();if(!r.ok)throw Error(p.error);S.file=p.filename;S.extras=p.extra_front_matter||"";S.banner=p.banner_image||"";S.width=p.banner_width;S.height=p.banner_height;S.remove=false;S.manualSlug=true;F.title.value=p.title||"";F.slug.value=p.slug||"";F.date.value=p.date;F.time.value=p.time;F.author.value=p.author||S.author;F.description.value=p.description||"";F.keywords.value=(p.keywords||[]).join(", ");F.alt.value=p.banner_image_name||"";setBody(p.body||"");F.banner.value=F.images.value="";$("#current").textContent=S.banner||"None";$("#remove-banner").hidden=!S.banner;$("#assets").hidden=true;$("#doc-title").textContent=p.title;$("#doc-path").textContent=`_posts/${p.filename}`;dirty(false);counts();render()}catch(e){notice(e.message,true)}}
const file=f=>new Promise((ok,no)=>{const r=new FileReader;r.onload=()=>ok({name:f.name,data:String(r.result).split(",",2)[1]});r.onerror=()=>no(Error(`Could not read ${f.name}`));r.readAsDataURL(f)});
function showAssets(items){const box=$("#assets");if(!items.length){box.hidden=true;return}box.replaceChildren(...items.map(a=>{const row=document.createElement("div"),code=document.createElement("code"),b=document.createElement("button");row.className="asset";code.textContent=a.markdown;b.className="copy";b.type="button";b.textContent="Copy Markdown";b.onclick=async()=>{await navigator.clipboard.writeText(a.markdown);b.textContent="Copied";setTimeout(()=>b.textContent="Copy Markdown",1500)};row.append(code,b);return row}));box.hidden=false}
async function save(){if(!$("#form").reportValidity())return;const b=$("#save");b.disabled=true;$("#status").textContent="Saving...";try{const data={original_filename:S.file,extra_front_matter:S.extras,title:F.title.value.trim(),slug:F.slug.value.trim(),date:F.date.value,time:F.time.value,author:F.author.value.trim(),description:F.description.value.trim(),keywords:F.keywords.value.split(/[,\n]/).map(v=>v.trim()).filter(Boolean),banner_image:S.banner,banner_width:S.width,banner_height:S.height,banner_image_name:F.alt.value.trim(),remove_banner:S.remove,banner:F.banner.files[0]?await file(F.banner.files[0]):null,assets:await Promise.all([...F.images.files].map(file)),body:getBody()};const r=await fetch("api/save",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)}),out=await r.json();if(!r.ok)throw Error(out.error);S.file=out.post.filename;S.banner=out.post.banner_image||"";S.width=out.post.banner_width;S.height=out.post.banner_height;S.remove=false;F.slug.value=out.post.slug;F.banner.value=F.images.value="";$("#current").textContent=S.banner||"None";$("#remove-banner").hidden=!S.banner;$("#doc-title").textContent=out.post.title;$("#doc-path").textContent=`_posts/${out.post.filename}`;showAssets(out.assets||[]);dirty(false);await list(false);notice("Post saved")}catch(e){dirty(true);notice(e.message,true)}finally{b.disabled=false}}
async function list(first=true){try{const r=await fetch("api/posts",{cache:"no-store"}),d=await r.json();if(!r.ok)throw Error(d.error);S.posts=d.posts;S.author=d.defaults.author;render();if(first)(S.posts.length?load(S.posts[0].filename):fresh())}catch(e){notice(e.message,true)}}
$("#new").onclick=fresh;$("#save").onclick=save;$("#search").oninput=render;$("#make-slug").onclick=()=>{F.slug.value=slug(F.title.value);S.manualSlug=true;dirty(true)};$("#remove-banner").onclick=()=>{S.remove=true;S.banner="";S.width=S.height=null;F.banner.value="";$("#current").textContent="None";$("#remove-banner").hidden=true;dirty(true)};$("#form").oninput=e=>{if(!S.file&&e.target===F.title&&!S.manualSlug)F.slug.value=slug(F.title.value);if(e.target===F.slug)S.manualSlug=true;dirty(true);counts()};if(tinyMDE)tinyMDE.addEventListener("change",()=>{dirty(true);counts()});window.onkeydown=e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="s"){e.preventDefault();save()}};window.onbeforeunload=e=>{if(S.dirty){e.preventDefault();e.returnValue=""}};list();})();</script></body></html>'''


def scalar(value: str) -> str:
    value = value.strip()
    if value.startswith('"') and value.endswith('"'):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value[1:-1]
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1].replace("''", "'")
    return value


def split_document(text: str) -> tuple[str, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return "", text
    for index, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            return "\n".join(lines[1:index]), "\n".join(lines[index + 1:]).lstrip("\n")
    raise ValueError("Front matter has no closing delimiter")


def parse_front(front: str) -> tuple[dict[str, object], str]:
    blocks: list[tuple[str, list[str]]] = []
    key = ""
    lines: list[str] = []
    for line in front.splitlines():
        match = re.match(r"^([A-Za-z0-9_-]+):(?:\s*(.*))?$", line)
        if match:
            if key:
                blocks.append((key, lines))
            key, lines = match.group(1), [line]
        elif key:
            lines.append(line)
    if key:
        blocks.append((key, lines))
    values: dict[str, object] = {}
    extras: list[str] = []
    for key, lines in blocks:
        if key not in KNOWN_KEYS:
            extras.extend(lines)
        elif key == "keywords":
            values[key] = [scalar(m.group(1)) for line in lines[1:] if (m := re.match(r"^\s*-\s+(.+)$", line))]
        elif key in {"banner_width", "banner_height"}:
            try:
                values[key] = int(lines[0].split(":", 1)[1].strip())
            except ValueError:
                values[key] = None
        else:
            values[key] = scalar(lines[0].split(":", 1)[1])
    return values, "\n".join(extras).strip()


def slugify(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", value).strip("-")[:100]


def post_name(value: str) -> str:
    if Path(value).name != value or not re.fullmatch(r"\d{4}-\d{2}-\d{2}-[a-z0-9][a-z0-9-]*\.markdown", value):
        raise ValueError("Invalid post filename")
    return value


def read_post(path: Path) -> dict[str, object]:
    front, body = split_document(path.read_text(encoding="utf-8"))
    data, extras = parse_front(front)
    match = re.match(r"^(\d{4}-\d{2}-\d{2})-(.+)\.markdown$", path.name)
    raw_date = str(data.get("date", ""))
    stamp = re.match(r"^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}(?::\d{2})?)", raw_date)
    time = stamp.group(2) if stamp else "12:00:00"
    if len(time) == 5:
        time += ":00"
    return {"filename": path.name, "slug": match.group(2) if match else slugify(str(data.get("title", ""))),
            "title": data.get("title", path.stem), "author": data.get("author", ""),
            "date": stamp.group(1) if stamp else (match.group(1) if match else ""), "time": time,
            "description": data.get("description", ""), "keywords": data.get("keywords", []),
            "banner_image": data.get("banner_image", ""), "banner_width": data.get("banner_width"),
            "banner_height": data.get("banner_height"), "banner_image_name": data.get("banner_image_name", ""),
            "extra_front_matter": extras, "body": body.rstrip() + ("\n" if body.strip() else "")}


def default_author(root: Path) -> str:
    for line in (root / "_config.yml").read_text(encoding="utf-8").splitlines():
        if match := re.match(r"^author:\s*(.+)$", line):
            return scalar(match.group(1))
    return ""


def decode_image(item: object) -> tuple[str, str, bytes]:
    if not isinstance(item, dict):
        raise ValueError("Invalid image upload")
    name = str(item.get("name", "image"))
    ext = Path(name).suffix.lower()
    if ext not in IMAGE_TYPES:
        raise ValueError(f"Unsupported image type: {ext or 'none'}")
    try:
        data = base64.b64decode(str(item.get("data", "")), validate=True)
    except (binascii.Error, ValueError) as error:
        raise ValueError(f"Could not decode {name}") from error
    if not data or len(data) > MAX_IMAGE:
        raise ValueError(f"{name} must be smaller than 12 MB")
    return name, ext, data


def dimensions(data: bytes, ext: str) -> tuple[int | None, int | None]:
    try:
        if ext == ".png" and data.startswith(b"\x89PNG\r\n\x1a\n"):
            return struct.unpack(">II", data[16:24])
        if ext == ".gif" and data[:6] in {b"GIF87a", b"GIF89a"}:
            return struct.unpack("<HH", data[6:10])
        if ext in {".jpg", ".jpeg"} and data.startswith(b"\xff\xd8"):
            offset = 2
            while offset + 9 < len(data):
                if data[offset] != 255:
                    offset += 1
                    continue
                marker = data[offset + 1]
                offset += 2
                length = struct.unpack(">H", data[offset:offset + 2])[0]
                if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
                    height, width = struct.unpack(">HH", data[offset + 3:offset + 7])
                    return width, height
                offset += length
    except (IndexError, struct.error, ValueError):
        pass
    return None, None


def unique_path(folder: Path, stem: str, ext: str, reuse: Path | None = None) -> Path:
    path = folder / f"{stem}{ext}"
    number = 2
    while path.exists() and path != reuse:
        path = folder / f"{stem}-{number}{ext}"
        number += 1
    return path


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def front_matter(data: dict[str, object], banner: dict[str, object], extras: str) -> str:
    quote = lambda value: json.dumps(str(value), ensure_ascii=False)
    lines = ["---", "layout: post", f"title: {quote(data['title'])}", f"author: {quote(data['author'])}",
             f"date: {data['date']}T{data['time']} +0000", f"description: {quote(data['description'])}", "keywords:"]
    lines.extend(f"  - {quote(word)}" for word in data["keywords"])
    if banner.get("path"):
        lines.append(f"banner_image: {banner['path']}")
        if banner.get("width"):
            lines.append(f"banner_width: {banner['width']}")
        if banner.get("height"):
            lines.append(f"banner_height: {banner['height']}")
        if data.get("banner_image_name"):
            lines.append(f"banner_image_name: {quote(data['banner_image_name'])}")
    if extras:
        lines.extend(extras.splitlines())
    return "\n".join(lines + ["---", ""])


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address: tuple[str, int], root: Path):
        self.root = root.resolve()
        self.posts = self.root / "_posts"
        self.assets = self.root / "assets" / "img" / "posts"
        super().__init__(address, Handler)


class Handler(BaseHTTPRequestHandler):
    server: Server

    def log_message(self, message: str, *args: object) -> None:
        print(f"[{self.log_date_time_string()}] {message % args}")

    def send_data(self, data: bytes, content_type: str, status: HTTPStatus = HTTPStatus.OK) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self';style-src 'unsafe-inline' https://unpkg.com;script-src 'unsafe-inline' https://unpkg.com;img-src 'self' data:;connect-src 'self'")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, value: object, status: HTTPStatus = HTTPStatus.OK) -> None:
        self.send_data(json.dumps(value, ensure_ascii=False).encode(), "application/json; charset=utf-8", status)

    def fail(self, message: str, status: HTTPStatus = HTTPStatus.BAD_REQUEST) -> None:
        self.send_json({"error": message}, status)

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if path in {"", "/"}:
            self.send_data(PAGE.encode(), "text/html; charset=utf-8")
        elif path == "/api/posts":
            posts = []
            for file in sorted(self.server.posts.glob("*.markdown"), reverse=True):
                try:
                    post = read_post(file)
                    posts.append({key: post[key] for key in ("filename", "title", "date", "description")})
                except (OSError, ValueError) as error:
                    posts.append({"filename": file.name, "title": file.stem, "date": file.name[:10], "description": str(error)})
            self.send_json({"posts": posts, "defaults": {"author": default_author(self.server.root)}})
        elif path.startswith("/api/post/"):
            try:
                file = self.server.posts / post_name(unquote(path.removeprefix("/api/post/")))
                if not file.is_file():
                    self.fail("Post not found", HTTPStatus.NOT_FOUND)
                else:
                    self.send_json(read_post(file))
            except (OSError, ValueError) as error:
                self.fail(str(error))
        else:
            self.fail("Not found", HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        if urlsplit(self.path).path != "/api/save":
            self.fail("Not found", HTTPStatus.NOT_FOUND)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_REQUEST:
                raise ValueError("Request must be smaller than 40 MB")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError("Invalid request")
            self.send_json(self.save(data))
        except FileExistsError as error:
            self.fail(str(error), HTTPStatus.CONFLICT)
        except (json.JSONDecodeError, OSError, ValueError) as error:
            self.fail(str(error))

    def save(self, data: dict[str, object]) -> dict[str, object]:
        for key in ("title", "author", "description", "date", "time"):
            data[key] = str(data.get(key, "")).strip()
            if not data[key]:
                raise ValueError(f"{key.title()} is required")
        slug = slugify(str(data.get("slug", "")) or str(data["title"]))
        if not slug:
            raise ValueError("Slug is required")
        dt.date.fromisoformat(str(data["date"]))
        dt.time.fromisoformat(str(data["time"]))
        if len(str(data["time"])) == 5:
            data["time"] = f"{data['time']}:00"
        data["time"] = str(data["time"])[:8]
        raw_keywords = data.get("keywords", [])
        if not isinstance(raw_keywords, list):
            raise ValueError("Keywords must be a list")
        data["keywords"] = list(dict.fromkeys(str(word).strip().lower() for word in raw_keywords if str(word).strip()))
        original_name = str(data.get("original_filename", ""))
        original = self.server.posts / post_name(original_name) if original_name else None
        if original and not original.is_file():
            raise ValueError("Original post no longer exists")
        filename = f"{data['date']}-{slug}.markdown"
        target = self.server.posts / filename
        if target.exists() and target != original:
            raise FileExistsError(f"{filename} already exists")
        extras = str(data.get("extra_front_matter", "")).strip()
        if any(line.strip() == "---" for line in extras.splitlines()):
            raise ValueError("Invalid extra front matter")
        banner = {"path": "" if data.get("remove_banner") else str(data.get("banner_image", "")),
                  "width": data.get("banner_width"), "height": data.get("banner_height")}
        reusable = None
        if banner["path"]:
            if not str(banner["path"]).startswith("/assets/img/posts/"):
                raise ValueError("Banner path is outside assets/img/posts")
            reusable = self.server.root / str(banner["path"]).lstrip("/")
        pending: list[tuple[Path, bytes]] = []
        if data.get("banner"):
            _, ext, content = decode_image(data["banner"])
            reuse = reusable if reusable and reusable.suffix.lower() == ext else None
            path = unique_path(self.server.assets, slug, ext, reuse)
            width, height = dimensions(content, ext)
            banner = {"path": f"/assets/img/posts/{path.name}", "width": width, "height": height}
            pending.append((path, content))
        uploaded = []
        images = data.get("assets", [])
        if not isinstance(images, list):
            raise ValueError("Assets must be a list")
        for image in images:
            name, ext, content = decode_image(image)
            path = unique_path(self.server.assets, f"{slug}-{slugify(Path(name).stem) or 'image'}", ext)
            public = f"/assets/img/posts/{path.name}"
            alt = Path(name).stem.replace("-", " ").replace("_", " ") or "Post image"
            uploaded.append({"path": public, "markdown": f"![{alt}]({{{{ '{public}' | relative_url }}}})"})
            pending.append((path, content))
        data["banner_image_name"] = str(data.get("banner_image_name", "")).strip()
        body = str(data.get("body", "")).rstrip()
        document = front_matter(data, banner, extras) + (f"\n{body}\n" if body else "\n")
        for path, content in pending:
            atomic_write(path, content)
        atomic_write(target, document.encode("utf-8"))
        if original and original != target:
            original.unlink()
        return {"post": {"filename": filename, "slug": slug, "title": data["title"],
                         "banner_image": banner["path"], "banner_width": banner["width"],
                         "banner_height": banner["height"]}, "assets": uploaded}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the local BizBazBoz post editor")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8010)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    root = args.root.resolve()
    if not (root / "_posts").is_dir() or not (root / "_config.yml").is_file():
        raise SystemExit(f"{root} is not the Jekyll project root")
    server = Server((args.host, args.port), root)
    print(f"Post editor: http://{args.host}:{args.port}/")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping post editor.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
