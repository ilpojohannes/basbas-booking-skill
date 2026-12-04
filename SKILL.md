---
name: basbas-booking-public
description: "Use when booking the original BasBas Bistro safely."
version: 1.2.0
---

# Pöytä BasBasiin. Ei taikatemppuja.

Vain alkuperäinen Baskeri & Basso Bistro Tehtaankadun sisäpihalla. Ei Kulmaa, Studiota, jonotuslistaa, puhelua tai muuta ravintolaa ilman erillistä lupaa.
Virallinen sivu https://basbas.fi/bistro/ ja sen varauslinkki. Nykyinen moduuli https://book.tableonline.com/mod_0VWSE3bovStZfY?lang=en .

## Jos käyttäjä haluaa seurata täyttä päivää

Lue [references/watch.md](references/watch.md). Kysy **vain ilmoitus vai erikseen luvallinen automaattinen varaus**, päivät vuosineen ja järjestyksessä, henkilömäärä, tarkat ajat tai hyväksytty aikaväli, aloitus, lopetus ja vähimmäisaika ennen ruokailua. Älä pyydä yhteystietoja pelkkään ilmoitukseen. Kysy allergiat ennen varauslupaa. Kerro, ettei saatavuushavainto todista peruutusta eikä pöytä pysy vapaana.

Seurannassa ei varata varmuuden vuoksi, paranneta nykyistä varausta eikä peruta mitään. Tavallinen tarkistusväli 10–15 minuuttia pienellä satunnaisviiveellä; virheissä harvemmin. Vain yksi sovittu seuranta. Palveluntarjoajan automaatiolupaa tai kiintiötä ei ole varmistettu: tarkista ehdot ennen käyttöä. Kerro ennen lupausta, mistä toimiva ajastus ja yksityinen ilmoitusyhteys tulevat; paketti ei asenna niitä. Ohjelman tuloste ei tarkoita toimitettua viestiä. Älä käynnistä oikeaa seurantaa tai varausta asennuksen/testauksen yhteydessä.

Varaava seuranta käyttää erillisiä tuoreita kirjoitukset estettyjä tarkistuksia jo vapautuneille päiville. Alla oleva vapautumisyön edellisen päivän vaatimus säilyy ennallaan. Tarkat komennot ja hyväksynnän malli ovat seurantaohjeessa.

## 1. Kysy puuttuvat asiat, älä täytä niitä itse

Kysy allergiat, erityisruokavaliot ja muut huomautukset ennen varausvaltuutusta. Tallenna käyttäjän hyväksymä täsmällinen teksti yksityisen konfiguraation `note`-kenttään; ei huomautusta = `""`. Älä jätä allergiaa pois automatisoinnin vuoksi. Huomautus välitetään varauksen mukana ja tarkistetaan palveluntarjoajan read-backista. Tämä ei takaa ravintolan mahdollisuutta toteuttaa pyyntöä tai allergeeniturvallisuutta.

- Ruokailupäivä **vuosineen** tai paremmuusjärjestykseen laitetut vaihtoehtoiset päivät. Tarkista päivämäärän viikonpäivä ohjelmallisesti ja kerro ristiriidasta. Älä muuta päivää hiljaa.
- Henkilömäärä. Tarkista nykyisestä live-käyttöliittymästä tuettu määrä (v1 hyväksyy 1–7, ei tarkoita että pöytiä löytyy).
- Ovatko kellonajat **täsmällinen paremmuusjärjestys** (esim. 18, 19, 17) vai **jatkuva aikaväli**, jonka sisällä muita aloitusaikoja saa valita? Diskreettiin listaan ei saa keksiä väliaikoja. Aikavälille kysy ihanneaika ja tasatilanteen järjestys; muodosta vasta sitten eksplisiittinen `slot_preferences`.
- Erityisruokavaliot, allergiat ja huomautus, myös vastaus ”ei”. Enintään 2000 UTF-16-koodiyksikköä; pelkkä tyhjä tila ei kelpaa. Tekstiä ei lyhennetä, siistitä tai kirjata lokeihin. Jos palvelu muuttaa tekstiä, kirjoitus estetään eikä allergiaa poisteta.
- Varaajan yhteystiedot paikallisesta käyttäjän hyväksymästä lähteestä. Ei salasanoja tai yhteystietoja chattiin. Erillinen omistettu 0600 JSON, ei agentin globaalia ympäristöä.

