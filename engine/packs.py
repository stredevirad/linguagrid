"""Language packs: list, import (install), activate/deactivate and remove - with no network, ever.

Two folders:
  packs/<locale>/            the DISTRIBUTABLE packs shipped in the repo (pack.json + glossary.json + categories.json),
                             plus packs/assets.json (the two shared IndicTrans2 model assets, listed once)
  data/packs/installed/<locale>/   what is INSTALLED on this device (a copy made by import_pack)
  data/packs/state.json      which installed packs are active

A pack needs model assets (pack.json "dependencies": ["en-indic", "indic-en"]); those live in models/ and are
installed by scripts/setup_models.py. Several packs share them.

remove(locale):
  - deletes the installed copy of the pack (a backup of it goes to data/packs/removed/, so glossary edits made on this
    device are not lost);
  - NEVER touches saved proposal variants or exported dictionaries (they live in data/proposals/ and exports/);
  - removes a model asset only if remove_unused_assets=True AND no other installed pack depends on it (a model is
    shared, so removing Malayalam keeps both models for Hindi).
A missing pack or model gives a PackError with a plain message - the caller shows it as a warning. Nothing is
downloaded at runtime.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED_KEYS = ("locale", "name", "version", "directions", "dependencies", "glossary", "categories")


class PackError(RuntimeError):
    """A pack is missing, inactive, broken or needs a model asset that is not installed."""


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass
class PackManager:
    """All pack operations, rooted in folders that tests can replace with temporary ones."""

    source_dir: Path = ROOT / "packs"
    install_dir: Path = ROOT / "data" / "packs" / "installed"
    models_dir: Path = ROOT / "models"

    @property
    def state_file(self) -> Path:
        return self.install_dir.parent / "state.json"

    # ---- state -----------------------------------------------------------------------------------------------
    def _state(self) -> dict:
        return _read_json(self.state_file) if self.state_file.exists() else {"active": []}

    def _save_state(self, state: dict) -> None:
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.state_file.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    def assets(self) -> dict[str, dict]:
        """The shared model assets from packs/assets.json, by id."""
        return {a["id"]: a for a in _read_json(self.source_dir / "assets.json")["assets"]}

    def asset_installed(self, asset_id: str) -> bool:
        a = self.assets().get(asset_id)
        if not a:
            return False
        return all((self.models_dir / f["path"]).exists() for f in a["files"])  # path = "<asset dir>/<file>"

    # ---- reading ---------------------------------------------------------------------------------------------
    def installed(self) -> list[str]:
        if not self.install_dir.exists():
            return []
        return sorted(p.name for p in self.install_dir.iterdir() if (p / "pack.json").exists())

    def manifest(self, locale: str) -> dict:
        p = self.install_dir / locale / "pack.json"
        if not p.exists():
            raise PackError(f"The {locale!r} language pack is not installed. Import it in the Packs tab "
                            f"(from packs/{locale}/). Nothing is downloaded at runtime.")
        return _read_json(p)

    def is_active(self, locale: str) -> bool:
        return locale in self.installed() and locale in self._state()["active"]

    def active_locales(self) -> list[str]:
        return [loc for loc in self.installed() if loc in self._state()["active"]]

    def list_packs(self) -> list[dict]:
        """Every pack that is installed or available to import, with its manifest info and status."""
        locales = sorted(set(self.installed()) | {p.parent.name for p in self.source_dir.glob("*/pack.json")})
        out = []
        for loc in locales:
            inst = loc in self.installed()
            man = _read_json((self.install_dir if inst else self.source_dir) / loc / "pack.json")
            missing = [a for a in man["dependencies"] if not self.asset_installed(a)]
            out.append({"locale": loc, "name": man["name"], "nativeName": man.get("nativeName", man["name"]),
                        "version": man["version"], "directions": man["directions"],
                        "dependencies": man["dependencies"], "installed": inst, "active": inst and self.is_active(loc),
                        "missingAssets": missing, "resources": man.get("resources", {}),
                        "sizes": man.get("sizes", {}), "licences": man.get("licences", {})})
        return out

    def require(self, locale: str) -> dict:
        """The manifest of an installed, active pack whose model assets are installed - or a PackError."""
        man = self.manifest(locale)
        if not self.is_active(locale):
            raise PackError(f"The {locale!r} language pack is installed but not active. Activate it in the Packs tab.")
        missing = [a for a in man["dependencies"] if not self.asset_installed(a)]
        if missing:
            raise PackError(f"The {locale!r} pack needs model asset(s) {', '.join(missing)}, which are not installed. "
                            f"Install them with scripts/setup_models.py (from a local folder with --offline-models).")
        return man

    # ---- changing ----------------------------------------------------------------------------------------------
    def import_pack(self, path: Path | str, activate: bool = True) -> dict:
        """Install a pack from a folder or a .zip containing pack.json. Checks the manifest and the SHA-256 of every
        resource it lists, then copies it to data/packs/installed/<locale>/ (replacing an older copy)."""
        path = Path(path)
        with tempfile.TemporaryDirectory() as tmp:
            if path.suffix.lower() == ".zip":
                with zipfile.ZipFile(path) as z:
                    for name in z.namelist():  # no absolute paths or ".." in a pack archive
                        if name.startswith(("/", "\\")) or ".." in Path(name).parts:
                            raise PackError(f"Unsafe path in pack archive: {name}")
                    z.extractall(tmp)
                found = list(Path(tmp).rglob("pack.json"))
                if len(found) != 1:
                    raise PackError("A pack archive must contain exactly one pack.json")
                folder = found[0].parent
            else:
                folder = path
            if not (folder / "pack.json").exists():
                raise PackError(f"No pack.json in {path}")
            man = _read_json(folder / "pack.json")
            missing = [k for k in REQUIRED_KEYS if k not in man]
            if missing:
                raise PackError(f"pack.json is missing {', '.join(missing)}")
            for fname, info in man.get("resources", {}).items():
                f = folder / fname
                if not f.exists():
                    raise PackError(f"Pack file {fname} is missing")
                if "sha256" in info and _sha256(f) != info["sha256"]:
                    raise PackError(f"Pack file {fname} does not match its SHA-256 in pack.json")
            dest = self.install_dir / man["locale"]
            if dest.exists():
                shutil.rmtree(dest)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(folder, dest)
        if activate:
            self.activate(man["locale"])
        return man

    def activate(self, locale: str, active: bool = True) -> None:
        self.manifest(locale)  # must be installed
        state = self._state()
        on = [loc for loc in state["active"] if loc != locale] + ([locale] if active else [])
        state["active"] = sorted(on)
        self._save_state(state)

    def remove(self, locale: str, remove_unused_assets: bool = False) -> dict:
        """Uninstall a pack. Saved proposals/dictionaries are not touched; shared models stay while another
        installed pack needs them. Returns what was removed and kept."""
        man = self.manifest(locale)
        backup = self.install_dir.parent / "removed" / f"{locale}-{time.strftime('%Y%m%d-%H%M%S')}"
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(self.install_dir / locale), str(backup))
        state = self._state()
        state["active"] = [loc for loc in state["active"] if loc != locale]
        self._save_state(state)
        still_needed = {a for loc in self.installed() for a in self.manifest(loc)["dependencies"]}
        kept = [a for a in man["dependencies"] if a in still_needed]
        unused = [a for a in man["dependencies"] if a not in still_needed]
        removed_assets = []
        if remove_unused_assets:
            for a in unused:
                d = self.models_dir / Path(self.assets()[a]["installDir"]).name
                if d.exists():
                    shutil.rmtree(d)
                    removed_assets.append(a)
        return {"removed": locale, "backup": str(backup), "assetsKept": kept, "assetsUnused": unused,
                "assetsRemoved": removed_assets}

    def ensure_defaults(self, locales: tuple[str, ...] = ("ml", "hi", "ta")) -> list[str]:
        """First start only (no state file yet): install the bundled packs. A pack the user removed later is never
        put back automatically."""
        if self.state_file.exists():
            return []
        done = []
        for loc in locales:
            if (self.source_dir / loc / "pack.json").exists():
                self.import_pack(self.source_dir / loc)
                done.append(loc)
        if not done:
            self._save_state({"active": []})
        return done


_default: PackManager | None = None


def manager() -> PackManager:
    """The shared PackManager (default folders), installing the bundled packs on the very first start."""
    global _default
    if _default is None:
        _default = PackManager()
        _default.ensure_defaults()
    return _default


def main(argv: list[str] | None = None) -> int:
    """Command line: python -m engine.packs [list | install-defaults | import <folder|zip> | remove <locale>]."""
    import sys
    args = sys.argv[1:] if argv is None else argv
    pm = PackManager()
    cmd = args[0] if args else "list"
    if cmd == "install-defaults":
        done = pm.ensure_defaults()
        print("installed:", ", ".join(done) if done else "nothing (packs were set up before)")
    elif cmd == "import" and len(args) == 2:
        print("installed:", pm.import_pack(args[1])["locale"])
    elif cmd == "remove" and len(args) == 2:
        print(json.dumps(pm.remove(args[1]), indent=2))
    elif cmd != "list":
        print(main.__doc__)
        return 2
    for p in pm.list_packs():
        state = "active" if p["active"] else ("installed" if p["installed"] else "available")
        miss = f"  MISSING MODEL ASSETS: {', '.join(p['missingAssets'])}" if p["missingAssets"] else ""
        print(f"  {p['locale']}  {p['name']:<10} v{p['version']}  {state}{miss}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
