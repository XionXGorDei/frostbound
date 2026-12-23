"""Builds dist/manifest.json for the client updater (client/update.ps1).

Mods and shader packs come from packwiz metafiles in pack/mods and pack/shaderpacks
(downloaded from Modrinth/CurseForge, as their licenses require). Any other file in pack/
(our own mod jars in mods/, config/, kubejs/, ...) is shipped as-is; its url is
relative to the manifest, so the updater fetches it from the same repo.

Usage: python tools/build_manifest.py
"""
import hashlib
import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "pack"
DIST = ROOT / "dist"
SKIP = {"pack.toml", "index.toml", ".packwizignore"}


def curseforge_url(file_id: int, filename: str) -> str:
    return f"https://mediafilez.forgecdn.net/files/{file_id // 1000}/{file_id % 1000}/{filename}"


def served_bytes(f: Path) -> bytes:
    """File content as GitHub serves it: .gitattributes stores text files with LF,
    so a CRLF working copy (files written by Python on Windows) must be hashed as LF."""
    data = f.read_bytes()
    if f.suffix == ".jar" or b"\0" in data[:8000]:
        return data
    return data.replace(b"\r\n", b"\n")


def main() -> None:
    pack = tomllib.loads((PACK / "pack.toml").read_text(encoding="utf-8"))
    files = []

    for meta in sorted([*(PACK / "mods").glob("*.pw.toml"), *(PACK / "shaderpacks").glob("*.pw.toml")]):
        m = tomllib.loads(meta.read_text(encoding="utf-8"))
        dl = m["download"]
        if "url" in dl:
            url = dl["url"]
        else:
            cf = m["update"]["curseforge"]
            url = curseforge_url(cf["file-id"], m["filename"])
        files.append({
            "path": f"{meta.parent.name}/{m['filename']}",
            "url": url,
            "hashAlgo": dl["hash-format"].upper(),
            "hash": dl["hash"],
            "side": m.get("side", "both"),
        })

    for f in sorted(PACK.rglob("*")):
        rel = f.relative_to(PACK).as_posix()
        if f.is_dir() or rel in SKIP or rel.endswith(".pw.toml"):
            continue
        files.append({
            "path": rel,
            "url": f"pack/{rel}",
            "hashAlgo": "SHA256",
            "hash": hashlib.sha256(served_bytes(f)).hexdigest(),
            "side": "both",
        })

    manifest = {
        "name": pack["name"],
        "version": pack["version"],
        "minecraft": pack["versions"]["minecraft"],
        "neoforge": pack["versions"]["neoforge"],
        "files": files,
    }
    DIST.mkdir(exist_ok=True)
    (DIST / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"manifest: {len(files)} files, pack {pack['version']}")


if __name__ == "__main__":
    main()
