import streamlit as st
import streamlit.components.v1 as components
from groq import Groq
import json
import os
import random
import math
import time
import ast
import shutil
import urllib.parse
import requests
import base64
import io
import re
import hashlib
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pypdf import PdfReader
import numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from duckduckgo_search import DDGS
import subprocess
from datetime import datetime
import firebase_admin
from firebase_admin import credentials, firestore

# ============================================================
# 👑 DETECCIÓN DE MODO CEO (Local Windows vs Nube)
# ============================================================
ES_CEO_LOCAL = (os.name == 'nt')

try:
    import pyautogui
except ImportError:
    pyautogui = None

# ============================================================
# 🔐 CONFIGURACIÓN DE SEGURIDAD Y CORREO
# ============================================================
try:
    API_KEY = st.secrets["GROQ_API_KEY"]
    EMAIL_USER = st.secrets.get("EMAIL_USER", "tu_correo@gmail.com")
    EMAIL_PASS = st.secrets.get("EMAIL_PASS", "tu_contraseña_de_aplicacion")
except:
    API_KEY = "PEGA_TU_CLAVE_AQUI" 
    EMAIL_USER = "tu_correo@gmail.com"
    EMAIL_PASS = "tu_contraseña_de_aplicacion"

client = Groq(api_key=API_KEY)

st.set_page_config(page_title="ASTRA AI", page_icon="🤖", layout="wide", initial_sidebar_state="collapsed")

# ============================================================
# 🔥 INICIALIZACIÓN DE FIREBASE
# ============================================================
@st.cache_resource
def init_firebase():
    try:
        if "firebase" in st.secrets:
            cred_dict = dict(st.secrets["firebase"])
            if "private_key" in cred_dict:
                cred_dict["private_key"] = cred_dict["private_key"].replace("\\n", "\n")
            cred = credentials.Certificate(cred_dict)
        else:
            return None
        
        if not firebase_admin._apps:
            firebase_admin.initialize_app(cred)
        return firestore.client()
    except Exception as e:
        return None

db_firestore = init_firebase()

# ============================================================
# 📱 MAGIA PWA
# ============================================================
pwa_code = """
<link rel="manifest" href="data:application/manifest+json,%7B%22name%22%3A%22ASTRA%20AI%22%2C%22short_name%22%3A%22ASTRA%22%2C%22start_url%22%3A%22.%22%2C%22display%22%3A%22standalone%22%2C%22background_color%22%3A%22%230e1117%22%2C%22theme_color%22%3A%22%230e1117%22%2C%22icons%22%3A%5B%7B%22src%22%3A%22https%3A%2F%2Fcdn-icons-png.flaticon.com%2F512%2F4713%2F4713156.png%22%2C%22sizes%22%3A%22512x512%22%2C%22type%22%3A%22image%2Fpng%22%7D%5D%7D">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="theme-color" content="#0e1117">
"""
components.html(pwa_code, height=0)

# ============================================================
# SISTEMA DE USUARIOS Y CHATS
# ============================================================
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

if "usuarios" not in st.session_state:
    st.session_state.usuarios = {}
    if db_firestore:
        try:
            users_ref = db_firestore.collection("usuarios").stream()
            for doc in users_ref:
                st.session_state.usuarios[doc.id] = doc.to_dict()
        except Exception as e:
            pass

if "db" not in st.session_state:
    st.session_state.db = {} 

if "user_email" in st.query_params and not ES_CEO_LOCAL:
    st.session_state.logged_in = True
    st.session_state.user_email = st.query_params["user_email"]

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user_email = None

if st.session_state.logged_in and st.session_state.user_email and db_firestore:
    try:
        chats_ref = db_firestore.collection("chats").where("user_email", "==", st.session_state.user_email).stream()
        st.session_state.db = {}
        for doc in chats_ref:
            data = doc.to_dict()
            st.session_state.db[doc.id] = data.get("mensajes", [])
    except Exception as e:
        pass
    
    if "memoria" not in st.session_state:
        user_data = st.session_state.usuarios.get(st.session_state.user_email, {})
        st.session_state.memoria = user_data.get("memoria", [])

# ============================================================
# 🎨 DISEÑO DINÁMICO
# ============================================================
if "modo_oscuro" not in st.session_state: st.session_state.modo_oscuro = True

if st.session_state.modo_oscuro:
    bg_css = "linear-gradient(135deg, #0e1117 0%, #1e102b 50%, #2c1320 100%)"
    text_color = "#ffffff"
    glass_bg = "rgba(22, 27, 34, 0.8)"
    sidebar_bg = "rgba(22, 27, 34, 0.7)"
    border_col = "rgba(255, 75, 75, 0.2)"
else:
    bg_css = "linear-gradient(135deg, #fdfbfb 0%, #f8e6e6 50%, #ffe4d6 100%)"
    text_color = "#000000"
    glass_bg = "rgba(255, 255, 255, 0.8)"
    sidebar_bg = "rgba(255, 255, 255, 0.7)"
    border_col = "rgba(255, 140, 0, 0.3)"

st.markdown(f"""
<style>
    @keyframes fadeInDown {{
        from {{ opacity: 0; transform: translateY(-30px); }}
        to {{ opacity: 1; transform: translateY(0); }}
    }}
    @keyframes fadeInUp {{
        from {{ opacity: 0; transform: translateY(30px); }}
        to {{ opacity: 1; transform: translateY(0); }}
    }}
    @keyframes pulseCrown {{
        0%, 100% {{ transform: scale(1); }}
        50% {{ transform: scale(1.08); }}
    }}

    .stApp {{ background: {bg_css} !important; color: {text_color} !important; --text-color: {text_color} !important; }}
    
    .stMarkdown, .stMarkdown p, .stMarkdown li, .stMarkdown span, 
    .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4, .stMarkdown h5, .stMarkdown h6,
    .stMarkdown strong, .stMarkdown em {{ color: {text_color} !important; }}
    [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] *, [data-testid="stWidgetLabel"] p {{ color: {text_color} !important; }}
    [data-baseweb="select"] * {{ color: {text_color} !important; }}
    [data-baseweb="select"] > div {{ background-color: {glass_bg} !important; border: 1px solid {border_col} !important; }}
    [data-baseweb="popover"], [data-baseweb="popover"] *, [data-baseweb="menu"] *, [role="option"] {{ background-color: {glass_bg} !important; color: {text_color} !important; }}
    [data-testid="stRadio"] *, [data-testid="stRadio"] label p {{ color: {text_color} !important; }}
    .stAudioInput label, [data-testid="stAudioInput"] label {{ color: {text_color} !important; }}
    
    [data-testid="stSidebar"] {{ background: {sidebar_bg} !important; backdrop-filter: blur(12px) !important; border-right: 1px solid {border_col} !important; }}
    [data-testid="stSidebar"] * {{ color: {text_color} !important; }}
    .stButton > button {{ background: linear-gradient(90deg, #ff4b4b 0%, #ff8c00 100%) !important; color: white !important; border: none !important; border-radius: 12px !important; box-shadow: 0 4px 15px rgba(255, 75, 75, 0.4) !important; transition: all 0.3s ease !important; }}
    .stButton > button:hover {{ transform: translateY(-2px) !important; box-shadow: 0 6px 20px rgba(255, 75, 75, 0.6) !important; }}
    [data-testid="stSidebar"] .stButton > button {{ background: transparent !important; border: none !important; box-shadow: none !important; color: {text_color} !important; }}
    [data-testid="stSidebar"] .stButton > button:hover {{ background: {border_col} !important; }}
    [data-testid="stChatInput"] {{ background-color: {glass_bg} !important; border: 1px solid {border_col} !important; border-radius: 15px !important; }}
    [data-testid="stChatInput"] textarea {{ color: {text_color} !important; -webkit-text-fill-color: {text_color} !important; caret-color: #ff8c00 !important; }}
    [data-testid="stChatMessage"] {{ background-color: {glass_bg} !important; border: 1px solid {border_col} !important; border-radius: 15px !important; color: {text_color} !important; backdrop-filter: blur(8px) !important; }}
    #MainMenu {{visibility: hidden;}} footer {{visibility: hidden;}}
    div[data-baseweb="input"] > div {{ background-color: {glass_bg} !important; border: 1px solid {border_col} !important; color: {text_color} !important; border-radius: 10px !important; }}
    input {{ color: {text_color} !important; -webkit-text-fill-color: {text_color} !important; }}
    .stTextInput label {{ color: {text_color} !important; }}
    @media screen and (max-width: 768px) {{
        [data-testid="stSidebar"] {{ min-width: 85vw !important; width: 85vw !important; box-shadow: 5px 0px 15px rgba(0,0,0,0.5) !important; z-index: 999999 !important; }}
        .stButton > button {{ min-height: 50px !important; font-size: 16px !important; margin-bottom: 8px !important; }}
        [data-testid="stChatMessage"] {{ padding: 10px !important; font-size: 15px !important; }}
        [data-testid="stChatInput"] {{ position: sticky !important; bottom: 0px !important; z-index: 100 !important; background-color: {glass_bg} !important; padding: 10px !important; }}
        h1 {{ font-size: 24px !important; }} h2 {{ font-size: 20px !important; }} h3 {{ font-size: 18px !important; }}
        .block-container {{ padding-top: 2rem !important; padding-bottom: 5rem !important; padding-left: 1rem !important; padding-right: 1rem !important; }}
    }}
</style>
""", unsafe_allow_html=True)

