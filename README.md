# skill-forge

Claude skill'leri için komut satırı aracı: şablondan yeni skill oluşturur, `SKILL.md` dosyasını ve klasörü kurallara göre denetler, skill'i yüklenmeye hazır bir `.skill` arşivine paketler.

Bir skill; `SKILL.md` dosyası (YAML ön bilgisi ve talimatlar) ile isteğe bağlı betikler, başvuru dosyaları ve varlıklardan oluşan bir klasördür. Claude her konuşmada yalnızca `name` ve `description` alanlarını görür, skill'in gövdesini ve diğer dosyaları gerektiğinde okur. Bu yüzden açıklamanın iyi yazılması, gövdenin kısa tutulması ve bağlantı verilen dosyaların gerçekten var olması önemlidir. skill-forge bunları paketlemeden önce yakalar.

## Kurulum

Python 3.10 veya üstü gerekir.

```bash
git clone https://github.com/CumaDogangithub/skill-forge.git
cd skill-forge
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Kurulumdan sonra `skill-forge` komutu kullanılabilir. Kurmadan denemek için `PYTHONPATH=src python -m skill_forge` de çalışır.

## Hızlı başlangıç

```bash
# 1. Şablondan iskelet oluştur
skill-forge new "Fatura Kontrol" --template scripts \
  --description "Faturalardaki tutar ve KDV hesaplarını kontrol eder. Kullanıcı fatura doğrulamak istediğinde kullan."

# 2. SKILL.md içindeki TODO'ları doldur, sonra denetle
skill-forge validate fatura-kontrol

# 3. Paketle
skill-forge package fatura-kontrol -o dist/

# 4. Paketin içeriğine bak
skill-forge info dist/fatura-kontrol.skill
```

Ad olarak başlık da verilebilir: `"Fatura Kontrol"` → `fatura-kontrol`, `"PDF Özetleyici"` → `pdf-ozetleyici`. Türkçe karakterler sadeleştirilir.

## Komutlar

| Komut | Ne yapar |
|---|---|
| `skill-forge new AD [-t şablon] [-d klasör] [--description metin] [--force]` | Şablondan yeni skill klasörü oluşturur |
| `skill-forge validate YOL... [--strict] [--format text\|json]` | Skill klasörünü, `SKILL.md` dosyasını ya da `.skill` paketini denetler |
| `skill-forge package YOL [-o çıktı] [--force] [--strict]` | Doğrulayıp `.skill` arşivi üretir |
| `skill-forge info YOL [--format text\|json]` | Ad, açıklama, dosyalar ve yaklaşık token sayısını gösterir |
| `skill-forge templates` | Şablonları listeler |

`validate` komutuna içinde `SKILL.md` olmayan bir klasör verilirse alt klasörlerdeki bütün skill'ler denetlenir:

```bash
skill-forge validate skills/ --strict
```

Çıkış kodları: `0` başarılı, `1` doğrulama ya da işlem hatası, `2` hatalı kullanım. `--strict` ile uyarılar da başarısızlık sayılır; CI'da bu şekilde kullanmak önerilir.

## Şablonlar

| Şablon | İçerik |
|---|---|
| `basic` | Yalnızca `SKILL.md` |
| `scripts` | `SKILL.md` ve çalıştırılabilir `scripts/ornek.py` |
| `references` | `SKILL.md` ve gerektiğinde okunacak `references/REFERENCE.md` |
| `full` | Betik, başvuru dosyası ve boş `assets/` klasörü |

Şablonlardaki `TODO` satırları bilerek bırakılır; doldurulana kadar `validate` uyarı (W108) verir.

## Denetim kuralları

Hatalar (E) paketlemeyi durdurur, uyarılar (W) yalnızca `--strict` ile durdurur.

| Kod | Kural |
|---|---|
| E000 / E001 | Klasör ya da `SKILL.md` yok |
| E002 | Ön bilgi yok, kapanmamış ya da geçerli YAML değil |
| E003 / E004 | `name` eksik ya da kurallara uymuyor: küçük harf, rakam, tek tire; en fazla 64 karakter; `claude` ve `anthropic` kelimeleri içeremez |
| E005 | `name` klasör adıyla aynı değil |
| E006 / E007 / E008 | `description` eksik, 1024 karakterden uzun ya da `<` `>` içeriyor |
| E009 | `allowed-tools` metin ya da metin listesi değil |
| E010 | `metadata` sözlük değil |
| E011 | Gövde boş |
| E012 | Gövdedeki göreli bağlantı var olmayan bir dosyaya ya da skill klasörünün dışına gidiyor |
| W101 | Bilinmeyen ön bilgi alanı (izinliler: `name`, `description`, `license`, `allowed-tools`, `metadata`, `compatibility`) |
| W102 | Gövde 500 satırdan uzun; ayrıntıyı ayrı dosyalara taşıyın |
| W103 | Açıklama 40 karakterden kısa; ne yaptığını ve ne zaman kullanılacağını yazın |
| W105 | Bağlantıda mutlak yol ya da ters bölü (`\`) var |
| W106 | 5 MB'tan büyük dosya |
| W107 | Gereksiz dosya ya da klasör (`.DS_Store`, `__pycache__`, `.pyc` …); bunlar pakete alınmaz |
| W108 | Açıklamada ya da gövdede doldurulmamış `TODO` var |

Kod bloklarının içindeki bağlantılar denetlenmez; `http:`, `https:`, `mailto:` bağlantıları ve `#bolum` gibi sayfa içi bağlantılar atlanır.

