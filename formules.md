Gebaseerd op **Bronnen:**
- **ERP1**: EnOcean Radio Protocol 1, V1.2 (9 november 2020) [EnOceanRadioProtocol1.pdf](https://www.enocean.com/wp-content/uploads/Knowledge-Base/EnOceanRadioProtocol1.pdf)
- **ERP2**: EnOcean Radio Protocol 2, V1.3 (31 juli 2020) [EnOceanRadioProtocol2.pdf](https://www.enocean.com/wp-content/uploads/Knowledge-Base/EnOceanRadioProtocol2.pdf)
- **PTM 535 manual**: PTM 535 / PTM 535U / PTM 535J User Manual, v1.6 (april 2021) [PTM 535 user manual](https://www.farnell.com/datasheets/3541724.pdf)
- **ECO 200 datasheet**: Energy Harvester ECO 200, juni 2021 [ECO 200 data sheet](https://www.farnell.com/datasheets/3775943.pdf)
- **Callebaut**: Callebaut & Van der Perre, *Characterization of LoRa Point-to-Point Path Loss: Measurement Campaigns and Modeling Considering Censored Data*, IEEE IoT Journal, 2020
- **AN5664**: STMicroelectronics, AN5664 "RSSI and SNR for LoRa modulation on STM32WL5x/Ex microcontrollers", Rev 2 (januari 2025)

**Welke variant gebruikt welk protocol?** PTM 535 (868,3 MHz, ASK) werkt met ERP1. PTM 535U (902,875 MHz) en PTM 535J (928,35 MHz) gebruiken FSK op 125 kbps, wat het frequentiedomein van ERP2 is. Die koppeling PTM 535U/J naar ERP2 is een afleiding uit PTM 535 manual §1.3 en ERP2 §3.1. De manual noemt ERP2 zelf niet.

**Label per formule:** *[bron]* komt letterlijk uit een document, *[afgeleid]* is een eigen berekening uit brongegevens, *[aanname]* is niet in de bronnen te vinden.

---

## 1. Bittijd

**Formule:**

$$T_{bit} = \frac{1}{R}$$

**Termen:**
- $R$: datasnelheid in bit/s (125 kbps voor ERP1 en ERP2)
- $T_{bit}$: duur van één bit in seconden (8 µs bij 125 kbps)

**Betekenis:** De tijd die één bit op de lucht duurt. Alle andere tijden volgen hieruit. Er is geen symbool-spreiding zoals bij LoRa: één bit is één symbool.

**Bron:** *[bron]* ERP1 hoofdstuk 3, tabel fysieke laag (data rate 125 kbps, duration of a bit 7,5 / 8 / 8,5 µs); ERP2 §3.1 (data rate 125 kbps).

---

## 2. Aantal bytes van een ERP1-subtelegram

**Formule:**

$$N_{bytes,1} = 1 + N_{data} + 4 + 1 + 1 \;(+\,5\ \text{bij encapsulation})$$

**Termen:**
- $1$: RORG, het telegramtype (bv. 0xF6 RPS, 0xD5 1BS, 0xA5 4BS)
- $N_{data}$: DATA in bytes (1 voor RPS en 1BS, 4 voor 4BS)
- $4$: TXID, het 32-bit zender-ID
- $1$: STATUS (repeater-niveau en soort hash)
- $1$: HASH (8-bit som of 8-bit CRC)
- $+5$: bij adressering komt 0xA6 (1 byte) en DESTID (4 bytes) erbij
- $N_{bytes,1}$: totale lengte, maximaal 21 bytes

**Betekenis:** De lengte wordt niet verzonden, de ontvanger telt de bytes tot het end-of-frame. Een RPS-telegram (knop) is dus 8 bytes op de lucht.

**Let op:** de PTM 535 manual noemt een "7 byte RPS telegram" (RORG + DATA + EURID + STATUS) en ERP1 figuur 1 telt de HASH er nog bij. Welke van de twee op de lucht gebruikt wordt, is niet expliciet beschreven. Hier is figuur 1 van ERP1 gevolgd.

**Bron:** *[bron]* ERP1 §2 (figuur 1, maximale lengte 21 bytes) en §5.3.2 (encapsulation, figuur 3); PTM 535 manual §3.1 (RPS 7 bytes).

---

## 3. Aantal bits van een ERP1-frame

**Formule:**

$$N_{bits,1} = N_{pre} + N_{SOF} + 12 \cdot N_{bytes,1}, \quad N_{pre} = 8,\ N_{SOF} = 4$$

**Termen:**
- $N_{pre}$: preamble van 8 bit (10101010)
- $N_{SOF}$: start of frame van 4 bit
- $12$: elke byte wordt 8-naar-12 gecodeerd. Er komen 4 bits bij: 2 inverse bits en 2 sync/EOF-bits die aangeven of er nog een byte volgt
- $N_{bytes,1}$: lengte uit formule 2

**Betekenis:** Het aantal bits dat daadwerkelijk uitgezonden wordt. De 8/12-codering vermindert de gelijkstroomcomponent van het signaal, maar kost 50 % extra bits.

**Bron:** *[bron]* ERP1 §1.7 (8-naar-12 codering), §1.8 (preamble 8 bit), §1.9 (start of frame 4 bit).

---

## 4. Aantal bytes van een ERP2-frame (Data_PL)

**Formule:**

$$N_{bytes,2} = 1 + N_{ID} + N_{data} + 1 \;(+1\ \text{ext. header})\;(+1\ \text{ext. type})\;(+4\ \text{Dest-ID})\;(+N_{opt})$$

**Termen:**
- $1$: header (adrescontrole, extended header ja/nee, telegramtype)
- $N_{ID}$: Originator-ID van 3, 4 of 6 bytes (24, 32 of 48 bit)
- $N_{data}$: Data_DL in bytes
- $1$: CRC (8 bit)
- ext. header, ext. type, Dest-ID en $N_{opt}$: optionele velden, afhankelijk van de header-bits
- $N_{bytes,2}$: lengte van Data_PL, 1 tot 255 bytes

**Betekenis:** ERP2 vervangt het EOF door een lengteveld en comprimeert de header. Bij telegrammen van 6 bytes of minder geldt een vaste structuur zonder CRC (alleen voor speciale berichten zoals acknowledge), die dit model niet dekt.

**Aanname:** voor een RPS-knop is $N_{data} = 1$ gekozen. De ERP2-specificatie en de PTM 535 manual geven geen veldindeling voor de PTM 535U/J-telegrammen. *[aanname]*

**Bron:** *[bron]* ERP2 §4.4 en §4.5 (header, extended header, extended type, Originator-ID, Destination-ID, optional data), §3.2 (minimum 1, maximum 255 bytes).

---

## 5. Aantal bits van een ERP2-frame

**Formule:**

$$N_{bits,2} = 16 + 16 + 8 + 8 \cdot N_{bytes,2}$$

**Termen:**
- $16$: preamble (0xAAAA)
- $16$: sync word (0xA93C)
- $8$: lengteveld
- $8 \cdot N_{bytes,2}$: Data_PL zonder extra codering (NRZ)

**Betekenis:** ERP2 heeft een langere preamble en sync word dan ERP1, maar gebruikt geen 8/12-codering. Voor langere telegrammen is ERP2 dus efficiënter.

**Bron:** *[bron]* ERP2 §3.2 (frame, tabel parameters: preamble 16 bit, sync 16 bit, lengte 1 byte) en §3.1 (coding NRZ).

---

## 6. Duur van één subtelegram (time on air)

**Formule:**

$$T_{sub} = N_{bits} \cdot T_{bit} + T_{extra}$$

**Termen:**
- $N_{bits}$: formule 3 (ERP1) of formule 5 (ERP2)
- $T_{bit}$: formule 1
- $T_{extra}$: optionele extra zendtijd. ERP1: pre-preamble emission van 8 tot 48 µs voor de preamble. ERP2: PA ramp-on en ramp-off van elk maximaal 40 µs
- $T_{sub}$: zendtijd van één subtelegram in seconden

**Betekenis:** Hoe lang de zender voor één subtelegram aanstaat. Voorbeeld ERP1 met RPS: $108 \cdot 8\,\mu s = 864\,\mu s$. De manual geeft "ongeveer 0,7 ms". 7 bytes zonder HASH zou $96 \cdot 8\,\mu s = 768\,\mu s$ geven. De berekening zit dus in de buurt van de manual.

**Bron:** *[bron]* ERP1 hoofdstuk 3 (pre-preamble emission 8 … 48 µs, §1.11); ERP2 §3.1 (PA ramp-on/off time 40 µs); PTM 535 manual §3.5 (subtelegram ongeveer 0,7 ms). Combinatie tot één formule is *[afgeleid]*.

---

## 7. Totale zendtijd en maturity time

**Formule:**

$$T_{tot} = n_{sub} \cdot T_{sub} \le T_{maturity}$$

**Termen:**
- $n_{sub}$: aantal subtelegrammen (ERP1: 3, ERP2: 2 tot 3, PTM 535 secure: 2)
- $T_{maturity}$: maximale TX maturity time: 40 ms (ERP1 en ERP2 op 868 en 902 MHz), 25 ms (ERP2 op 921 en 928 MHz)
- $T_{tot}$: totale zendtijd van één actie (knopdruk) in seconden

**Betekenis:** Een telegram bestaat uit maximaal 3 identieke subtelegrammen. Ze worden binnen de TX maturity time uitgezonden op willekeurige tijdstippen (1 ms-tijdslots), zodat botsingen met andere zenders onwaarschijnlijk zijn. De zender staat bijvoorbeeld $3 \cdot 0{,}864 = 2{,}6$ ms aan binnen een venster van 40 ms. De RX maturity time is 100 ms.

**Redundantie in ERP2:** minstens één herhaling, maximaal twee, met minstens 12 ms tussen eerste en tweede zending. Voor Japan moeten de herhalingen binnen 50 ms klaar zijn.

**Bron:** *[bron]* ERP1 §4.2 (tabel 1, tabel 2); ERP2 §4.2.1 en §4.2.2 (tabel 1 en 3), §5.1 (redundantie), §5.2 en bijlage A.4 (Japan); PTM 535 manual §3.5 (3 subtelegrammen binnen 40 ms, secure: 2 subtelegrammen van ongeveer 1,3 ms).

---

## 8. Data-integriteit (hash en CRC)

**Formules:**

$$H_{som} = \Big(\sum_i b_i\Big) \bmod 256$$

$$CRC = \text{rest van } (x^8 \cdot b(x)) \text{ gedeeld door } G(x) = x^8 + x^2 + x + 1$$

**Termen:**
- $b_i$: de bytes van het subtelegram zonder HASH
- $G(x)$: generatorpolynoom (0x07)
- ERP1: STATUS-bit 27 = 0 betekent 8-bit som, 1 betekent 8-bit CRC
- ERP2: altijd de 8-bit CRC, berekend over elke byte van Data_PL (het lengteveld telt niet mee)

**Betekenis:** De HASH beschermt tegen verzendfouten, niet tegen aanvallen. Een ontvanger negeert een subtelegram met een foute hash. Dit bepaalt of een subtelegram als "ontvangen" geldt, maar heeft geen invloed op de zendtijd (de HASH zit al in de byte-telling).

**Bron:** *[bron]* ERP1 §4.3 (tabel 3, §4.3.2 en §4.3.3); ERP2 §4.6.

---

## 9. Beschikbare energie

**Formule:**

$$E_{beschikbaar} = E_{budget} \cdot \eta$$

**Termen:**
- $E_{budget}$: energie van de harvester per actie. ECO 200: 120 … 210 µJ bij 2 V
- $\eta$: efficiëntie tussen harvester en radiochip (dimensieloos, 0 tot 1)
- $E_{beschikbaar}$: energie voor één transmissie

**Betekenis:** Het totaal beschikbare energie voor één knopdruk. De ECO 200-waarde is al gemeten met de referentieschakeling uit de datasheet, daarom is η standaard 100 %. Een lagere η is nodig bij een andere schakeling.

**Bron:** *[bron]* ECO 200 datasheet (energy output 120 … 210 µJ @ 2 V); PTM 535 manual §1.3 (voeding ECO 200 of gelijkwaardige energiepuls). De vermenigvuldiging met η volgt de code van de LoRa-simulator.

---

## 10. Vermogen voor transmissie

**Formule:**

$$P_{transmissie} = U \cdot I$$

**Termen:**
- $U$: voedingsspanning in V (2 V bij ECO 200)
- $I$: stroom tijdens transmissie in A

**Betekenis:** Elektrisch vermogen tijdens het zenden. De stroom staat in geen enkel PTM 535-document. De standaardwaarde van 30 mA is een *[afgeleide schatting]* zodat drie subtelegrammen in het ECO 200-budget passen (formule 12). Een meting aan de module geeft een betere waarde.

**Bron:** *[afgeleid]* uit ECO 200 datasheet (2 V) en formule 11. Een artikel noemt ongeveer 50 µWs per telegram, [techbriefs](https://www.techbriefs.com/component/content/article/16492-energy-harvesting-wireless-lighting-control-systems), wat dezelfde grootteorde geeft.

---

## 11. Energiekost van de transmissie

**Formules:**

$$E_{sub} = P_{transmissie} \cdot T_{sub}$$

$$E_{kost} = P_{transmissie} \cdot T_{tot} = n_{sub} \cdot E_{sub}$$

**Termen:**
- $E_{sub}$: energie van één subtelegram in J
- $E_{kost}$: totale energie van de transmissie in J

**Betekenis:** Energie is vermogen maal tijd. Voorbeeld met de standaardwaarden (2 V, 30 mA, 864 µs): $E_{sub} = 51{,}8$ µJ en $E_{kost} = 155$ µJ, binnen de 120 … 210 µJ van de ECO 200. Dit klopt met de datasheet-uitspraak dat een actie voor 3 subtelegrammen volstaat.

**Bron:** *[afgeleid]* uit formules 6 en 10; vergelijking met ECO 200 datasheet (genoeg energie voor 3 subtelegrammen met PTM 535 in standaardmodus).

---

## 12. Aantal subtelegrammen binnen het budget

**Formule:**

$$n_{max} = \left\lfloor \frac{E_{beschikbaar}}{E_{sub}} \right\rfloor$$

**Termen:**
- $E_{beschikbaar}$: formule 9
- $E_{sub}$: formule 11

**Betekenis:** Hoeveel subtelegrammen één energiepuls kan betalen. In ERP2 mag de zender bij energiekrapte liever minder redundantie gebruiken dan een lager link budget (voorkeur voor zendvermogen boven redundantie). Een secure PTM 535 aan de ECO 200 zendt altijd 2 subtelegrammen.

**Bron:** *[afgeleid]*; ERP2 §5.1 (voetnoot: link budget heeft voorkeur boven een tweede redundante zending); PTM 535 manual §4.1.

---

## 13. Ontvangen vermogen RSSI (Received Signal Strength Indicator)

**Formule:**

$$P_{rx} = P_{tx} - PL$$

**Termen:**
- $P_{rx}$: ontvangen vermogen in dBm
- $P_{tx}$: zendvermogen in dBm (PTM 535: +5 dBm, PTM 535U: +4 dBm, PTM 535J: 0 dBm)
- $PL$: path loss in dB

**Betekenis:** Het vermogen na path loss, in dBm (decibel ten opzichte van 1 mW).

**Bron:** *[bron]* PTM 535 manual §1.3 (zendvermogen per variant) en §6.1 (maximaal +5 dBm met whip-antenne). ERP1 §1.2 laat tot +14 dBm toe, minimaal 6 dBm moet haalbaar zijn.

---

## 14. Path loss (log-distance model)

**Formule:**

$$PL(d) = PL(d_0) + 10\,n\,\log_{10}\left(\frac{d}{d_0}\right) + \chi_\sigma, \quad d \ge d_0$$

met een correctie voor de frequentie

$$PL(d_0)_f = PL(d_0) + 20\log_{10}\left(\frac{f}{869{,}525\ \text{MHz}}\right)$$

en voor vrije ruimte

$$PL_{FSPL}(d_0) = 20\log_{10}\left(\frac{4\pi\, d_0\, f}{c}\right), \quad n = 2,\ \sigma = 0$$

**Termen:**
- $PL(d_0)$, $n$, $\sigma$: per omgeving uit Tabel 4 van de paper (ML-schatting): stedelijk 74,85 dB / 2,75 / 11,25 dB, kust 43,96 / 3,62 / 27,51, bosrijk 95,52 / 2,03 / 6,87
- $d_0$: referentieafstand, 1 m
- $\chi_\sigma$: shadowing, normaal verdeeld $\mathcal{N}(0,\sigma^2)$ in dB
- $f$: frequentie van de zender (868,3 / 902,875 / 928,35 MHz)
- $c$: lichtsnelheid

**Betekenis:** Het gemiddelde path loss groeit logaritmisch met de afstand, $\chi_\sigma$ is de willekeurige afwijking. De parameters komen uit LoRa-metingen op 869,525 MHz met zender en handheld-ontvanger op 1,5 m hoogte. Voor EnOcean is dat een **aanname**: zelfde 868 MHz-band, maar andere antennes en een andere ontvanger. De frequentiecorrectie is klein (maximaal 0,6 dB voor 928 MHz). De vrije-ruimte-optie is een bovengrens zonder obstakels en geeft bereiken ver boven de 300 m van de manual, omdat reflecties op de grond en de antennes niet meegerekend zijn.

**Bron:** *[bron]* Callebaut & Van der Perre, IEEE IoT Journal, 2020, vergelijking (1) en Tabel 4. Frequentiecorrectie en FSPL: Friis-vergelijking *[afgeleid]*.

---

## 15. Ruisvloer van de ontvanger

**Formule:**

$$N = 10\,\log_{10}(k\,T\cdot 1000) + 10\,\log_{10}(B) + NF$$

**Termen:**
- $N$: ruisvloer in dBm
- $k$: Boltzmann-constante, $T$: temperatuur in K (290 K geeft $-174$ dBm/Hz)
- $B$: ruisbandbreedte van de ontvanger in Hz
- $NF$: noise figure, hier 7 dB aangenomen

**Aannames:** EnOcean geeft geen ontvangerbandbreedte of noise figure. Voor ERP1 (ASK) is $B = 125$ kHz gekozen (gelijk aan de datasnelheid), wat $N = -116$ dBm geeft. Voor ERP2 (FSK, ±62,5 kHz deviatie) is de regel van Carson gebruikt, $B = 2\,(\Delta f + R/2) = 250$ kHz, wat $N = -113$ dBm geeft. $NF = 7$ dB is overgenomen uit de LoRa-simulator. *[aanname]*

**Bron:** *[bron]* AN5664 vergelijking (2) voor de vorm van de formule. Regel van Carson: algemene radiotheorie *[afgeleid]*. Deviatie ±62,5 kHz uit ERP2 §3.1.

---

## 16. Signaal-ruisverhouding (SNR)

**Formules:**

$$SNR = P_{rx} - N$$

$$SNR_{min} = RSS_{min} - N$$

**Termen:**
- $P_{rx}$: formule 13, $N$: formule 15
- $RSS_{min}$: gevoeligheid van de ontvanger, formule 17
- $SNR_{min}$: **impliciete** minimale SNR

**Betekenis:** Met de aannames van formule 15 geeft $RSS_{min} = -93$ dBm een $SNR_{min}$ van ongeveer 23 dB voor ERP1. Dat is hoog ten opzichte van LoRa, dat nog onder de ruisvloer ontvangt (zie de LoRa-simulator). ASK op 125 kbps heeft geen processing gain. Daarom is korte zendtijd per bit de manier waarop EnOcean energie bespaart, niet een lagere ontvangstdrempel. Deze SNR_min is een afleiding, EnOcean specificeert hem niet.

**Bron:** *[afgeleid]* uit ERP1 tabel fysieke laag en formule 15.

---

## 17. Packet error ratio (PER)

**Formule:**

$$PER(d) = \Pr\big(PL_s > PL_{th}\big) = 1 - \Phi\left(\frac{PL_{th} - PL_m(d)}{\sigma}\right)$$

met de path-loss-drempel

$$PL_{th} = P_{tx} - RSS_{min}$$

**Termen:**
- $PL_s$: werkelijk path loss van één subtelegram, $PL_m(d)$: gemiddeld path loss (formule 14 met $\chi_\sigma = 0$)
- $RSS_{min}$: gevoeligheid bij 0,1 % PER, **−93 dBm** (ERP1, meetpakket van 10 bytes)
- $\Phi$: CDF van de standaardnormale verdeling
- $\sigma$: standaardafwijking van de shadowing in dB. Bij $\sigma = 0$ (vrije ruimte) is de PER 0 % tot de drempel en 100 % erboven

**Betekenis:** Een subtelegram gaat verloren als het path loss boven $PL_{th}$ komt. Bij $PL_m(d) = PL_{th}$ is de PER 50 %. Met $P_{tx} = +5$ dBm geeft dat $PL_{th} = 98$ dB. Er geldt $PRR = 1 - PER$.

**Beperkingen:**
- ERP2 specificeert geen gevoeligheid. De ERP1-waarde is overgenomen. *[aanname]*
- De drie subtelegrammen staan binnen 40 ms en zien vrijwel dezelfde shadowing. Ze verbeteren de kans tegen botsingen en interferentie, niet tegen een te groot path loss. De PER hier geldt dus per subtelegram én per telegram.
- Botsingen met andere zenders zijn niet gemodelleerd.

**Bron:** *[bron]* ERP1 §1.3 en tabel fysieke laag (sensitivity −93 dBm bij 0,1 % PER); Callebaut & Van der Perre 2020, vergelijking (6) en sectie V-A voor de vorm van de PER-formule.

---

## 18. Bereik

**Formule:**

$$d_{bereik} = d_0 \cdot 10^{\frac{PL_{th} - m - PL(d_0)}{10\,n}}$$

**Termen:**
- $m$: marge in dB. $m = 0$ geeft de afstand met PER 50 %, $m = \sigma$ de afstand waarbij ongeveer 84 % van de subtelegrammen aankomt
- overige termen: zie formules 14 en 17

**Betekenis:** Het model inverteren naar een afstand. Resultaten voor een PTM 535 (+5 dBm, −93 dBm, 868,3 MHz): stedelijk 7,0 m (50 %) en 2,7 m (84 %), kust 31 m en 5,4 m, bosrijk 1,3 m en 0,6 m. De manual noemt tot 30 m binnen en tot 300 m in vrij veld. Het LoRa-model met een handheld-ontvanger op 1,5 m hoogte is dus voor EnOcean pessimistisch, behalve in de kustomgeving. De waardes onder $d_0 = 1$ m vallen buiten het geldigheidsgebied van het model.

**Bron:** *[afgeleid]* uit formules 14 en 17; vergelijking met PTM 535 manual §1.3 en §5.5 (typisch 30 m in gangen, tot 100 m in hallen, 10 m door een gewapend-betonnen plafond).
