"""16:9 wide fields for full-frame shots (see fields.wide)."""
import sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fields

if __name__ == "__main__":
    t = time.time()
    with ProcessPoolExecutor(3) as ex:
        futs = {k: ex.submit(fields.wide, k) for k in ("array16", "point", "array4")}
        for k, f in futs.items():
            E = f.result(); np.save(fields.OUT / f"{k}_wide.npy", E.astype(np.complex64)); print(k, E.shape, round(time.time() - t, 1))
