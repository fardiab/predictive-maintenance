# Predictive Maintenance

Məqsəd hər avadanlıq üçün növbəti 24 saatda nasazlıq riskini hesablamaqdır. Random Forest 100 cihazı riskə görə sıralayır. Gündə iki yoxlama limiti ilə ilkin model 168 haldan 45-ni, xəta və texniki xidmət tarixçəsini nəzərə alan yeni model 122-ni əvvəlcədən seçimə daxil edib. [İnteraktiv hesabatı](backtest.html) endirib brauzerdə açın.

## Sintetik demo

Python 3.9 və ya daha yeni versiya kifayətdir. Layihənin əsas qovluğunda macOS və Linux üçün əmrlər

```bash
PYTHONPATH=src python3 -m predictive_maintenance examples/readings.csv examples/failures.csv --observed-until 2026-01-03T00:00:00Z
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Data

Hər iki CSV-də `machine_id` və UTC offset ilə ISO 8601 formatlı `time` olmalıdır. Sensor sütunları olduğu kimi saxlanır. Hər nasazlıq ayrıca sətirdir. `--observed-until` bütün avadanlıqlar üzrə nasazlıq jurnalının tam olduğu son andır.

| failure_24h | Mənası |
| --- | --- |
| 1 | Ölçmədən sonra ən gec 24 saat ərzində eyni avadanlıqda nasazlıq qeydə alınıb |
| 0 | Tam 24 saat müşahidə olunub və nasazlıq baş verməyib |
| Boş | Müşahidə müddəti çatmır və nasazlıq qeydə alınmayıb. Bu sətir train və evaluation üçün yararsızdır |

## Struktur

- [labels.py](src/predictive_maintenance/labels.py) hər avadanlıq üzrə növbəti hadisəni tapır.
- [__main__.py](src/predictive_maintenance/__main__.py) CLI vasitəsilə CSV oxuyur və nəticəni standart çıxışa yazır.
- [tests](tests) vaxt sərhədlərini və avadanlıqların ayrı hesablanmasını yoxlayır.
- [examples](examples) sintetik sensor ölçmələrini və nasazlıq jurnalını saxlayır.
- `data/raw/` orijinal, `data/processed/` emal edilmiş lokal fayllar üçündür.

## Maintenance Planner

[İnteraktiv demo](planner.html) faylını lokal brauzerdə açın. 1–6 arası gündəlik limit seçin. Hər gün eyni vaxtda vibrasiyası yüksək nasoslar və sabit siyahı üzrə növbəti nasoslar seçilir. Nəticə hər üsulun növbəti 24 saatda nasazlıq qeydə alınan neçə cihazı əvvəlcədən seçdiyini göstərir.

[Planner](src/predictive_maintenance/planner.py) tam müşahidə olunmuş günlərdə eyni cihazları müqayisə edir. Bərabər balda cihaz kodu əsas götürülür. [Demo ölçmələri](examples/fleet.csv) və [nasazlıq jurnalı](examples/fleet_failures.csv) sintetikdir. Vibrasiya (mm/s) bu ssenaridə sadə baseline kimi istifadə olunur. Rəqəmlər real avadanlıqda effektivliyi göstərmir.

HTML faylını yenidən yaratmaq üçün layihənin əsas qovluğunda bu əmri işlədin.

```bash
PYTHONPATH=src python3 app/build_demo.py
```

## Random Forest · 100 cihaz

[İnteraktiv hesabatı](backtest.html) lokal brauzerdə açın. Gündə 1–10 cihaz seçmək olur. Altı nasoslu sintetik demo ayrıca saxlanır.

[Microsoft Azure PdM datasetini](https://www.kaggle.com/datasets/arnabbiswas1/microsoft-azure-predictive-maintenance) ZIP formatında `data/raw/azure.zip` kimi saxlayın. Python 3.11+ ilə layihə qovluğunda işlədin.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-train.txt
export PYTHONPATH=src
python -m predictive_maintenance.benchmark
python app/build_report.py
python -m unittest discover -s tests
```

- **Features** — saat 08:00-da gərginlik, fırlanma sürəti, təzyiq, vibrasiya və bu saat daxil olmaqla əvvəlki 6 və 24 saatın ortalamaları.
- **Target** — növbəti 24 saatda həmin cihazın ən azı bir komponenti sıradan çıxıbsa 1. Bir cihazda eyni pəncərədəki nasazlıqlar bir dəfə sayılır.
- **Train** — 2 yanvar – 29 sentyabr 2015. 27 100 sətirdən 528-i müsbətdir. 30 sentyabrın target pəncərəsi test başlanğıcına çatdığı üçün həmin gün kənarda saxlanır.
- **Test** — 1 oktyabr – 30 dekabr 2015. Son natamam gün çıxarılır. 91 gün ərzində 9 100 cihaz-günü üzrə 168 müsbət hal var.

Yeni model saat 08:00 daxil olmaqla son 24 saatda beş növ xəta üzrə sayları və dörd komponentin hər birinin son xidmətindən keçən saatları da istifadə edir. Əvvəlki xidmət məlum deyilsə, dəyər -1 olur.

Gündə iki cihaz seçəndə yeni Random Forest 168 haldan 122-ni, ilkin Random Forest 45-ni, cari vibrasiya 16-nı, adi növbə 2-ni əhatə edib. Modelin 182 seçimindən 122-si sonradan nasazlıqla üst-üstə düşüb. Eyni test dövrünə əvvəlki modeldə də baxılıb. Nəticəni müstəqil təsdiqləmək üçün yeni dövr lazımdır. Bu, tarixi nümunə üzərində sıralama sınağıdır. Real nasazlıqların qarşısının alınmasını ölçmür. Saatlar mənbədəki kimidir. Nasazlıq vaxtlarının əsasən saat 06:00-da cəmlənməsi nəticələrin başqa iş rejimlərinə tətbiqini məhdudlaşdırır.