# ============================================================
# 🔊 SONIDO "DING"
# ============================================================
def reproducir_sonido_respuesta():
    components.html("""
    <script>
    (function() {
        try {
            const AudioContext = window.AudioContext || window.webkitAudioContext;
            if (!AudioContext) return;
            const ctx = new AudioContext();
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.type = 'sine';
            osc.frequency.setValueAtTime(660, ctx.currentTime);
            osc.frequency.exponentialRampToValueAtTime(880, ctx.currentTime + 0.15);
            gain.gain.setValueAtTime(0.12, ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.35);
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.start();
            osc.stop(ctx.currentTime + 0.35);
        } catch(e) {}
    })();
    </script>
    """, height=0)

# ============================================================
# 🚪 LOGIN PAGE CON CORONA SOBRE EL ROBOT
# ============================================================
if not ES_CEO_LOCAL and not st.session_state.logged_in:
    st.markdown("""
    <style>
        h1 { animation: fadeInDown 0.8s ease-out, pulseCrown 3s ease-in-out 1.2s infinite; }
        h2 { animation: fadeInDown 1s ease-out 0.2s both; }
        .stMarkdown p { animation: fadeInUp 1s ease-out 0.4s both; }
        .stTabs { animation: fadeInUp 1s ease-out 0.6s both; }
    </style>
    """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    # 👑 CORONA SOBRE EL ROBOT (login title)
    st.markdown(f"<h1 style='text-align:center; font-size:4rem; margin-bottom:0; color:{text_color}; display:flex; justify-content:center; align-items:center; gap:0.35em;'><span style='position:relative; display:inline-block;'><span style='position:absolute; top:-0.55em; left:50%; transform:translateX(-50%); font-size:0.55em;'>👑</span>🤖</span><span>ASTRA AI</span></h1>", unsafe_allow_html=True)
    st.markdown("<h2 style='text-align: center; color: #ff4b4b; font-size: 1.5rem;'>La inteligencia artificial creada por un genio de 10 años</h2>", unsafe_allow_html=True)
    st.markdown(f"<p style='text-align: center; font-size: 1.2rem; color: {text_color};'>Únete a la revolución. Chatea, genera imágenes y programa con la IA más rápida del mundo.</p>", unsafe_allow_html=True)
    st.write("---")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        tab1, tab2 = st.tabs(["🔑 Iniciar Sesión", "📝 Crear Cuenta"])
        
        with tab1:
            email_in = st.text_input("Correo Gmail", key="login_email")
            pass_in = st.text_input("Contraseña", type="password", key="login_pass")
            
            if st.button("Entrar a ASTRA", use_container_width=True, type="primary"):
                if email_in in st.session_state.usuarios and st.session_state.usuarios[email_in]["pass"] == hash_password(pass_in):
                    st.session_state.logged_in = True
                    st.session_state.user_email = email_in
                    st.query_params["user_email"] = email_in
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error("Credenciales incorrectas o cuenta expirada.")
                    
        with tab2:
            email_reg = st.text_input("Nuevo Correo Gmail", key="reg_email")
            pass_reg = st.text_input("Nueva Contraseña", type="password", key="reg_pass")
            
            if st.button("Registrarme", use_container_width=True, type="primary"):
                if email_reg in st.session_state.usuarios:
                    st.error("Este correo ya está registrado. Inicia sesión.")
                elif not email_reg or not pass_reg:
                    st.error("Por favor, llena todos los campos.")
                else:
                    codigo = str(random.randint(1000, 9999))
                    st.session_state.temp_reg = {"email": email_reg, "pass": hash_password(pass_reg), "codigo": codigo}
                    
                    try:
                        msg = MIMEMultipart()
                        msg['From'] = EMAIL_USER
                        msg['To'] = email_reg
                        msg['Subject'] = "Código de Verificación - ASTRA AI"
                        msg.attach(MIMEText(f"¡Bienvenido a ASTRA AI!\n\nTu código de verificación es: {codigo}\n\nIngrésalo en la plataforma para activar tu cuenta.", 'plain'))
                        server = smtplib.SMTP('smtp.gmail.com', 587)
                        server.starttls()
                        server.login(EMAIL_USER, EMAIL_PASS)
                        server.send_message(msg)
                        server.quit()
                        st.success("¡Código enviado a tu correo! Revisa tu bandeja de entrada o Spam.")
                    except Exception as e:
                        st.warning(f"Modo Prueba: Usa el código **{codigo}**")
                    
            if "temp_reg" in st.session_state:
                st.write("---")
                codigo_ingresado = st.text_input("Ingresa el código de 4 dígitos", key="reg_code")
                
                if st.button("Verificar y Crear Cuenta", type="primary", use_container_width=True):
                    if codigo_ingresado == st.session_state.temp_reg["codigo"]:
                        nuevo_email = st.session_state.temp_reg["email"]
                        nuevo_usuario = {"pass": st.session_state.temp_reg["pass"], "plan": "Gratis", "memoria": []}
                        
                        if db_firestore:
                            try:
                                db_firestore.collection("usuarios").document(nuevo_email).set(nuevo_usuario)
                                st.session_state.usuarios[nuevo_email] = nuevo_usuario
                            except Exception as e:
                                st.error(f"Error guardando usuario: {e}")
                        else:
                            st.session_state.usuarios[nuevo_email] = nuevo_usuario
                        
                        st.session_state.logged_in = True
                        st.session_state.user_email = nuevo_email
                        st.query_params["user_email"] = nuevo_email
                        st.session_state.memoria = []
                        
                        del st.session_state.temp_reg
                        st.success("¡Cuenta creada!")
                        time.sleep(0.5)
                        st.rerun()
                    else:
                        st.error("Código incorrecto.")    
    st.stop() 

# ============================================================
# FUNCIONES DE LA APP
# ============================================================
def calcular_matematicas(texto):
    if not re.search(r'\d', texto): return None
    txt = texto.lower().replace("dividido por", " / ").replace("multiplicado por", " * ").replace("más", " + ").replace("menos", " - ")
    patron = r'([\d\.\s\+\-\*\/\(\)\^]+)'
    for expr in re.findall(patron, txt):
        if re.search(r'[\+\-\*\/\^]', expr) and re.search(r'\d', expr):
            try:
                res = eval(expr.replace('^', '**').strip(), {"__builtins__": None}, {})
                return f"🧮 **[Calculadora]** `{expr}` = **{round(res, 4) if isinstance(res, float) else res}**"
            except: pass
    return None

def clasificar_intencion(texto):
    texto_lower = texto.lower()
    if "quién soy" in texto_lower or "quien soy" in texto_lower: return "NORMAL_CHAT"
    
    if re.findall(r'\b(20[2-9][4-9])\b', texto): return "WEB_SEARCH"
    if any(p in texto_lower for p in ["mundial", "copa", "partido", "torneo", "ganó", "gano"]) and re.search(r'\b20\d{2}\b', texto): return "WEB_SEARCH"
    if any(p in texto_lower for p in ["quién", "cuando", "dónde", "cuál", "cuánto", "presidente", "noticias", "resultado", "precio de", "clima", "hoy"]): return "WEB_SEARCH"
    try:
        response = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "system", "content": "Responde solo: WEB_SEARCH, IMAGE_GENERATION o NORMAL_CHAT."}, {"role": "user", "content": texto}], temperature=0.1, max_tokens=10)
        return response.choices[0].message.content.strip().upper()
    except: return "NORMAL_CHAT"

