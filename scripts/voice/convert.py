"""Turns a trained voice (agaraw-voice, made by train.py) into two small files for the browser.
The app does not use a trained voice now. The code that played one is in the history of docs/voice-worker.js (28 December 2026).
Needs: torch, transformers, onnx, onnxscript. After it, put the new sizes and fingerprints it prints in docs/voice-worker.js."""
import hashlib
from pathlib import Path
import numpy as np, onnx, torch
import transformers.models.vits.modeling_vits as V
from onnx import TensorProto, helper, numpy_helper
from torch.nn.utils import parametrize

# ============== CONFIG ==============
VOICE = "agaraw-voice"                                      # folder made by train.py
OUT = Path(__file__).resolve().parents[2] / "docs" / "voice"
# ====================================

# The same function without the parts that cannot be converted
if hasattr(V, "torch_compilable_check"): V.torch_compilable_check = lambda *a, **k: None
inner = V._rational_quadratic_spline
def spline(x, w, h, d, reverse=False, tail_bound=5.0, min_bin_width=1e-3, min_bin_height=1e-3, min_derivative=1e-3):
    c = torch.full_like(d[..., :1], float(np.log(np.exp(1 - min_derivative) - 1))); d = torch.cat([c, d, c], -1)
    y, l = inner(x.clamp(-tail_bound, tail_bound), w, h, d, reverse, tail_bound, min_bin_width, min_bin_height, min_derivative)
    ok = (x >= -tail_bound) & (x <= tail_bound)
    return torch.where(ok, y, x), torch.where(ok, l, torch.zeros_like(l))
V._unconstrained_rational_quadratic_spline = spline

class Letters(torch.nn.Module):
    def __init__(s, m): super().__init__(); s.text, s.time = m.text_encoder, m.duration_predictor
    def forward(s, ids):
        mask = torch.ones_like(ids).float().unsqueeze(1)
        e = s.text(input_ids=ids, padding_mask=mask.transpose(1, 2), attention_mask=torch.ones_like(ids), return_dict=True)
        return e.prior_means, e.prior_log_variances, s.time(e.last_hidden_state.transpose(1, 2), mask, reverse=True, noise_scale=0.0)

class Sound(torch.nn.Module):
    def __init__(s, m): super().__init__(); s.flow, s.decoder = m.flow, m.decoder
    def forward(s, z): return s.decoder(s.flow(z, torch.ones_like(z[:, :1]), reverse=True))[:, 0]

def shrink(path, bits):
    """weights in 16 or 8 bits; the computer turns them back into 32 bits when it opens the file"""
    m = onnx.load(path); g = m.graph; nodes, keep, used = [], [], {}
    for n in g.node:
        for i in n.input: used.setdefault(i, set()).add(n.op_type)
    for t in g.initializer:
        a, kinds = numpy_helper.to_array(t), used.get(t.name, set())
        if a.dtype != np.float32 or a.size < 256: keep.append(t)
        elif bits == 8 and a.ndim >= 2:
            ax = a.ndim - 1 if "MatMul" in kinds else 1 if "ConvTranspose" in kinds else 0
            s = np.maximum(np.abs(a).max(axis=tuple(i for i in range(a.ndim) if i != ax)), 1e-9) / 127
            q = np.clip(np.round(a / s.reshape([-1 if i == ax else 1 for i in range(a.ndim)])), -127, 127).astype(np.int8)
            keep += [numpy_helper.from_array(q, t.name + "_q"), numpy_helper.from_array(s.astype(np.float32), t.name + "_s")]
            nodes.append(helper.make_node("DequantizeLinear", [t.name + "_q", t.name + "_s"], [t.name], axis=ax))
        else:
            keep.append(numpy_helper.from_array(a.astype(np.float16), t.name + "_h"))
            nodes.append(helper.make_node("Cast", [t.name + "_h"], [t.name], to=TensorProto.FLOAT))
    nodes += list(g.node); del g.node[:], g.initializer[:], g.value_info[:]
    g.node.extend(nodes); g.initializer.extend(keep); onnx.save(m, path)

def main():
    model = V.VitsModel.from_pretrained(VOICE).float().eval()
    for c in model.modules():
        if parametrize.is_parametrized(c, "weight"): parametrize.remove_parametrizations(c, "weight")
    D = torch.export.Dim
    for name, net, x, i, o, shape, bits in (
            ("letters", Letters(model), torch.randint(1, 30, (1, 33)), "ids", ["m", "logs", "logd"], {1: D("letters", min=3, max=1000)}, 16),
            ("sound", Sound(model), torch.randn(1, 192, 77), "z", ["wave"], {2: D("frames", min=4, max=4000)}, 8)):
        p = str(OUT / f"{name}.onnx")
        with torch.no_grad():
            torch.onnx.export(net.eval(), (x,), p, input_names=[i], output_names=o, dynamic_shapes=(shape,), opset_version=18, dynamo=True, external_data=False)
        shrink(p, bits); b = Path(p).read_bytes(); print(name, [len(b), hashlib.sha256(b).hexdigest()[:16]])

if __name__ == "__main__": main()
