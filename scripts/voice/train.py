# Trains a natural Tamazight voice from Abdelhaque Id Ali's recordings (TOSD, Apache 2.0),
# starting from Meta's Tachelhit voice (non-commercial licence), and lets you hear the result.
#
# Kaggle: new notebook > Settings: Internet ON, Accelerator "GPU T4 x2" > paste in one cell > Run.
# Results in /kaggle/working:  listen.html (open it to hear the test)  and  agaraw-voice.zip (the voice).
# Training settings follow https://github.com/ylacombe/finetune-hf-vits (MIT).

# ---------------- CONFIG ----------------
TRAIN_MINUTES = 60        # training stops by itself after this time
BATCH_SIZE = 16           # use 8 if the GPU runs out of memory
LEARNING_RATE = 2e-5
MIN_SEC, MAX_SEC = 1.0, 11.0
MAX_CLIPS = None          # None = all the recordings
SPEED = 0.9               # speed of the test words, below 1 = slower
SEED = 7
BASE_MODEL = "facebook/mms-tts-shi"
DATASET = "Tamazight-NLP/TOSD"
OUT = "/kaggle/working"
WORDS = [
    ('ⴰⵎⴰⵏ', "water"),
    ('ⵜⴰⴼⵓⴽⵜ', "sun"),
    ('ⴰⵢⵢⵓⵔ', "moon"),
    ('ⴰⴷⵔⴰⵔ', "mountain"),
    ('ⴰⵔⴳⴰⵣ', "man"),
    ('ⵜⴰⵎⵖⴰⵔⵜ', "woman"),
    ('ⵜⵉⴳⵎⵎⵉ', "house"),
    ('ⴰⵖⵔⵓⵎ', "bread"),
    ('ⴰⵊⵏⵏⴰ', "sky"),
    ('ⵜⴰⵢⵛⵓⴽⵜ', "pelican"),
    ('ⴰⵎⵙⵜⴰⵏ', "lawyer"),
    ('ⴰⵙⴳⴳⵯⴰⵙ', "year"),
    ('ⴰⴹⴰⵕ', "foot"),
    ('ⴰⵎⵥⵥⵓⵖ', "ear"),
    ('ⵉⴹ', "night"),
    ('ⵟⵟⵚ', "sleep"),
    ('ⵉⵥⵉ', "fly (insect)"),
    ('ⴰⵇⵎⵓ', "mouth"),
    ('ⴰⵅⴰⵎ', "tent"),
    ('ⵓⵍ', "heart"),
    ('ⴽⵛⵎ', "enter"),
    ('ⴼⴼⵖ', "go out"),
    ('ⵙⵙⴰⵡⵍ', "speak"),
    ('ⴰⵙⵉⴼ', "river"),
    ('ⵉⵥⵕⵉ', "eyesight"),
    ('ⵜⵉⵟⵟ', "eye"),
    ('ⴰⵃⵓⵍⵉ', "ram"),
    ('ⵜⴰⵎⴰⵣⵉⵖⵜ', "Tamazight"),
    ('ⵜⵉⴼⵉⵏⴰⵖ', "Tifinagh"),
    ('ⴰⴳⴰⵔⴰⵡ ⵏ ⵡⴰⵡⴰⵍ ⴰⵎⴰⵣⵉⵖ', "the dictionary's name"),
]
# ----------------------------------------

import subprocess, sys
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers", "datasets", "soundfile", "scipy", "huggingface_hub"], check=False)
import base64, io, math, os, random, re, shutil, time, warnings
import numpy as np, soundfile as sf, torch, torch.nn as nn, torch.nn.functional as F
from scipy.signal import resample_poly
from torch.nn.utils import parametrize
from torch.nn.utils.parametrizations import weight_norm
from transformers import VitsModel, VitsTokenizer
from transformers.audio_utils import mel_filter_bank
warnings.filterwarnings("ignore")
if not os.path.isdir(OUT): OUT = "."
DEV = "cuda" if torch.cuda.is_available() else "cpu"
RATE, HOP, FFT, SEG = 16000, 256, 1024, 32      # SEG: frames of sound judged at each step