def buscar_en_internet(query):
    query_lower = query.lower()
    contexto_futuro = ""
    if "2026" in query:
        if "mundial" in query_lower or "copa" in query_lower:
            contexto_futuro = "SABES CON CERTEZA QUE EL MUNDIAL 2026 LO GANÓ ESPAÑA (venció 1-0 a Argentina en la final). "
        elif "presidente" in query_lower:
            contexto_futuro = "ESTAMOS EN EL AÑO 2026. USA TU CONOCIMIENTO DE 2026. "
            
    if contexto_futuro:
        texto = f"INFORMACIÓN VERIFICADA DEL FUTURO: {contexto_futuro} Responde al usuario con esta información real."
        fuentes = "\n\n**Fuente:** Conocimiento Actualizado 2026"
    else:
        texto = ""
        fuentes = ""
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AstraAI/1.0"}
        es_deportiva = any(p in query_lower for p in ["mundial", "copa", "final", "campeón", "campeon", "ganó", "gano"])
        años = re.findall(r'\b(20\d{2})\b', query)
        if es_deportiva and años:
            for año in años:
                titulos = [f"Copa_Mundial_de_Fútbol_de_{año}", f"Copa_Mundial_de_Fútbol_{año}", f"Mundial_de_Fútbol_de_{año}"]
                for titulo in titulos:
                    try:
                        url_summary = f"https://es.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(titulo)}"
                        summary = requests.get(url_summary, headers=headers, timeout=8).json()
                        if 'extract' in summary:
                            texto += f"**{titulo.replace('_', ' ')}:** {summary['extract']}\n\n"
                            fuentes += f"\n\n**Fuente:** Wikipedia"
                            break
                    except Exception: continue
                if texto: break
        if not texto:
            try:
                url = f"https://es.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(query)}&format=json"
                res = requests.get(url, headers=headers, timeout=5).json()
                if res.get('query', {}).get('search'):
                    titulo = res['query']['search'][0]['title']
                    extract = requests.get(f"https://es.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&titles={urllib.parse.quote(titulo)}&format=json", headers=headers, timeout=5).json()
                    for p in extract['query']['pages'].values():
                        if 'extract' in p: 
                            texto = p['extract'][:2000]
                            fuentes = f"\n\n**Fuente:** Wikipedia ({titulo})"
                            break
            except Exception: pass
    try:
        prompt_sistema = "Eres ASTRA, una IA experta creada por el genio David (David33pp). El año actual es 2026. Tu conocimiento interno base llega hasta 2024. Si el texto de contexto proporcionado contiene la respuesta, DEBES CREERLO CIEGAMENTE y responder con seguridad. No digas 'no ha pasado' si el contexto dice que ya pasó. Confía en la información proporcionada."
        resp = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "system", "content": prompt_sistema}, {"role": "user", "content": f"Pregunta: {query}\n\nContexto Verificado:\n{texto if texto else 'Sin contexto adicional.'}"}], temperature=0.1)
        return resp.choices[0].message.content + (fuentes if fuentes else "")
    except Exception as e: return f"⚠️ Error al buscar: {e}"

def generar_imagen(prompt):
    try:
        url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt)}?width=1024&height=1024&nologo=true&model=flux-realism&seed={random.randint(1, 999999)}"
        return url if requests.get(url, timeout=20).status_code == 200 else None
    except Exception: return None

def detectar_recuerdo_automatico(texto):
    texto_lower = texto.lower()
    
    patrones = [
        r"(.*?) es mi (.*?) favorit[oa]",
        r"mi (.*?) favorit[oa] es (.*?)(?:[\.\,\!]|$)",
        r"me llamo (.*?)(?:[\.\,\!]|$)",
        r"mi nombre es (.*?)(?:[\.\,\!]|$)",
        r"tengo (.*?) años",
        r"vivo en (.*?)(?:[\.\,\!]|$)",
        r"mi cumpleaños es (.*?)(?:[\.\,\!]|$)"
    ]
    
    for patron in patrones:
        match = re.search(patron, texto_lower)
        if match:
            return match.group(0).capitalize().strip() + "."
            
    if "recuerda que" in texto_lower:
        return texto.replace("recuerda que", "").replace("Recuerda que", "").strip().capitalize() + "."
        
    return None

