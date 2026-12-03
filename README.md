# Karafsa OS

**Süleyman tarafından yapılmıştır.**

Debian (bookworm) tabanlı, yetkili/etik güvenlik testi için önceden
yapılandırılmış bir `live-build` projesi. XFCE masaüstü, kırmızı-siyah tema.

## Özellikler

- **Kali + Debian karışımı**: masaüstü ve sistem tabanı saf Debian
  (bookworm), pentest araçları (Metasploit, Wireshark, Burpsuite, Hydra,
  Ghidra, Volatility3 vb.) Kali deposundan APT pinning ile sadece
  gerekli paketler için çekiliyor.
- **KarafsaAI**: panelden tek tıkla açılan, niyeti anlayan yapay zeka
  asistanı — üç ayrı modda çalışır:
  - `recon_baslat`: hedef tarama/pentest zinciri (nmap, whatweb,
    gobuster, enum4linux), exploit adımı her zaman senin `y` onayınla.
  - `kod_calistir`: genel kodlama/otomasyon görevleri — "bana bir
    yılan oyunu yaz" gibi isteklerde gerekirse internetten araştırıp
    (DuckDuckGo), kodu kendi yazıp izole bir dizinde çalıştırır, hata
    alırsa otomatik düzeltip tekrar dener (en fazla 5 deneme).
  - `web_arama`: günlük/genel sorular için arama yapıp cevaplar.
- **Otonom öğrenme**: `--learn` ile internetten kodlama ve pentest
  konularında kendi kendine öğrenir, arka planda düzenli çalışan bir
  servisle (`karafsa-learn.service`) bilgisini güncel tutar.
- **Güvenlik sınırları kod içine gömülü**: tehlikeli komutlar
  (`rm -rf /`, `dd`, `mkfs`, `sudo` vb.) ayardan kapatılamayacak
  şekilde otomatik reddedilir; exploit onayı hiçbir moddan atlanamaz.
- **Özelleştirilmiş görsel kimlik**: kan kırmızısı "K" logosu, özel
  duvar kağıdı, Plymouth açılış animasyonu, Compiz 3D küp efekti,
  kırmızı terminal teması ve MOTD banner'ı.
- **Karafsa Ayarları**: panel ikonu, duvar kağıdı, vurgu rengi ve
  KarafsaAI davranışlarını tek pencereden yönetebileceğin GUI.
- **Telefondan bile derlenebilir**: GitHub Actions ile bulutta ISO
  üretimi, bilgisayar gerekmeden.

## ÖNEMLİ — Önce oku

Bu proje **sadece yasal olarak yetkilendirilmiş** ortamlarda (kendi
laboratuvarın, CTF makineleri, üzerinde yazılı izin aldığın sistemler)
kullanılmak üzere hazırlanmıştır. İçindeki araçlar (Nmap, Metasploit,
Hydra, Aircrack-ng vb.) izinsiz sistemlere karşı kullanıldığında suç
teşkil eder. Bu sistem **otonom saldırı yapmaz** — her araç senin
komutunla, senin kontrolünde çalışır.

## Notlar

İnternet erisimi olmayan bir gelistirme ortaminda gercek ISO burada
uretilemedi, bunun yerine sana **tam bir live-build yapilandirmasi**
hazirlandi. Asagidaki adimlari kendi bilgisayarinda (internet erisimi
olan bir Debian 12 / Ubuntu 22.04+ makine, gercek ya da sanal) veya
GitHub Actions uzerinden calistirarak ISO'yu uretebilirsin.

## Klasör yapısı

```
karafsa-build/
├── auto/config                  # lb config parametreleri
├── build.sh                     # tek komutla derleme scripti
├── config/
│   ├── package-lists/
│   │   ├── desktop.list.chroot        # XFCE masaüstü
│   │   ├── recon.list.chroot          # nmap, wireshark, tcpdump vb.
│   │   ├── webapp.list.chroot         # sqlmap, nikto, burpsuite vb.
│   │   ├── exploitation.list.chroot   # metasploit, hydra, hashcat vb.
│   │   └── forensics-re.list.chroot   # ghidra, radare2, volatility3 vb.
│   ├── archives/
│   │   ├── kali.list.chroot     # Kali deposu (bazı araçlar Debian'da yok)
│   │   └── kali.key.chroot      # build.sh her calistirmada otomatik indirir/dogrular
│   └── includes.chroot/         # hostname, os-release, tema, duvar kağıdı, MOTD
```

