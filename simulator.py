import streamlit as st
from berekeningen import *
import numpy as np
import plotly.graph_objects as go #voor de zone

st.set_page_config(layout="wide")

st.title("One-time transmission EnOcean Sim (ERP1 / ERP2, PTM 535)")


# ============================================================
# EXPERIMENTELE MODUS
# ============================================================

if "experimentele_modus" not in st.session_state:
    st.session_state.experimentele_modus = False

st.session_state.experimentele_modus = st.toggle(
    "Experimentele modus inschakelen",
    value=st.session_state.experimentele_modus,
    help="Geeft toegang tot eigen frequentie, zendvermogen, datasnelheid en gevoeligheid (buiten de PTM 535-specificaties)."
)

experimenteel = st.session_state.experimentele_modus

# if experimenteel:
#     st.warning(
#         "Experimentele modus actief: sommige instellingen vallen buiten "
#         "de specificaties van de PTM 535 en zijn niet gevalideerd."
#     )


# constanten
d0 = 1 # Callebaut & Van der Perre (referentieafstand 1 m)


links, rechts = st.columns([1, 2])

with links:
    st.header("Radio-instellingen")

    opties = list(PTM535.keys()) + (["Eigen instellingen"] if experimenteel else [])
    variant = st.selectbox("Zendermodule", opties)   # PTM 535 user manual §1.2 en §1.3

    if variant == "Eigen instellingen":
        protocol = st.radio("Protocol", ["ERP1", "ERP2"], horizontal=True)
        f_mhz = st.number_input("Frequentie [MHz]", min_value=300.0, max_value=2500.0, value=868.3)
        p_tx = st.slider("Zendvermogen [dBm]", min_value=-10, max_value=14, value=5)   # ERP1: max 14 dBm toegelaten
        datarate = st.slider("Datasnelheid [kbps]", min_value=10, max_value=1000, value=125) * 1000.0
        t_maturity = TX_MATURITY["ERP1"] if protocol == "ERP1" else TX_MATURITY["ERP2 868/902"]
    else:
        v = PTM535[variant]
        protocol, f_mhz, p_tx, t_maturity = v["protocol"], v["f_mhz"], v["p_tx"], v["maturity"]
        datarate = DATARATE
        st.write(f"Modulatie: **{v['mod']}**, protocol: **{protocol}**, frequentie: **{f_mhz} MHz**, zendvermogen: **{p_tx:+.0f} dBm**, datasnelheid: **125 kbps**")

    t_bit = bittijd(datarate)
    st.write("De berekende bittijd is:", round(t_bit * 1e6, 3), "µs")

    t_extra_us = st.slider(
        "Extra zendtijd per subtelegram [µs] (pre-preamble ERP1: 8–48 µs, PA ramp ERP2: 40 µs)",
        min_value=0, max_value=100, value=0,
    )
    t_extra = t_extra_us * 1e-6

    st.header("Pakket")

    secure = st.checkbox(
        "Enhanced security modus (2 subtelegrammen van ~1,3 ms)",
        value=False,
        help="PTM 535 user manual §3.5. De lengte in bytes is hier afgeleid uit 1,3 ms.",
    )

    if secure:
        n_sub = 2
        n_bytes = bytes_voor_duur(1.3e-3, protocol, t_bit)
        st.write(f"Afgeleide lengte: {n_bytes} bytes (uit ~1,3 ms), 2 subtelegrammen")
    else:
        if protocol == "ERP1":
            keuze = st.selectbox("Telegramtype", ["RPS (0xF6): 1 byte data", "1BS (0xD5): 1 byte data",
                                                   "4BS (0xA5): 4 byte data", "Zelf kiezen"])
            n_data = {"RPS (0xF6): 1 byte data": 1, "1BS (0xD5): 1 byte data": 1,
                      "4BS (0xA5): 4 byte data": 4}.get(keuze)
            if n_data is None:
                n_data = st.slider("Data-lengte [bytes]", min_value=1, max_value=14, value=1)
            encap = st.checkbox("Adressering met encapsulation (DESTID, +5 bytes)", value=False)
            n_bytes = erp1_telegramlengte(n_data, encap)
            if n_bytes > ERP1_MAX_BYTES:
                st.error(f"ERP1 laat maximaal {ERP1_MAX_BYTES} bytes toe, dit pakket is {n_bytes} bytes.")
        else:
            n_data = st.slider("Data_DL-lengte [bytes]", min_value=1, max_value=240, value=1)
            id_bits = st.selectbox("Originator-ID [bit]", [24, 32, 48], index=1)
            dest = st.checkbox("Destination-ID (32 bit)", value=False)
            ext = st.checkbox("Extended header (alleen in netspanningsapparaten nodig)", value=False)
            ext_type = st.checkbox("Extended telegram type", value=False)
            n_opt = st.slider("Optionele data [bytes]", min_value=0, max_value=15, value=0)
            n_bytes = erp2_telegramlengte(n_data, id_bits, dest, ext, ext_type, n_opt)
            if n_bytes <= 6:
                st.warning("Lengte <= 6 bytes heeft een vaste structuur zonder CRC (ERP2 §4.4); dit model geldt voor > 6 bytes.")
            if n_bytes > ERP2_MAX_BYTES:
                st.error(f"ERP2 laat maximaal {ERP2_MAX_BYTES} bytes toe.")

        if protocol == "ERP1" and not experimenteel:
            n_sub = 3        # ERP1 §2: drie identieke subtelegrammen
            st.write("Aantal subtelegrammen: 3 (vast, ERP1 §2 en PTM 535 manual §3.5)")
        else:
            n_sub = st.slider(
                "Aantal subtelegrammen",
                min_value=1 if experimenteel else (2 if protocol == "ERP2" else 3),
                max_value=3,
                value=3,
            )

    st.write("De telegramlengte is:", n_bytes, "bytes")

    n_bits = erp1_bits(n_bytes) if protocol == "ERP1" else erp2_bits(n_bytes)
    st.write("Het aantal bits in het frame (met preamble en sync) is:", n_bits, "bits")

    t_sub = subtelegramduur(n_bits, t_bit, t_extra)
    t_tot = telegramduur(t_sub, n_sub)

    st.write("De time on air van één subtelegram is:", round(t_sub * 1000, 3), "ms")
    st.write("De totale zendtijd van alle subtelegrammen is:", round(t_tot * 1000, 3), "ms")

    if past_in_maturity(t_tot, t_maturity):
        st.markdown(f":green[Past binnen de TX maturity time van {t_maturity*1000:.0f} ms]")
    else:
        st.markdown(f":red[Past niet binnen de TX maturity time van {t_maturity*1000:.0f} ms]")

    with st.expander("Hash / CRC-8 berekenen (voorbeeld)"):
        hex_in = st.text_input("Bytes in hex (zonder HASH/CRC)", value="F6 50 00 12 34 56 30")
        try:
            bts = [int(x, 16) for x in hex_in.split()]
            st.write("8-bit som (ERP1, STATUS bit 27 = 0):", f"0x{hash_som(bts):02X}")
            st.write("8-bit CRC (ERP1 met STATUS bit 27 = 1, ERP2):", f"0x{crc8(bts):02X}")
        except ValueError:
            st.write("Geef geldige hexwaarden in, gescheiden door spaties.")

    st.header("Energie")

    spanning = st.slider(              #ECO 200: 120...210 µJ @ 2 V
        "Spanning [V]",
        min_value=0.0,
        max_value=5.0,
        value=2.0,
    )
    stroom = st.slider(              #chip afhankelijk (niet in datasheet, schatting)
        "Stroom tijdens transmissie [mA]",
        min_value=0,
        max_value=200,
        value=30,
        help="Niet vermeld in de PTM 535-documenten. Standaardwaarde is een schatting zodat 3 subtelegrammen binnen het ECO 200-budget van 120–210 µJ passen.",
    )

    vermogentransmissie = vermogen_transmissie(spanning, stroom / 1000)
    st.write("Het gebruikt vermogen voor een transmissie is:", round(vermogentransmissie * 1000, 3), "mW")

    e_sub = energie_transmissie(vermogentransmissie, t_sub)
    e_tx = energie_transmissie(vermogentransmissie, t_tot)
    st.write("Energie per subtelegram:", round(e_sub * 1e6, 3), "µJ")
    st.write("Het gebruikt energie voor een transmissie is:", round(e_tx * 1e6, 3), "µJ")

    energiebudget = st.slider(              #ECO 200 data sheet: 120 ... 210 µJ
        "Energiebudget [µJ]",
        min_value=0,
        max_value=500,
        value=120,
        step=5,
    )

    efficientie = st.slider(              #ECO 200: energie is al gespecificeerd met de referentieschakeling
        "efficientie [%]",
        min_value=0,
        max_value=100,
        value=100,
    )

    e_beschikbaar = beschikbare_energie(energiebudget * 1e-6, efficientie / 100)
    st.write("Het beschikbaar energie voor een transmissie is:", round(e_beschikbaar * 1e6, 3), "µJ")
    st.write("Aantal subtelegrammen dat het budget toelaat:", max_subtelegrammen(e_beschikbaar, e_sub))

    if e_tx <= e_beschikbaar:
        st.markdown(":green[Past binnen het budget]")
    else:
        st.markdown(":red[Past niet binnen het budget]")

    st.header("Pathloss")

    omgeving = st.radio(
        "Omgeving (Callebaut, 868 MHz, 1,5 m hoogte)",
        list(OMGEVING.keys()) + ["Vrije ruimte (theoretisch)"],
        index=0,
    )

    par = omgeving_parameters(omgeving, f_mhz)
    pl_d0, n, sigma = par["pl_d0"], par["n"], par["sigma"]

    default_rss = RSS_MIN[protocol]
    if experimenteel:
        rss_min = st.slider("Gevoeligheid [dBm]", min_value=-120, max_value=-60, value=int(default_rss))
    else:
        rss_min = default_rss
        st.write("Gevoeligheid (0,1 % PER, ERP1):", rss_min, "dBm" + (" (aanname voor ERP2)" if protocol == "ERP2" else ""))

    d = st.slider(
        "Afstand tussen zender en ontvanger [m]",
        min_value=1,
        max_value=500,
        value=10)

    pl = pathloss(pl_d0, n, d)
    st.write("Het pathloss is:", round(pl, 3), "dB")

    rssi = p_ontvangen(p_tx, pl)
    st.write("De RSSI received signal strength indicator (ontvangen vermogen) is:", round(rssi, 3), "dBm")

    temperatuur = st.slider(
        "Omgevingstemperatuur [K]",
        min_value=233,
        max_value=320,
        value=290,
    )

    if protocol == "ERP1":
        bb = datarate / 1000                      # aanname: ruisbandbreedte ~ datasnelheid
    else:
        bb = carson_bandbreedte(62.5, datarate / 1000) if datarate == DATARATE else 2 * datarate / 1000
    st.write("Aangenomen ruisbandbreedte:", round(bb, 1), "kHz")

    ruis = ruisvloer(bb, temperatuur)
    st.write("de ruisvloer (noise) is:", round(ruis, 3), "dBm")
    st.write("De SNR op deze afstand is:", round(rssi - ruis, 3), "dB")
    st.write("Impliciete minimale SNR (gevoeligheid minus ruisvloer):", round(snr_min_impliciet(rss_min, bb, temperatuur), 3), "dB")

    pl_th = pl_drempel(p_tx, rss_min)
    per_d = float(per(pl, pl_th, sigma))
    st.write(f"PER op deze afstand: {per_d:.1f} % (PRR {100 - per_d:.1f} %)")

    d50 = bereik(pl_d0, n, pl_th)
    d84 = bereik(pl_d0, n, pl_th, marge=sigma)
    st.write(f"Modelbereik bij PER 50 %: {d50:.1f} m" + (" (onder de referentieafstand van 1 m)" if d50 < d0 else ""))
    if sigma > 0:
        st.write(f"Modelbereik bij ~84 % ontvangst (PL_m + σ = PL_th): {d84:.1f} m" + (" (onder de referentieafstand van 1 m)" if d84 < d0 else ""))
    st.caption("Ter vergelijking: PTM 535 manual §1.3 vermeldt tot 300 m vrij veld en tot 30 m binnen.")


