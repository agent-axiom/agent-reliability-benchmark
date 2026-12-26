import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import lab
from chaos import hosted, local
from cloud.run import Ledger, credentials
from cloud.protocol import USD

if __name__ == "__main__":
    mode, out, arg = sys.argv[1:]
    out = Path(out)
    out.mkdir(exist_ok=True, parents=True)
    if mode == "local":
        sys.argv = [sys.argv[0], arg, str(out), Path(arg).name]
        local.main(Path(arg), out)
    elif mode == "cloud":
        ledger = Ledger(out / "chaos.sqlite", 5 * USD)
        keys = credentials(Path(arg))

        def collect(m):
            hosted.collect(
                m, keys, ledger, out, 4 if m.startswith("gpt") else 2, lab.cases(m)
            )

        with ThreadPoolExecutor(4) as pool:
            list(pool.map(collect, lab.CLOUD))
        print(ledger.status())
