import hashlib, os, io

base = r"C:\Users\sysan\Desktop\exp8-2\prompts"
expect = {
    "n02_system.txt": "60d4d5d7c1f475ce818012d9d59199d28bc8ea0ed6e7fc0bb31be48407d0076a",
    "n02_user.txt":   "24c0315dbe301911e86374d9314d083dc3d86dd9d1a70b96f3e4b6dd8c256cce",
    "n04_system.txt": "e91ca0e837ce5170b46bcb95f64f37351b1960502735aa69b8013fe28e11e522",
    "n04_user.txt":   "9d818b2f407ec74e0ef9d6770197f8e30481f247fabeba2ba8a304f18834d9b2",
    "n06_system.txt": "efbc4ecc4cba08b67453238f02ecd7c0e7686a3367b5cb2d81ed95186839e997",
    "n06_user.txt":   "f02b391478d187808a834d2531194b5ac0b4cb402f55b784a20b51f05162a83f",
}

def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

for fn, exp in expect.items():
    raw = io.open(os.path.join(base, fn), encoding="utf-8").read()
    raw = raw.replace("\r\n", "\n")
    trim = raw.rstrip("\n")
    print(fn, "rawMatch=", sha(raw) == exp, "trimMatch=", sha(trim) == exp)