## Kurulum adımları (kendi makinende)

1. Bu klasörü internet erişimi olan bir Debian 12 (bookworm) / Ubuntu 22.04+
   makineye kopyala (en az ~20GB boş disk alanı önerilir).

2. Derle:
   ```bash
   cd karafsa-build
   sudo ./build.sh
   ```
   `build.sh` artık şunları otomatik yapıyor: root/disk/internet ön
   kontrolleri, gerekli araçların kurulumu, **Kali GPG anahtarının
   otomatik indirilip doğrulanması** (elle `wget` yapmana gerek yok —
   önceki sürümde build'in "ikide bir" farklı hatalarla durmasının asıl
   sebebi buydu: `kali.key.chroot` gerçek bir anahtar değil yer tutucuydu),
   ve `lb clean && lb build`. Tüm çıktı `karafsa-build-*.log` dosyasına
   da yazılır. Bu işlem internet hızına göre 30 dk - birkaç saat sürebilir.

3. Sonuç: klasörde `karafsa-*.iso` dosyası oluşacak. Bunu USB'ye yazmak için:
   ```bash
   sudo dd if=karafsa-*.iso of=/dev/sdX bs=4M status=progress oflag=sync
   ```
   (`/dev/sdX` yerine gerçek USB aygıtını yaz — dikkatli ol, yanlış disk
   seçersen veri kaybı olur.)

## Build hata ayıklama

- **`NO_PUBKEY` / imza doğrulama hatası**: `sudo ./build.sh` içinde artık
  anahtar otomatik yenileniyor; yine de görürsen `config/archives/kali.key.chroot`
  dosyasını silip scripti tekrar çalıştır.
- **Rastgele/değişken paket hataları**: genelde mirror'dan gelen geçici
  bir kesinti. `auto/config` içine `Acquire::Retries=3` eklendi, ama hâlâ
  olursa scripti tekrar çalıştırmak (apt önbelleği kalır, daha hızlı gider)
  genelde çözer.
- **"disk full" / alan bitti**: `lb clean --purge` ile önceki build
  kalıntılarını temizleyip tekrar dene; en az 20GB boş alan gerekiyor.
- Ayrıntılı log her zaman `karafsa-build-<tarih>.log` dosyasında.
- **"Unable to locate package X" / Bluetooth-firmware postinst hatası**:
  `build.sh` artık `lb build`'den önce tüm paket listelerini gerçek
  arşivlere karşı doğruluyor; bulunamayan paketler otomatik yorum satırına
  çevrilip loglanıyor, build durmuyor. Ayrıca `firmware-realtek-rtl8723cs-bt`
  gibi chroot içinde donanım algılaması olmadığı için hata veren
  Bluetooth/firmware paketleri `config/archives/firmware-fix.pref.chroot`
  içinde pinlenerek engellendi. Benzer bir MediaTek/Broadcom BT paketi
  sorun çıkarırsa aynı dosyaya aynı formatta bir blok ekleyerek çözebilirsin.

## Notlar

- **Metasploit, WPScan, CrackMapExec, Ghidra, Volatility3, Autopsy**
  resmi Debian depolarında yok; bunlar Kali deposundan, APT pinning ile
  (`config/includes.chroot/etc/apt/preferences.d/karafsa-kali-pin`)
  sadece bu belirli paketler için çekiliyor. Sistemin geri kalanı saf
  Debian olarak kalıyor.
- **Burpsuite** paketi bazı Debian sürümlerinde bulunmayabilir; bulunamazsa
  `webapp.list.chroot` dosyasından çıkarıp community sürümünü manuel
  kurman gerekebilir.
- Klavye/dil `tr_TR.UTF-8` ve `tr` klavye düzeni olarak ayarlandı
  (`auto/config` içinde değiştirilebilir).
- Kullanıcı adı: `karafsa` (canlı ortamda otomatik giriş yapılır, kalıcı
  kuruluma root/kullanıcı şifresini kurulum sırasında sen belirlersin).
