# Vapaan pöydän seuranta

Vain alkuperäinen BasBas Bistro. Seuranta havaitsee saatavuuden: se ei tiedä, onko joku perunut. Ei jonotuslistaa, varmuuden vuoksi tehtyjä varauksia, nykyisen varauksen parantamista, muutoksia eikä peruutuksia.

## Sovi ensin

Kysy päivät vuosineen mieluisuusjärjestyksessä, henkilömäärä, tarkat toiveajat järjestyksessä tai hyväksytty aikaväli, seurannan alku ja loppu sekä kuinka paljon ennen ruokailua pöytä saa löytyä. Aikavälille sovi ihanneaika ja järjestys; tallenna vasta sitten kaikki sallitut aloitusajat järjestyksessä `slot_preferences`-listaan. Älä keksi väliaikoja täsmälliseen listaan. Kysy, onko käyttäjällä jo varaus: älä käynnistä seurantaa sen parantamiseksi. Varmista allergiat ja täsmällinen huomautus myös automaattista varausta varten. Vain ilmoitusta varten ei tarvita yhteystietoja.

Valitse erikseen:
- `notify-only`: havainto tulostetaan ohjelman tulokseen. Ei varausta eikä yhteystietojen lukua.
- `auto-book`: pyydä täsmällinen lupa ensimmäiseen sovittuun pöytään ilman uutta kysymystä. Lupa sitoo koko seuranta-asetuksen, nykyiset ehdot jokaiselle päivälle sekä huomautuksen. Rakentamis- tai asennuslupa ei ole varauslupa.

Selvitä ennen lupausta, pysyykö käyttäjän käynnistämä ohjelma toiminnassa ja mihin ilmoitus toimitetaan. Paketissa ei ole viestipalvelua, sähköpostiasiakasta, taustapalvelua eikä ajastinta. Mitään ei aktivoida asentamalla.

## Asetukset ja käynnistäminen

Kopioi `templates/watch.example.json` yksityiseen 0700-hakemistoon, tiedosto 0600. Vaihda kaikki päivät ja aikarajat sovittuihin. Esimerkki on kuvitteellinen ja vanhenee. Säilytä myös hyväksyntä, yhteystiedot ja `BASBAS_STATE_DIR` repositorion ulkopuolella. Älä kopioi yksityisen tuotantokampanjan tilaa. Käytä samaa tilahakemistoa uudelleenkäynnistyksissä.

`campaigns` sisältää 1–7 päivän tavalliset asetukset paremmuusjärjestyksessä: sama `campaign_id`, henkilömäärä ja huomautus kaikille. Päiväjärjestys voittaa kellonaikajärjestyksen. Jokaisen päivän `windows` kattaa seurannan alku–loppurajan; `release_at` on alkuperäinen vapautuminen, ei ruokailu eikä seurannan alku. Seuranta alkaa vasta vapautumisen jälkeen, ja live-kalenterin on sallittava päivä. Kaikilla ajoilla sama alkuperäisen Bistron tunnistus ja ei-maksuja-raja.

```sh
python scripts/watch.py validate --config PRIVATE_WATCH
# Seuraavat komennot käynnistävät oikeita lukutarkistuksia: vain erillisellä käyttöluvalla.
python scripts/watch.py tick --config PRIVATE_WATCH
python scripts/watch.py run --config PRIVATE_WATCH
python scripts/watch.py stop --config PRIVATE_WATCH
```

`tick` tekee enintään yhden tarkistuskierroksen. `run` on oma rajattu etualan odotussilmukka; hostin on pidettävä prosessi elossa. Se ei asenna eikä aktivoi mitään. `stop` lopettaa seuraavan kierroksen; jo käynnissä oleva kierros/varaus voi päättyä ennen kuin pysäytys saa lukon. Samassa tilahakemistossa sallitaan vain yksi aktiivinen seuranta. Älä kierrä rajaa eri tilahakemistoilla tai rinnakkaisilla hosteilla.

Varaava ajo tarvitsee lisäksi `--approval-file PRIVATE_APPROVAL --contact-file PRIVATE_CONTACT`. Hyväksynnän pohja on `watch-approval.example.json`: sen `watch` on täsmälleen käynnistettävä asetus (`mode=auto-book`), `approved=true` vasta käyttäjän täsmällisen luvan jälkeen ja `terms_fingerprints` sisältää tuoreet oikeiden ehtojen sormenjäljet päivittäin. Testiehtojen sormenjäljet eivät kelpaa oikeaksi hyväksynnäksi. Tiedostoa ei luoda eikä hyväksyntää päätellä automaattisesti. Yhteystietojen sopimus on sama kuin tavallisessa runnerissa.

