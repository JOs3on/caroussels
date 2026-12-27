"""Check the versioned Gemini shot lists without opening Chrome or submitting jobs."""
import argparse
import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(folder, name):
    with (folder / f"{name}.csv").open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, strict=True))


def check(root, persona, prefix, local=False):
    base = Path("data/personas") / persona
    folder = root / base

    def require(valid, message):
        if not valid:
            raise ValueError(f"{persona}: {message}")

    template, = read(folder, "template")
    require(template["persona"] == persona, "template belongs to another persona")
    refs = [Path(template[k]) for k in ("reference_path", "comparison_only_path")]
    require(refs[0] != refs[1], "comparison and primary must differ")
    for path in refs:
        require(path.parent == base / "references", f"wrong reference folder for {path}")
        if local:
            from PIL import Image
            file = root / path
            require(file.resolve().parent == (folder / "references").resolve(), "outside references")
            with Image.open(file) as img:
                img.load()

    parts = {}
    for kind, count in (("location", 3), ("outfit", 10), ("pose", 10)):
        rows = read(folder, kind + "s")
        parts[kind] = {r[kind + "_id"]: r["description"] for r in rows}
        expected = {f"{prefix}-{kind[0].upper()}{i:02}" for i in range(1, count + 1)}
        require(len(rows) == count and set(parts[kind]) == expected, f"invalid {kind} IDs")
        require(all(s.strip() for s in parts[kind].values()), f"empty {kind}")

    shots = read(folder, "manifest")
    require(Counter(s["batch"] for s in shots) == {"pilot": 6, "reserve": 24, "catalogue": 270},
            "unexpected batch counts")
    require({s["shot_id"] for s in shots} == {f"{prefix}-{i:03}" for i in range(1, 301)},
            "missing, duplicate or invalid shot ID")
    prompts = set()
    for s in shots:
        key = s["shot_id"]
        require(Path(s["reference_path"]) == refs[0], f"{key} wrong reference")
        require(Path(s["output_stem"]) == base / "generated" / key, f"{key} wrong output")
        fields = [
            template["identity"],
            "POSE (inject one single pose only): " + parts["pose"][s["pose_id"]],
            "OUTFIT: " + parts["outfit"][s["outfit_id"]],
            "ENVIRONMENT & LIGHTING: " + parts["location"][s["location_id"]],
            "QUALITY & CAMERA: " + template["quality_camera"],
            "NEGATIVES: " + template["negatives"],
        ]
        require(s["prompt"] == "\n\n".join(fields), f"{key} stale prompt")
        require(s["prompt"] not in prompts, f"{key} duplicate prompt")
        prompts.add(s["prompt"])
    return len(prompts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true", help="also decode private references with Pillow")
    args = parser.parse_args()
    for name, code in (("claire", "CL"), ("noemie", "NO")):
        print(name, check(ROOT, name, code, args.local), "unique prompts verified")
