# Weather Simulator

Weather Simulator ir Streamlit lietotne, kas:
- nolasa laikapstākļu datus no CSV,
- var iegut live datus no Open-Meteo,
- filtrē datus pec pilsētas,
- attēlo temperatūru, mitrumu vai vēja ātrumu grafika,
- aprēķina vidējo vērtību izvelētajam periodam.

## Prasības

- Windows + PowerShell
- Python 3.10+ (ieteicams)

## Projekta palaišana

1. Atver PowerShell un parej uz projekta mapi:

```powershell
cd "c:\Users\viola\OneDrive\Documents\IT kursi\Programmatūras uzturēšana\Weatherapp"
```

2. Izveido virtuālo vidi (ja vel nav):

```powershell
python -m venv .venv
```

3. Aktivizē virtuālo vidi:

```powershell
.\.venv\Scripts\Activate.ps1
```

4. Uzinstalē atkarības:

```powershell
python -m pip install -r requirements.txt
```

5. Palaid lietotni:

```powershell
python -m streamlit run app.py
```

6. Atver parlūkā URL, ko parāda termināls (parasti http://localhost:8501).

## Datu avoti lietotnē

Lietotne atbalsta 2 režīmus:
- CSV file: izmanto weather_data.csv failu.
- Live Open-Meteo: ielādē reālos datus pēc izvēlētas lokācijas vai custom koordinatām.

## Testu palaišana

Palaid visus testus:

```powershell
python -m pytest tests.py -q
```

## Biežākas problēmas

1. Kļūda No module named streamlit
- Tu, visticamak, neesi aktivizējusi virtualo vidi.
- Risinājums: aktivizē .venv un pārinstalē atkarības.

2. Port is already in use
- Palaid ar citu portu:

```powershell
python -m streamlit run app.py --server.port 8510
```

3. Live dati neieladējas
- Pārbaudi interneta savienojumu.
- Pārbaudi, vai koordināti ir pareizi.

## Noderīgas komandas

Apturēt Streamlit serveri:
- nospied Ctrl + C terminālī, kur serveris darbojas.

Iziet no virtualas vides:

```powershell
deactivate
```

Atgriezties virtualajā vidē:

```powershell
.\.venv\Scripts\Activate.ps1
```
