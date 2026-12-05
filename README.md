# 🎮 DualShock Pult Yoxlama (PS4 klub)

PlayStation klubu üçün DualShock 4 pultlarını USB / Bluetooth ilə PC-yə qoşub yoxlamaq üçün masaüstü və veb proqram.

## Fayllar

| Fayl | Təsvir |
|------|--------|
| `main.py` | Python masaüstü proqramı (Tkinter + Pygame) |
| `requirements.txt` | Lazım olan kitabxana (`pygame-ce`) |
| `index.html` | Veb versiyası |
| `css/style.css` | Veb stillər |
| `js/script.js` | Veb JavaScript (Gamepad API) |

## Python masaüstü proqramı

### Quraşdırma
```powershell
pip uninstall -y pygame   # köhnə paket qurulubsa (pygame-ce ilə toqquşur)
pip install -r requirements.txt
```

### İşlətmə
```powershell
python main.py
```

### Xüsusiyyətlər
- Pult avtomatik qoşulur (Bluetooth / USB)
- Bütün düymələr, D-pad, L2/R2 triqləri, analog mischələr real vaxtda görünür
- Basılan düymənin üstündə **"basıldı"** yazısı (ağ rəngdə)
- Raw Data paneli — düymə/axis indeksləri
- **Düymə Xəritəsi** — fərqli pult sxemləri üçün kalibrasiya və xəritə redaktoru (`mapping.json`)
- 16 addımlıq avtomatik test və nəticə cədvəli
- Vibration testi və battery qeydi
- Nəticəni TXT faylı olaraq yadda saxlama

## Veb versiyası

`index.html` faylını Chrome / Edge / Firefox brauzerində açın və "Pulta Bağlan" düyməsinə basın.

## Qeyd

PS (Home) düyməsi bəzi sistemlərdə əməliyyat sistemi tərəfindən tutulduğu üçün görünməyə bilər. Bu proqram xətası deyil, sistem məhdudiyyətidir.