# ---------- 1. Tifinagh -> the letters of the model ----------
LATIN = dict(zip("ⴰⴱⴳⴷⴹⴼⴽⵀⵃⵄⵅⵇⵉⵊⵍⵎⵏⵓⵔⵕⵖⵙⵚⵛⵜⵟⵡⵢⵣⵥⵯⴵⵞⵒⵠⴸ", "abgdḍfkhḥɛxqijlmnurṛɣsṣctṭwyzẓʷǧčpvd"))
# ṛ and ʷ do not exist in Meta's model: they take two letters it never uses, and are learned here
SPELL = {"ɛ": "ε", "x": "ḫ", "ɣ": "ġ", "c": "š", "ǧ": "dj", "č": "tš", "p": "b", "v": "f", "ṛ": "â", "ʷ": "ÿ"}
NEW = {"â": "r", "ÿ": "w"}

def read(word):
    """The reading rules: double consonants are one long unit; a short vowel where consonants cannot be said together."""
    u = []
    for c in (LATIN[c] for c in word if c in LATIN):
        if u and u[-1] == c and c not in "aiu": u[-1] = c + c
        elif c == "ʷ" and u: u[-1] += c
        else: u.append(c)
    vowel = lambda x: x in ("a", "i", "u", "e")
    for i in range(len(u) - 1, 0, -1):
        if vowel(u[i]) or vowel(u[i-1]) or (i + 1 < len(u) and vowel(u[i+1])): continue
        if i == len(u) - 1 and u[i] == "t" and len(u[i-1]) == 1 and i > 1 and vowel(u[i-2]): continue
        u.insert(i, "e")
    return "".join(u)

def spell(text):
    words = re.sub(r"[^\u2D30-\u2D7F]+", " ", text).split()
    return "".join(SPELL.get(c, c) for c in " ".join(read(w) for w in words))