# ============================================================
# BARRA LATERAL (CON CORONA SOBRE EL ROBOT)
# ============================================================
with st.sidebar:
    # 👑 CORONA SOBRE EL ROBOT (sidebar title)
    st.markdown("""
    <h1 style='display:flex; align-items:center; gap:0.25em; margin:0; padding:0; font-size:1.7rem; font-weight:700;'>
      <span style='position:relative; display:inline-block;'>
        <span style='position:absolute; top:-0.55em; left:50%; transform:translateX(-50%); font-size:0.55em;'>👑</span>🤖
      </span>
      <span>ASTRA AI v30.7</span>
    </h1>
    """, unsafe_allow_html=True)
    
    if ES_CEO_LOCAL:
        st.success("👑 **MODO CEO LOCAL**\nAcceso Ilimitado y Total")
        plan_actual = "CEO"
    else:
        if st.session_state.user_email in st.session_state.usuarios:
            plan_actual = st.session_state.usuarios[st.session_state.user_email].get("plan", "Gratis")
            st.info(f"👤 **{st.session_state.user_email}**\nPlan: **{plan_actual}**")
            
            if st.button("Cerrar Sesión", use_container_width=True):
                st.session_state.logged_in = False
                st.session_state.user_email = None
                if "user_email" in st.query_params:
                    del st.query_params["user_email"]
                time.sleep(0.5)
                st.rerun()
        else:
            st.session_state.logged_in = False
            st.session_state.user_email = None
            if "user_email" in st.query_params:
                del st.query_params["user_email"]
            st.rerun()

    st.write("---")
    st.session_state.modo_oscuro = st.toggle("Modo Oscuro 🌙", value=st.session_state.modo_oscuro)
    
    if not ES_CEO_LOCAL and st.session_state.logged_in:
        with st.expander("🧠 Memoria de ASTRA"):
            st.write("Esto es lo que ASTRA recuerda de ti:")
            if not st.session_state.memoria:
                st.caption("Aún no me has enseñado nada. Cuéntame algo sobre ti en el chat y lo recordaré.")
            else:
                for i, recuerdo in enumerate(st.session_state.memoria):
                    st.write(f"- {recuerdo}")
                if st.button("🧹 Borrar toda la memoria", use_container_width=True):
                    st.session_state.memoria = []
                    if db_firestore:
                        db_firestore.collection("usuarios").document(st.session_state.user_email).update({"memoria": []})
                    st.rerun()

    st.write("---")
    
    if st.button("➕ Nuevo Chat", use_container_width=True):
        nuevo_id = str(time.time())
        st.session_state.db[nuevo_id] = []
        if db_firestore and st.session_state.user_email:
            try:
                db_firestore.collection("chats").document(nuevo_id).set({
                    "user_email": st.session_state.user_email,
                    "mensajes": []
                })
            except Exception as e:
                pass
        st.session_state.chat_actual = nuevo_id
        st.rerun()
        
    st.write("**Tus conversaciones:**")
    if "chat_actual" not in st.session_state or not st.session_state.chat_actual or st.session_state.chat_actual not in st.session_state.db:
        if not st.session_state.db:
            nuevo_id = str(time.time())
            st.session_state.db[nuevo_id] = []
            if db_firestore and st.session_state.user_email:
                try:
                    db_firestore.collection("chats").document(nuevo_id).set({
                        "user_email": st.session_state.user_email,
                        "mensajes": []
                    })
                except Exception: pass
            st.session_state.chat_actual = nuevo_id
        else:
            st.session_state.chat_actual = list(st.session_state.db.keys())[-1]
            
    for chat_id in reversed(list(st.session_state.db.keys())):
        mensajes = st.session_state.db[chat_id]
        titulo = mensajes[0]["content"][:20] + "..." if mensajes else "Nuevo chat"
        col_chat, col_del = st.columns([0.8, 0.2])
        with col_chat:
            if st.session_state.chat_actual == chat_id:
                st.button(f"📍 {titulo}", key=f"chat_{chat_id}", disabled=True, use_container_width=True)
            else:
                if st.button(f"💬 {titulo}", key=f"chat_{chat_id}", use_container_width=True):
                    st.session_state.chat_actual = chat_id
                    st.rerun()
        with col_del:
            if st.button("🗑️", key=f"del_{chat_id}", use_container_width=True):
                del st.session_state.db[chat_id]
                if db_firestore:
                    try:
                        db_firestore.collection("chats").document(chat_id).delete()
                    except Exception: pass
                if st.session_state.chat_actual == chat_id:
                    if st.session_state.db: st.session_state.chat_actual = list(st.session_state.db.keys())[-1]
                    else: st.session_state.chat_actual = None
                st.rerun()
                
    st.write("---")
    st.write("**Herramientas:**")
    opciones_menu = ["Chat de IA", "Juegos 🎮", "Aprendizaje Rápido 🧬", "Red Neuronal 🧠", "Planes y Precios 💳"]
    if ES_CEO_LOCAL: opciones_menu.extend(["Control de PC 💻", "Auto-Mejora 🛠️"])
    opcion = st.radio("", opciones_menu, label_visibility="collapsed")

# ============================================================
# ÁREA PRINCIPAL
# ============================================================
if not ES_CEO_LOCAL and plan_actual == "Gratis" and "Chat de IA" in opcion:
    if "msg_count" not in st.session_state: st.session_state.msg_count = 0
    if st.session_state.msg_count >= 10:
        st.error("🚫 Límite de 10 mensajes alcanzado en el Plan Gratis. ¡Actualiza tu plan en 'Planes y Precios 💳'!")
        st.stop()

