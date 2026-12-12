import io, re, sys

def norm(s):
    s = str(s or "").strip()
    s = re.sub(r"\.0+$", "", s)
    return re.sub(r"^0+", "", s) or s

PILOT, KAT, ELO = sys.argv[1], sys.argv[2], sys.argv[3]

fix = []
for ln in io.open(PILOT, encoding="utf-8"):
    ln = ln.strip()
    if ln and not ln.startswith("#"):
        r = [x.strip() for x in ln.split("|")]
        if r and r[0]:
            fix.append(r[0])

elo = []
for ln in io.open(ELO, encoding="utf-8"):
    r = ln.strip().split("|")
    if len(r) >= 4 and r[0].isdigit():
        elo.append((int(r[0]), r[1], r[2]))

kat = set(norm(x.strip()) for x in io.open(KAT, encoding="utf-8") if x.strip())

elo20 = [s for (i, s, _) in elo if i <= 20]
elo21_30 = [(i, s, n) for (i, s, n) in elo if 21 <= i <= 30]

print("rogzitett fix lista:", len(fix), "| elo top-20:", len(elo20), "| elo 21-30:", len(elo21_30))
print()
print("=== A FIX 20 ES AZ ELO TOP-20 (halmazkent) ===")
fixn = set(norm(f) for f in fix)
elon = set(norm(s) for s in elo20)
be = [s for s in elo20 if norm(s) not in fixn]
ki = [f for f in fix if norm(f) not in elon]
print("az elo top-20-ban VAN, a fix listan NINCS:", len(be), be)
print("a fix listan VAN, az elo top-20-ban NINCS:", len(ki), ki)
print("halmazkent azonos:", "IGEN" if not be and not ki else "NEM")
print()
sorrend = [norm(s) for s in elo20] == [norm(f) for f in fix]
print("=== SORREND azonos:", "IGEN" if sorrend else "NEM", "===")
if not sorrend:
    for idx, (s, f) in enumerate(zip(elo20, fix), 1):
        if norm(s) != norm(f):
            print(f"  {idx:02d}. elo={s}  fix={f}")
print()
print("=== A HATAR SZOMSZEDSAGA: 21-30 a katalogusban? ===")
hianyzo = 0
for i, s, n in elo21_30:
    if norm(s) not in kat:
        hianyzo += 1
        print(f"  {i:02d}. {s} NINCS a katalogusban: {n}")
print(f"  21-30 kozul a katalogusban: {10 - hianyzo}/10, kivezetett-gyanus: {hianyzo}")
print()
print("=== KONTROLLOK ===")
print("negativ (99999999999):", "nincs (helyes)" if norm("99999999999") not in kat else "ROSSZ")
print("pozitiv (elo 01. tetel):", "megtalalva (helyes)" if norm(elo[0][1]) in kat else "NEM talalta")
