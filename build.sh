#!/bin/bash
# Karafsa OS - Build Script
# Debian tabanli, yetkili guvenlik testi araclariyla gelen dagitim
#
# KULLANIM:
#   Bu script internet erisimi olan bir Debian 12 (bookworm) / Ubuntu 22.04+
#   makinede (gercek ya da sanal) calistirilmalidir.
#
#   sudo ./build.sh
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

LOG_FILE="$SCRIPT_DIR/karafsa-build-$(date +%Y%m%d-%H%M%S).log"

log() {
  echo "[$(date +%H:%M:%S)] $*" | tee -a "$LOG_FILE"
}

on_error() {
  local line=$1
  log "!!! HATA: Script ${line}. satirda durdu."
  log "!!! Detayli log: $LOG_FILE"
  log "!!! En sik nedenler: internet kesintisi, disk dolu, veya mirror gecici hatasi."
  log "!!! 'sudo ./build.sh' ile tekrar calistirmak genelde yeterli olur (kaldiginiz yerden devam etmez ama 'lb build' apt onbellegini yeniden kullanir)."
}
trap 'on_error $LINENO' ERR

log "=== Karafsa OS Build Script ==="

# 0. Root kontrolu
if [ "$EUID" -ne 0 ]; then
  echo "Lutfen root olarak calistirin: sudo ./build.sh"
  exit 1
fi

# 0a. Ayni anda ikinci bir build baslatilmasin (ör. simgeye iki kez tiklamak
#     ya da build bitmeden terminali kapatip tekrar calistirmak). Ikinci
#     "lb build" ayni anda calisirsa apt/dpkg kilit hatalariyla ya da yarim
#     kalmis .build/ durumuyla sonuclanabiliyor.
LOCK_FILE="$SCRIPT_DIR/.karafsa-build.lock"
exec 200>"$LOCK_FILE"
if ! flock -n 200; then
  echo "Baska bir Karafsa build islemi zaten calisiyor gibi gorunuyor ($LOCK_FILE kilitli)."
  echo "Onceki islem bittiginde ya da gercekten calismiyorsa $LOCK_FILE dosyasini silip tekrar deneyin."
  exit 1
fi

# 0b. apt tabanli sistem mi
if ! command -v apt-get >/dev/null 2>&1; then
  echo "Bu script sadece apt tabanli (Debian/Ubuntu) sistemlerde calisir."
  exit 1
fi

# 0c. Calistirma izinlerini onar (repo GitHub'dan "Download ZIP" ile
#     indirildiginde ya da bazi dosya paylasim yontemleriyle tasindiginda
#     hook/*.chroot ve includes.chroot/usr/local/bin/* dosyalarinin +x biti
#     kaybolabiliyor. Izinsiz hook'lar live-build tarafindan sessizce
#     atlanir, izinsiz /usr/local/bin scriptleri ise kurulu sistemde
#     "Permission denied" ile calismaz - ikisi de icerigi degistirmeden
#     burada onarilir.)
find config/hooks -type f -name '*.chroot' -exec chmod +x {} + 2>/dev/null || true
find config/includes.chroot/usr/local/bin -type f -exec chmod +x {} + 2>/dev/null || true
[ -f config/includes.chroot/usr/local/bin/karafsaai-kodagent.py ] && \
  chmod +x config/includes.chroot/usr/local/bin/karafsaai-kodagent.py || true

export DEBIAN_FRONTEND=noninteractive

# 1. Bos disk alani kontrolu (live-build + ISO icin ~20GB oneriliyor)
AVAILABLE_GB=$(df --output=avail -BG "$SCRIPT_DIR" 2>/dev/null | tail -1 | tr -dc '0-9' || echo 0)
if [ "${AVAILABLE_GB:-0}" -lt 20 ]; then
  log "UYARI: Bu diskte yaklasik ${AVAILABLE_GB}GB bos alan var. En az 20GB onerilir, yoksa build alan bitince yarim kalir."
fi

# 2. Gerekli araclari kur (gnupg ve wget dahil, Kali anahtari icin gerekiyor)
log "Gerekli araclar kuruluyor (live-build, gnupg, wget)..."
apt-get update -o Acquire::Retries=3 2>&1 | tee -a "$LOG_FILE"
apt-get install -y --no-install-recommends \
  live-build live-config live-boot debootstrap gnupg wget ca-certificates 2>&1 | tee -a "$LOG_FILE"

# 3. Internet / Kali arsivine erisim kontrolu
if ! wget -q --spider --tries=2 --timeout=15 https://archive.kali.org 2>/dev/null; then
  log "HATA: https://archive.kali.org adresine erisilemiyor. Internet baglantisini veya firewall/DNS ayarlarini kontrol edin."
  exit 1
fi

# 4. Kali GPG anahtarini kontrol et / gerekirse indir
#    (Repodaki kali.key.chroot bir yer tutucudur; gecerli bir GPG anahtari
#    degilse lb build chroot asamasinda NO_PUBKEY hatasiyla duracaktir.)
KALI_KEY="config/archives/kali.key.chroot"
if [ ! -s "$KALI_KEY" ] || ! gpg --list-packets "$KALI_KEY" >/dev/null 2>&1; then
  log "Kali GPG anahtari eksik/gecersiz, indiriliyor..."
  TMP_KEY="$(mktemp)"
  wget -qO "$TMP_KEY" https://archive.kali.org/archive-key.asc
  gpg --dearmor < "$TMP_KEY" > "$KALI_KEY"
  rm -f "$TMP_KEY"
  log "Kali anahtari guncellendi: $KALI_KEY"
