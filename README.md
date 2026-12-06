# 🎮 DualShock Pult Yoxlama (PS4 klub)

PlayStation klubu üçün DualShock 4 pultlarını USB / Bluetooth ilə PC-yə qoşub yoxlamaq üçün masaüstü proqram.

## Fayllar

| Fayl | Təsvir |
|------|--------|
| `main.py` | Python masaüstü proqramı (Tkinter + pygame-ce) |
| `requirements.txt` | Lazım olan kitabxana (`pygame-ce`) |

## Quraşdırma
```powershell
pip uninstall -y pygame   # köhnə paket qurulubsa (pygame-ce ilə toqquşur)
pip install -r requirements.txt
```

## İşlətmə
```powershell
python main.py
```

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
