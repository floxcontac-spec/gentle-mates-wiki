#!/usr/bin/env python3
"""Lance les tests de scripts/tests en parallèle (une classe de tests par processus)."""
import concurrent.futures, os, subprocess, sys, time, unittest

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.join(SCRIPTS, "tests")

def classes(suite):
    for t in suite:
        if isinstance(t, unittest.TestSuite): yield from classes(t)
        else: yield f"{type(t).__module__}.{type(t).__qualname__}"

def lancer(nom):
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([TESTS, SCRIPTS]))
    t = time.time()
    r = subprocess.run([sys.executable, "-m", "unittest", nom], cwd=os.path.dirname(SCRIPTS), env=env,
                       capture_output=True, text=True, errors="replace")
    return nom, r, time.time() - t

def main():
    sys.path[:0] = [TESTS, SCRIPTS]
    liste = list(classes(unittest.defaultTestLoader.discover(TESTS)))
    noms = list(dict.fromkeys(liste))
    echecs = []
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count() or 4) as ex:
        for nom, r, duree in ex.map(lancer, noms):
            print(f"{'ok ' if r.returncode == 0 else 'ÉCHEC'} {duree:5.1f} s  {nom}", flush=True)
            if r.returncode: echecs.append((nom, r.stderr[-6000:]))
    for nom, sortie in echecs: print(f"\n===== {nom}\n{sortie}")
    print(f"\n{len(liste)} tests, {len(echecs)} classe(s) en échec")
    sys.exit(1 if echecs or not liste else 0)

if __name__ == "__main__":
    main()