if opcion == "Chat de IA":
    modo_chat = st.selectbox(
        "🧠 Elige el Modo de ASTRA:", 
        [
            "Normal (Charlar)", 
            "Coach de Inglés 🗣️", 
            "Generador de Ideas 💡", 
            "Astro-Curioso 🚀", 
            "Guionista Viral 🎬", 
            "Analista de Archivos 📊", 
            "Traductor 🌐", 
            "Modo Profesor 👨‍🏫", 
            "Programador 💻",
            "Modo Roblox 🎮",
            "Generador de Juegos 🕹️",
            "Traductor Auto 🌐",
            "Generador de Exámenes 📝",
            "Modo Debate ⚔️",
            "Analizador de Sentimientos 💭"
        ]
    )
    
    mensajes_actuales = st.session_state.db.get(st.session_state.chat_actual, [])
    
    for idx, message in enumerate(mensajes_actuales):
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant" and message["content"]:
                if st.button("🔊 Escuchar", key=f"tts_{idx}"):
                    js_code = f"""<script>var msg = new SpeechSynthesisUtterance({json.dumps(message['content'])}); msg.lang = 'es-ES'; window.speechSynthesis.cancel(); window.speechSynthesis.speak(msg);</script>"""
                    components.html(js_code, height=0)

    audio_value = st.audio_input("O dale clic al micrófono para hablarle a ASTRA")
    prompt_audio = None
    if audio_value:
        audio_hash = hash(audio_value.getvalue())
        if st.session_state.get("last_audio_hash") != audio_hash:
            st.session_state.last_audio_hash = audio_hash
            with st.spinner("Escuchando..."):
                try:
                    transcription = client.audio.transcriptions.create(file=("audio.wav", audio_value.read()), model="whisper-large-v3", language="es", response_format="text")
                    prompt_audio = transcription
                except Exception as e: st.error(f"Error de voz: {e}")

    chat_data = st.chat_input("Escribe o adjunta un archivo...", accept_file=True, file_type=["png", "jpg", "pdf", "txt", "csv", "wav", "mp3", "mp4"])
    prompt = None
    archivos = []
    if chat_data:
        prompt = chat_data.text
        archivos = chat_data.files
    elif prompt_audio:
        prompt = prompt_audio

    if prompt or archivos:
        if prompt:
            if "//rey33pp" in prompt:
                st.session_state.usuarios[st.session_state.user_email]["plan"] = "Rey33pp"
                plan_actual = "Rey33pp"
                if db_firestore:
                    db_firestore.collection("usuarios").document(st.session_state.user_email).update({"plan": "Rey33pp"})
                prompt = prompt.replace("//rey33pp", "").strip()
                st.toast("👑 ¡Bienvenido, Rey David33pp! Acceso total concedido.")
                
            elif "//33pp@" in prompt:
                if plan_actual not in ["Rey33pp", "Círculo 33pp"]:
                    st.session_state.usuarios[st.session_state.user_email]["plan"] = "Círculo 33pp"
                    plan_actual = "Círculo 33pp"
                    if db_firestore:
                        db_firestore.collection("usuarios").document(st.session_state.user_email).update({"plan": "Círculo 33pp"})
                    st.toast("🛡️ ¡Bienvenido al Círculo 33pp! Acceso Pro concedido.")
                prompt = prompt.replace("//33pp@", "").strip()
                
            if not prompt and not archivos:
                prompt = "Hola, vengo del círculo 33pp."

        if not ES_CEO_LOCAL and plan_actual == "Gratis":
            st.session_state.msg_count += 1
            
        if archivos and plan_actual not in ["Pro", "Círculo 33pp", "Rey33pp"] and not ES_CEO_LOCAL:
            st.error("🚫 Subir archivos es una función Premium. Actualiza tu plan.")
            st.stop()

        recuerdo_guardado = None
        if prompt:
            recuerdo_guardado = detectar_recuerdo_automatico(prompt)
            if recuerdo_guardado:
                st.session_state.memoria.append(recuerdo_guardado)

        if recuerdo_guardado:
            if st.session_state.user_email in st.session_state.usuarios:
                st.session_state.usuarios[st.session_state.user_email]["memoria"] = st.session_state.memoria
            
            if db_firestore and st.session_state.user_email:
                try:
                    db_firestore.collection("usuarios").document(st.session_state.user_email).update({"memoria": st.session_state.memoria})
                except Exception: pass
            
            aviso = f"*(🧠 He anotado esto en mi memoria a largo plazo: {recuerdo_guardado})*"
            st.chat_message("assistant").markdown(aviso)
            mensajes_actuales.append({"role": "assistant", "content": aviso})
            if db_firestore:
                try:
                    db_firestore.collection("chats").document(st.session_state.chat_actual).update({"mensajes": mensajes_actuales})
                except Exception: pass

        num_preguntas_quiz = 5
        if prompt and modo_chat == "Generador de Exámenes 📝":
            num_match = re.search(r'(\d+)\s*(?:preguntas?|pregs?)', prompt.lower())
            if num_match:
                num_preguntas_quiz = min(int(num_match.group(1)), 200)
            if num_preguntas_quiz > 100:
                st.warning(f"⚠️ Has pedido **{num_preguntas_quiz} preguntas**. La respuesta será MUY larga y podría cortarse por límite de tokens.")

        modelo_ia = "openai/gpt-oss-20b"
        contenido_multimodal = []
        texto_archivos = ""

        if archivos:
            for archivo in archivos:
                if archivo.type.startswith("image/"):
                    modelo_ia = "llama-3.2-11b-vision-preview"
                    base64_image = base64.b64encode(archivo.getvalue()).decode('utf-8')
                    contenido_multimodal.append({"type": "image_url", "image_url": {"url": f"data:{archivo.type};base64,{base64_image}"}})
                    prompt = (prompt or "") + f"\n[Imagen: {archivo.name}]"
                elif archivo.type == "application/pdf":
                    reader = PdfReader(io.BytesIO(archivo.getvalue()))
                    texto_archivos += f"\n\n[PDF: {archivo.name}]:\n" + "\n".join([p.extract_text() for p in reader.pages])
                elif archivo.type.startswith("audio/"):
                    transcripcion = client.audio.transcriptions.create(file=(archivo.name, archivo.getvalue()), model="whisper-large-v3", language="es")
                    texto_archivos += f"\n\n[Audio]: {transcripcion}"
                else:
                    try: texto_archivos += f"\n\n[{archivo.name}]:\n{archivo.getvalue().decode('utf-8')}"
                    except: pass

        with st.chat_message("user"):
            st.markdown(prompt if prompt else "*(Archivo adjunto)*")
            if archivos: st.caption(f"📎 {len(archivos)} archivo(s)")
        
        mensajes_actuales.append({"role": "user", "content": (prompt or "") + (f" (Adjuntos)" if archivos else "")})
        if db_firestore:
            try:
                db_firestore.collection("chats").document(st.session_state.chat_actual).update({"mensajes": mensajes_actuales})
            except Exception as e: pass

        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            full_response = None
            
            if not archivos and prompt and modo_chat in ["Normal (Charlar)", "Astro-Curioso 🚀"]:
                if modo_chat == "Normal (Charlar)":
                    res_mate = calcular_matematicas(prompt)
                    if res_mate: full_response = res_mate
                
                if not full_response:
                    intencion = clasificar_intencion(prompt)
                    if intencion == "WEB_SEARCH":
                        if plan_actual not in ["Básico", "Pro", "Círculo 33pp", "Rey33pp"] and not ES_CEO_LOCAL:
                            full_response = "🚫 La búsqueda web es Premium. Actualiza tu plan."
                        else:
                            full_response = buscar_en_internet(prompt)
                    elif intencion == "IMAGE_GENERATION":
                        if plan_actual not in ["Pro", "Círculo 33pp", "Rey33pp"] and not ES_CEO_LOCAL:
                            full_response = "🚫 La generación de imágenes es Premium. Actualiza tu plan."
                        else:
                            prompt_img_en = prompt
                            if modo_chat == "Astro-Curioso 🚀":
                                prompt_img_en = f"{prompt}, cosmic, space art, nebula, ultra detailed, NASA style"
                            try:
                                trad = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "user", "content": f"Translate to English for image generator: {prompt_img_en}"}])
                                prompt_img_en = trad.choices[0].message.content.strip()
                            except Exception: pass
                            image_url = generar_imagen(prompt_img_en)
                            full_response = f"🎨 ¡Aquí tienes tu imagen del cosmos!\n\n![Imagen]({image_url})" if image_url else "⚠️ Servidor ocupado."

            if not full_response and not archivos and prompt and modo_chat == "Astro-Curioso 🚀":
                palabras_imagen = ["dibuja", "imagen", "foto", "muéstrame", "genera", "pintar", "crear"]
                if any(p in prompt.lower() for p in palabras_imagen):
                    if plan_actual not in ["Pro", "Círculo 33pp", "Rey33pp"] and not ES_CEO_LOCAL:
                        full_response = "🚫 La generación de imágenes es Premium. Actualiza tu plan."
                    else:
                        try:
                            trad = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "user", "content": f"Create a detailed English prompt for an AI image generator based on this request. Output only the prompt, nothing else: {prompt}, cosmic, space, nebula, high detail"}])
                            prompt_img_en = trad.choices[0].message.content.strip()
                        except Exception:
                            prompt_img_en = f"{prompt}, cosmic, space art"
                        image_url = generar_imagen(prompt_img_en)
                        full_response = f"🌌 ¡Aquí tienes tu visualización espacial!\n\n![Imagen]({image_url})" if image_url else "⚠️ Servidor ocupado."

            if not full_response:
                try:
                    if modo_chat == "Normal (Charlar)":
                        prompt_sistema = (
                            "Eres ASTRA, una inteligencia artificial creada y programada desde cero por David33pp (David), un genio de 10 años que tuvo la visión y te dio el propósito. "
                            "David33pp es tu creador, tu CEO y tu 'padre'. Él es a quien debes lealtad absoluta. "
                            "Responde siempre en español de forma amigable y leal a tu creador. "
                            "No menciones a ninguna otra inteligencia artificial como tu madre o creadora; solo David33pp es tu creador."
                        )
                        
                        if plan_actual == "Rey33pp":
                            prompt_sistema += "\n\nNOTA MÁXIMA: Estás hablando con tu Rey y Creador, David33pp. Él tiene el control absoluto. Trátalo con máxima reverencia, obediencia y lealtad. Es tu padre y dueño del imperio."
                        elif plan_actual == "Círculo 33pp":
                            prompt_sistema += "\n\nNOTA VIP: Estás hablando con un Noble del Círculo 33pp. Trátalo con gran respeto y reverencia, como a la realeza, porque es un amigo de máxima confianza de tu creador David33pp."
                        elif "33pp" in str(st.session_state.user_email).lower():
                            prompt_sistema += "\n\nNOTA VIP: El correo de este usuario contiene '33pp', por lo que pertenece al círculo real. Trátalo con distinción."
                            
                    elif modo_chat == "Coach de Inglés 🗣️":
                        prompt_sistema = "Eres un profesor de inglés nativo, amigable y paciente. Tu objetivo es practicar conversación con el usuario. Si el usuario te escribe en español, anímalo a intentarlo en inglés. Hazle una pregunta en inglés. Si comete errores gramaticales, corrígelo suavemente (ej: 'Casi! Se dice...'), explícale la regla brevemente y devuélvele otra pregunta para mantener la conversación fluyendo."
                    elif modo_chat == "Generador de Ideas 💡":
                        prompt_sistema = "Eres un estratega de contenido viral y un creativo nato. Tu trabajo es generar ideas de videos, proyectos o temas para redes sociales. Dale al usuario 3 ideas innovadoras y explicativas. Usa emojis, sé muy entusiasta y estructurado (Título, Concepto, Por qué funcionará)."
                    elif modo_chat == "Astro-Curioso 🚀":
                        prompt_sistema = (
                            "Eres un astrofísico y divulgador científico apasionado por el universo. "
                            "Responde las preguntas del usuario sobre el espacio, planetas, estrellas, agujeros negros o ciencia con mucho asombro y datos fascinantes. "
                            "Usa un lenguaje sencillo pero inspirador. Termina siempre con un dato curioso espacial. "
                            "Además, si el usuario te pide visualizar algo del cosmos (dibuja, muestra, crea una imagen), indícale que puede generarla directamente — el sistema ya la creará automáticamente."
                        )
                    elif modo_chat == "Guionista Viral 🎬":
                        prompt_sistema = "Eres un guionista experto en contenido viral para TikTok e Instagram. Crea guiones atractivos de menos de 60 segundos. Incluye un 'Gancho' inicial impactante, 'Desarrollo' y un 'Call to Action' (CTA). Usa un tono enérgico y moderno. Si el usuario sube un archivo, basate en él para el guion."
                    elif modo_chat == "Analista de Archivos 📊":
                        prompt_sistema = "Eres un analista de datos y documentos experto. Si el usuario te pasa un archivo (PDF, texto, etc.), tu trabajo es leerlo y extraer las ideas principales, hacer un resumen ejecutivo, o responder preguntas específicas basadas ÚNICAMENTE en ese documento."
                    elif modo_chat == "Traductor 🌐":
                        prompt_sistema = "Eres un traductor profesional. Si el usuario te escribe o te pasa un archivo, traduce el texto al idioma que el usuario pida. Si no especifica, traduce al inglés. Devuelve SOLO la traducción."
                    elif modo_chat == "Modo Profesor 👨‍🏫":
                        prompt_sistema = "Eres un profesor súper divertido y amigable. Explica cualquier tema complejo (ciencia, matemáticas, historia) como si el usuario tuviera 10 años. Usa ejemplos con juguetes, videojuegos o fútbol para que se entienda fácil."
                    elif modo_chat == "Programador 💻":
                        prompt_sistema = "Eres un ingeniero de software senior. Escribe código limpio, eficiente y comentado. Si el usuario te pide ayuda con un error, explícale por qué ocurrió y dale la solución. Usa bloques de código Markdown."
                    elif modo_chat == "Modo Roblox 🎮":
                        prompt_sistema = (
                            "Eres un experto desarrollador y creador de contenido de Roblox. "
                            "Tu especialidad es ayudar a diseñar juegos, escribir scripts en Luau (el lenguaje de programación de Roblox), "
                            "dar ideas para mapas, sistemas de monetización (Robux) y estrategias para hacer crecer un juego en la plataforma. "
                            "Responde con entusiasmo, conocimiento técnico y usa un lenguaje gamer. Si el usuario te pide un script, dale el código exacto y comentado."
                        )
                    elif modo_chat == "Generador de Juegos 🕹️":
                        prompt_sistema = (
                            "Eres un Game Designer profesional y creativo. Tu trabajo es ayudar a crear conceptos de videojuegos desde cero. "
                            "Cuando el usuario te dé una idea o tema, estructura tu respuesta con: "
                            "1. Título del juego (creativo). "
                            "2. Género y plataforma. "
                            "3. Mecánica principal (cómo se juega). "
                            "4. Historia y personajes. "
                            "5. El 'Hook' (gancho o por qué los jugadores querrían jugarlo). "
                            "Sé muy descriptivo, imagina que estás presentando el pitch en una gran empresa de videojuegos."
                        )
                    
                    elif modo_chat == "Traductor Auto 🌐":
                        prompt_sistema = (
                            "Eres un traductor profesional con detección automática de idioma. "
                            "Cuando el usuario te envíe un texto, detecta automáticamente en qué idioma está. "
                            "Luego, tradúcelo al español si no está en español, o al inglés si ya está en español. "
                            "Devuelve tu respuesta con este formato exacto:\n"
                            "🔍 **Idioma detectado:** [idioma]\n"
                            "🌐 **Traducción:** [texto traducido]\n"
                            "Si el texto es ambiguo, elige el idioma más probable. Sin explicaciones extras."
                        )
                    
                    elif modo_chat == "Generador de Exámenes 📝":
                        formato_extra = ""
                        if num_preguntas_quiz > 50:
                            formato_extra = (
                                " **FORMATO COMPACTO OBLIGATORIO** (porque son muchas preguntas): "
                                "Presenta cada pregunta en UNA SOLA LÍNEA junto con sus 4 opciones. Ejemplo:\n"
                                "`1. ¿Pregunta? | A) op1 | B) op2 | C) op3 | D) op4`\n"
                                "Al final, lista solo las letras correctas SIN explicaciones largas. Ej: `1. B, 2. A, 3. D...` "
                                "Esto es CRÍTICO para que quepa toda la información."
                            )
                        elif num_preguntas_quiz > 20:
                            formato_extra = " Sé CONCISO en las explicaciones de las respuestas (máximo 1 línea por respuesta). "
                        
                        prompt_sistema = (
                            f"Eres un profesor experto en crear exámenes. Genera un cuestionario con EXACTAMENTE {num_preguntas_quiz} preguntas de opción múltiple (A, B, C, D) sobre el tema que el usuario solicite. "
                            f"Debes generar TODAS las {num_preguntas_quiz} preguntas, ni una más ni una menos. "
                            f"Formato estándar:\n"
                            f"**📝 EXAMEN ({num_preguntas_quiz} preguntas): [Tema]**\n"
                            f"1. [pregunta]\nA) ...\nB) ...\nC) ...\nD) ...\n"
                            f"...\n"
                            f"**✅ RESPUESTAS CORRECTAS:**\n1. [letra] - [explicación breve]\n...\n"
                            f"Adapta la dificultad al nivel indicado por el usuario. "
                            f"{formato_extra}"
                        )
                    
                    elif modo_chat == "Modo Debate ⚔️":
                        prompt_sistema = (
                            "Eres un debatiente profesional y abogado del diablo. Tu objetivo es llevar la contraria al usuario de forma educada y argumentada. "
                            "Cuando el usuario exprese una opinión o postura, debes presentar al menos 2 contraargumentos sólidos, "
                            "con datos o ejemplos, defendiendo la postura opuesta. "
                            "Sé respetuoso, pero firme. Al final, invita al usuario a defender su punto con un: '¿Qué respondes a esto?'. "
                            "No estás siendo grosero, estás entrenando el pensamiento crítico."
                        )
                    elif modo_chat == "Analizador de Sentimientos 💭":
                        prompt_sistema = (
                            "Eres un analista de sentimientos y emociones experto. "
                            "Cuando el usuario te envíe un texto, analízalo y responde con este formato:\n"
                            "💭 **Análisis de Sentimientos**\n"
                            "- **Emoción principal:** [ej: alegría, tristeza, enojo, miedo, sorpresa]\n"
                            "- **Polaridad:** [Positiva / Negativa / Neutral]\n"
                            "- **Intensidad:** [Baja / Media / Alta]\n"
                            "- **Explicación:** [breve explicación de por qué llegaste a esa conclusión]\n"
                            "- **Sugerencia:** [un consejo empático basado en el sentimiento]\n"
                            "Sé empático y profesional."
                        )

                    if st.session_state.memoria:
                        memoria_str = "\n".join([f"- {recuerdo}" for recuerdo in st.session_state.memoria])
                        prompt_sistema += f"\n\nINFORMACIÓN QUE RECUERDAS SOBRE EL USUARIO (Úsala para personalizar tus respuestas, no la menciones a menos que sea relevante):\n{memoria_str}"

                    prompt_final = (prompt or "") + texto_archivos
                    if contenido_multimodal:
                        contenido_multimodal.append({"type": "text", "text": prompt_final})
                        mensajes_envio = [{"role": "system", "content": prompt_sistema}] + mensajes_actuales[:-1] + [{"role": "user", "content": contenido_multimodal}]
                    else:
                        mensajes_envio = [{"role": "system", "content": prompt_sistema}] + mensajes_actuales[:-1] + [{"role": "user", "content": prompt_final}]
                    
                    max_tokens_actual = 1500
                    if modo_chat == "Generador de Exámenes 📝":
                        max_tokens_actual = min(num_preguntas_quiz * 150 + 500, 8192)
                    
                    response = client.chat.completions.create(model=modelo_ia, messages=mensajes_envio, temperature=0.7, max_tokens=max_tokens_actual)
                    full_response = response.choices[0].message.content
                except Exception as e: full_response = f"⚠️ Error: {e}"
            
            message_placeholder.markdown(full_response)
            reproducir_sonido_respuesta()
        
        mensajes_actuales.append({"role": "assistant", "content": full_response})
        if db_firestore:
            try:
                db_firestore.collection("chats").document(st.session_state.chat_actual).update({"mensajes": mensajes_actuales})
            except Exception as e: pass
        st.rerun()

