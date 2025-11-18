# Az Ortholog Finder Tool v2 pipeline — lépésről lépésre

## Bemenet (amit a felhasználó megad)
- **Fajok** (2-10 modellorganizmus, pl. S.cerevisiae, H.sapiens, S.pombe)
- **GO term-ek** (pl. `GO:0008361` = cell size regulation) VAGY **preset** (pl. "Autophagy")
- **Stringency level** (2-5) — milyen szigorú szűrőt alkalmazzon
- **Hit threshold** — min. hány fajban legyen GO-annotált protein

---

## 1. lépés: GO term feloldás
- Ha preset-et választottak → betölti a preset-hez tartozó GO term listát az adatbázisból
- Ha kézzel adtak GO ID-kat → azokat használja

## 2. lépés: Seed proteinek keresése
A GO termekhez tartozó proteineket keresi **két stratégiával**:

1. **Lokális DB** (gyors): A legacy import-ból származó `go_annotations` tábla — ha van találat, azt használja
2. **QuickGO API** (live): Ha lokálisan nincs, minden GO term + faj kombinációra lekérdezi a QuickGO-t (EBI), majd **cross-reference** — csak azokat tartja meg, amik a mi protein DB-nkben is megvannak (25K protein, legacy importból)

**Eredmény:** `{faj_kód: [UniProt accession-ök]}` — pl. `{sc: [P24279, P06169, ...], hs: [Q13315, ...]}`.

## 3. lépés: Ortholog csoportok építése
Minden seed proteinhez megkeresi az ortológjait a **legacy adatbázisból** (71K ortológ pár, az ALL_ortholog_dbs_merged.csv-ből):

- Veszi a seed proteint (pl. CDK1/P24279 élesztőben)
- Megkeresi az összes ortológ párját a kiválasztott fajokban
- Egy **csoport** = a seed protein + összes ortológja minden fajban
- Deduplikáció: ha két seed protein ugyanazt a csoportot hozná létre, csak egyszer szerepel

**Eredmény:** pl. 130 egyedi ortholog csoport, mindegyikben `{sc: [P24279], hs: [P06493], sp: [P04551], ...}`

## 3b. lépés: OMA élő gazdagítás
Ha egy csoportból hiányzik egy kiválasztott faj (pl. a legacy DB-ben nem volt ortológ X.tropicalis-ra):
- Az OMA Browser API-ból lekéri az 1:1 ortológokat
- Ha talál a hiányzó fajban → hozzáadja a csoporthoz

## 4. lépés: Pathway annotáció gazdagítás
Minden csoport proteinjeihez betölti a **KEGG és Reactome pathway adatokat** a lokális DB-ből (83K pathway membership rekord).

## 5. lépés: Stringency szűrők (a régi Lekeres osztály logikája)

| Level | Feltétel | Mit szűr |
|-------|----------|----------|
| **2** | A csoport **MINDEN** kiválasztott fajban tartalmaz proteint | Gyenge ortológ csoportok |
| **3** | Van pathway annotáció (KEGG vagy Reactome) | Funkcionálisan nem jellemzett csoportok |
| **4** | Legalább egy protein megjelenik **publikált screen** listákon | Kísérleti bizonyíték nélküliek |
| **5** | **Konzervált** pathway-ek MINDEN fajban | Csak a legmagabiztosabb csoportok |

## 6. lépés: H/M arány és Novel Prediction (a PhD kulcs-logikája)

Minden szűrt csoportra kiszámítja a **Hit/Member arányt**:

- **Hit** = a csoport azon proteinje, ami annotálva van a query GO termmel
- **Member** = a csoport összes proteinje abban a fajban
- **H/M arány** = Hit / Member (fajonként)

**Conserved Core:** Ha **minden** kiválasztott fajban van legalább 1 hit → a funkció evolúciósan konzervált ebben a csoportban.

**Novel Prediction:** Ha **pontosan 1 faj** hiányzik (nincs hit), DE:
- Az átlag H/M > **0.79**
- Az össz H/M > **0.49**
→ A tool **prediktálja**, hogy az a faj is rendelkezik ezzel a funkcióval, csak még nincs annotálva. Ez volt a PhD fő eredménye — új sejtméret-szabályozó gének predikciója.

## 7. lépés: Venn diagram + végső output
- **Venn/UpSet data**: 2^n-1 részhalmaz-metszet (melyik faj-kombináció hány csoportot tartalmaz)
- **Rendezés**: Conserved core → Novel prediction → Conservation score szerint csökkenő

---

## Összefoglalva egy mondatban
A tool egy **GO term** alapján megkeresi az annotált proteineket, felépíti az **ortológ csoportjaikat** a kiválasztott fajok között, szűri a megbízhatóságukat (**stringency level**), és a **H/M arány** alapján azonosítja az **evolúciósan konzervált** funkciókat és **prediktálja** az eddig nem annotált fajok funkcióit.

---

## Fő forrásfájlok

| Fájl | Szerep |
|------|--------|
| `backend/app/services/analysis_service.py` | Pipeline orchestrátor (1-7. lépés) |
| `backend/app/services/ortholog_service.py` | Ortológ csoport építés (3. lépés) |
| `backend/app/services/prediction_service.py` | H/M arány + Novel Prediction (6. lépés) |
| `backend/app/services/pathway_service.py` | Pathway gazdagítás + konzervációs szűrő (4-5. lépés) |
| `backend/app/services/venn_service.py` | Venn/UpSet diagram adat (7. lépés) |
| `backend/app/services/network_service.py` | STRING PPI hálózat |
| `backend/app/integrations/quickgo_client.py` | QuickGO API (GO annotációk) |
| `backend/app/integrations/oma_client.py` | OMA API (élő ortológok) |
