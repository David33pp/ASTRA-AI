import streamlit as st
from groq import Groq
import json, os, time

# PON TU CLAVE AQUI
API_KEY = "PEGA_TU_CLAVE_AQUI"
client = Groq(api_key=API_KEY)

st.set_page_config(page_title="ASTRA AI", layout="wide", initial_sidebar_state="expanded")

# Forzar modo oscuro básico
st.markdown("""
<style>
    .stApp { background-color: #0e1117; color: #ffffff; }
    [data-testid="stSidebar"] { background-color: #161b22; }
</style>
""", unsafe_allow_html=True)

# BARRA LATERAL
with st.sidebar:
    st.title("🤖 ASTRA AI")
    st.write("¡Barra recuperada con éxito!")
    if st.button("Botón de prueba"):
        st.write("Funciona!")

# ÁREA PRINCIPAL
st.header("Bienvenido al sistema, David")
st.write("Si ves la barra lateral a la izquierda, el problema era el archivo viejo.")