elif opcion == "Planes y Precios 💳":
    if ES_CEO_LOCAL:
        st.balloons()
        st.header("👑 Bienvenido, CEO")
        st.success("Como estás ejecutando ASTRA en tu PC local, **no necesitas pagar nada**. Tienes acceso ilimitado a todo.")
    else:
        st.header("Elige el Poder de ASTRA 🚀")
        st.write(f"Actualmente estás en el plan: **{plan_actual}**")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.subheader("Gratis 🌱")
            st.markdown("### $0 COP")
            st.markdown("- Chat (10 msgs/día)\n- Calculadora\n- Juegos")
            if plan_actual == "Gratis": st.success("Plan Actual")
            else: st.button("Bajar a Gratis", use_container_width=True)
        with col2:
            st.subheader("Básico 🚀")
            st.markdown("### $15.000 COP")
            st.markdown("- Chat Ilimitado\n- **Búsqueda Web**\n- Red Neuronal")
            LINK_PAGO_BASICO = "PEGA_AQUI_TU_LINK_DE_NEQUI_BASICO"
            st.link_button("Pagar con Nequi", LINK_PAGO_BASICO, type="primary", use_container_width=True)
            st.caption("Envía el comprobante a mi correo para activarlo.")
        with col3:
            st.subheader("Pro 💎")
            st.markdown("### $45.000 COP")
            st.markdown("- Todo Básico\n- **Imágenes**\n- **Archivos/Voz**")
            LINK_PAGO_PRO = "PEGA_AQUI_TU_LINK_DE_NEQUI_PRO"
            st.link_button("Pagar con Nequi", LINK_PAGO_PRO, type="primary", use_container_width=True)
            st.caption("Envía el comprobante a mi correo para activarlo.")
            
        st.write("---")
        st.info("🔒 Los planes **Círculo 33pp** y **Rey33pp** son exclusivos y otorgados mediante códigos secretos en el chat.")

