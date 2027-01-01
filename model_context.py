"""Check vLLM's advertised window and prepare a matching Codex profile on start."""
import json
import os
import re
import sys
import tomllib
from pathlib import Path

SUFFIXES = {262144: "", 524288: "-512k", 1048576: "-1m"}


def validate_profile(config, catalog, context):
    if config.get("model_context_window") != context:
        raise ValueError(f"Profile context does not match {context} tokens")
    matching = [model for model in catalog["models"]
                if model["slug"] == config["model"]]
    if len(matching) != 1 or any(matching[0].get(key) != context
                                for key in ("context_window", "max_context_window")):
        raise ValueError(f"Catalog must contain one matching model at {context} tokens")


def install_profile(folder, base, context):
    name = base + SUFFIXES[context]
    template = (folder / f"{base}.config.toml").read_text()
    config = tomllib.loads(template)
    source = config["model_catalog_json"]
    catalog = (folder / source).read_text()
    data = json.loads(catalog)
    validate_profile(config, data, 262144)
    target = f"{name}-models.json"
    if name != base:
        for model in data["models"]:
            model["context_window"] = model["max_context_window"] = context
        catalog = json.dumps(data, indent=2) + "\n"
        # Preserve the source TOML formatting and comments. Literal string
        # replacement silently misses legal TOML spacing or digit separators.
        template, count = re.subn(
            r"(?m)^([ \t]*model_context_window[ \t]*=[ \t]*)\+?[0-9_]+(?=[ \t]*(?:#[^\n]*)?$)",
            lambda match: f"{match[1]}{context}", template,
        )
        if count != 1:
            raise ValueError("Expected one editable model_context_window assignment")
    if source != target:
        # The installed catalog is always named after the installed profile,
        # even when the source template used a different catalog filename.
        template, count = re.subn(
            rf"(?m)^([ \t]*model_catalog_json[ \t]*=[ \t]*)(['\"]){re.escape(source)}\2(?=[ \t]*(?:#[^\n]*)?$)",
            lambda match: f"{match[1]}{match[2]}{target}{match[2]}", template,
        )
        if count != 1:
            raise ValueError("Expected one editable model_catalog_json assignment")

    # Check the exact generated pair before creating or modifying any file.
    installed = tomllib.loads(template)
    if installed.get("model_catalog_json") != target:
        raise ValueError("Profile does not reference its installed catalog")
    validate_profile(installed, json.loads(catalog), context)

    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    files = {home / target: catalog, home / f"{name}.config.toml": template}
    for path, content in files.items():
        if path.is_symlink() or (path.exists() and path.read_text() != content):
            sys.exit(f"Server running. Refusing to overwrite {path}. Review the existing profile.")
    for path, content in files.items():
        if not path.exists():
            with path.open("x") as stream:
                path.chmod(0o600)
                stream.write(content)
    print(f"Codex command: codex --profile {name}")


def main():
    base = sys.argv[1]
    folder = Path(sys.argv[2]) / "codex-client"
    model = tomllib.loads((folder / f"{base}.config.toml").read_text())["model"]
    listing = json.load(sys.stdin)["data"]
    active = next((item for item in listing if item["id"] == model), None)
    if active is None:
        sys.exit(f"{model} missing from model list")
    actual = active.get("max_model_len")
    print(f"{model} context: {actual} tokens")
    if len(sys.argv) > 3:
        requested = int(sys.argv[3])
        if actual != requested:
            sys.exit(f"Requested {requested} tokens, server reports {actual}. "
                     "Run ./stop.sh before switching windows.")
        if requested not in SUFFIXES:
            sys.exit(f"Unsupported profile context: {requested} tokens")
        try:
            install_profile(folder, base, requested)
        except (OSError, ValueError, KeyError, TypeError) as error:
            sys.exit(f"Server running. Invalid profile template: {error}")


if __name__ == "__main__":
    main()