with rechts:

    # HEATMAP (interactief, transparante achtergrond)
    st.header("Bereik rond de zender")

    max_straal = st.slider("Maximale afstand tot de zender [m]", min_value=10, max_value=1000, value=100, step=10)

    # raster over het vierkant [-max_straal, max_straal]²
    N = 200
    as_waarden = np.linspace(-max_straal, max_straal, N)
    X, Y = np.meshgrid(as_waarden, as_waarden)

    # afstand tot de zender (minimaal d0, anders log10(0))
    r = np.maximum(np.sqrt(X**2 + Y**2), d0)

    # zelfde functies als eerder, nu voor het hele raster (chi = 0)
    pl_h = pathloss(pl_d0, n, r)
    rssi_h = p_ontvangen(p_tx, pl_h)
    snr_h = rssi_h - ruis

    per_h = per(pl_h, pl_th, sigma)

    fig = go.Figure()

    fig.add_trace(go.Heatmap(
        x=as_waarden,
        y=as_waarden,
        z=per_h,
        zmin=0, zmax=100,
        colorscale="RdYlGn_r",
        zsmooth="best",                       # vloeiend vlak, geen cellen
        colorbar=dict(title="PER [%]"),
        customdata=np.dstack([r, rssi_h, snr_h]),
        hovertemplate=(
            "Afstand: %{customdata[0]:.0f} m<br>"
            "RSSI: %{customdata[1]:.1f} dBm<br>"
            "SNR: %{customdata[2]:.1f} dB<br>"
            "PER: %{z:.1f} %<extra></extra>"
        ),
    ))

    for niveau in (10, 50, 90):
        fig.add_trace(go.Contour(
            x=as_waarden, y=as_waarden, z=per_h,
            contours=dict(start=niveau, end=niveau, size=1,
                          coloring="lines", showlabels=True,
                          labelformat=".0f", labelfont=dict(size=11)),
            line=dict(color="rgba(0,0,0,0.6)", width=1.5),
            showscale=False,
            hoverinfo="skip",
        ))

    # zender in het midden
    fig.add_trace(go.Scatter(
        x=[0], y=[0], mode="markers", name="Zender",
        marker=dict(size=10, color="white", line=dict(color="black", width=2)),
        hovertemplate="Zender<extra></extra>",
        showlegend=False,
    ))

    fig.update_layout(
        width=700, height=650,
        paper_bgcolor="rgba(0,0,0,0)",        # transparante achtergrond
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(title="x [m]", range=[-max_straal, max_straal], constrain="domain"),
        yaxis=dict(title="y [m]", range=[-max_straal, max_straal],
                   scaleanchor="x", scaleratio=1),   # vierkant
    )

    st.plotly_chart(fig, width="content")

    st.markdown(
        "- **RSSI (dBm):** het ontvangen vermogen. Hoe negatiever, hoe zwakker het signaal.\n"
        "- **SNR (dB):** hoeveel het signaal boven (positief) of onder (negatief) de ruisvloer ligt. ASK/FSK heeft geen processing gain zoals LoRa, dus de SNR moet hier positief zijn.\n"
        "- **PER (%):** de kans dat een subtelegram niet aankomt. Hoe roder, hoe minder pakketten aankomen. De drie subtelegrammen zijn binnen 40 ms verzonden en zien dezelfde shadowing, dus ze verbeteren de PER enkel tegen botsingen, niet tegen path loss.\n"
        "- **Zone:** het model heeft geen richting, dus de waardes gelden in alle richtingen rond de zender (het witte punt)."
    )