# ---------- 2. Sound ----------
MEL = torch.tensor(mel_filter_bank(1 + FFT // 2, 80, 0.0, RATE / 2, RATE, norm="slaney", mel_scale="slaney"), dtype=torch.float32).T
def spectrogram(x):                               # (batch, samples) -> (batch, 513, frames)
    p = (FFT - HOP) // 2
    x = F.pad(x.unsqueeze(1), (p, p), mode="reflect").squeeze(1)
    s = torch.stft(x, FFT, HOP, FFT, torch.hann_window(FFT, device=x.device), center=False, return_complex=True)
    return torch.sqrt(s.real ** 2 + s.imag ** 2 + 1e-6)
def mel(spec): return torch.log(torch.clamp(MEL.to(spec.device) @ spec, min=1e-5))

def clean(x, rate):
    """mono, 16 kHz, silence cut at both ends, even loudness"""
    if x.ndim > 1: x = x.mean(1)
    if rate != RATE:
        g = math.gcd(rate, RATE); x = resample_poly(x, RATE // g, rate // g)
    x = x - x.mean(); n = len(x) // 160
    if n < 10: return None
    e = np.sqrt((x[:n*160].reshape(n, 160) ** 2).mean(1)); loud = np.where(e > e.max() * 0.03)[0]
    if not len(loud): return None
    x = x[max(0, loud[0] - 8) * 160:(loud[-1] + 12) * 160]
    x = x * min(0.08 / (np.sqrt((x ** 2).mean()) + 1e-9), 0.95 / (np.abs(x).max() + 1e-9))
    return x.astype(np.float32)

def load_data(tok):
    from datasets import load_dataset, Audio
    ds = load_dataset(DATASET, split="train").cast_column("audio", Audio(decode=False))
    data, dropped = [], 0
    for r in ds:
        a = r["audio"]; text = r["text"] or ""
        try: x, rate = sf.read(io.BytesIO(a["bytes"]) if a.get("bytes") else a["path"], dtype="float32")
        except Exception: dropped += 1; continue
        x = clean(x, rate); s = spell(text)
        ids = tok(s).input_ids if s else []
        if x is None or re.search(r"\d", text) or len(s) < 2 or not MIN_SEC <= len(x) / RATE <= MAX_SEC or len(x) // HOP < len(ids) + 2:
            dropped += 1; continue
        data.append((torch.tensor(ids), torch.tensor(x[:len(x) // HOP * HOP]), text))
        if MAX_CLIPS and len(data) >= MAX_CLIPS: break
    print(f"{len(data)} recordings kept, {dropped} left out, {sum(len(d[1]) for d in data) / RATE / 60:.0f} minutes of speech")
    return data

def batches(data):
    while True:
        order = random.sample(range(len(data)), len(data)); size = BATCH_SIZE * 8; out = []
        for i in range(0, len(order), size):       # similar lengths together
            part = sorted(order[i:i+size], key=lambda k: len(data[k][1]))
            out += [part[j:j+BATCH_SIZE] for j in range(0, len(part), BATCH_SIZE)]
        random.shuffle(out)
        for b in out:
            if len(b) < 2: continue
            t = nn.utils.rnn.pad_sequence([data[k][0] for k in b], batch_first=True)
            w = nn.utils.rnn.pad_sequence([data[k][1] for k in b], batch_first=True)
            yield t, torch.tensor([len(data[k][0]) for k in b]), w, torch.tensor([len(data[k][1]) // HOP for k in b])

# ---------- 3. The judge: a network that tells real sound from generated sound ----------
class Judge(nn.Module):
    def __init__(self, period):
        super().__init__(); self.period = period
        if period:
            ch = [1, 32, 128, 512, 1024]
            self.convs = nn.ModuleList([nn.Conv2d(a, b, (5, 1), (3, 1), (2, 0)) for a, b in zip(ch, ch[1:])] + [nn.Conv2d(1024, 1024, (5, 1), 1, (2, 0))])
            self.conv_post = nn.Conv2d(1024, 1, (3, 1), 1, (1, 0))
        else:
            c = [(1, 16, 15, 1, 1), (16, 64, 41, 4, 4), (64, 256, 41, 4, 16), (256, 1024, 41, 4, 64), (1024, 1024, 41, 4, 256), (1024, 1024, 5, 1, 1)]
            self.convs = nn.ModuleList([nn.Conv1d(a, b, k, s, k // 2, groups=g) for a, b, k, s, g in c])
            self.conv_post = nn.Conv1d(1024, 1, 3, 1, 1)
    def forward(self, x):
        if self.period:
            if x.shape[-1] % self.period: x = F.pad(x, (0, self.period - x.shape[-1] % self.period), mode="reflect")
            x = x.view(x.shape[0], 1, -1, self.period)
        maps = []
        for c in self.convs: x = F.leaky_relu(c(x), 0.1); maps.append(x)
        x = self.conv_post(x); maps.append(x)
        return x.flatten(1), maps

class Judges(nn.Module):
    def __init__(self):
        super().__init__(); self.discriminators = nn.ModuleList([Judge(p) for p in (0, 2, 3, 5, 7, 11)])
    def forward(self, x): return [d(x) for d in self.discriminators]

def load_judges():
    from huggingface_hub import hf_hub_download
    j = Judges()
    for lang in (BASE_MODEL.split("mms-tts-")[-1], "eng"):
        try:
            sd = torch.load(hf_hub_download("facebook/mms-tts", f"full_models/{lang}/D_100000.pth"), map_location="cpu", weights_only=False)["model"]
            plain = {}
            for k, v in sd.items():
                if k.endswith("weight_g"):
                    w = sd[k[:-1] + "v"]; plain[k[:-2]] = w * v / w.flatten(1).norm(dim=1).view(-1, *[1] * (w.dim() - 1))
                elif not k.endswith("weight_v"): plain[k] = v
            j.load_state_dict(plain); print("judge network loaded:", lang); break
        except Exception as e: print("judge network", lang, "not usable:", str(e)[:120])
    else: print("the judge starts from zero: the voice will need more time")
    for d in j.discriminators:
        for c in [*d.convs, d.conv_post]: weight_norm(c)
    return j

# ---------- 4. Which letter is said when ----------
def align(score, tl, sl):
    """best monotonic path; score: (batch, frames, letters)"""
    v = score.astype(np.float64); B, S, T = v.shape; low = -1e18; q = np.full((B, S, T), low)
    v = np.where(np.arange(T)[None, None] < tl[:, None, None], v, low)
    q[:, 0, 0] = v[:, 0, 0]
    for s in range(1, S):
        up = np.concatenate([np.full((B, 1), low), q[:, s-1, :-1]], 1)
        q[:, s] = np.maximum(np.maximum(q[:, s-1], up) + v[:, s], low)
    path = np.zeros((B, S, T), np.float32); k = tl - 1; b = np.arange(B)
    for s in range(S - 1, -1, -1):
        on = s < sl; path[b[on], s, k[on]] = 1
        if s: k = np.where(on & (k > 0) & ((k == s) | (q[b, s-1, np.maximum(k-1, 0)] > q[b, s-1, k])), k - 1, k)
    return path

# ---------- 5. Training ----------
def cut(x, start, size): return torch.stack([x[i, ..., s:s+size] for i, s in enumerate(start.tolist())])

def train(model, judges, data, minutes, on_quarter=None):
    model.train(); judges.train(); model.to(DEV); judges.to(DEV)
    model.decoder.apply_weight_norm()
    amp = DEV == "cuda"; auto = lambda on=True: torch.autocast(DEV, dtype=torch.float16, enabled=amp and on)
    og = torch.optim.AdamW(model.parameters(), LEARNING_RATE, betas=(0.8, 0.99), eps=1e-9)
    od = torch.optim.AdamW(judges.parameters(), LEARNING_RATE, betas=(0.8, 0.99), eps=1e-9)
    sg, sd = torch.amp.GradScaler(DEV, enabled=amp), torch.amp.GradScaler(DEV, enabled=amp)
    t0, step, log, quarter, bad = time.time(), 0, [], 1, 0
    try:
        for t, tl, wav, sl in batches(data):
            t, tl, wav, sl = t.to(DEV), tl.to(DEV), wav.to(DEV), sl.to(DEV)
            spec = spectrogram(wav); n = spec.shape[-1]; sl = sl.clamp(max=n)
            tm = (torch.arange(t.shape[1], device=DEV)[None] < tl[:, None]).float()
            sm = (torch.arange(n, device=DEV)[None] < sl[:, None]).float().unsqueeze(1)
            with auto():
                z, _, logs_q = model.posterior_encoder(spec, sm)
                zp = model.flow(z, sm)
                e = model.text_encoder(input_ids=t, padding_mask=tm.unsqueeze(-1), attention_mask=tm.long(), return_dict=True)
            h, m, logs = e.last_hidden_state.float().transpose(1, 2), e.prior_means.float().transpose(1, 2), e.prior_log_variances.float().transpose(1, 2)
            z, zp, logs_q = z.float(), zp.float(), logs_q.float()
            with torch.no_grad():
                p = torch.exp(-2 * logs)
                score = (-0.5 * math.log(2 * math.pi) - logs).sum(1, keepdim=True) + (-0.5 * zp ** 2).transpose(1, 2) @ p \
                    + zp.transpose(1, 2) @ (m * p) + (-0.5 * m ** 2 * p).sum(1, keepdim=True)
                path = torch.from_numpy(align(score.cpu().numpy(), tl.cpu().numpy(), sl.cpu().numpy())).to(DEV)
            dur = path.sum(1).unsqueeze(1)
            loss_dur = (model.duration_predictor(h, tm.unsqueeze(1), durations=dur, reverse=False) / tm.sum()).sum()
            m, logs = (path @ m.transpose(1, 2)).transpose(1, 2), (path @ logs.transpose(1, 2)).transpose(1, 2)
            loss_kl = ((logs - logs_q - 0.5 + 0.5 * (zp - m) ** 2 * torch.exp(-2 * logs)) * sm).sum() / sm.sum()
            start = (torch.rand(len(sl), device=DEV) * (sl - SEG).clamp(min=0)).long()
            real = cut(wav, start * HOP, SEG * HOP).unsqueeze(1)
            with auto(): fake = model.decoder(cut(z, start, SEG))
            fake = fake.float()
            with auto(): dr, df = judges(real), judges(fake.detach())
            loss_d = sum(((1 - a[0].float()) ** 2).mean() + (b[0].float() ** 2).mean() for a, b in zip(dr, df))
            od.zero_grad(); sd.scale(3 * loss_d).backward(); sd.unscale_(od)
            nn.utils.clip_grad_norm_(judges.parameters(), 1000); sd.step(od); sd.update()
            with auto(): dr, df = judges(real), judges(fake)
            loss_mel = F.l1_loss(mel(spectrogram(fake.squeeze(1))), cut(mel(spec), start, SEG))
            loss_f = 2 * sum((x.float().detach() - y.float()).abs().mean() for a, b in zip(dr, df) for x, y in zip(a[1], b[1]))
            loss_g = sum(((1 - b[0].float()) ** 2).mean() for b in df)
            loss = 35 * loss_mel + 1.5 * loss_kl + loss_dur + loss_f + loss_g
            if not torch.isfinite(loss):
                bad += 1; og.zero_grad()
                if bad > 50: raise RuntimeError("the training is unstable: lower LEARNING_RATE to 1e-5")
                continue
            og.zero_grad(); sg.scale(loss).backward(); sg.unscale_(og)
            nn.utils.clip_grad_norm_(model.parameters(), 1000); sg.step(og); sg.update()
            step += 1; log.append([loss_mel.item(), loss_kl.item(), loss_dur.item(), loss_d.item()])
            mins = (time.time() - t0) / 60
            if step == 1 or step % 100 == 0:
                a = np.mean(log[-100:], 0); print(f"{mins:5.1f} min | step {step} | sound {a[0]:.3f} | letters {a[1]:.3f} | rhythm {a[2]:.3f} | judge {a[3]:.2f}", flush=True)
            if on_quarter and quarter < 4 and mins >= minutes * quarter / 4: on_quarter(quarter); quarter += 1; model.train()
            if mins >= minutes: break
    except KeyboardInterrupt: print("stopped by hand: the voice is saved as it is now")
    for c in model.decoder.modules():
        if parametrize.is_parametrized(c, "weight"): parametrize.remove_parametrizations(c, "weight")
    print("steps:", step); return log

# ---------- 6. Listening ----------
def wav64(x):
    x = np.asarray(x, np.float32); x = x / max(1e-6, np.abs(x).max()) * 0.9
    b = io.BytesIO(); sf.write(b, x, RATE, format="WAV", subtype="PCM_16"); return base64.b64encode(b.getvalue()).decode()

def say(model, tok, text):
    model.eval(); model.speaking_rate = SPEED; torch.manual_seed(SEED)
    with torch.no_grad(): x = model(**tok(spell(text), return_tensors="pt").to(DEV)).waveform[0].float().cpu().numpy()
    return wav64(x)

def page(columns, held):
    play = lambda a: f"<audio controls preload=none src='data:audio/wav;base64,{a}'></audio>"
    h = ["<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Tamazight voice test</title><style>body{font:17px system-ui;margin:20px}"
         "td,th{padding:8px;border-bottom:1px solid #ccc;text-align:left}b{font-size:22px}audio{width:200px;height:34px}</style><h1>Tamazight voice test</h1><p>Voice trained on the recordings of Abdelhaque Id Ali (TOSD)</p>",
         "<table><tr><th>Word" + "".join(f"<th>{n}" for n in columns)]
    for w, m in WORDS: h.append(f"<tr><td><b>{w}</b><br>{' '.join(read(x) for x in w.split())} · {m}" + "".join(f"<td>{play(c[w])}" for c in columns.values()))
    h.append("</table><h2>Sentences the voice never heard</h2><table><tr><th>Sentence<th>Real recording<th>Trained voice")
    for text, real, new in held: h.append(f"<tr><td>{text}<td>{play(real)}<td>{play(new)}")
    path = os.path.join(OUT, "listen.html"); open(path, "w", encoding="utf8").write("\n".join(h) + "</table>"); return path

def main():
    random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)
    print("computer:", torch.cuda.get_device_name(0) if DEV == "cuda" else "no GPU! Choose Accelerator: GPU T4 x2, otherwise the training is far too slow")
    tok = VitsTokenizer.from_pretrained(BASE_MODEL)
    model, info = VitsModel.from_pretrained(BASE_MODEL, output_loading_info=True); model = model.float()
    if any("posterior" in k for k in info["missing_keys"]): raise SystemExit("This base model has no training part (posterior encoder). Send this message to Claude.")
    ids = tok.get_vocab(); lost = {c for w, _ in WORDS for c in spell(w)} - set(ids)
    print("letters missing from the model:", lost or "none")
    data = load_data(tok); random.shuffle(data)
    test, data = data[:4], data[4:]
    columns = {}; speak = lambda name: columns.__setitem__(name, {w: say(model, tok, w) for w, _ in WORDS})
    model.to(DEV); speak("Before (Meta)")
    with torch.no_grad():
        E = model.text_encoder.embed_tokens.weight
        for new, old in NEW.items(): E[ids[new]] = E[ids[old]]
    def hear(q): speak(f"{TRAIN_MINUTES * q // 4} min"); page(columns, []); print("   listen.html updated: you can already download it")
    train(model, load_judges(), data, TRAIN_MINUTES, hear)
    speak("Final voice"); keep = {k: columns[k] for k in ("Before (Meta)", "Final voice")}
    if f"{TRAIN_MINUTES // 2} min" in columns: keep = {"Before (Meta)": keep["Before (Meta)"], "Half-way": columns[f"{TRAIN_MINUTES // 2} min"], "Final voice": keep["Final voice"]}
    path = page(keep, [(t, wav64(x.numpy()), say(model, tok, t)) for _, x, t in test])
    d = os.path.join(OUT, "agaraw-voice"); model.save_pretrained(d); tok.save_pretrained(d); shutil.make_archive(d, "zip", d)
    print("\nDone. Download and open:", path, "\nThe voice:", d + ".zip")

if __name__ == "__main__":
    main()
