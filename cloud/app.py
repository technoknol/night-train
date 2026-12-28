# the film on rented graphics cards (modal.com): python -m modal run cloud/app.py::<test|film>
# test = a few pictures; film = all 1350, then the camera look. pictures that exist are not made again
import os, subprocess, time, modal

app = modal.App("night-train")
vol = modal.Volume.from_name("night-train", create_if_missing=True)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
base = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install(
        "curl",
        "xz-utils",
        "ffmpeg",
        "libx11-6",
        "libxi6",
        "libxxf86vm1",
        "libxfixes3",
        "libxrender1",
        "libgl1",
        "libegl1",
        "libsm6",
        "libice6",
        "libxkbcommon0",
        "libgomp1",
    )
    .pip_install("numpy", "scipy", "pillow")
)
blender = base.run_commands(
    "mkdir -p /opt/blender && curl -sL https://download.blender.org/release/Blender5.3/blender-5.3.0-linux-x64.tar.xz | tar xJ -C /opt/blender --strip-components=1",
    "/opt/blender/blender --version",
)


def files(image):
    image = image.add_local_dir(f"{ROOT}/blend", "/p/blend", ignore=["__pycache__"])
    for n in ("path.json", "decals.png", "video.py"):
        image = image.add_local_file(f"{ROOT}/work/{n}", f"/p/work/{n}")
    return image


if modal.is_local():
    blender, base = files(blender), files(base)
GPU = os.environ.get("GPU", "L40S")


@app.function(
    image=blender,
    gpu=GPU,
    cpu=float(os.environ.get("CPUS", "6")),
    memory=14336,
    volumes={"/p/work/film": vol},
    timeout=5400,
    retries=2,
    max_containers=10,
)
def part(a, b, step, spp, pct, out, dev="OPTIX CUDA"):
    vol.reload()
    t = time.time()
    p = subprocess.Popen(
        [
            "/opt/blender/blender",
            "-b",
            "--factory-startup",
            "-P",
            "/p/blend/flight.py",
            "--",
            *map(str, (a, b, step, spp, pct, out)),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env={**os.environ, "DEV": dev},
        cwd="/p",
    )
    L = []
    for l in p.stdout:
        if l.startswith(("RENDER", "note")) or "rror" in l:
            L.append(l.rstrip()[:300])
            quiet = l.startswith("RENDER") and b - a > 20 and int(l.split()[1]) % 25
            if not quiet:
                print(L[-1], flush=True)
    p.wait()
    vol.commit()
    return a, b, p.returncode, round(time.time() - t, 1), L


@app.local_entrypoint()
def test(frames="60,340,700,900,1000", spp: int = 48, pct: int = 100, out: str = "gtest", dev: str = "OPTIX CUDA"):
    F = [int(x) for x in frames.split(",")]
    for q in part.starmap([(f, f + 2, 1, spp, pct, out, dev) for f in F]):
        print(q[:4])
        print("\n".join(q[4]))


@app.function(image=base, cpu=32, memory=49152, volumes={"/p/work/film": vol}, timeout=5400)
def look(folder, a, b, out, crf="15"):
    vol.reload()
    t = time.time()
    p = subprocess.run(
        ["python", "work/video.py", folder, f"work/film/{out}", str(a), str(b), "1"],
        cwd="/p",
        env={**os.environ, "NP": "30", "CRF": crf, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"},
        capture_output=True,
        text=True,
    )
    vol.commit()
    return p.returncode, round(time.time() - t), p.stdout[-600:], p.stderr[-1500:]


@app.function(image=base, volumes={"/p/work/film": vol}, timeout=600)
def count(folder):
    vol.reload()
    import numpy as np

    F = sorted(os.listdir(f"/p/work/film/{folder}"))
    return len(F), [f for f in F if os.path.getsize(f"/p/work/film/{folder}/{f}") < 8_000_000]


@app.local_entrypoint()
def film(out: str = "film1", spp: int = 80, pct: int = 100, first: int = 0, last: int = 1349, size: int = 45):
    t = time.time()
    T = []
    for q in part.starmap(
        [(a, min(last, a + size - 1), 1, spp, pct, out) for a in range(first, last + 1, size)], order_outputs=False
    ):
        T.append(q[3])
        print(
            q[:4],
            round(time.time() - t),
            "s",
            [l for l in q[4] if "rror" in l and "OptiX" not in l and "HIP" not in l],
            flush=True,
        )
    print("machine seconds", sum(T))
    print("pictures", count.remote(out))
    print("look", *look.remote(out, first, last, f"{out}.mp4"))
    print("all", round(time.time() - t), "s")
