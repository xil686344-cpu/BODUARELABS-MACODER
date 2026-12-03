#!/usr/bin/env python3
"""CLI consulente: cosa può reggere questo Mac + catene di modelli consigliate.

Uso:
  python3 tools/advise_config.py                        # report, sola lettura
  python3 tools/advise_config.py --benchmark             # + misura tok/s reali
                                                        #   (solo modelli installati)
  python3 tools/advise_config.py --write config.suggested.toml
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import advisor


def main(argv=None):
    ap = argparse.ArgumentParser(description="Consulente configurazione Mac + modelli")
    ap.add_argument("--endpoint", default="http://127.0.0.1:11434")
    ap.add_argument("--benchmark", action="store_true",
                    help="misura tok/s sui modelli installati (locale, richiede tempo)")
    ap.add_argument("--write", default="",
                    help="scrive config.suggested.toml col profilo default (esplicito)")
    args = ap.parse_args(argv)

    p = advisor.probe(args.endpoint)
    rec = advisor.recommend(p)
    print(advisor.render_report(p, rec))

    if args.benchmark:
        print("== Benchmark locale (modelli installati) ==")
        if not p["installed"]:
            print("  nessun modello da misurare.")
        for m in p["installed"]:
            if m not in advisor.CATALOG:
                print("  %s: modello non in catalogo, salto" % m)
                continue
            r = advisor.benchmark(args.endpoint, m)
            if r and r.get("tok_s"):
                print("  %s: %.1f tok/s (muro %.1fs)" % (m, r["tok_s"], r["wall_s"]))
            else:
                print("  %s: misura fallita (%s)" % (m, (r or {}).get("error", "?")))

    if args.write:
        if not rec["default"]:
            print("Nessun profilo adatto: file non scritto.")
            return 1
        prof = next(x for x in rec["profiles"] if x["name"] == rec["default"])
        Path(args.write).write_text(advisor.suggested_toml(args.endpoint, prof),
                                    encoding="utf-8")
        print("Scritto %s (profilo '%s'): rivedilo e copialo in config.toml." % (
            args.write, prof["name"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
