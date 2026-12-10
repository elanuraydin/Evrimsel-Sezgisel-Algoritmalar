"""Komut satırındaki --ornek (kucuk / buyuk) ve --kapasite değerlerini ortak.py'ye iletir.

Betiklerde ortak.py'den ÖNCE içe aktarılır:
    import ornek_secimi  # noqa: F401
    import ortak
"""

import os
import sys

for _i, _a in enumerate(sys.argv):
    if _a == "--ornek" and _i + 1 < len(sys.argv):
        os.environ["CVRP_ORNEK"] = sys.argv[_i + 1]
    if _a == "--kapasite" and _i + 1 < len(sys.argv):   # yalnız kapasite duyarlılığı için
        os.environ["CVRP_KAPASITE"] = sys.argv[_i + 1]