# 🎮 DualShock Pult Yoxlama (PS4 klub)

PlayStation klubu üçün DualShock 4 pultlarını USB / Bluetooth ilə PC-yə qoşub yoxlamaq üçün masaüstü proqram.

## Fayllar

| Fayl | Təsvir |
|------|--------|
| `main.py` | Python masaüstü proqramı (Tkinter + pygame-ce) |
| `requirements.txt` | Lazım olan kitabxana (`pygame-ce`) |
| `android/` | Android tətbiqi (Kotlin + Jetpack Compose) |

## Quraşdırma
```powershell
pip uninstall -y pygame   # köhnə paket qurulubsa (pygame-ce ilə toqquşur)
pip install -r requirements.txt
```

## İşlətmə
```powershell
python main.py
```

## Android tətbiqi

Android versiyası `android/` qovluğundadır. APK-nı GitHub Actions avtomatik qurur:

1. `android/` qovluğunda dəyişiklik `main` budağına push olunanda (və ya **Actions → Android APK → Run workflow** ilə əl ilə) qurulma başlayır.
2. Qurulma bitəndən sonra həmin run-ın səhifəsində **Artifacts → `ds4-yoxlama-apk`** faylını endirin.
3. ZIP faylını açın, `app-debug.apk` faylını telefona köçürüb quraşdırın (tanınmayan mənbələrdən quraşdırmaya icazə vermək lazımdır).

Pultu telefona Bluetooth ilə (PS + Share düymələrini basıb saxlayın) və ya OTG adapterlə USB kabel vasitəsilə qoşun. Vibrasiya və batareyanın avtomatik oxunması üçün Android 12 və daha yeni versiya tövsiyə olunur.

## Xüsusiyyətlər
- Müasir, qaranlıq və animasiyalı interfeys (yan menyu, sürüşən səhifə keçidləri, bildirişlər)
- Pult avtomatik qoşulur (Bluetooth / USB), ayrılanda yenidən tapılır
- Bütün düymələr, D-pad, analoq L2/R2 triqerləri və analoqlar real vaxtda görünür
- Basılan düymənin üstündə **"basıldı"** yazısı
- Raw Data paneli — düymə/axis indeksləri
- **Düymə Xəritəsi** — fərqli pult sxemləri üçün kalibrasiya və xəritə redaktoru (`mapping.json`)
- Geri sayım halqası ilə 16 addımlıq avtomatik test və nəticə cədvəli
- Vibrasiya testi və batareya qeydi
- Nəticəni TXT faylı olaraq yadda saxlama

## Qeyd

PS (Home) düyməsi bəzi sistemlərdə əməliyyat sistemi tərəfindən tutulduğu üçün görünməyə bilər. Bu proqram xətası deyil, sistem məhdudiyyətidir.
