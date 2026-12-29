#!/bin/sh
# Builds docs/voice/: the MBROLA program for the browser, and the ar1 sound set. Needs git and "pip install ziglang".
# ============== CONFIG ==============
WORK="${TMPDIR:-/tmp}/agaraw-player"
MBROLA=274dead162f2826dc38c208fba92efeddb724c33         # https://github.com/numediart/MBROLA (AGPL-3.0), not modified
SOUNDS=fe05a0ccef6a941207fd6aaad0b31294a1f93a51         # https://github.com/numediart/MBROLA-voices
# ====================================
set -e
OUT="$(cd "$(dirname "$0")/../../docs/voice" && pwd)"
mkdir -p "$WORK"
get(){ [ -d "$WORK/$1" ] || git clone -q --filter=blob:none --no-checkout "https://github.com/numediart/$1" "$WORK/$1"; }
get MBROLA; git -C "$WORK/MBROLA" checkout -q "$MBROLA"
get MBROLA-voices; git -C "$WORK/MBROLA-voices" checkout -q "$SOUNDS" -- data/ar1
cd "$WORK/MBROLA"
python3 -m ziglang cc -target wasm32-wasi -Oz -s -w -std=c89 -DLITTLE_ENDIAN -DROMDATABASE_STORE -DROMDATABASE_INIT \
  -IParser -IStandalone -IMisc -ILibOneChannel -ILibMultiChannel -IEngine -IDatabase \
  Standalone/synth.c Engine/mbrola.c Engine/diphone.c Parser/phone.c Parser/parser_input.c Parser/input_file.c Parser/phonbuff.c \
  Misc/audio.c Misc/vp_error.c Misc/mbralloc.c Misc/common.c Database/database.c Database/database_old.c Database/diphone_info.c \
  Database/little_big.c Database/hash_tab.c Database/zstring_list.c Database/rom_handling.c Database/rom_database.c -lm -o mbrola.wasm
gzip -9nc mbrola.wasm > "$OUT/mbrola.wasm.gz"
gzip -9nc ../MBROLA-voices/data/ar1/ar1 > "$OUT/ar1.gz"
ls -l "$OUT"
