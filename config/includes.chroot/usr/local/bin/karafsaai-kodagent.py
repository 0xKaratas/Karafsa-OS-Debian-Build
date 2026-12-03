#!/usr/bin/env python3
"""
KarafsaAI Kod Ajani

Genel amacli kodlama/otomasyon gorevlerini (ör. "terminalde bir yilan oyunu yap")
yerel bir Ollama modeline yazdirir, izole bir gecici dizinde calistirir, hata
alirsa modele hatayi geri verip düzelttirir ve en fazla MAX_ATTEMPTS kez dener.

Bu, guvenlik_terminali / karafsaai (recon-exploit) aracindan tamamen AYRI bir
katmandir: burada hedef tarama, exploit veya payload uretimi YOKTUR, dolayisiyla
o araclardaki "y" onay adimi burada gecerli degildir. Yine de temel bir zarar
onleme filtresi (DANGEROUS_PATTERNS) uygulanir; sistem genelini etkileyebilecek
komutlar calistirilmadan once reddedilir.
"""
import json
import os
import re
import subprocess
import sys
import urllib.request
import urllib.parse

MODEL = os.environ.get("KARAFSA_MODEL", "qwen2.5:7b")
MAX_ATTEMPTS = 5

# Zaman asimi artik sabit degil - gorevin agirligina gore otomatik ayarlanir.
TIMEOUT_BASE = 20        # basit script (hesap makinesi, kucuk otomasyon vb.)
TIMEOUT_ORTA = 60        # orta (dosya isleme, cok adimli mantik, cok satirli oyun)
TIMEOUT_AGIR = 180       # agir (3D, grafik, pencere/render dongusu olan islerse)

ORTA_HINTS = [
    "csv", "excel", "dosya", "veritabani", "veritabanı", "database",
    "api", "web sitesi", "site yap", "bot", "analiz",
]
AGIR_HINTS = [
    "3d", "3 boyutlu", "opengl", "pygame", "unity", "grafik motoru",
    "oyun motoru", "voxel", "render", "kamera", "fizik motoru",
    "minecraft", "shader", "mesh", "animasyon", "canlandirma",
]
TERMINAL_HINTS = [
    "terminal araci", "terminal aracı", "cli", "komut satiri",
    "komut satırı", "konsol araci", "konsol aracı", "komut araci",
    "komut aracı", "shell script", "bash araci", "bash aracı",
    "sistem araci", "sistem aracı", "yonetim araci", "yönetim aracı",
    "izleme araci", "izleme aracı", "monitor", "dosya araci",
    "dosya aracı", "yedekleme araci", "yedekleme aracı", "log araci",
    "log aracı",
]


def is_terminal_tool(gorev: str) -> bool:
    low = gorev.lower()
    return any(h in low for h in TERMINAL_HINTS)


def timeout_for(gorev: str) -> int:
    """Gorev tarifine bakip ne kadar sure taninmasi gerektigine karar verir."""
    low = gorev.lower()
    if any(h in low for h in AGIR_HINTS):
        return TIMEOUT_AGIR
    if any(h in low for h in ORTA_HINTS):
        return TIMEOUT_ORTA
    return TIMEOUT_BASE

# Arastirma gerektiren gorevleri yakalamak icin anahtar kelimeler
RESEARCH_HINTS = [
    "oyun", "game", "arac", "tool", "uygulama", "app", "nasil yapilir",
    "how to", "kutuphane", "library", "api", "framework", "algoritma",
]