else
  log "Kali GPG anahtari gecerli gorunuyor, tekrar indirilmedi."
fi

# 5. lb config zaten config/ ve auto/config icinde hazir olarak geliyor.
#    Sifirdan uretmek isterseniz: rm -rf config auto/config sonra 'lb config ...' calistirin.

# 5b. Paket listelerini dogrula: bulunamayan/sorunlu paketleri otomatik atla
#     (ör. firmware-mediatek*, firmware-realtek-rtl8723cs-bt gibi paketler
#     bazi mirror/arsiv kombinasyonlarinda "Unable to locate package" ya da
#     chroot icinde postinst hatasi vererek TUM build'i durdurabiliyor.
#     Burada gercek repolara (bookworm + kali-rolling) karsi ayri, host
#     sistemi kirletmeyen bir apt "sandbox" ile her paket adi kontrol
#     edilir; bulunamayan satirlar yorum satirina cevrilip loglanir,
#     build kesintisiz devam eder.)
log "Paket listeleri dogrulaniyor (sorunlu/bulunamayan paketler otomatik atlanacak)..."

SANDBOX_DIR="$(mktemp -d)"
trap 'rm -rf "$SANDBOX_DIR"' EXIT
mkdir -p "$SANDBOX_DIR/lists.d" "$SANDBOX_DIR/apt.conf.d" "$SANDBOX_DIR/keyrings"

cp config/archives/kali.key.chroot "$SANDBOX_DIR/keyrings/kali.gpg" 2>/dev/null || true
cat > "$SANDBOX_DIR/sources.list" <<EOF
deb http://deb.debian.org/debian bookworm main contrib non-free non-free-firmware
deb http://security.debian.org/debian-security bookworm-security main contrib non-free non-free-firmware
EOF
if [ -s "$SANDBOX_DIR/keyrings/kali.gpg" ] && gpg --list-packets "$SANDBOX_DIR/keyrings/kali.gpg" >/dev/null 2>&1; then
  echo "deb [signed-by=$SANDBOX_DIR/keyrings/kali.gpg] http://http.kali.org/kali kali-rolling main contrib non-free non-free-firmware" \
    >> "$SANDBOX_DIR/sources.list"
fi

APT_SANDBOX=(apt-get -o Dir::Etc::sourcelist="$SANDBOX_DIR/sources.list" \
  -o Dir::Etc::sourceparts=/dev/null \
  -o Dir::State::status=/var/lib/dpkg/status \
  -o Dir::Cache="$SANDBOX_DIR/cache" \
  -o Dir::State::lists="$SANDBOX_DIR/lists.d" \
  -o Acquire::Retries=3)
mkdir -p "$SANDBOX_DIR/cache/archives/partial"

if "${APT_SANDBOX[@]}" update >>"$LOG_FILE" 2>&1; then
  APT_CACHE_SANDBOX=(apt-cache -o Dir::State::lists="$SANDBOX_DIR/lists.d")
  for LIST_FILE in config/package-lists/*.list.chroot; do
    [ -f "$LIST_FILE" ] || continue
    SKIPPED=0
    TMP_LIST="$(mktemp)"
    while IFS= read -r LINE || [ -n "$LINE" ]; do
      PKG="$(echo "$LINE" | sed 's/#.*//' | xargs)"
      if [ -z "$PKG" ]; then
        echo "$LINE" >> "$TMP_LIST"
        continue
      fi
      if "${APT_CACHE_SANDBOX[@]}" show "$PKG" >/dev/null 2>&1; then
        echo "$LINE" >> "$TMP_LIST"
      else
        log "  UYARI: '$PKG' bulunamadi ($LIST_FILE) -> atlaniyor"
        echo "# AUTO-SKIPPED (bulunamadi, $(date +%Y-%m-%d)): $LINE" >> "$TMP_LIST"
        SKIPPED=$((SKIPPED + 1))
      fi
    done < "$LIST_FILE"
    mv "$TMP_LIST" "$LIST_FILE"
    if [ "$SKIPPED" -gt 0 ]; then
      log "  $LIST_FILE: $SKIPPED paket atlandi (repoda bulunamadi)."
    fi
  done
else
  log "UYARI: Paket dogrulama icin sandbox apt-get update basarisiz oldu, dogrulama atlaniyor (build normal sekilde devam edecek)."
fi
rm -rf "$SANDBOX_DIR"

# 6. Onceki build kalintilarini temizle
log "Onceki build kalintilari temizleniyor (lb clean)..."
lb clean --purge 2>&1 | tee -a "$LOG_FILE" || true

# 7. Derle
log "ISO derleniyor (internet hizina gore 30dk - birkac saat surebilir)..."
if ! lb build 2>&1 | tee -a "$LOG_FILE"; then
  log "!!! lb build basarisiz oldu. Yukaridaki ciktinin sonuna ve $LOG_FILE dosyasina bakin."
  log "!!! 'binary_chroot' asamasindaysa genelde bir paket bulunamiyordur (Adlar guncel mi?)."
  log "!!! 'NO_PUBKEY' hatasi goruyorsaniz bu scripti tekrar calistirin, anahtar yeniden indirilecek."
  exit 1
fi

echo ""
ISO_RESULT="$(ls -- *.iso 2>/dev/null | head -n1 || true)"
if [ -n "$ISO_RESULT" ]; then
  log "=== Derleme basarili: $ISO_RESULT ($(du -h -- "$ISO_RESULT" | cut -f1)) ==="
else
  log "=== Derleme 'basarili' dedi ama ISO bulunamadi. $LOG_FILE dosyasini kontrol edin. ==="
  exit 1
fi
