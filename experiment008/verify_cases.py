import sys
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "experiment005"))
from verify import verify  # noqa:E402

if __name__ == "__main__":
    repo, out = map(Path, sys.argv[1:])

    def job(c):
        print(c["id"], verify(repo, out, c)["original"], flush=True)

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(job, json.loads((here / "cases.json").read_text())))
