import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import re

st.set_page_config(page_title="METAR Aeronautical Dashboard Pro", layout="wide")

st.title("✈️ Dashboard Profesional de Meteorología Aeronáutica")
st.caption("Análisis operacional METAR - ICAO / OACI")

uploaded = st.file_uploader("Cargar archivo CSV METAR", type=["csv"])

def parse_wind(w):
    if pd.isna(w):
        return np.nan, np.nan, np.nan
    m = re.match(r'([0-9]{3}|VRB)([0-9]{2})(G([0-9]{2}))?KT', str(w))
    if not m:
        return np.nan, np.nan, np.nan
    d = np.nan if m.group(1) == "VRB" else int(m.group(1))
    s = int(m.group(2))
    g = int(m.group(4)) if m.group(4) else np.nan
    return d, s, g

if uploaded:
    df = pd.read_csv(uploaded)

    if "temperature_c" in df:
        df["temperature_c"] = pd.to_numeric(df["temperature_c"].astype(str).str.replace("M","-"), errors="coerce")
    if "dewpoint_c" in df:
        df["dewpoint_c"] = pd.to_numeric(df["dewpoint_c"].astype(str).str.replace("M","-"), errors="coerce")
    if "qnh_hpa" in df:
        df["qnh_hpa_num"] = pd.to_numeric(df["qnh_hpa"].astype(str).str.replace("Q",""), errors="coerce")

    if "wind" in df:
        tmp = df["wind"].apply(parse_wind)
        df["wind_dir"] = tmp.apply(lambda x:x[0])
        df["wind_speed"] = tmp.apply(lambda x:x[1])
        df["wind_gust"] = tmp.apply(lambda x:x[2])

    st.sidebar.header("Filtros")
    if "station" in df:
        station = st.sidebar.multiselect("Estación", df["station"].dropna().unique(), default=list(df["station"].dropna().unique()))
        df = df[df["station"].isin(station)]

    st.subheader("KPIs Operacionales")
    c1,c2,c3,c4,c5,c6 = st.columns(6)

    c1.metric("Temp Máx", f"{df['temperature_c'].max():.1f} °C" if 'temperature_c' in df else "-")
    c2.metric("Temp Mín", f"{df['temperature_c'].min():.1f} °C" if 'temperature_c' in df else "-")
    c3.metric("QNH Máx", f"{df['qnh_hpa_num'].max():.0f}" if 'qnh_hpa_num' in df else "-")
    c4.metric("QNH Mín", f"{df['qnh_hpa_num'].min():.0f}" if 'qnh_hpa_num' in df else "-")
    c5.metric("Viento Máx", f"{df['wind_speed'].max():.0f} kt" if 'wind_speed' in df else "-")
    c6.metric("Registros", len(df))

    tab1,tab2,tab3,tab4,tab5 = st.tabs([
        "Meteorología",
        "Viento",
        "Fenómenos",
        "Seguridad Operacional",
        "Datos"
    ])

    with tab1:
        col1,col2 = st.columns(2)

        if "temperature_c" in df:
            fig = px.line(df, y="temperature_c", title="Temperatura")
            col1.plotly_chart(fig, use_container_width=True)

        if "dewpoint_c" in df:
            fig = px.line(df, y="dewpoint_c", title="Punto de Rocío")
            col2.plotly_chart(fig, use_container_width=True)

        if "qnh_hpa_num" in df:
            fig = px.line(df, y="qnh_hpa_num", title="QNH")
            st.plotly_chart(fig, use_container_width=True)

    with tab2:

        col1,col2 = st.columns(2)

        if "wind_speed" in df:
            fig = px.histogram(df, x="wind_speed",
                               title="Distribución Velocidad del Viento")
            col1.plotly_chart(fig, use_container_width=True)

        if "wind_dir" in df:
            rose = df.dropna(subset=["wind_dir"])
            fig = px.bar_polar(
                rose,
                r=np.ones(len(rose)),
                theta="wind_dir",
                title="Rosa de Vientos"
            )
            col2.plotly_chart(fig, use_container_width=True)

        runway = st.number_input(
            "Cabecera de pista (ej. RWY10 = 100°)",
            value=100
        )

        if "wind_dir" in df and "wind_speed" in df:
            d = np.radians(df["wind_dir"] - runway)
            df["crosswind"] = abs(df["wind_speed"] * np.sin(d))
            st.plotly_chart(
                px.line(df, y="crosswind",
                        title="Componente de Viento Cruzado"),
                use_container_width=True
            )

    with tab3:
        if "raw_metar" in df:
            ph = {
                "RA": df["raw_metar"].str.contains("RA",na=False).sum(),
                "DZ": df["raw_metar"].str.contains("DZ",na=False).sum(),
                "VCSH": df["raw_metar"].str.contains("VCSH",na=False).sum(),
                "HZ": df["raw_metar"].str.contains("HZ",na=False).sum(),
                "TCU": df["raw_metar"].str.contains("TCU",na=False).sum()
            }

            p = pd.DataFrame({"Fenómeno":ph.keys(),"Frecuencia":ph.values()})
            st.plotly_chart(px.bar(p,x="Fenómeno",y="Frecuencia"),
                            use_container_width=True)

    with tab4:

        if "raw_metar" in df:
            bird = df["raw_metar"].str.contains("BIRD",na=False).sum()
            rain = df["raw_metar"].str.contains("RA|DZ",na=False).sum()

            c1,c2 = st.columns(2)
            c1.metric("Bird Hazard", bird)
            c2.metric("Eventos de precipitación", rain)

        if "visibility_m" in df:
            vis = pd.to_numeric(df["visibility_m"], errors="coerce")
            st.plotly_chart(
                px.histogram(x=vis, title="Distribución de Visibilidad"),
                use_container_width=True
            )

    with tab5:
        st.dataframe(df, use_container_width=True)

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Descargar datos filtrados",
            csv,
            "metar_filtrado.csv",
            "text/csv"
        )
else:
    st.info("Cargue un archivo CSV para iniciar el análisis.")