Kysy erillisenä, vapaaehtoisena asiana täsmälleen:
> Haluatko, että tarkistan varausvahvistuksen myös sähköpostistasi, jos sähköpostiyhteys on käytettävissä?

Sähköposti ei ole edellytys varaukselle. `email_check_opt_in=false` oletuksena. Myöntävä vastaus koskee vain tämän varauksen vahvistusviestiä; ei yleistä postilaatikon tutkimista. Selvitä käytössä oleva sähköpostityökalu ja sen käyttöoikeudet, älä pyydä salasanaa chattiin. Paketissa ei ole sähköpostiasiakasta. Sähköpostin tarkistuslupa ei ole markkinointilupa.

## 2. Selvitä kyvykkyydet ennen lupausta

Lue README ja aja `python scripts/setup_check.py`. Se kokeilee oikeaa paikallista selainta, ei asenna mitään. Puuttuva Playwright/Chromium on este: selitä asennus ja mahdolliset kulut ja pyydä lupa, älä asenna automaattisesti. Hostin `crontab`/`systemctl`/`hermes` löytyminen ei todista ajastimen toimintaa. Selvitä agentin kestävät ajastustyökalut, niiden tila, aikavyöhyke, aikakatkaisut ja tuloksen palautuskanava. Chat ei herää itsestään. Jos kestävää ajastusta ei ole, sano se ja tarjoa käyttäjän käynnistämää ajoa.

Hermesissä käytä saatavilla olevan cron-työkalun skeemaa, älä arvaa komentoparametreja, chat-ID:tä tai toimituskohdetta. Listaa ennen luontia, päivitä saman tehtävän olemassa oleva ajastus. Luo/muuta vasta käyttäjän hyväksynnällä. Lue ajastus takaisin ja varmista absoluuttinen suoritushetki Helsinki-ajassa, vain yksi kampanja, kertaluonteisuus, sallittu aikaraja ja toimituskohde. `scripts/host_adapter.py` määrittelee testatun neutraalin `capabilities/create_once/read`-sopimuksen; se ei itse koske hostiin.

## 3. Näytä yhteenveto ja hanki ennakkovaltuutus

Yhteenveto: Bistro, tarkat päivät ja niiden järjestys, henkilömäärä, kellonaikojen semantiikka ja järjestys, huomautus, markkinointi pois, hyväksyttävät nykyiset ehdot ja rajatut yritysikkunat Helsinki-ajassa. Erota ruokailupäivä, arvioitu vapautumispäivä ja havaittu vapautumishetki. Tavallinen 30 päivän raja on tarkistettava live-moduulin `last_bookable_date`-arvosta, ei lupaus tulevasta varastosta.

Pyydä yksiselitteinen lupa: ”Saanko varata tämän yhteenvedon mukaisen ensimmäisen sallitun pöydän näissä aikarajoissa ilman uutta kysymystä?” Täsmällinen ennakkovaltuutus riittää vapautumishetkellä. Tallenna hyväksyntä erilliseen 0600 tiedostoon vasta vastauksen jälkeen. Se sisältää kampanjan kaikki kentät, täsmällisen paikan ja live-ehtojen sormenjäljen. Älä luo hyväksyntää mallipohjan `approved=false` vaihtamiseksi omin päin.

Uusi maksu, ennakkomaksu, korttitakuu, no-show/peruutusmaksu, minimikulutus, olennainen ehtomuutos, CAPTCHA tai 3-D Secure: **pysähdy ja pyydä uusi päätös**. V1 ei tue maksuvelvoitteita edes yleisellä varausluvalla. Älä muuta ehtohashia vain saadaksesi testit läpi.

## Ennen varausyötä: valmiuslista

Sano ”valmistelut ovat valmiit” vasta kun **kaikki** on todennettu:

