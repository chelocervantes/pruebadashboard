import streamlit as st
import pandas as pd
import plotly.express as px
import re

st.set_page_config(page_title="Dashboard Meteorológico Aeronáutico", layout="wide")

st.title("✈️ Dashboard Meteorológico Aeronáutico METAR")
st.markdown("Carga un archivo CSV derivado de METAR para análisis operacional y climatológico.")

uploaded_file = st.file_uploader("Cargar archivo CSV", type=["csv"])

if uploaded_file:
    df = pd.read_csv(uploaded_file)

    st.sidebar.header("Filtros")
    st.sidebar.write(f"Registros: {len(df)}")

    st.subheader("Vista previa")
    st.dataframe(df.head())

    # Conversión numérica
    for c in ["temperature_c","dewpoint_c"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c].astype(str).str.replace("M","-"), errors="coerce")

    if "qnh_hpa" in df.columns:
        df["qnh_hpa_num"] = pd.to_numeric(df["qnh_hpa"].astype(str).str.replace("Q",""), errors="coerce")

    # KPIs
    st.subheader("Indicadores Principales")
    c1,c2,c3,c4,c5 = st.columns(5)

    if "temperature_c" in df.columns:
        c1.metric("Temp Máx", round(df["temperature_c"].max(),1))
        c2.metric("Temp Mín", round(df["temperature_c"].min(),1))

    if "qnh_hpa_num" in df.columns:
        c3.metric("QNH Máx", round(df["qnh_hpa_num"].max(),1))
        c4.metric("QNH Mín", round(df["qnh_hpa_num"].min(),1))

    if "visibility_m" in df.columns:
        vis = pd.to_numeric(df["visibility_m"], errors="coerce")
        c5.metric("Visibilidad Mín", int(vis.min()))

    st.divider()

    if "temperature_c" in df.columns:
        fig = px.line(df, y="temperature_c", title="Temperatura")
        st.plotly_chart(fig, use_container_width=True)

    if "dewpoint_c" in df.columns:
        fig = px.line(df, y="dewpoint_c", title="Punto de Rocío")
        st.plotly_chart(fig, use_container_width=True)

    if "qnh_hpa_num" in df.columns:
        fig = px.line(df, y="qnh_hpa_num", title="QNH")
        st.plotly_chart(fig, use_container_width=True)

    if "wind" in df.columns:
        st.subheader("Análisis de Viento")

        def speed(x):
            m = re.search(r'(\d{2})KT', str(x))
            return int(m.group(1)) if m else None

        df["wind_speed_kt"] = df["wind"].apply(speed)

        fig = px.histogram(df, x="wind_speed_kt", nbins=20,
                           title="Distribución de Velocidad del Viento")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Calidad Operacional")

    if "raw_metar" in df.columns:
        bird = df["raw_metar"].str.contains("BIRD", na=False).sum()
        rain = df["raw_metar"].str.contains("RA|DZ", na=False).sum()

        c1,c2 = st.columns(2)
        c1.metric("Eventos Bird Hazard", int(bird))
        c2.metric("Eventos de Precipitación", int(rain))

    st.subheader("Frecuencia de Fenómenos")

    if "raw_metar" in df.columns:
        phenomena = {
            "RA": df["raw_metar"].str.contains("RA", na=False).sum(),
            "DZ": df["raw_metar"].str.contains("DZ", na=False).sum(),
            "VCSH": df["raw_metar"].str.contains("VCSH", na=False).sum(),
            "HZ": df["raw_metar"].str.contains("HZ", na=False).sum(),
            "TCU": df["raw_metar"].str.contains("TCU", na=False).sum(),
        }

        p = pd.DataFrame(
            {"Fenómeno": list(phenomena.keys()),
             "Frecuencia": list(phenomena.values())}
        )

        fig = px.bar(p, x="Fenómeno", y="Frecuencia",
                     title="Fenómenos Meteorológicos")
        st.plotly_chart(fig, use_container_width=True)

    st.success("Dashboard generado correctamente.")
else:
    st.info("Cargue un archivo CSV para comenzar.")
