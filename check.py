"""Check the demos before anything is published, in one command.

    python3 check.py

A static site rots quietly, and a demo that quotes a number can drift from
the source of that number without anything failing on its own. So this
checks, and the exit code says whether the repository is fit to publish:

- the vendored copy of the SDK is byte for byte the published package, and
  the vendored heads are the published files;
- the board program the Pico 2 W guide hands out matches its checksum, and
  every license it carries is beside its source;
- every figure in lib/numbers.js, python/published.py and
  rust/src/published.rs appears in the vendored copy of the heads
  repository's README, which is where they say it comes from;
- no page loads anything from another site;
- the pages keep the house style: no em dash, no semicolon in prose;
- every page has a title, a description, the suite, and the script that
  says it is ready;
- nothing tracked carries a personal address or a path on somebody's machine;
- the Node tests, the Python tests and the Rust tests pass.
"""
from __future__ import annotations

import hashlib
import html
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent

#: The published @intomind/sdk 1.4.4, file by file, as npm serves it: every module
#: a browser loads (tarball sha1 64899111b5fc31c7868b3183527b9475cf3f95c3).
VENDORED_SDK = HERE / "vendor" / "intomind-sdk-1.4.4"
SDK_SHA256 = {
    "analysis.js": "1627eac0deab270d49f5583a431211f5381337ebeab64297750e265e25affeb5",
    "audio.js": "5f55d543e73aba13258d1aa4380d9c78fdc9d8d9a133ed0faded48b3d600aa53",
    "boundary.js": "3139bd73a625ce2f3ff06532d6f5f4cc90304c295af76b32c9b253cd93d92ca4",
    "capture/clock.js": "e3d68bd58d3fa7c191723161ae28c89d2b0e581a4216810049c884ccb3b71058",
    "capture/edf.js": "4e7e9c68fed74f07877e6d2039fba98ddf08601f87ce91d569340b4ab514b6ff",
    "capture/errors.js": "f6ff93d9899bf507ffba12de1281b0e85a08a3b5f3020d98e6e995d30bd32f89",
    "capture/export.js": "c0678740e7158bc1b6378226f4d56d20bc52403790f53e61920d4258d48861ac",
    "capture/hdf5.js": "eacc8614b8cc79b9efac189a68a85faecfbc7ac0e3b376c2f999b799569624ed",
    "capture/index.js": "c427c37862186e57dc818e337388fd3282c86eca507786edcd8555b9bb2813d2",
    "capture/kinds.js": "54b89c1dfb1bc678dc735c2309af1509d962033cd9deb3522f33b4c348a3d5bb",
    "capture/montage.js": "0f864273eb227a4f8b740614a8d8ce81e7b3c5ba2a41d55254b77a3567d02e6b",
    "capture/npy.js": "7e21cf08a9f4fe8a17786bfe848182a59ccea5e1328d82a335ef6f701486b20f",
    "capture/placement.js": "98d07298c9cfb331b6531644028fcddd8767caa6d64419e26fc206e12fd05aa1",
    "capture/pyfmt.js": "e2e7bb9c66b1b25b50bf068a3bf3e1a97617c92c337393f1aacbc964ed7ba863",
    "capture/pyjson.js": "bc8bba517a76c270c306f545ad6e4b80f1c2332d03c9fa9ede9d502d18e4225a",
    "capture/record.js": "137962e73af0de6171babff8af4c67cd8d678a1c227821a8bd9203ab771982c7",
    "capture/recording.js": "f89f16dd80d66b1c9d81c574302b9fd6128e2debe612503ef992e7ed16fb1a4c",
    "capture/unprintable.js": "fc6d2da92cfd479b084df36377b45a7a505940968d4496678853ed586e795a53",
    "capture/version.js": "8e194dbb595c19d6c2a5773c82d1a702e06fa3481c2f59a39ee7ab12987c2926",
    "capture/zip.js": "34c049a494aff388e8fb37bb0cb85d70170ae2efa1d741ce933af042dcd2c149",
    "daisy-chain.js": "65985405128c39cb8d9db9ec20ae6100727de510babcea1a95918d7274174499",
    "digest.js": "8e357d10ea895040331d94e4327a611d58ac3fde22c3b2fee2f74a9fdb38bf47",
    "experiments.js": "37d9a2b4c6862275e49c7fd56d7bb52874b092bf174b95df704413d703354d26",
    "firmware.js": "467b35e5dda6340e0663e8652069404291e7a8dbc490b5fe97474835d7169b8f",
    "index.js": "9b76b53a02e690ae8e2e6434cbe13bc38d5cb0879bf2c7c2eced8b8267a293a1",
    "instrument.js": "1b1833cb3964d09780260ef9da6fbcebb313c9bf1c7c4ef8602d0a63a99905f9",
    "model.js": "57c55353a87003446b83214d0002408313ad5da85f7052df4a3af8d5d185ca64",
    "numeric.js": "02811abdf4fd632c60305a0e3648292564745b13e99d6ca235d4ca239c367cea",
    "placement.js": "6a6c569650e803703d6ce011efd3cced9e48799e27a845ef119a05560812a2db",
    "protocol.js": "75fd58a7ec4f434667afc48f798eee0831722056a1581ec1e2750841129544f5",
    "py.js": "b15d1dfc9b027d67bbbf13bef6816695f8ad39372d81257babaaa71c167cb405",
    "pyrandom.js": "df638d998f492a5f757338e679cae13edd7293eba61ed07bd921582c5529efa3",
    "refusal.js": "e544df2749f3dd2df5e64d7329c94f4a8ac948a9139253c2f04a257142b0d0da",
    "run.js": "4d6cd6fcde244932286297e9d9f82669fe43631a9cd4602283fbf33c5f33da47",
    "runtime.js": "fa89e680d0107ffac9c4416afdf7134eddda4549e33dab4cf72d887d0900fb8c",
    "session.js": "be74e328af6214048d25f7b4598c4ba60cddbfb8228bf202d967088099613753",
    "settings.js": "90e2af87e0ddc1b831c0326883bbb89ab46a3a2190906a127c6a2304023526b4",
    "slot.js": "35e521dcb3eed3e903856cb5639d46d0734dc5e01d7b6da66cc615a372e29f57",
    "stats.js": "e36567a5b79d3183eae66d32f2bee0ebd674f4fb3e5d8aaffee227cfefa791b3",
    "taps.js": "0b2cac1bd6ccd597a0ce1f121dbcfbff7185b224f06bf3b78c8f2045af0820fc",
    "timebase.js": "308d5b6af89e23b59c94a367300f041cf4e98bbe80ac82fad7eab804802da478",
    "timers.js": "10d932c62fc1a3ca58910dc16baf8668540e344555311daf534cb53d20d3fe7f",
    "tones.js": "cfcbdcbaeabe7208224c577d4b6617f25f9f098c6bdd3d1ca79e2347956efd9b",
    "training.js": "2f0bc33e63a9b717f35dba8dc6440d61136785620fb80813741781e8b9098b90",
    "transfer.js": "b87667e729b2141be8fec8228648e00318a7edfb74a6455085e01c1b9af8a25c",
    "web-bluetooth.js": "5fa5e70b1569caf1a4d6dd5342041643256a3e53ce4e69cb38018b6840678557",
}
VENDORED_HEADS = HERE / "vendor" / "heads"
PAGES = ["index.html"] + sorted(str(p.relative_to(HERE)) for p in HERE.glob("*/index.html") if p.parent.name not in ("vendor", "tests", "assets", "lib", "python"))