- [ ] Bistro, päivät, henkilömäärä, aikajärjestys ja yritysikkunat sekä täsmällinen huomautus (tai ettei sitä tarvita) on sovittu. Käyttäjän täsmällinen varausvaltuutus on tallennettu tälle kokonaisuudelle ja nykyisille ehdoille.
- [ ] Yhteystietolähde on käyttäjän hyväksymä ja erillinen yksityinen 0600-tiedosto; ympäröivä hakemisto 0700. Ei yhteystietoja chattiin tai ajastimen komentoon.
- [ ] Paikallinen selain toimii. Edellisen päivän `previous-day` on tuottanut tuoreen `compatibility-ready`-tuloksen samalle `scope_hash`-arvolle, `mode=dry-run`; palveluntarjoajan kirjoitukset on estetty ja paikalliset harjoitukset läpäisty. Tarkista myös oikea päivä kohdan 4 mukaan.
- [ ] Käyttäjän hyväksymä kestävä kertaluonteinen ajastus on luettu takaisin käytössä olevasta ajastimesta: täsmälleen sovittu suoritushetki, aikavyöhyke, komento, yksi kampanja ja sallittu aikaraja. Pelkkä työkalun löytyminen ei riitä.
- [ ] Tuloksen yksityinen toimituskohde ja käyttöoikeus on tarkistettu käytössä olevasta viestiyhteydestä. Älä arvaa kohdetta tai päättele toimitusta ajastuksen onnistumisesta.

Puuttuva tai vanhentunut tarkistus tarkoittaa ”valmistelu kesken”, kerro puuttuva kohta. `scripts/host_adapter.py:readiness` tarjoaa testattavan, vain lukevan yhteenvedon: anna `expected_job` (id/at/argv), sama `scope_hash`, `provider_preflight` (tallennettu previous-day-tulos) sekä erikseen todennetut `scope_authorized`, `contacts_private` ja `delivery_verified`. Sovitin lukee ajastuksen itse takaisin. Muut hyväksynnät ovat kutsujan todennuksia, eivät automaattista yhteystietojen tai viestiyhteyden tarkistusta. Paketti ei toteuta ajastinta eikä tulosten lähettäjää.

`preparation-ready` tarkoittaa vain valmisteluja: se ei väitä vapautumatonta pöytää saatavaksi eikä anna kirjoituslupaa (`inventory_verified=false`, `commit_allowed=false`). Vapautumishetkellä tarvitaan vielä tuore `release-rehearsal`, oikea saatavuus ja kaikki runnerin turvaportit. Myöhempi epäonnistuminen mitätöi aiemman valmiuden.

## 4. Turvallinen valmistelu ja ajo

Kopioi esimerkkikonfiguraatio yksityiseen hakemistoon, muuta arvot sovittuun mandaattiin. Tiedostot 0600, hakemistot 0700. Polut ovat käyttäjän valitsemia. Tila on `$BASBAS_STATE_DIR` tai `$XDG_STATE_HOME/basbas-booking-public` (oletus `~/.local/state`). Ei tuotantokampanjoiden tilan lukua tai kopiointia.

1. `python scripts/cli.py validate --config CONFIG`
2. `python -m unittest discover -s tests -v` ja `python tests/browser_flows.py -v`.
3. Päivänä ennen **vapautumista**, ei ruokailua: `python scripts/cli.py previous-day --config CONFIG`. Tämä yhdistää kirjoitukset estetyn live-yhteensopivuustarkistuksen ja paikallisesti interceptoidut success/fallback/pending/canceled-harjoitukset. Vapautumaton tavoite ei ole virhe yhteensopivuustestissä, mutta ei myöskään näyttö tarjolla olevasta pöydästä. Viimeisin epäonnistuminen korvaa aiemman onnistumisen.
4. Vapautumishetkellä `python scripts/cli.py release-rehearsal --config CONFIG`: kaikki palveluntarjoajan kirjoitukset estetty, yhteystietoja ei lueta eikä syötetä. Commit edellyttää alle 5 minuuttia vanhaa `dry-run-ready`-tulosta sekä edellisen päivän `compatibility-ready`-tulosta täsmälleen samalle konfiguraatiolle.
5. Vain hyväksytyssä ikkunassa, oikeilla aiemmilla tuloksilla ja käyttäjän luvalla: `python scripts/runner.py --config CONFIG --mode commit --approval-file APPROVAL --contact-file CONTACT`. **Tätä komentoa ei ajeta asennus- tai jakelutestinä.** Kontaktikenttien täyttäminen voi jo itsessään tehdä varauksen; verkkokirjoitusten portti on siksi käytössä ennen syöttöä. Ehtoruutu pidetään pois päältä, kunnes kontaktien jälkeen paljastuva `textarea#note` on täytetty ja tarkistettu. Ennenaikainen POST estetään pysyvästi paikallisesti ja ajo päättyy ennen kirjoitusta; sitä ei toisteta. Vain hyväksytyn POSTin välitön verkkolähetys luo pysyvän yritysmerkinnän.

