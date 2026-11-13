"""Colab notebook'larının ortak hücreleri: temiz klon + kurulum, paket açma (ADR-003)."""

SETUP = r'''import importlib
import os
import re
import shutil
import subprocess
import sys
from getpass import getpass

from google.colab import drive

REPO = "cansukalkan/adapt-vision-ai"
REPO_DIR = "/content/adapt-vision-ai"
DRIVE = "/content/drive/MyDrive/adapt-vision"
BUNDLE_ZIP = f"{DRIVE}/bundles/research_split_mvtec3_v1.zip"
print("Python", sys.version)

drive.mount("/content/drive")
assert os.path.isfile(BUNDLE_ZIP), f"Önce paketi Drive'a yükleyin: {BUNDLE_ZIP}"
# Her çalıştırmada temiz klon: eski bir oturumdaki bayat kod asla kullanılmaz.
shutil.rmtree(REPO_DIR, ignore_errors=True)
# Özel depo: salt okunur token sorulur, ekranda görünmez ve kaydedilmez.
token = getpass("GitHub token (salt okunur): ").strip()
if not re.fullmatch(r"(github_pat_|ghp_)[A-Za-z0-9_]{20,}", token):
    del token  # hatalı yapıştırma ekrana ya da hata iletisine asla yazılmaz
    raise ValueError("Token biçimi geçersiz: 'github_pat_' ile başlayan token'ı yapıştırın "
                     "(panoda başka bir metin olabilir). Hücreyi yeniden çalıştırın.")
url = f"https://{token}@github.com/{REPO}.git"
del token
clone = subprocess.run(["git", "clone", "-q", url, REPO_DIR], capture_output=True, text=True)
del url
if clone.returncode != 0:
    safe = re.sub(r"https://[^@\s]+@", "https://***@", clone.stderr)
    raise RuntimeError("Klonlama başarısız (token/izinleri kontrol edin):\n" + safe)
subprocess.run(["git", "-C", REPO_DIR, "remote", "set-url", "origin",
                f"https://github.com/{REPO}.git"], check=True)
commit = subprocess.run(["git", "-C", REPO_DIR, "rev-parse", "--short", "HEAD"],
                        capture_output=True, text=True, check=True).stdout.strip()
print("Depo commit:", commit)

# Colab'ın önceden kurulu torch/torchvision'ı korunur; yalnız proje + anomalib kurulur.
pip = [sys.executable, "-m", "pip", "install", "-q"]
subprocess.run([*pip, REPO_DIR, "anomalib==2.7.0"], check=True)
# Aynı sürüm numarası önceden kuruluysa pip atlayabilir: proje kodu zorla yenilenir.
subprocess.run([*pip, "--force-reinstall", "--no-deps", REPO_DIR], check=True)
for module in [m for m in sys.modules if m == "adapt_vision" or m.startswith("adapt_vision.")]:
    del sys.modules[module]
os.chdir(REPO_DIR)
importlib.invalidate_caches()
adapt_vision = importlib.import_module("adapt_vision")
for required in ("adapt_vision.data.bundle", "adapt_vision.execution.baseline",
                 "adapt_vision.vision.patchcore", "adapt_vision.execution.experiment",
                 "adapt_vision.vision.efficientad", "adapt_vision.execution.pilot"):
    importlib.import_module(required)  # eksik modül varsa burada, açık biçimde düşer
print("adapt_vision", adapt_vision.__version__, "kuruldu:", adapt_vision.__file__)
'''

EXTRACT = r'''import shutil
from pathlib import Path

from adapt_vision.data.bundle import extract_bundle

LOCAL_ZIP = Path("/content/research.zip")
shutil.copy(BUNDLE_ZIP, LOCAL_ZIP)  # Drive'dan okumaktan çok daha hızlı
contents = extract_bundle(LOCAL_ZIP, Path("/content/bundle"))
print("Paket doğrulandı:", len(contents.manifest.entries), "dosya")
print(contents.index.groupby(["category", "split"]).size().unstack())
'''
