#Berekening voor de EnOcean-simulator (ERP1 / ERP2, PTM 535)
from math import ceil, floor, pi
import numpy as np
from scipy.stats import norm

Boltzmann = 1.380649e-23   # J/K
LICHTSNELHEID = 299792458  # m/s

# ============================================================
# BRONNEN (afkorting -> document)
# ============================================================
# ERP1  = EnOcean Radio Protocol 1, V1.2 (9 november 2020)
#         https://www.enocean.com/wp-content/uploads/Knowledge-Base/EnOceanRadioProtocol1.pdf
# ERP2  = EnOcean Radio Protocol 2, V1.3 (31 juli 2020)
#         https://www.enocean.com/wp-content/uploads/Knowledge-Base/EnOceanRadioProtocol2.pdf
# PTM535= PTM 535 / 535U / 535J User Manual v1.6 (april 2021)
#         https://www.farnell.com/datasheets/3541724.pdf
# ECO200= ECO 200 Data Sheet (juni 2021)
#         https://www.farnell.com/datasheets/3775943.pdf
# CALL  = Callebaut & Van der Perre, Characterization of LoRa Point-to-Point Path Loss (IEEE IoT Journal, 2020)
# AN5664= STMicroelectronics AN5664 (ruisvloer-formule)

DATARATE = 125e3           # bit/s, ERP1 tabel fysieke laag en ERP2 §3.1 (beide 125 kbps)


# ------------------------------------------------------------
# 1. Bittijd
# ------------------------------------------------------------
def bittijd(datarate=DATARATE):
    return 1 / datarate    # s  (125 kbps -> 8 µs, ERP1 "Duration of a Bit": 8 µs typ.)


# ------------------------------------------------------------
# 2-3. ERP1: lengte en aantal bits
# ------------------------------------------------------------
ERP1_PREAMBLE_BITS = 8       # ERP1 §1.8
ERP1_SOF_BITS = 4            # ERP1 §1.9
ERP1_BITS_PER_BYTE = 12      # ERP1 §1.7 (8-naar-12 codering)
ERP1_MAX_BYTES = 21          # ERP1 §2 (maximale geldige lengte)

def erp1_telegramlengte(n_data, encapsulatie=False):
    # RORG (1) + DATA (n) + TXID (4) + STATUS (1) + HASH (1)   [ERP1 §2, figuur 1]
    n = 1 + n_data + 4 + 1 + 1
    if encapsulatie:
        n += 5               # 0xA6 (1) + DESTID (4)             [ERP1 §5.3.2]
    return n

def erp1_bits(n_bytes):
    return ERP1_PREAMBLE_BITS + ERP1_SOF_BITS + ERP1_BITS_PER_BYTE * n_bytes


# ------------------------------------------------------------
# 4-5. ERP2: lengte en aantal bits
# ------------------------------------------------------------
ERP2_PREAMBLE_BITS = 16      # ERP2 §3.2 (0xAAAA)
ERP2_SYNC_BITS = 16          # ERP2 §3.2 (0xA93C)
ERP2_LENGTH_BITS = 8         # ERP2 §3.2 (lengteveld, 1 byte)
ERP2_MAX_BYTES = 255         # ERP2 §3.2 (maximum Data_PL)

def erp2_telegramlengte(n_data, id_bits=32, dest_id=False, ext_header=False,
                        ext_type=False, n_optioneel=0):
    # Header (1) [+ extended header (1)] [+ extended type (1)] + Originator-ID (3/4/6)
    # [+ Destination-ID (4)] + Data_DL (n) [+ optional data] + CRC (1)       [ERP2 §4.5]
    id_bytes = {24: 3, 32: 4, 48: 6}[id_bits]
    if n_optioneel > 0:
        ext_header = True    # lengte optionele data zit in de extended header
    n = 1 + id_bytes + n_data + 1
    if ext_header:
        n += 1
    if ext_type:
        n += 1
    if dest_id:
        n += 4
    n += n_optioneel
    return n