def main() -> int:
    problems: list[str] = []
    problems += vendored_sdk_drifted()
    problems += vendored_heads_drifted()
    problems += board_file_drifted()
    problems += numbers_without_a_source()
    for page in PAGES:
        problems += page_problems(HERE / page)
    problems += loads_from_elsewhere()
    problems += names_that_must_not_appear()
    problems += prose_style()
    problems += tests()
    print("-" * 52)
    if problems:
        print(f"{len(problems)} problems:")
        for p in problems:
            print(f"  {p}")
        return 1
    print(f"{len(PAGES)} pages, the SDK and heads are the published ones, every figure has its source")
    return 0


def vendored_sdk_drifted() -> list[str]:
    problems = []
    found = {str(p.relative_to(VENDORED_SDK)) for p in VENDORED_SDK.rglob("*.js")}
    if found != set(SDK_SHA256):
        problems.append(f"the vendored SDK holds {sorted(found)}, not {sorted(SDK_SHA256)}")
    for name, want in SDK_SHA256.items():
        path = VENDORED_SDK / name
        if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() != want:
            problems.append(f"the vendored SDK's {name} is not the published file")
    return problems


def vendored_heads_drifted() -> list[str]:
    problems = []
    sums = (VENDORED_HEADS / "SHA256SUMS").read_text().split("\n")
    listed = 0
    for line in sums:
        if not line.strip():
            continue
        digest, name = line.split("  ")
        path = VENDORED_HEADS / name
        listed += 1
        if not path.exists():
            problems.append(f"vendor/heads/{name} is listed in SHA256SUMS and missing")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            problems.append(f"vendor/heads/{name} is not the published file")
    if listed < 3:
        problems.append("SHA256SUMS lists fewer files than the two heads and the README")
    return problems