JSON çıktısı başka araçlara bağlamak için uygundur:

```bash
skill-forge validate skills/ --format json
```

```json
[
  {
    "path": "skills/fatura-kontrol",
    "name": "fatura-kontrol",
    "ok": true,
    "errors": 0,
    "warnings": 1,
    "issues": [
      {"code": "W108", "severity": "warning", "message": "Gövdede doldurulmamış TODO var", "line": 10}
    ],
    "passed": true
  }
]
```

## Paket biçimi

`.skill` dosyası, skill klasörünü kök dizin olarak içeren bir zip arşividir:

```
fatura-kontrol.skill
└── fatura-kontrol/
    ├── SKILL.md
    └── scripts/ornek.py
```

- Dosyalar sıralı eklenir ve tarih bilgisi sabitlenir; aynı içerik her zaman bayt bayt aynı paketi üretir.
- Betiklerin çalıştırma izni korunur.
- `__pycache__`, `.git`, `.venv`, `node_modules`, `.DS_Store`, `*.pyc` ve eski `.skill` dosyaları pakete alınmaz; sembolik bağlantılar atlanır.
- Çıktı yolu verilmezse paket skill klasörünün yanına `<ad>.skill` olarak yazılır. Var olan paketin üzerine yazmak için `--force` gerekir.
- `validate` ve `info` komutları `.skill` dosyasını da kabul eder; paket geçici bir klasöre açılıp yeniden denetlenir. Birden fazla kök klasör, `..` içeren yollar ya da `SKILL.md` olmayan arşivler reddedilir.

## Örnek skill

[examples/csv-ozetleyici](examples/csv-ozetleyici) bütün kurallardan uyarısız geçen tam bir örnektir: CSV dosyalarını sütun sütun özetleyen bir betik, bir başvuru dosyası ve bunları ne zaman kullanacağını anlatan bir `SKILL.md` içerir. CI her çalıştırmada bu örneği `--strict` ile denetleyip paketler.

```bash
skill-forge validate examples --strict
python examples/csv-ozetleyici/scripts/ozet.py veri.csv --ayrac ";"
```

## Python'dan kullanım

```python
from skill_forge.scaffold import create_skill
from skill_forge.validate import validate_skill
from skill_forge.package import build_package

skill = create_skill("rapor-yazici", parent="skills", template="references")
result = validate_skill(skill.path)
for issue in result.issues:
    print(issue)

if result.ok:
    package = build_package(skill.path, output="dist/")
    print(package.path, package.files)
```

## Proje yapısı

```
src/skill_forge/
  frontmatter.py   SKILL.md ön bilgisini okuma ve yazma
  naming.py        ad kuralları ve Türkçe karakter sadeleştirme
  validate.py      denetim kuralları
  templates.py     şablonlar
  scaffold.py      şablondan skill oluşturma
  package.py       .skill paketleme ve paket okuma
  info.py          özet bilgi ve token tahmini
  cli.py           komut satırı
examples/          örnek skill
tests/             pytest testleri
```

## Testler

```bash
pytest -q
```

Testler geçici klasörlerde çalışır, ağ bağlantısı gerektirmez.