Runner käyttää nykyisen UI:n havaittua yhtä POST-sopimusta, ei legacy-API:a. Tuore selain tarkistaa moduulin, ravintolan, Bistro-tervehdyksen, päivän, henkilöt, ajat, ehdot ja rahaehdot uudelleen. Service workerit ja WebSocketit estetään. Markkinointi pysyy pois. Tuntemattomat pyynnöt, lisätuotteet tai vastaustilat pysäyttävät.

V1:n runner käsittelee yhtä päivää per konfiguraatio. Agentti käsittelee hyväksytyt päivät järjestyksessä. Seuraavaan päivään saa edetä vain varmistetusti **ennen kirjoitusta** syntyneestä puuttuvan saatavuuden tuloksesta; ei aikakatkaisun/virheen perusteella. Eri päiville omat konfiguraatiot ja täsmälliset hyväksynnät, mutta **sama `campaign_id` kaikille yhden varausmandaatin vaihtoehtopäiville**. Tämä sitoo yhden atomisen yritysmerkinnän koko mandaattiin: kirjoituksen alettua myös muut päivät lukittuvat. Harjoitustulokset erotellaan kampanjan sisällä päivittäin. Säilytä sama sovittu päivien järjestys ihmisen yhteenvedossa. Ei rinnakkaisia commit-ajoja. Päiväjärjestyksen orkestrointi ei ole automaattinen host-ajastin tässä paketissa.

## 5. Päättele lopputulos varovasti

Ainoa success: exact read-back samasta booking ID:stä, oikeat moduuli- ja ravintola-ID:t, päivä, henkilömäärä ja Helsinki-aika, `reserved`/`confirmed`, `state.current` sama, `ttl=null`, puuttuvat kentät/promootiot täsmälleen tyhjiä, nollamaksut ja ei takuuta. UTC pitää muuntaa Europe/Helsinkiin, ei käyttää aina +02. Tarkista näkyvä vahvistus kun saatavilla; sen puute raportoidaan varoituksena. Vapaaehtoinen sähköposti voi vahvistaa vain tämän varauksen, jos lupa ja yhteys ovat olemassa.

Jos huomautus on annettu, myös `customer.note` pitää palautua täsmälleen hyväksyttynä. Puuttuva tai eri teksti tarkoittaa `submitted-or-ambiguous` ja `note_delivery=unverified`: kerro erikseen, ettei huomautuksen perillemenoa ole varmennettu. Älä varaa uudelleen; selvitä olemassa oleva varaus. Mockin `verified-mock-readback` ei todista tallennusta oikealle palvelimelle.

Pending, canceled tai epäselvä vastaus ei ole onnistuminen. Kun kirjoitus on alkanut, yritys on pysyvästi terminaalinen, myös verkkovirheessä. Älä poista merkintää, varaa vaihtoehtoa tai yritä uudelleen. Sovita olemassa oleva varaus vain tarkalla read-backilla tai käyttäjän sallimalla vahvistusviestillä. Älä peru tai tee siivouskirjoitusta omin päin.

`python scripts/cli.py report --config CONFIG` tekee rajatun raportin ilman yhteystietoja tai reusable tokeneita. Ilmoita suomeksi täsmällinen päivä, Helsinki-kellonaika, henkilöt ja vahvistettu/epäselvä/estynyt tila; booking ID voidaan kertoa yksityisessä kanavassa, ei julkisessa jakelussa. Älä julkaise tosielämän varausdataa.

Uudelleenyrittämistä vain ennen ensimmäistä kirjoitusta, vain käyttäjän erikseen hyväksymissä `windows`-ikkunoissa. Älä jatka yön yli tai aamulle ilman täsmällistä erillistä lupaa. Teknistä UI-korjausta saa tehdä vain säilyttäen turvaportit ja ajamalla regressiot sekä tuore read-only rehearsal uudelleen. V1 ei sisällä automaattista korjaussupervisoria. Saatavuutta, tarkkaa vapautumisaikaa tai onnistumista ei voi luvata 100 %.