## Turvarajat

Lukukierros käyttää kirjoitukset estävää selainajuria: ei yhteystietoja, POSTia eikä holdia. Tavallinen tarkistusväli on valittu 600–900 sekuntia + 0–60 sekunnin satunnaisviive. Virheissä väli kaksinkertaistuu enintään 64-kertaiseksi, ja palvelimen `Retry-After` voi pidentää sitä edelleen (sekunnit tai HTTP-päivä). Viive säilyy uudelleenkäynnistyksessä; ennen lukua tallennetaan myös kaatumisviive. Yksi kierros voi lukea useita hyväksyttyjä päiviä ja selaimen tarvitsemia kalenteritietoja. Tämä ei ole palveluntarjoajan hyväksymä pyyntökiintiö eikä lupaus automaation sallittavuudesta. Ei estoja kiertäviä reittejä; tuntemattomat ehdot, rahaehdot tai pysyvä palveluvirhe pysäyttävät.

Saatavuuden löydyttyä varaava tila tekee ensin paikalliset onnistumis-/pending-/canceled-harjoitukset, kirjoitukset estetyn yhteensopivuustarkistuksen ja erillisen tuoreen kirjoitukset estetyn saatavuusharjoituksen. Molemmat sidotaan koko seurannan ja päivän asetusten sormenjälkiin, ikä enintään viisi minuuttia. Epäonnistuminen, myös selaimen käynnistymisvirhe, mitätöi aiemman valmiuden. Nämä ovat erilliset `watch-compatibility` ja `watch-rehearsal`: tavallinen vapautumishetken `previous-day`/`release-rehearsal`-polku ei muutu.

Ennen varaajalle luovutusta tallennetaan pysyvä `booking-started`. Sen jälkeen mikä tahansa epäselvyys, keskeytys tai kaatuminen päättää seurannan: ei toista yritystä. Nykyinen runner tarkistaa luvan, ehdot, huomautuksen, vähimmäisennakkoajan, viimeisen takarajan sekä yhden atomisen POST-yrityksen ennen lähetystä. Vahvistus perustuu täsmälliseen palvelimen read-backiin. Myös aiempi saman kampanjan yritys pysäyttää seurannan. Tila päättyy lisäksi takarajaan, liian lyhyeen ennakkoaikaan tai käyttäjän pysäytykseen. Älä poista yritysmerkintöjä.

## Ilmoitusliitäntä

CLI palauttaa JSONin `events`-listaan vain uuden päivän ja kellonajan ensimmäisen havainnon. Sama havainto ei ilmoitu uudestaan edes katoamisen, palaamisen tai uudelleenkäynnistyksen jälkeen. Viestissä sanotaan ”pöytä oli saatavilla tarkistushetkellä”, ei ”peruutus varmistettu”. Pöytä voi kadota ennen varausta.

Tämä on **enintään kerran tehtävä luovutus**, ei toimituskuittaus: havainto merkitään nähdyksi ennen tulostusta, joten prosessin kaatuminen tai kadonnut stdout voi hukata ilmoituksen. Hostin pitää ottaa tulos talteen yksityisesti; paketti ei lupaa luotettavaa viestijonoa. `scripts/watch_delivery.py:deliver` tarjoaa erikseen testatun sopimuksen: hyväksytty yksityinen kohde tarkistetaan, hostin `send_once` käyttää pysyvää `event_id`-duplikaattiestoa ja `read` vahvistaa täsmälleen saman toimituksen. Epäselvä kuittaus ei ole toimitettu. Konkreettinen viestityökalu ja tarvittava pysyvä tulostalteenotto on toteutettava ja varmennettava hostissa ennen automaattisten ilmoitusten lupaamista. Älä kirjaa yhteystietoja tai huomautusta.

## Julkinen palveluntarjoajatieto

Tarkistuksessa alkuperäisen Bistron [virallinen sivu](https://basbas.fi/bistro/) kertoo 1–7 hengen onlinevarauksista 30 vuorokautta eteenpäin ja saman viikon puhelintiedusteluista. Se ei julkaise automaattisen seurannan pyyntökiintiötä. [TableOnlinen käyttöehdot](https://www.tableonline.fi/en/terms) löytyivät julkisesta hausta, mutta sivun suora nouto epäonnistui; automaation sallittavuutta tai lukurajaa ei saatu varmistettua. Tarkista nykyiset ehdot ja tarvittaessa lupa palveluntarjoajalta ennen käyttöä. Tuntematonta rajaa ei tulkita luvaksi.