def erp2_bits(n_bytes):
    return ERP2_PREAMBLE_BITS + ERP2_SYNC_BITS + ERP2_LENGTH_BITS + 8 * n_bytes


# ------------------------------------------------------------
# 6-7. Tijd in de lucht
# ------------------------------------------------------------
def subtelegramduur(n_bits, t_bit, t_extra=0.0):
    # t_extra: optioneel pre-preamble (ERP1: 8..48 µs) of PA ramp-on/off (ERP2: 40 µs elk)
    return n_bits * t_bit + t_extra

def telegramduur(t_sub, n_sub):
    return n_sub * t_sub

TX_MATURITY = {             # s, maximale tijd waarbinnen alle subtelegrammen verzonden moeten zijn
    "ERP1": 40e-3,          # ERP1 tabel 1
    "ERP2 868/902": 40e-3,  # ERP2 tabel 3
    "ERP2 928": 25e-3,      # ERP2 tabel 1 (921/928 MHz)
}
RX_MATURITY = 100e-3        # s, ERP1 tabel 1 en ERP2 tabel 1/3

def past_in_maturity(t_tot, t_maturity):
    return t_tot <= t_maturity

def bytes_voor_duur(t_sub_doel, protocol, t_bit):
    # PTM535 §3.5: secure subtelegram ~1,3 ms. Dit omrekenen naar bytes is EIGEN afleiding.
    n_bits = t_sub_doel / t_bit
    if protocol == "ERP1":
        return round((n_bits - ERP1_PREAMBLE_BITS - ERP1_SOF_BITS) / ERP1_BITS_PER_BYTE)
    return round((n_bits - ERP2_PREAMBLE_BITS - ERP2_SYNC_BITS - ERP2_LENGTH_BITS) / 8)


# ------------------------------------------------------------
# 8. Data-integriteit
# ------------------------------------------------------------
def hash_som(bytes_):
    # ERP1 §4.3.2: som van alle bytes behalve HASH, overflow genegeerd
    return sum(bytes_) & 0xFF

def crc8(bytes_):
    # ERP1 §4.3.3 en ERP2 §4.6: generatorpolynoom x^8 + x^2 + x + 1 (0x07), startwaarde 0
    crc = 0
    for b in bytes_:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc


# ------------------------------------------------------------
# 9-12. Energie
# ------------------------------------------------------------
def beschikbare_energie(budget, efficientie):
    return budget * efficientie

def vermogen_transmissie(spanning, stroom):
    return spanning * stroom

def energie_transmissie(vermogen, duur):
    return vermogen * duur

def max_subtelegrammen(e_beschikbaar, e_sub):
    if e_sub <= 0:
        return 0
    return floor(e_beschikbaar / e_sub)

def stroom_uit_energie(e_sub, spanning, t_sub):
    # inverse van E = U * I * t  (EIGEN afleiding om de stroom te schatten)
    return e_sub / (spanning * t_sub)


# ------------------------------------------------------------
# 13. Ontvangen vermogen
# ------------------------------------------------------------
def p_ontvangen(p_tx, PL):
    return p_tx - PL


# ------------------------------------------------------------
# 14. Path loss
# ------------------------------------------------------------
OMGEVING = {    #data komt uit (tabel 4) # Characterization of LoRa Point-to-Point Path-Loss:Measurement Campaigns and Modeling Considering Censored Data (Gilles Callebaut & Liesbet Van der Perre)
    "Stedelijk":    {"pl_d0": 74.85, "n": 2.75, "sigma": 11.25},        #ML schatting
    "Kust":  {"pl_d0": 43.96, "n": 3.62, "sigma": 27.51},
    "Bosrijk": {"pl_d0": 95.52, "n": 2.03, "sigma": 6.87},
}
F_REF_MHZ = 869.525   # meetfrequentie van de paper (868 MHz-band, 1,5 m hoogte)

def fspl_d0(f_mhz, d0=1.0):
    # Friis (vrije ruimte): PL(d0) = 20*log10(4*pi*d0*f/c)
    return 20 * np.log10(4 * pi * d0 * f_mhz * 1e6 / LICHTSNELHEID)

