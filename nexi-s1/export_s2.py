"""Export trained S2 checkpoint to the nexi-s2 binary format:
[u32 LE header_len][JSON header][f32 LE tensor data in header order]
"""
import json
import struct
import sys

import torch


def export(ckpt_path: str, out_path: str):
    ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    sd = ck["weights"]
    order = ["emb.weight"]
    n_layers = 0
    while f"enc.layers.{n_layers}.norm1.weight" in sd:
        n_layers += 1
    for l in range(n_layers):
        p = f"enc.layers.{l}."
        for s in ["norm1.weight", "norm1.bias", "self_attn.in_proj_weight",
                  "self_attn.in_proj_bias", "self_attn.out_proj.weight",
                  "self_attn.out_proj.bias", "norm2.weight", "norm2.bias",
                  "linear1.weight", "linear1.bias", "linear2.weight",
                  "linear2.bias"]:
            order.append(p + s)
    order += ["cand_pool.weight", "cand_pool.bias", "abstain.weight", "abstain.bias"]
    tensors = []
    offset = 0
    blobs = []
    for name in order:
        w = sd[name].detach().to(torch.float32).contiguous()
        shape = list(w.shape)
        flat = w.numpy().astype("float32").tobytes() if hasattr(w, "numpy") else w.cpu().numpy().tobytes()
        n = 1
        for s in shape:
            n *= s
        tensors.append({"name": name, "shape": shape, "offset": offset})
        offset += n
        blobs.append(flat)
    d = sd["emb.weight"].shape[1]
    header = {"d": d, "heads": 4, "layers": n_layers, "vocab": 4096,
              "max_cands": 32, "tensors": tensors,
              "metrics": ck.get("metrics", {})}
    hj = json.dumps(header).encode()
    with open(out_path, "wb") as f:
        f.write(struct.pack("<I", len(hj)))
        f.write(hj)
        for b in blobs:
            f.write(b)
    print(f"exported {out_path}: {len(order)} tensors, "
          f"{offset} params, {4 + len(hj) + sum(len(b) for b in blobs)} bytes")


if __name__ == "__main__":
    export(sys.argv[1] if len(sys.argv) > 1 else "/home/ubuntu/s2/s2.pt",
           sys.argv[2] if len(sys.argv) > 2 else "/home/ubuntu/s2/nexi-s2.bin")