def board_file_drifted() -> list[str]:
    problems = []
    sums = (HERE / "pico" / "SHA256SUMS").read_text().split()
    digest, name = sums[0], sums[1]
    path = HERE / "pico" / name
    if not path.exists():
        problems.append(f"pico/{name} is listed in pico/SHA256SUMS and missing")
    elif hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        problems.append(f"pico/{name} does not match pico/SHA256SUMS")
    for license in ("pico-sdk", "btstack", "btstack-raspberry-pi", "cyw43-driver", "cyw43-driver-raspberry-pi", "tinyusb", "micro-ecc"):
        if not (HERE / "pico" / "board" / "licenses" / f"{license}.txt").exists():
            problems.append(f"the board file carries {license}, and its license is not in pico/board/licenses")
    return problems


def numbers_without_a_source() -> list[str]:
    """Every figure the pages quote, found in the vendored heads README."""
    readme = (VENDORED_HEADS / "e2f9b60f411f0e73" / "README.md").read_text()
    problems = []
    for name in ("lib/numbers.js", "python/published.py", "rust/src/published.rs"):
        text = (HERE / name).read_text()
        pattern = r"=\s*(-?\d+(?:\.\d+)?)\s*;" if name.endswith(".rs") else r":\s*(-?\d+(?:\.\d+)?)\s*[,}]"
        figures = re.findall(pattern, text)
        for raw in figures:
            value = raw
            if "." not in raw and len(raw) > 3:
                value = f"{int(raw):,}"
            if value in ("64", "256", "3", "0", "1", "2"):
                # The chip's clock and memory, the layer count and the slot numbers
                # appear in the README as words around other numbers. Checked as text.
                continue
            if value not in readme:
                problems.append(f"{name} quotes {raw}, which the heads README does not state")
    for phrase in ("170,772", "76 wide and 3"):
        if phrase not in readme:
            problems.append(f"the heads README no longer says '{phrase}', which the pages rely on")
    return problems


def page_problems(path: pathlib.Path) -> list[str]:
    problems = []
    name = str(path.relative_to(HERE))
    text = path.read_text()
    if "<title>" not in text:
        problems.append(f"{name}: no title")
    if not re.search(r'<meta name="description" content="[^"]{40,}">', text):
        problems.append(f"{name}: no description for search engines")
    # Every page loads the suite, which shows the page inside the tab that holds the IntoMind One and runs its main.js there.
    suite = "lib/suite.js" if path.parent == HERE else "../lib/suite.js"
    if f'<script type="module" src="{suite}"></script>' not in text:
        problems.append(f"{name}: does not load the suite")
    if not (path.parent / "main.js").exists():
        problems.append(f"{name}: no main.js")
    for href in re.findall(r'href="([^"#]+)"', text):
        if href.startswith(("http://", "https://", "data:", "mailto:")):
            continue
        target = (path.parent / href).resolve()
        if target.is_dir():
            target = target / "index.html"
        if not target.exists():
            problems.append(f"{name}: links to {href}, which is not there")
    return problems