def frequentiecorrectie(f_mhz, f_ref=F_REF_MHZ):
    return 20 * np.log10(f_mhz / f_ref)

def omgeving_parameters(naam, f_mhz):
    if naam == "Vrije ruimte (theoretisch)":
        return {"pl_d0": float(fspl_d0(f_mhz)), "n": 2.0, "sigma": 0.0}
    p = dict(OMGEVING[naam])
    p["pl_d0"] = p["pl_d0"] + float(frequentiecorrectie(f_mhz))
    return p

def shadowing(sigma):
    return np.random.normal(0, sigma) # normaalverdeling

def pathloss(pl_d0, n, d, chi=0.0, d0 = 1.0 ): #G. Callebaut paper
    return pl_d0 + 10 * n * np.log10(d / d0) + chi


# ------------------------------------------------------------
# 15-16. Ruisvloer en SNR
# ------------------------------------------------------------
def ruisvloer(bb, T, nf=7.0):           #uit datasheet van stm RSSI and SNR for LoRa® modulation on STM32WL5x/Ex microcontrollers
    return 10 * np.log10(Boltzmann * T * 1000) + 10 * np.log10(bb*1000) + nf    #bb in kHz, *1000 om naar miliwatt om te zetten (dBm)

def carson_bandbreedte(delta_f_khz, datarate_kbps):
    # Regel van Carson (algemene radiotheorie, niet uit EnOcean-bron): B = 2 * (delta_f + R/2)
    return 2 * (delta_f_khz + datarate_kbps / 2)

def snr_min_impliciet(rss_min, bb, T, nf=7.0):
    # SNR die nodig is om de gevoeligheid te halen: S_min - N  (EIGEN afleiding)
    return rss_min - ruisvloer(bb, T, nf)


# ------------------------------------------------------------
# 17. Packet error ratio
# ------------------------------------------------------------
# Gevoeligheid [dBm] bij 0,1 % PER, meetpakket 10 bytes (ERP1 §1.3 en tabel fysieke laag).
RSS_MIN = {
    "ERP1": -93.0,   # ERP1 tabel fysieke laag
    "ERP2": -93.0,   # AANNAME: ERP2 geeft geen gevoeligheid; ERP1-waarde overgenomen
}

def pl_drempel(p_tx, rss_min):
    return p_tx - rss_min          # maximaal path loss dat nog gedemoduleerd wordt

def per(pl_m, pl_th, sigma):
    pl_m = np.asarray(pl_m, dtype=float)
    if sigma <= 0:                 # geen shadowing: harde drempel
        return 100.0 * (pl_m > pl_th)
    return 100 * (1 - norm.cdf((pl_th - pl_m) / sigma))     # in %


# ------------------------------------------------------------
# 18. Bereik (inverse van het path-lossmodel)
# ------------------------------------------------------------
def bereik(pl_d0, n, pl_th, marge=0.0, d0=1.0):
    # afstand waarbij PL_m(d) + marge = PL_th ; marge = 0 -> PER 50 %, marge = sigma -> PER ~16 %
    return d0 * 10 ** ((pl_th - marge - pl_d0) / (10 * n))


# ------------------------------------------------------------
# PTM 535-varianten (PTM535 §1.2 en §1.3)
# ------------------------------------------------------------
PTM535 = {
    "PTM 535 (868,3 MHz, ASK)":   {"f_mhz": 868.300, "mod": "ASK", "p_tx": 5.0, "protocol": "ERP1",
                                     "maturity": TX_MATURITY["ERP1"]},
    "PTM 535U (902,875 MHz, FSK)": {"f_mhz": 902.875, "mod": "FSK", "p_tx": 4.0, "protocol": "ERP2",
                                     "maturity": TX_MATURITY["ERP2 868/902"]},
    "PTM 535J (928,35 MHz, FSK)":  {"f_mhz": 928.350, "mod": "FSK", "p_tx": 0.0, "protocol": "ERP2",
                                     "maturity": TX_MATURITY["ERP2 928"]},
}
