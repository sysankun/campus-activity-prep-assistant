import io, json, os, difflib

base = r"C:\Users\sysan\Desktop\exp8-2\prompts"
bp = json.load(io.open(r"C:\Users\sysan\Desktop\exp8-2\tests\backend_prompts.json", encoding="utf-8"))

mapping = [
    ("大模型",   "n02_system.txt", "n02_user.txt"),
    ("大模型_1", "n04_system.txt", "n04_user.txt"),
    ("大模型_2", "n06_system.txt", "n06_user.txt"),
]

def load(fn):
    return io.open(os.path.join(base, fn), encoding="utf-8").read().replace("\r\n", "\n")

for node, sf, uf in mapping:
    bsys, buser = bp[node]["sys"], bp[node]["user"]
    lsys, luser = load(sf), load(uf)
    for label, b, l in [("sys", bsys, lsys), ("user", buser, luser)]:
        if b == l:
            print(node, label, "EXACT match")
        elif b.rstrip("\n") == l.rstrip("\n"):
            print(node, label, "match ignoring trailing newline")
        else:
            print("----", node, label, "DIFF ----")
            for line in difflib.unified_diff(l.splitlines(), b.splitlines(), lineterm=""):
                print(line)