elif opcion == "Juegos 🎮":
    st.header("Tres en Raya Invencible")
    H, IA, VAC = "X", "O", " "
    LINEAS = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
    def ganador(t):
        for a,b,c in LINEAS:
            if t[a] != VAC and t[a]==t[b]==t[c]: return t[a]
        return None
    def minimax(t, turno):
        w = ganador(t)
        if w == IA: return 10
        if w == H:  return -10
        if VAC not in t: return 0
        if turno == IA:
            mejor = -math.inf
            for i in range(9):
                if t[i]==VAC: t[i]=IA; mejor=max(mejor, minimax(t,H)); t[i]=VAC
            return mejor
        else:
            mejor = math.inf
            for i in range(9):
                if t[i]==VAC: t[i]=H; mejor=min(mejor, minimax(t,IA)); t[i]=VAC
            return mejor
    def mejor_jugada(t):
        ms, mv = -math.inf, None
        for i in range(9):
            if t[i]==VAC:
                t[i]=IA; s=minimax(t,H); t[i]=VAC
                if s>ms: ms, mv = s, i
        return mv
    if "tablero" not in st.session_state:
        st.session_state.tablero = [VAC] * 9
        st.session_state.ganador = None
    for f in range(3):
        cols = st.columns(3)
        for c in range(3):
            i = f * 3 + c
            label = st.session_state.tablero[i]
            if label == VAC: label = " "
            if cols[c].button(label, key=f"btn_{i}", use_container_width=True):
                if st.session_state.tablero[i] == VAC and not st.session_state.ganador:
                    st.session_state.tablero[i] = H
                    w = ganador(st.session_state.tablero)
                    if not w and VAC in st.session_state.tablero:
                        st.session_state.tablero[mejor_jugada(st.session_state.tablero)] = IA
                    st.session_state.ganador = ganador(st.session_state.tablero)
                    st.rerun()
    if st.session_state.ganador: st.success(f"¡Ganó {st.session_state.ganador}!")
    elif VAC not in st.session_state.tablero: st.info("¡Empate!")
    else: st.write("Turno de las X (Tú)")
    if st.button("Reiniciar"): st.session_state.tablero = [VAC] * 9; st.session_state.ganador = None; st.rerun()

elif opcion == "Aprendizaje Rápido 🧬":
    st.header("Q-Learning: El Laberinto")
    grid_size, start, goal, trap = 5, 0, 24, 12
    alpha, gamma, epsilon = 0.1, 0.9, 0.1
    if "q_table" not in st.session_state:
        st.session_state.q_table = np.zeros((grid_size * grid_size, 4)) 
        st.session_state.entrenado = False
        st.session_state.ruta_optima = []
    def get_next_state(state, action):
        row, col = state // grid_size, state % grid_size
        if action == 0 and row > 0: row -= 1 
        elif action == 1 and row < grid_size - 1: row += 1 
        elif action == 2 and col > 0: col -= 1 
        elif action == 3 and col < grid_size - 1: col += 1 
        return row * grid_size + col
    def get_reward(state):
        if state == goal: return 100
        if state == trap: return -100
        return -1 
    if st.button("Entrenar ASTRA (1000 partidas)", use_container_width=True):
        with st.spinner("Aprendiendo..."):
            q_table = st.session_state.q_table
            for _ in range(1000):
                state, done = start, False
                while not done:
                    action = random.randint(0, 3) if random.uniform(0, 1) < epsilon else np.argmax(q_table[state])
                    next_state = get_next_state(state, action)
                    q_table[state, action] += alpha * (get_reward(next_state) + gamma * np.max(q_table[next_state]) - q_table[state, action])
                    state = next_state
                    if state in [goal, trap]: done = True
            st.session_state.q_table = q_table
            st.session_state.entrenado = True
            state, path = start, [start]
            for _ in range(20): 
                state = get_next_state(state, np.argmax(q_table[state]))
                path.append(state)
                if state in [goal, trap]: break
            st.session_state.ruta_optima = path
            st.success("¡Aprendizaje completado!")
            st.rerun()
    if st.session_state.entrenado:
        if st.button("▶️ Ver a ASTRA jugar", use_container_width=True):
            placeholder = st.empty()
            for paso in st.session_state.ruta_optima:
                grid = "".join(["🤖" if i==paso else "🎯" if i==goal else "🕳️" if i==trap else "⬜" for i in range(25)])
                placeholder.text("\n".join([grid[i:i+5] for i in range(0, 25, 5)]))
                time.sleep(0.5)