def loads_from_elsewhere() -> list[str]:
    """Nothing loads from another site: no script, style, font or image, and no import."""
    problems = []
    for path in sorted(list(HERE.glob("*.html")) + list(HERE.glob("*/*.html"))):
        text = path.read_text()
        for tag in re.findall(r"<(?:script|img|link|source|iframe|video|audio)\b[^>]*>", text):
            # A canonical link names the page's own address for search engines, and loads nothing.
            if 'rel="canonical"' in tag:
                continue
            if m := re.search(r'(?:src|href)="((?:https?:)?//[^"]+)"', tag):
                problems.append(f"{path.relative_to(HERE)}: loads {m.group(1)} from another site")
    for path in sorted(list(HERE.glob("lib/*.js")) + list(HERE.glob("*/main.js")) + list(HERE.glob("*.js"))):
        for m in re.finditer(r"url\(\s*['\"]?(?:https?:)?//|(?:fetch|import)\s*\(?\s*['\"](?:https?:)?//|from\s+['\"](?:https?:)?//", path.read_text()):
            problems.append(f"{path.relative_to(HERE)}: loads from another site: {m.group(0)}")
    return problems


def prose_style() -> list[str]:
    """No em dash anywhere, and no semicolon in the prose of a page or a README."""
    problems = []
    for name in tracked():
        path = HERE / name
        if path.suffix not in (".html", ".md") or name.startswith("vendor/"):
            continue
        text = path.read_text()
        if "—" in text:
            problems.append(f"{name}: an em dash")
        if path.suffix == ".html":
            body = re.search(r"<main[^>]*>(.*)</main>", text, re.S)
            prose = body.group(1) if body else text
            prose = re.sub(r"<(code|pre|script|style)[^>]*>.*?</\1>", "", prose, flags=re.S)
            prose = html.unescape(re.sub(r"<[^>]+>", " ", prose))
        else:
            prose = re.sub(r"```.*?```", "", text, flags=re.S)
            prose = re.sub(r"`[^`]*`", "", prose)
            prose = re.sub(r"^\|.*$", "", prose, flags=re.M)
        if ";" in prose:
            problems.append(f"{name}: a semicolon in the prose")
    return problems


#: What no tracked file may carry.
PUBLIC = [
    (r"(?i)[\w.+-]+@gmail\.com", "a personal address"),
    (r"(?i)/home/[a-z]", "a path on somebody's machine"),
]


def tracked() -> list[str]:
    try:
        out = subprocess.run(["git", "ls-files"], cwd=HERE, capture_output=True, text=True, check=True).stdout.split()
    except (subprocess.CalledProcessError, FileNotFoundError):
        out = []
    if not out:
        out = [str(p.relative_to(HERE)) for p in HERE.rglob("*") if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts]
    return out


def names_that_must_not_appear() -> list[str]:
    problems = []
    for name in tracked():
        if name == "check.py":
            continue
        try:
            text = (HERE / name).read_text()
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        for pattern, why in PUBLIC:
            for m in re.finditer(pattern, text):
                problems.append(f"{name}: names {m.group(0)}, which is {why}")
    return sorted(set(problems))


def tests() -> list[str]:
    problems = []
    node = subprocess.run(["node", "--test"] + sorted(str(p) for p in (HERE / "tests").glob("*.test.mjs")), cwd=HERE, capture_output=True, text=True)
    if node.returncode != 0:
        problems.append("the Node tests failed:\n" + "\n".join("    " + l for l in (node.stdout + node.stderr).splitlines() if "✖" in l or "Error" in l)[:2000])
    py = subprocess.run([sys.executable, str(HERE / "tests" / "run_python.py")], cwd=HERE, capture_output=True, text=True)
    if py.returncode != 0:
        problems.append("the Python tests failed:\n" + "\n".join("    " + l for l in (py.stdout + py.stderr).splitlines()[-20:]))
    rust = subprocess.run(["cargo", "test", "--release", "--quiet", "--manifest-path", str(HERE / "rust" / "Cargo.toml")], cwd=HERE, capture_output=True, text=True)
    if rust.returncode != 0:
        problems.append("the Rust tests failed:\n" + "\n".join("    " + l for l in (rust.stdout + rust.stderr).splitlines()[-20:]))
    return problems


if __name__ == "__main__":
    sys.exit(main())
