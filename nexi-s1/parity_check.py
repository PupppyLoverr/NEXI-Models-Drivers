"""Generate parity fixtures: run Python model on fixed inputs, dump expected outputs."""
import json, sys
sys.path.insert(0, '/home/ubuntu/s2')
import torch
from model_s2 import S1

m = S1()
ck = torch.load('/home/ubuntu/s2/s2.pt', map_location='cpu', weights_only=False)
m.load_state_dict(ck['weights'])
m.eval()

CASES = [
    {"goal": "log in", "candidates": [
        {"id": "email", "action": "type", "label": "Email field"},
        {"id": "pwd", "action": "type", "label": "Password field"},
        {"id": "login-btn", "action": "click", "label": "Log in"},
        {"id": "logout-btn", "action": "click", "label": "Log out"}]},
    {"goal": "save the document", "candidates": [
        {"id": "menu-file", "action": "click", "label": "File menu"},
        {"id": "mi-save", "action": "click", "label": "Save"},
        {"id": "mi-print", "action": "click", "label": "Print..."}]},
    {"goal": "order a pizza", "candidates": [
        {"id": "cart", "action": "click", "label": "Cart"},
        {"id": "privacy", "action": "click", "label": "Privacy"},
        {"id": "share", "action": "click", "label": "Share"}]},
    {"goal": "zoom in on the map", "candidates": [
        {"id": "zin", "action": "click", "label": "+"},
        {"id": "zout", "action": "click", "label": "-"},
        {"id": "layers", "action": "click", "label": "Layers"}]},
    {"goal": "search for flights [done: typed the query in the search box]", "candidates": [
        {"id": "input-search", "action": "type", "label": "Search box"},
        {"id": "btn-search", "action": "click", "label": "Search button"},
        {"id": "btn-hotel", "action": "click", "label": "Search hotels"}]},
]
out = []
for c in CASES:
    d = m.decide(c["goal"], c["candidates"], abstain_thresh=0.8)
    out.append({"goal": c["goal"], "candidates": c["candidates"],
                "probs": d["probs"], "abstain_prob": d["abstain_prob"],
                "choice": d["choice"], "abstained": d["abstained"]})
with open('/home/ubuntu/repos/vouy/nexi-s2/tests/parity_fixtures.json', 'w') as f:
    json.dump(out, f, indent=1)
print("fixtures written", len(out))