- Tema: koyu GTK teması + özel kırmızı-siyah duvar kağıdı + kırmızı
  terminal banner'ı (MOTD).

## Yeni eklenenler (v1.1)

- **3D Küp efekti (Compiz)**: Ctrl+Alt+sol tık basılı tutup fareyi sürükleyince
  masaüstü/pencereler bir küpün yüzeylerine sarılıp döner (klasik "Desktop Cube"
  efekti). `compiz`, `compiz-plugins-extra` ile geliyor, varsayılan profil
  `config/includes.chroot/etc/skel/.config/compiz-1/compizconfig/Default.ini`
  içinde. **Not**: Compiz artık aktif geliştirilmiyor; sanal makinede 3D
  hızlandırma (VirtualBox/VMware 3D acceleration) açık olmalı, yoksa küp
  çalışmaz. Gerçek donanımda sorunsuz çalışır.
- **Masaüstü ikonları**: Çöp kutusu, Bilgisayarım (dosya yöneticisi), Tarayıcı,
  Terminal, Root Terminal — hepsi `config/includes.chroot/etc/skel/Desktop/`
  altında `.desktop` dosyaları olarak geliyor.
- **Root Terminal**: `pkexec` ile şifre sorup root yetkili terminal açar
  (gksu/gksudo artık Debian'da yok, bu yüzden pkexec kullanıldı).
- **KarafsaAI** (panelin sağ üstünde, saat/tepsi ikonlarının solunda):
  `/usr/local/bin/karafsaai` — hedef IP/domain sorar, **recon adımlarını
  (nmap, whatweb, gobuster, enum4linux) otomatik zincirler**, bulduğu
  servislere göre **exploit önerileri sunar ama her birini senin `y`
  onayın olmadan asla çalıştırmaz** (nikto, sqlmap, crackmapexec, hydra).
  Bu onay mantığı kod içine gömülü — bir ayardan kapatılamaz. Sadece
  yetkilendirilmiş hedefler (kendi lab/CTF makinen) için kullanılmalıdır.

## Yeni eklenenler (v1.2)

- **Duvar kağıdı sadeleşti**: düz siyah zemin, sadece kırmızı "KARAFSA" yazısı
  (alt başlık kaldırıldı).
- **KarafsaAI artık en sağ üst köşede** (saat/tepsinin bile sağında).
- **Tıklayınca dikdörtgen bir giriş kutusu açılıyor** (`yad` ile,
  `/usr/local/bin/karafsaai-router`). Yazdığın şeye göre otomatik karar
  veriyor:
  - IP/domain içeriyorsa veya "tara", "nmap", "hedef", "pentest", "ctf" gibi
    kelimeler geçiyorsa → KarafsaAI güvenlik terminalini o hedefle açar
    (recon otomatik, exploit yine onaylı).
  - Diğer her şey ("İzmir'e gitmek istiyorum", "şunu almak istiyorum" gibi
    genel istekler) → tarayıcıyı açıp yazdığın şeyi Google'da arar, senin
    yerine arama yapmış olur.
  - **Önemli sınır**: bu hâlâ gerçek bir dil modeli değil, anahtar kelime
    tabanlı bir yönlendirme. "İzmir'e nasıl giderim" gibi karmaşık niyetleri
    gerçek bir LLM kadar anlayamaz — pratikte Google'a sorup sonucu
    getirdiği için çoğu günlük istek için işe yarar, ama bir öncekinde
    konuştuğumuz gibi tam bir yapay zeka deneyimi için buna bir LLM API'si
    (Anthropic/OpenAI) bağlamak gerekir. İstersen bir sonraki adımda bunu
    ekleyebiliriz.

## Telefondan derleme (GitHub Actions)

Bilgisayar olmadan, sadece telefonla ISO'yu buluttaki bir GitHub sunucusunda
derletip sonra bilgisayarına indirebilirsin.

1. **GitHub hesabı aç** (yoksa) — telefon tarayıcısından github.com, ücretsiz.
2. **Yeni repo oluştur**: github.com/new → isim ver (örn. `karafsa-os`) →
   **Private** seçebilirsin → "Create repository".
3. **Dosyaları yükle**: Repo sayfasında "Add file" → "Upload files" →
   bu arşivi açtığın klasördeki TÜM dosya ve klasörleri seç (telefonun dosya
   yöneticisinden `karafsa-build` klasörünü aç, içindekileri seç) → yükle →
   "Commit changes". `.github/workflows/build-iso.yml` dosyasının da
   yüklendiğinden emin ol (gizli `.github` klasörünü bazı dosya yöneticileri
   göstermeyebilir — GitHub'ın mobil web arayüzünde "upload folder" seçeneği
   varsa tüm klasörü tek seferde sürükleyip bırakmak daha güvenli).
4. **Derlemeyi başlat**: Repo → "Actions" sekmesi → soldan
   "Karafsa OS ISO derle" workflow'unu seç → sağda "Run workflow" → "Run
   workflow" butonuna tekrar bas.
5. **Bekle**: Derleme 1-3 saat sürebilir (GitHub'ın ücretsiz sunucusunda).
   Actions sekmesinden ilerlemeyi telefondan takip edebilirsin.
6. **İndir**: Derleme yeşil tik ile bitince, o çalışmanın sayfasında en altta
   "Artifacts" bölümünde `karafsa-os-iso` göreceksin — dokunup indir (bir
   `.zip` iner, içinde `.iso` dosyası vardır).
7. Bu `.zip`'i bilgisayarına aktar (Google Drive, WhatsApp'a kendine gönder,
   kablo vb. neyle rahatsan), aç, ISO'yu çıkar, yukarıdaki "Kurulum adımları"
   bölümündeki gibi USB'ye yaz veya VM'e bağla.

**Not**: GitHub'ın ücretsiz planında aylık sınırlı Actions dakikası var
(public repo'larda sınırsız, private repo'larda ~2000 dk/ay). Bir ISO
derlemesi birkaç yüz dakika sürebileceğinden, birden fazla deneme
yapman gerekirse sınıra dikkat et.

## Genişletme

Yeni bir araç eklemek istersen `config/package-lists/` altına yeni bir
`.list.chroot` dosyası ekleyip paket ismini yazman yeterli — `lb build`
bir sonraki derlemede otomatik dahil eder.
## v1.3 Yenilikler

### KarafsaAI v1.3 (KARAFSA-NET modülü)
- `--learn [konu]` — internetten otonom öğrenme (kodlama + pentest taktikleri, ~26 konu), `/var/lib/karafsa/learned/` altına `.md` olarak kaydeder + `index.md`
- `--ask 'soru'` — internetten araştırıp cevap verir
- `--search 'sorgu'` — DuckDuckGo web araması
- `--cve` — NVD CVE beslemesi
- `--anon` — Tor anonimliği (127.0.0.1:9050) + rastgele User-Agent, iz temizleme
- `--payload LHOST LPORT` — msfvenom + bash reverse shell üretici
- `--fast HEDEF` — nmap hızlı tam port taraması (`-p- --min-rate 3000`)
- Arka plan öğrenme: `karafsa-learn.service` + `.timer` — açılıştan 3 dk sonra ve her 6 saatte bir otomatik çalışır (sen kullanmıyorken bile internetten öğrenir)

### Yeni masaüstü teması (kan kırmızısı "K")
- Üst panelde "karafsa" yazısı kaldırıldı → kan kırmızısı **K** logo butonu (KaraFSA-OS simgesi)
- Yeni duvar kâğıdı: siyah zemin + parlayan kan kırmızısı kan damlalı K
- Kan kırmızısı renk şeması (xsettings) + kırmızı 16 renkli terminal paleti
- Compiz 3D küp tamamen serbest: küpü çevir `<Ctrl+Alt>+sol sürükle`, ok tuşlarıyla döndür, duvar sonsuz sarar
  (v1.4.1: sürüklerken kamera geri çekiliyor — `[rotate] s0_zoom = 0.1` — böylece yukarı/aşağı
  eğerken küpün üst/alt yüzleri de tam görünüyor, sadece ön yüz değil)
- MOTD: blok kırmızı K ASCII logosu

## v1.4 Yenilikler

### Yeni logo/tema
- Panel butonu, masaustu ikonu ve duvar kagidi: kirmizi "K" harfinin tepesinden
  giren gri celik bir kilic (Black Arch tarzi agresif sembol), kolun uzerinde
  carpismis/asinmis gorunum veren ince bir catlak detayi. Uretim script'i:
  `assets/generate_logo.py` (PIL ile, tamamen vektor/kod tabanli, disaridan
  gorsel indirmez). `karafsa-plain.png` adinda yazisiz bir duvar kagidi
  varyanti da uretiyor (Karafsa Ayarlari'ndaki "duz siyah" secenegi bunu kullanir).
- **"I use Karafsa OS btw"**: her yeni terminal acildiginda `fastfetch` ile
  K logosu ve bu sozu gosterir (`/etc/skel/.config/fastfetch/config.jsonc`,
  `/etc/profile.d/99-karafsa-fastfetch.sh`), ayrica SSH/konsol giris banner'inda
  (`/etc/update-motd.d/00-karafsa`) da yer alir.
- **Karafsa Ayarlari** (`karafsa-settings`, masaustunde kisayolu var): tek
  pencereden panel/K butonu ikon boyutu, duvar kagidi, vurgu rengi ve
  KarafsaAI'nin `--learn` zamanlayicisi / varsayilan `--anon` davranisini
  ayarlayan yad tabanli GUI. Secimler `~/.config/karafsa/settings.conf`'a
  yazilir ve `xfconf-query` ile anlik uygulanir.
- **Acilis ekrani (Plymouth)**: `config/includes.chroot/usr/share/plymouth/themes/karafsa/`
  altinda basit bir script temasi - siyah zemin ortasinda K+kilic logosu ve
  altinda ince kirmizi yukleniyor cubugu. `config/hooks/live/0100-karafsa-plymouth.hook.chroot`
  derleme sirasinda bunu varsayilan tema yapar.
- **Isolinux/boot menu splash**: `config/bootloaders/isolinux/splash.png`.

### KarafsaAI Router v2 - genel kodlama araci (kod_calistir)
Router artik Ollama'nin tool-calling ozelligini kullanarak niyeti anahtar
kelimeyle degil, cumlenin anlamiyla ayirt ediyor ve 3 araçtan birini seciyor:

- `recon_baslat` - hedef tarama/pentest (mevcut `karafsaai` script'i; exploit
  adiminda **hala** `y` onayi ister, bu mekanizma **degismedi**).
- `kod_calistir` - **yeni**: "bana terminalde bir yilan oyunu yaz", "şu CSV'yi
  analiz eden script yaz" gibi genel kodlama/otomasyon isteklerinde, model
  kodu yazip `~/karafsa-kod/gorev-XXXX/` altinda izole bir dizinde calistirir;
  hata alirsa hatayi modele geri verip en fazla 5 kez duzeltip tekrar dener.
  Bu, `recon_baslat`'tan tamamen ayri bir katmandir: **saldiri/exploit araci
  degildir**, dolayisiyla onay istemez, ama `rm -rf /`, `dd`, `mkfs`, `sudo`
  gibi sistem genelini etkileyebilecek komut kaliplari calistirilmadan once
  otomatik reddedilir (`karafsaai-kodagent.py` icindeki `DANGEROUS_PATTERNS`).
- `web_arama` - gunluk/genel sorular.

**Kurulum (kendi makinende, ISO'yu calistirdiktan sonra)**:
```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen2.5:7b
ollama serve &   # arka planda calissin
```
Ollama calismiyorsa router otomatik olarak eski anahtar-kelime tabanli
moda (`fallback_route`) duser, hicbir zaman calismaz durumda kalmaz.

**Onemli sinir**: `kod_calistir` genel programlama gorevleri icindir.
Tarama/exploit/payload uretimi hala sadece `recon_baslat` -> `karafsaai`
uzerinden, senin `y` onayinla yapilir; bu iki katman kasitli olarak ayri
tutulmustur ve `kod_calistir` exploit onay mekanizmasini atlamak icin
kullanilamaz (model "bunun yerine tarama yap" gibi bir kodu recon araclarini
dogrudan calistiracak sekilde yazsa bile, bu yalnizca whitelist'teki genel
kutuphaneler/komutlarla sinirlidir; gercek saldiri fonksiyonlari `karafsaai`
script'inin icinde, router'in disinda kalir).
