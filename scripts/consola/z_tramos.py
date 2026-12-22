"""Resume un registro de send.py con telemetría `stream`: tiempo, error y PWM de cada movimiento de Z (J2).

Uso:  pc\\.venv\\Scripts\\python.exe scripts\\consola\\z_tramos.py datos\\raw\\...\\registro.log
"""
import re
import sys

sys.stdout.reconfigure(errors="replace")
rows, ev = [], []
for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    m = re.search(r"D,(\d+),(.*)", line)
    if m:
        f = m.group(2).split(",")
        try:
            rows.append((int(m.group(1)) / 1000, float(f[1]), float(f[4]), float(f[7]), f[-1].strip()))
        except (ValueError, IndexError):
            pass
    elif re.search(r"move_done|err |fault=(?!none)|stall|follow|limit_|soft_", line):
        ev.append(line.strip())
print("\n".join(ev))
seg, cur = [], None
for r in rows:
    if r[4] == "MOVING":
        cur = cur or []
        cur.append(r)
    elif cur:
        seg.append(cur)
        cur = None
if cur:
    seg.append(cur)
for s in seg:
    e = [abs(a - b) for _, a, b, _, _ in s]
    d = [abs(x[3]) for x in s]
    dist = abs(s[-1][2] - s[0][2])
    t = s[-1][0] - s[0][0]
    print(f"tramo {s[0][2]:6.1f} -> {s[-1][2]:6.1f} mm: {t:5.1f} s ({dist / t:.2f} mm/s de media), error máx. {max(e):.2f} mm, "
          f"PWM medio {sum(d) / len(d):.2f}, máx. {max(d):.2f}")