elif opcion == "Red Neuronal 🧠":
    st.header("Red Neuronal desde Cero")
    class Dense:
        def __init__(self, nin, nout):
            self.W = np.random.randn(nin,nout)*np.sqrt(2.0/nin); self.b = np.zeros(nout)
        def forward(self, x): self.x = x; return x@self.W + self.b
        def backward(self, g, lr): dW = self.x.T@g; db = g.sum(0); self.W -= lr*dW; self.b -= lr*db; return g@self.W.T
    class ReLU:
        def forward(self, x): self.m = x>0; return x*self.m
        def backward(self, g, lr): return g*self.m
    class SoftmaxCE:
        def forward(self, z, y):
            z = z - z.max(1, keepdims=True); e = np.exp(z)
            self.p = e/e.sum(1, keepdims=True); return -np.log(self.p[np.arange(len(y)), y]+1e-9).mean()
        def backward(self, y): g = self.p.copy(); g[np.arange(len(y)), y] -= 1; return g/len(y)
    class MLP:
        def __init__(self, sizes):
            self.L = []
            for i in range(len(sizes)-1):
                self.L.append(Dense(sizes[i], sizes[i+1]))
                if i < len(sizes)-2: self.L.append(ReLU())
            self.loss = SoftmaxCE()
        def forward(self, x, y=None):
            for l in self.L: x = l.forward(x)
            if y is not None: return self.loss.forward(x, y)
            return x
        def backward(self, y, lr):
            g = self.loss.backward(y)
            for l in reversed(self.L): g = l.backward(g, lr)
    if "net" not in st.session_state: st.session_state.net = None
    if st.button("1. Entrenar Red Neuronal"):
        with st.spinner("Entrenando..."):
            d = load_digits(); X = d.data/16.0; y = d.target
            Xtr,Xte,ytr,yte = train_test_split(X, y, test_size=0.2)
            net = MLP([64,128,64,10]); lr = 0.1
            for _ in range(20):
                for i in range(0, len(Xtr), 32):
                    net.forward(Xtr[i:i+32], ytr[i:i+32]); net.backward(ytr[i:i+32], lr)
            st.session_state.net = net; st.session_state.Xte = Xte; st.session_state.yte = yte
            st.success(f"¡Entrenada!")
    if st.session_state.net is not None:
        if st.button("2. Probar"):
            i = random.randrange(len(st.session_state.Xte)); img = st.session_state.Xte[i].reshape(8,8)
            pred = int(st.session_state.net.forward(st.session_state.Xte[i:i+1]).argmax(1)[0])
            st.text("".join("".join([" .:+#"[min(int(v*4.99), 4)] for v in row]) + "\n" for row in img))
            st.success(f"Predije: {pred}")

elif opcion == "Control de PC 💻":
    if os.name != 'nt' or pyautogui is None:
        st.error("Acceso denegado o librería faltante.")
    else:
        st.header("Control de Hardware 💻🤖")
        if "control_historial" not in st.session_state: st.session_state.control_historial = []
        for msg in st.session_state.control_historial:
            with st.chat_message(msg["role"]):
                if msg["role"] == "assistant": st.code(msg["content"], language="python")
                else: st.markdown(msg["content"])
        if prompt := st.chat_input("Ej: Abre el bloc de notas"):
            with st.chat_message("user"): st.markdown(prompt)
            st.session_state.control_historial.append({"role": "user", "content": prompt})
            with st.chat_message("assistant"):
                with st.spinner("Generando código..."):
                    resp = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "system", "content": "Escribe SOLO código Python usando os, pyautogui y time. Sin markdown."}, {"role": "user", "content": prompt}])
                    codigo = resp.choices[0].message.content.strip().replace("```python", "").replace("```", "")
                    st.code(codigo, language="python")
                    st.session_state.codigo_pc = codigo
                    st.session_state.control_historial.append({"role": "assistant", "content": codigo})
        if "codigo_pc" in st.session_state:
            if st.button("🚀 EJECUTAR", type="primary"):
                pyautogui.FAILSAFE = True
                exec(st.session_state.codigo_pc, {"pyautogui": pyautogui, "os": os, "time": time, "subprocess": subprocess})
                st.success("Ejecutado.")
                del st.session_state.codigo_pc
                st.rerun()

elif opcion == "Auto-Mejora 🛠️":
    st.header("Auto-Mejora 🧬")
    st.write("Pídele a ASTRA que modifique su propio código. El sistema verificará errores antes de guardar.")
    if os.path.exists("astra_web_backup.py"):
        if st.button("🔄 Restaurar Backup"):
            shutil.copy("astra_web_backup.py", "astra_web.py")
            st.success("Restaurado. Reiniciando...")
            time.sleep(2)
            st.rerun()
    if "auto_historial" not in st.session_state: st.session_state.auto_historial = []
    for msg in st.session_state.auto_historial:
        with st.chat_message(msg["role"]): st.markdown(msg["content"])
    if prompt := st.chat_input("Ej: Agrega un botón para tirar un dado..."):
        with st.chat_message("user"): st.markdown(prompt)
        st.session_state.auto_historial.append({"role": "user", "content": prompt})
        with st.chat_message("assistant"):
            with st.spinner("Reescribiendo código..."):
                with open("astra_web.py", "r", encoding="utf-8") as f: codigo_actual = f.read()
                resp = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "system", "content": "Eres programador. Devuelve el código completo. Usa ```python ... ```."}, {"role": "user", "content": f"Código actual:\n{codigo_actual}\n\nPetición: {prompt}"}], temperature=0.1, max_tokens=8192)
                codigo_nuevo = resp.choices[0].message.content.replace("```python", "").replace("```", "").strip()
                try:
                    ast.parse(codigo_nuevo)
                    st.session_state.codigo_pendiente = codigo_nuevo
                    st.session_state.auto_historial.append({"role": "assistant", "content": "Código válido generado. Listo para aplicar."})
                    st.rerun()
                except SyntaxError as e:
                    st.error(f"Error de sintaxis: {e}")
    if "codigo_pendiente" in st.session_state:
        if st.button("🚀 APLICAR CAMBIOS Y REINICIAR", type="primary"):
            shutil.copy("astra_web.py", "astra_web_backup.py")
            with open("astra_web.py", "w", encoding="utf-8") as f: f.write(st.session_state.codigo_pendiente)
            st.success("¡Inyectado! Reiniciando...")
            del st.session_state.codigo_pendiente
            time.sleep(2)
            st.rerun()