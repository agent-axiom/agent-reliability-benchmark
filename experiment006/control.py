from evaluate import BANK, run, prepare, Path, sys, ThreadPoolExecutor, json

repo, folder = map(Path, sys.argv[1:])
out = folder / "controls"
out.mkdir(exist_ok=True)


def one(c):
    d = prepare(repo, folder / "trees", c)
    states = []
    for phase in ("fix", "parent"):
        state, log = run(d, c, phase, "", True)
        (out / (c["id"] + "-" + phase + ".log")).write_text(log)
        states.append(state)
    print(c["id"], states, flush=True)
    (out / (c["id"] + ".json")).write_text(json.dumps(states))


with ThreadPoolExecutor(3) as pool:
    list(pool.map(one, BANK))
