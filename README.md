# BasBas-pöytävarausskilli

Pöytä BasBasiin ilman keskiyön päivystystä tai varauskalenterin jatkuvaa päivittämistä.

Skilli antaa agentillesi kaksi tapaa auttaa:

- **Varaa uuden päivän avautuessa:** agentti yrittää sovittuja aikoja mieluisimmasta alkaen.
- **Seuraa vapautuvia pöytiä:** agentti ilmoittaa sopivasta pöydästä tai varaa sen erillisellä ennakkoluvallasi.

## Näin varaus etenee

```mermaid
flowchart TD
    A["Milloin BasBasiin?<br/>Päivät, henkilömäärä ja sopivat ajat"] --> B{"Miten etsitään pöytä?"}
    B --> C["Uusi päivä avautuu<br/>Odota sovittua varaushetkeä"]
    B --> D["Etsi vapautuvia pöytiä<br/>Seuraa sovittuun määräaikaan asti"]
    D --> E{"Sopiva pöytä löytyi"}
    E --> F["Vain ilmoitus<br/>Saat tiedon ja varaat itse"]
    E --> G["Varaa ennakkoluvallani"]
    C --> H["Varaa BasBasista sovituilla tiedoilla<br/>Allergiat ja huomautukset mukaan"]
    G --> H
    H --> I["Tarkista vahvistus ja kerro tulos<br/>Halutessasi myös sähköpostista"]
```

## Esimerkkikeskustelu

*Kuvitteellinen tilanne, ei oikea varaus.*

**Sinä:** Pöytä neljälle BasBas Bistroon 25.11.2026. Mieluiten klo 18, sitten 19 tai 17.

**Agentti:** Onko allergioita, erityisruokavalioita tai muuta kerrottavaa ravintolalle?

**Sinä:** Yksi on kasvissyöjä.

**Agentti:** Lisään huomautuksen ”Yksi on kasvissyöjä.” ja tarkistan sen varauksen vahvistustiedoista.

**Agentti:** Käytetään hyväksymääsi yksityistä yhteystietotiedostoa. Ennen lupapyyntöä tarkistan ehdot ja sovitaan yritysaika sekä minne kerron tuloksen. Kerron myös, jos ajastus ei onnistu.

## Aloita tästä

Anna agentillesi koko tämä paketti ja pyydä sitä lukemaan [SKILL.md](SKILL.md). Se kysyy varaustoiveet ja tarkistaa tarvittavat yhteydet. Pelkkä chat ei herää varaamaan: ajastus pitää järjestää erikseen.

Tarvitaan Python 3.11+, Playwright ja Chromium. Asenna riippuvuudet omaan virtuaaliympäristöön:

```sh
pip install -r requirements.txt
python -m playwright install chromium
python scripts/setup_check.py
```

Harjoittele ilman oikeaa varausta:

```sh
python -m unittest discover -s tests
python tests/browser_flows.py
python scripts/cli.py mock --config templates/campaign.example.json
```

Esimerkit löytyvät [templates](templates/)-kansiosta. Säilytä oikeat yhteystiedot ja hyväksyntä yksityisissä tiedostoissa, ei tässä repositoriossa. Tarkat valmistelu- ja varausohjeet ovat [SKILL.md](SKILL.md):ssä.

## Vapautuvien pöytien seuranta

**Sinä:** Etsi BasBasista pöytä neljälle sovituille päiville klo 18 tai 19. Ilmoita löydöstä, älä varaa. Lopeta seuranta vuorokautta ennen ruokailua.

**Agentti:** Sovitaan tarkat päivät ja seurannan päättymisaika sekä minne ilmoitan löydöstä. Jos haluat minun myös varaavan, pyydän siihen erillisen luvan.

Vahti tarkistaa saatavuuden noin 10–15 minuutin välein ja hidastaa palveluvirheissä. Se ei pidä pöytää sinulle, vaihda nykyistä varaustasi tai peru mitään. Vapaa pöytä voi kadota ennen varaamista, eikä sen vapautumisen syytä välttämättä tiedetä.

[Seurannan käyttöönotto](references/watch.md). Agentin pitää järjestää seurannan käynnissä pysyminen ja ilmoitusten lähetys; paketti ei aktivoi niitä itsestään. Ilmoituksen perillemeno ei ole taattu. Palveluntarjoajan automaatiolupaa tai sallittua tarkistustahtia ei ole varmistettu.

## Rajat

- Vain BasBas Bistro, sovitut päivät ja ajat. Tavallinen varaaja käsittelee yhden päivän kerrallaan; seurannassa on rajattu päivälista.
- Oikea varaus vaatii lupasi. Vapautumisyön ajo tarvitsee edellisen päivän ja varaushetken tarkistukset; jo vapautuneiden päivien seurannalla on omat tuoreet tarkistuksensa.
- Ei tuplavarauksia: epäselvä lähetys selvitetään ennen uutta yritystä.
- Maksuja ja korttitakuita ei tueta.
- Allergia- ja ruokavaliohuomautukset välitetään täsmällisinä (enintään 2000 UTF-16-koodiyksikköä). Jos vahvistustiedoista puuttuu huomautus tai se on muuttunut, tulos jää epäselväksi: ei uutta varausta. Ravintolan mahdollisuutta toteuttaa pyyntöä ei voi luvata.
- Huomautuspolku on testattu oikealla julkisella käyttöliittymällä ja paikallisilla testivastauksilla. Tällä muutoksella ei ole tehty oikeaa varausta tai todennettu huomautuksen tallentumista oikealle palvelimelle.
- Sähköpostivarmistus on vapaaehtoinen ja vaatii agentin oman sähköpostiyhteyden. Osoitteen antaminen varausta varten ei anna postin lukulupaa.
- Harjoituksen onnistuminen ei ole oikea varaus.

Julkaistu [MIT-lisenssillä](LICENSE). [Kolmansien osapuolten oikeudet](LICENSE-NOTE.md).