def web_search(query, limit=5):
    """DuckDuckGo uzerinden basit web aramasi (karafsaai'deki fonksiyonla ayni mantik)."""
    try:
        q = urllib.parse.quote(query)
        req = urllib.request.Request(
            f"https://html.duckduckgo.com/html/?q={q}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode(errors="ignore")
        results = []
        for m in re.finditer(
            r'result__a[^>]*href="([^"]+)"[^>]*>(.*?)</a>.*?result__snippet[^>]*>(.*?)</a>',
            html, re.DOTALL,
        ):
            url_raw, title, snippet = m.groups()
            u = url_raw
            mm = re.search(r'uddg=([^&]+)', url_raw)
            if mm:
                u = urllib.parse.unquote(mm.group(1))
            title = re.sub(r"<.*?>", "", title).strip()
            snippet = re.sub(r"<.*?>", "", snippet).strip()
            results.append((u, title, snippet))
            if len(results) >= limit:
                break
        return results
    except Exception:
        return []


def needs_research(gorev: str) -> bool:
    low = gorev.lower()
    return any(h in low for h in RESEARCH_HINTS)


def is_heavy(gorev: str) -> bool:
    low = gorev.lower()
    return any(h in low for h in AGIR_HINTS)


# 3D/oyun gorevleri icin modele verilen ornek iskelet (few-shot). Modelin
# sifirdan, hicbir referans olmadan bir 3D sahne kurmaya calismasi yerine,
# calisan bir baslangic noktasindan kendi isteğine gore SEKILLENDIRMESI
# (bloklari, renkleri, hareketi, oyun mantigini degistirmesi/genisletmesi)
# icin var. Python yerine tarayicida calisan Three.js secildi, cunku 7B'lik
# bir model icin gercek bir 3D motoru (OpenGL/Vulkan) Python'da sifirdan
# yazmak pratik olarak imkansiza yakin; Three.js + CDN ile taniyip tekrar
# uretebilecegi cok daha basit, iyi belgelenmis bir kalip.
THREEJS_SKELETON = '''
Asagidaki, temel bir 3D voxel (kup dunyasi) iskeleti. Bunu KOPYALAMA -
kullanicinin istedigi oyuna gore SEKILLENDIR: farkli blok turleri, renkler,
oyun mantigi (envanter, hedef, dusman, puan vb.) ekleyebilir, hareket/kamera
sistemini degistirebilirsin. Onemli olan calisan bir tek-dosya HTML uretmen:

```html
<!DOCTYPE html>
<html><head><meta charset="utf-8">
<style>body{margin:0;overflow:hidden}canvas{display:block}
#info{position:fixed;top:10px;left:10px;color:#fff;font-family:monospace;
background:rgba(0,0,0,.5);padding:8px;z-index:10}</style></head>
<body>
<div id="info">WASD: hareket | Fare: bak (tikla-kilitle) | Sol tik: blok kir | Sag tik: blok koy</div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/128/three.min.js"></script>
<script>
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x87ceeb);
const camera = new THREE.PerspectiveCamera(75, innerWidth/innerHeight, 0.1, 1000);
const renderer = new THREE.WebGLRenderer();
renderer.setSize(innerWidth, innerHeight);
document.body.appendChild(renderer.domElement);
scene.add(new THREE.AmbientLight(0xffffff, 0.6));
const sun = new THREE.DirectionalLight(0xffffff, 0.6); sun.position.set(5,10,5);
scene.add(sun);

const blocks = new Map();
const geo = new THREE.BoxGeometry(1,1,1);
const mat = new THREE.MeshLambertMaterial({color:0x2e8b57});
function key(x,y,z){return x+","+y+","+z;}
function addBlock(x,y,z,color){
  const m = new THREE.Mesh(geo, color?new THREE.MeshLambertMaterial({color}):mat);
  m.position.set(x,y,z); scene.add(m); blocks.set(key(x,y,z), m);
}
for(let x=-8;x<8;x++) for(let z=-8;z<8;z++) addBlock(x,0,z);

camera.position.set(0,3,8);
let yaw=0, pitch=0;
document.body.addEventListener('click', ()=>document.body.requestPointerLock());
document.addEventListener('mousemove', e=>{
  if(document.pointerLockElement){
    yaw -= e.movementX*0.002; pitch -= e.movementY*0.002;
    pitch = Math.max(-1.5, Math.min(1.5, pitch));
  }
});
const keys = {};
addEventListener('keydown', e=>keys[e.key.toLowerCase()]=true);
addEventListener('keyup', e=>keys[e.key.toLowerCase()]=false);

const raycaster = new THREE.Raycaster();
addEventListener('mousedown', e=>{
  raycaster.setFromCamera({x:0,y:0}, camera);
  const hit = raycaster.intersectObjects(scene.children).find(h=>h.object.geometry===geo);
  if(!hit) return;
  if(e.button===0){ scene.remove(hit.object); }
  else if(e.button===2){
    const p = hit.object.position.clone().add(hit.face.normal);
    addBlock(Math.round(p.x), Math.round(p.y), Math.round(p.z), 0x8b5a2b);
  }
});
addEventListener('contextmenu', e=>e.preventDefault());

function animate(){
  requestAnimationFrame(animate);
  const speed = 0.1;
  const dir = new THREE.Vector3(Math.sin(yaw),0,Math.cos(yaw));
  const right = new THREE.Vector3(Math.sin(yaw+Math.PI/2),0,Math.cos(yaw+Math.PI/2));
  if(keys['w']) camera.position.addScaledVector(dir, -speed);
  if(keys['s']) camera.position.addScaledVector(dir, speed);
  if(keys['a']) camera.position.addScaledVector(right, -speed);
  if(keys['d']) camera.position.addScaledVector(right, speed);
  camera.rotation.set(pitch, yaw, 0, 'YXZ');
  renderer.render(scene, camera);
}
animate();
</script></body></html>
```
'''

# Terminal/CLI araclari icin ornek iskelet (few-shot). Amac ayni: modelin
# sifirdan, dagimik bir yapida ("input() ile soru sor, if/else yigini")
# yazmasi yerine, argparse tabanli, alt komutlu, --help destegi olan,
# gercek bir terminal araci gibi HISSETTIREN bir kaliptan kendi isteğine
# gore SEKILLENDIRMESI.
CLI_SKELETON = '''
Asagida, temel bir terminal araci iskeleti (argparse + alt komutlar + renkli
cikti). Bunu KOPYALAMA - kullanicinin istedigi araca gore SEKILLENDIR: farkli
alt komutlar, secenekler (--flag), gercek islevsellik ekle/degistir. Onemli
olan calisan, argparse tabanli, --help ile kendini aciklayan bir arac uretmen:

```python
#!/usr/bin/env python3
import argparse
import sys

RESET = "\\033[0m"
GREEN = "\\033[92m"
RED = "\\033[91m"
YELLOW = "\\033[93m"


def cmd_durum(args):
    print(f"{GREEN}[OK]{RESET} Arac calisiyor. Hedef: {args.hedef or 'belirtilmedi'}")


def cmd_listele(args):
    ornek = ["ogeler burada listelenir"]
    for o in ornek:
        print(f"{YELLOW}-{RESET} {o}")


def main():
    parser = argparse.ArgumentParser(
        description="Ornek terminal araci - kullanicinin istedigine gore degistirilir.",
    )
    sub = parser.add_subparsers(dest="komut", required=True)

    p1 = sub.add_parser("durum", help="Genel durumu goster")
    p1.add_argument("--hedef", help="Isteğe bagli hedef/parametre")
    p1.set_defaults(func=cmd_durum)

    p2 = sub.add_parser("listele", help="Ogeleri listele")
    p2.set_defaults(func=cmd_listele)

    args = parser.parse_args()
    try:
        args.func(args)
    except Exception as e:
        print(f"{RED}[HATA]{RESET} {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
```

Not: eger gorev tek bir basit islev ise (subcommand gerektirmiyorsa), argparse
yine de kullan ama sub-komut yerine dogrudan --flag'lerle calisan basit bir
CLI yeterli - gereksiz karmasiklik ekleme, gorevin buyuklugune gore olcekle.
'''


def research_context(gorev: str) -> str:
    """Gorevle ilgili internetten kisa bir baglam metni toplar."""
    if is_heavy(gorev):
        query = gorev + " three.js javascript ornek kod nasil yapilir"
    elif is_terminal_tool(gorev):
        query = gorev + " python cli argparse ornek kod nasil yapilir"
    else:
        query = gorev + " python nasil yapilir ornek kod"
    results = web_search(query, limit=5)
    if not results:
        return ""
    lines = ["Internetten bulunan ilgili kaynaklar (referans icin, kopyalama, kendi kodunu yaz):"]
    for u, title, snippet in results:
        lines.append(f"- {title}: {snippet}")
    return "\n".join(lines)

DANGEROUS_PATTERNS = [
    r"rm\s+-rf\s+/(?!\S)", r"rm\s+-rf\s+/\*", r"\bmkfs\.", r"\bmkfs\b",
    r"dd\s+if=.*of=/dev/", r":\(\)\{.*\|.*&.*\};", r"\bshutdown\b", r"\breboot\b",
    r">\s*/dev/sd", r"\bsudo\b", r"\bsu\s+-?\s*root\b", r"chmod\s+-R\s+777\s+/",
    r"\bwipefs\b", r"iptables\s+-F", r"/etc/passwd", r"/etc/shadow",
    r"curl.+\|\s*bash", r"wget.+\|\s*sh",
]


def is_dangerous(code: str) -> bool:
    low = code.lower()
    return any(re.search(p, low) for p in DANGEROUS_PATTERNS)


def ollama_chat(messages):
    payload = {"model": MODEL, "messages": messages, "stream": False}
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/chat",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())


def extract_code(text):
    """Yanitin icindeki ilk kod bloguni (```python```, ```bash``` veya ```html```) ayiklar."""
    m = re.search(r"```(python|bash|sh|html)?\s*\n(.*?)```", text, re.DOTALL)
    if m:
        lang = (m.group(1) or "python").lower()
        return lang, m.group(2).strip()
    return "python", text.strip()


def check_html(code):
    """3D/oyun gorevleri Python calistirilmiyor, tarayicida aciliyor - bu
    yuzden gercek hatalar ancak tarayicida cikar. Burada sadece belirgin,
    modelin yarim/bozuk birakmis olabilecegi yapisal sorunlari yakalariz:
    temel etiketlerin varligi ve <script> icindeki suslu parantez dengesi."""
    problems = []
    for tag in ("<html", "<script", "</script>", "</html>"):
        if tag not in code:
            problems.append(f"Eksik/hatali etiket: {tag}")
    scripts = re.findall(r"<script[^>]*>(.*?)</script>", code, re.DOTALL)
    js = "\n".join(s for s in scripts if "src=" not in s)
    if js.count("{") != js.count("}"):
        problems.append("<script> icinde suslu parantezler dengesiz - kod yarim/bozuk olabilir.")
    if js.count("(") != js.count(")"):
        problems.append("<script> icinde parantezler dengesiz - kod yarim/bozuk olabilir.")
    return problems


def run_code(lang, code, workdir, timeout_seconds):
    if lang == "html":
        path = os.path.join(workdir, "oyun.html")
        with open(path, "w") as f:
            f.write(code)
        problems = check_html(code)
        if problems:
            return 1, "", "Yapisal sorunlar bulundu:\n" + "\n".join(problems)
        try:
            subprocess.Popen(["xdg-open", path])
        except FileNotFoundError:
            subprocess.Popen(["firefox-esr", path])
        return 0, f"Tarayicida acildi: {path}\n(Calisirken bir hata gorursen F12 > Console'dan bakabilirsin.)", ""

    if lang in ("bash", "sh"):
        path = os.path.join(workdir, "gorev.sh")
        runner = ["bash", path]
    else:
        path = os.path.join(workdir, "gorev.py")
        runner = ["python3", path]
    with open(path, "w") as f:
        f.write(code)
    try:
        proc = subprocess.run(
            runner, cwd=workdir, capture_output=True, text=True,
            timeout=timeout_seconds,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Zaman asimi (script cok uzun surdu ya da girdi bekliyor olabilir)."


def main():
    if len(sys.argv) < 3:
        print("Kullanim: karafsaai-kodagent.py <gorev> <workdir>")
        return
    gorev = sys.argv[1]
    workdir = sys.argv[2]
    os.makedirs(workdir, exist_ok=True)

    print(f"[KarafsaAI Kod Ajani] Gorev: {gorev}")
    print(f"[KarafsaAI Kod Ajani] Calisma dizini: {workdir}\n")

    timeout_seconds = timeout_for(gorev)
    print(f"[KarafsaAI Kod Ajani] Bu gorev icin zaman siniri: {timeout_seconds} saniye\n")

    heavy = is_heavy(gorev)
    terminal_tool = is_terminal_tool(gorev)

    if heavy:
        system_content = (
            "Sen bir oyun/grafik kodlama asistanisin. Kullanicinin istedigi "
            "3D/gorsel gorevi, tarayicida calisan TEK BIR HTML dosyasi "
            "(Three.js kullanarak) olarak yaz. Sadece tek bir kod blogu "
            "don (```html ... ```). Asagida sana calisan bir baslangic "
            "iskeleti veriliyor - onu birebir kopyalama, kullanicinin TAM "
            "OLARAK ne istedigine gore SEKILLENDIR (yeni blok/nesne turleri, "
            "renkler, oyun mantigi, hedefler, kontroller ekle/degistir). "
            "Onemli olan senin o anki isteğe gore GERCEKTEN YENIDEN YAZMAN, "
            "sadece iskeleti degistirmeden kopyalaman degil.\n\n"
            + THREEJS_SKELETON
        )
    elif terminal_tool:
        system_content = (
            "Sen bir terminal/CLI arac gelistirme asistanisin. Kullanicinin "
            "istedigi terminal aracini, argparse tabanli, --help destekli, "
            "gercek bir komut satiri araci gibi hissettiren TEK BIR Python "
            "script'i olarak yaz. Sadece tek bir kod blogu don "
            "(```python ... ```). Script otomatik/demo modda calisabilmeli "
            "(interaktif input() kullanma), ama gercek argparse argumanlarini "
            "(--flag, alt komutlar) destekleyebilir. Asagida sana bir "
            "baslangic iskeleti veriliyor - onu birebir kopyalama, "
            "kullanicinin TAM OLARAK ne istedigine gore SEKILLENDIR (farkli "
            "alt komutlar, gercek islevsellik, kullanicinin istedigi ozel "
            "mantik). Basit bir gorevse gereksiz karmasiklik ekleme, "
            "gorevin buyuklugune gore olcekle.\n\n"
            + CLI_SKELETON
        )
    else:
        system_content = (
            "Sen bir kodlama asistanisin. Kullanicinin istedigi gorevi tek bir "
            "Python (veya gerekiyorsa bash) script'i olarak yaz. Sadece tek bir "
            "kod blogu don (```python ... ```). Script calistirilabilir ve "
            "bagimsiz olmali, disaridan girdi beklememeli (interaktif input() "
            "kullanma, otomatik/demo modda calissin)."
        )

    if needs_research(gorev):
        print("[KarafsaAI Kod Ajani] Konuyla ilgili internetten arastiriliyor...")
        ctx = research_context(gorev)
        if ctx:
            print(ctx + "\n")
            system_content += "\n\n" + ctx

    messages = [
        {"role": "system", "content": system_content},
        {"role": "user", "content": gorev},
    ]

    max_attempts = 8 if heavy else MAX_ATTEMPTS

    for attempt in range(1, max_attempts + 1):
        print(f"--- Deneme {attempt}/{max_attempts} ---")
        try:
            resp = ollama_chat(messages)
        except Exception as e:
            print(f"Ollama'ya ulasilamadi: {e}")
            print("Ollama'nin calistigindan emin ol: `ollama serve` ve modelin indirili oldugundan: "
                  f"`ollama pull {MODEL}`")
            return

        content = resp.get("message", {}).get("content", "")
        lang, code = extract_code(content)

        if is_dangerous(code):
            print("Uretilen kod potansiyel olarak yikici bir komut icerdigi icin calistirilmadi.")
            messages.append({"role": "assistant", "content": content})
            messages.append({"role": "user", "content": (
                "Bu kod sistem genelini etkileyebilecek tehlikeli bir komut "
                "iceriyordu (ör. rm -rf /, sudo, dd, mkfs vb.). Ayni gorevi, "
                "sadece bu calisma dizini icinde kalan, sistem genelini "
                "etkilemeyen bir sekilde tekrar yaz."
            )})
            continue

        rc, out, err = run_code(lang, code, workdir, timeout_seconds)
        if rc == 0:
            print("\n[Basarili]\n")
            if out:
                print(out)
            print(f"\nDosya: {workdir}")
            return

        print(f"[Hata - cikis kodu {rc}]")
        if out:
            print(out)
        if err:
            print(err)

        if attempt == max_attempts:
            print("\nMaksimum deneme sayisina ulasildi, gorev tamamlanamadi.")
            print(f"Son kod ve hata icin: {workdir}")
            return

        messages.append({"role": "assistant", "content": content})
        messages.append({"role": "user", "content": (
            f"Script calistirildiginda su hatayi verdi, lutfen duzelt ve "
            f"tekrar tam kod olarak don:\n\n{err or out}"
        )})

    input("\nEnter'a bas kapatmak icin...")


if __name__ == "__main__":
    main()
