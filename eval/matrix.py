"""The experiment setups: none, each layer alone, all, all-but-one, plus time-rotation variants."""
from defense.config import LAYERS

def setups():
    out = [("none", [], "off")]
    out += [(f"only_{n}", [n], "off") for n in LAYERS]
    out += [("all", list(LAYERS), "off")]
    out += [(f"without_{n}", [x for x in LAYERS if x != n], "off") for n in LAYERS]
    for rotation in ("slow", "fast"):
        for name, layers in (("only_fake_keys", ["fake_keys"]), ("only_endless_targets", ["endless_targets"]),
                             ("all", list(LAYERS))):
            out.append((f"{name}_{rotation}", layers, rotation))
    return out

if __name__ == "__main__":
    for name, layers, rotation in setups():
        print(f"{name:32} rotation={rotation:5} {','.join(layers) or '-'}")
    print(len(setups()), "setups")
