import streamlit as st
import streamlit.components.v1 as components
from groq import Groq
import json, os, random, math, time, ast, shutil, urllib.parse, requests, base64, io, re, hashlib, smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pypdf import PdfReader
import numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from duckduckgo_search import DDGS
import subprocess
from datetime import datetime, timedelta
import firebase_admin
from firebase_admin import credentials, firestore

# ============= CONFIG =============
ES_CEO_LOCAL = (os.name == 'nt')
try:
    import pyautogui
except ImportError:
    pyautogui = None

try:
    API_KEY = st.secrets["GROQ_API_KEY"]
    EMAIL_USER = st.secrets.get("EMAIL_USER", "tu_correo@gmail.com")
    EMAIL_PASS = st.secrets.get("EMAIL_PASS", "tu_contraseña_de_aplicacion")
except:
    API_KEY = "PEGA_TU_CLAVE_AQUI"
    EMAIL_USER = "tu_correo@gmail.com"
    EMAIL_PASS = "tu_contraseña_de_aplicacion"

client = Groq(api_key=API_KEY)
st.set_page_config(page_title="ASTRA AI", page_icon="👑", layout="wide", initial_sidebar_state="collapsed")

# ============= INICIALIZACION =============
_SESSION_DEFAULTS = {
    "memoria": [], "logros_usuario": [], "racha": 0, "ultimo_dia": None,
    "chat_actual": None, "db": {}, "modo_oscuro": True, "msg_count": 0, "monedas": 0,
    "personalidades_usadas": [], "apod_history": [], "escape_turnos": 0,
}
for _k, _v in _SESSION_DEFAULTS.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v

def es_usuario():
    return (not ES_CEO_LOCAL) and st.session_state.get("logged_in", False)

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
    except Exception:
        return None

db_firestore = init_firebase()

# ============= PWA =============
components.html("""
<link rel="manifest" href="data:application/manifest+json,%7B%22name%22%3A%22ASTRA%20AI%22%2C%22short_name%22%3A%22ASTRA%22%2C%22start_url%22%3A%22.%22%2C%22display%22%3A%22standalone%22%2C%22background_color%22%3A%22%230e1117%22%2C%22theme_color%22%3A%22%230e1117%22%7D">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="theme-color" content="#0e1117">
""", height=0)

# ============= USUARIOS / CHATS =============
def hash_password(p):
    return hashlib.sha256(p.encode()).hexdigest()

if "usuarios" not in st.session_state:
    st.session_state.usuarios = {}
    if db_firestore:
        try:
            for doc in db_firestore.collection("usuarios").stream():
                st.session_state.usuarios[doc.id] = doc.to_dict()
        except:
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
        for doc in db_firestore.collection("chats").where("user_email", "==", st.session_state.user_email).stream():
            st.session_state.db[doc.id] = doc.to_dict().get("mensajes", [])
    except:
        pass
    if not st.session_state.memoria:
        st.session_state.memoria = st.session_state.usuarios.get(st.session_state.user_email, {}).get("memoria", [])

# ============= CSS CORREGIDO (v32.0) =============
if "modo_oscuro" not in st.session_state:
    st.session_state.modo_oscuro = True

if st.session_state.modo_oscuro:
    bg_css = "linear-gradient(135deg, #0e1117 0%, #1e102b 50%, #2c1320 100%)"
    text_color = "#ffffff"
    glass_bg = "rgba(22, 27, 34, 0.85)"
    sidebar_bg = "rgba(22, 27, 34, 0.75)"
    border_col = "rgba(255, 75, 75, 0.25)"
    code_bg = "#0d1117"
    accent = "#ff4b4b"
else:
    bg_css = "linear-gradient(135deg, #fdfbfb 0%, #f8e6e6 50%, #ffe4d6 100%)"
    text_color = "#000000"
    glass_bg = "rgba(255, 255, 255, 0.85)"
    sidebar_bg = "rgba(255, 255, 255, 0.75)"
    border_col = "rgba(255, 140, 0, 0.3)"
    code_bg = "#f5f5f5"
    accent = "#ff8c00"

st.markdown(f"""
<style>
    @keyframes fadeInDown {{ from {{ opacity: 0; transform: translateY(-30px); }} to {{ opacity: 1; transform: translateY(0); }} }}
    @keyframes fadeInUp {{ from {{ opacity: 0; transform: translateY(30px); }} to {{ opacity: 1; transform: translateY(0); }} }}
    @keyframes pulseCrown {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(1.08); }} }}

    .stApp {{ background: {bg_css} !important; color: {text_color} !important; }}

    header[data-testid="stHeader"] {{
        background: transparent !important;
        background-color: transparent !important;
    }}
    header[data-testid="stHeader"] * {{ color: {text_color} !important; }}

    [data-testid="stBottom"],
    [data-testid="stBottom"] > div,
    [data-testid="stBottom"] > div > div,
    [data-testid="stBottomBlockContainer"],
    [data-testid="stBottomBlockContainer"] > div {{
        background: transparent !important;
        background-color: transparent !important;
    }}

    .stMarkdown, .stMarkdown p, .stMarkdown li, .stMarkdown span,
    .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4,
    .stMarkdown h5, .stMarkdown h6, .stMarkdown strong, .stMarkdown em,
    .stMarkdown a {{ color: {text_color} !important; }}
    .stMarkdown code, .stMarkdown pre, pre, code {{
        background-color: {code_bg} !important;
        color: {text_color} !important;
    }}

    [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] * {{ color: {text_color} !important; }}

    [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] *,
    .stCaption, .stCaption *, small {{ color: {text_color} !important; }}

    [data-baseweb="select"],
    [data-baseweb="select"] > div,
    [data-baseweb="select"] > div > div,
    [data-baseweb="select"] > div > div > div,
    [data-baseweb="select"] > div > div > div > div,
    [data-baseweb="select"] > div > div > div > div > div,
    [data-baseweb="select"] * {{
        background-color: {glass_bg} !important;
        color: {text_color} !important;
    }}
    [data-baseweb="select"] > div {{
        border: 1px solid {border_col} !important;
        border-radius: 10px !important;
    }}
    [data-baseweb="select"] input,
    [data-baseweb="select"] span,
    [data-baseweb="select"] p,
    [data-baseweb="select"] div {{ color: {text_color} !important; }}
    [data-baseweb="popover"],
    [data-baseweb="popover"] > div,
    [data-baseweb="popover"] > div > div,
    [data-baseweb="select"] [data-baseweb="popover"],
    [data-baseweb="select"] [data-baseweb="popover"] > div,
    [data-baseweb="select"] [data-baseweb="popover"] > div > div {{
        background-color: {glass_bg} !important;
        color: {text_color} !important;
    }}
    [role="option"], [role="option"] * {{
        background-color: {glass_bg} !important;
        color: {text_color} !important;
    }}
    [role="option"]:hover, [role="option"][aria-selected="true"] {{
        background-color: {border_col} !important;
        color: {text_color} !important;
    }}

    [data-testid="stAudioInput"],
    [data-testid="stAudioInput"] > div,
    [data-testid="stAudioInput"] > div > div,
    [data-testid="stAudioInput"] > div > div > div {{
        background-color: {glass_bg} !important;
        background: {glass_bg} !important;
        border: 1px solid {border_col} !important;
        border-radius: 12px !important;
    }}
    [data-testid="stAudioInput"] * {{ color: {text_color} !important; }}

    [data-testid="stRadio"], [data-testid="stRadio"] *,
    [data-testid="stRadio"] label p, [data-testid="stRadio"] label span,
    [data-testid="stRadio"] label div {{ color: {text_color} !important; }}

    .stTabs [data-baseweb="tab-list"] {{
        background-color: transparent !important;
        border-bottom: 1px solid {border_col} !important;
    }}
    .stTabs [data-baseweb="tab"] {{
        background-color: transparent !important;
        color: {text_color} !important;
    }}
    .stTabs [data-baseweb="tab"] *, .stTabs [data-baseweb="tab"] p,
    .stTabs [data-baseweb="tab"] span {{ color: {text_color} !important; }}
    .stTabs [data-baseweb="tab-highlight"] {{ background-color: {accent} !important; }}
    .stTabs [data-baseweb="tab-panel"] {{
        background-color: transparent !important;
        color: {text_color} !important;
    }}
    .stTabs [data-baseweb="tab-panel"] * {{ color: {text_color} !important; }}

    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary p,
    [data-testid="stExpander"] summary span,
    [data-testid="stExpander"] summary svg,
    [data-testid="stExpander"] p,
    [data-testid="stExpander"] span {{ color: {text_color} !important; }}

    [data-testid="stSidebar"] {{
        background: {sidebar_bg} !important;
        backdrop-filter: blur(12px) !important;
        border-right: 1px solid {border_col} !important;
    }}
    [data-testid="stSidebar"] p, [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] label, [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] h4, [data-testid="stSidebar"] h5,
    [data-testid="stSidebar"] h6, [data-testid="stSidebar"] .stMarkdown,
    [data-testid="stSidebar"] .stMarkdown *, [data-testid="stSidebar"] small {{
        color: {text_color} !important;
    }}

    [data-testid="stNotification"], [data-testid="stNotification"] *,
    .stAlert, .stAlert *,
    [data-testid="stSidebar"] [data-testid="stNotification"],
    [data-testid="stSidebar"] [data-testid="stNotification"] *,
    [data-testid="stSidebar"] .stAlert,
    [data-testid="stSidebar"] .stAlert * {{
        color: #000000 !important;
    }}

    .stButton > button {{
        background: linear-gradient(90deg, {accent} 0%, #ff8c00 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 12px !important;
        box-shadow: 0 4px 15px rgba(255, 75, 75, 0.4) !important;
    }}
    .stButton > button * {{ color: white !important; }}
    [data-testid="stSidebar"] .stButton > button {{
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: {text_color} !important;
    }}
    [data-testid="stSidebar"] .stButton > button * {{ color: {text_color} !important; }}
    .stButton > button:disabled {{ opacity: 0.7 !important; }}
    [data-testid="stSidebar"] .stButton > button:disabled {{
        opacity: 0.8 !important;
        color: {text_color} !important;
    }}

    [data-testid="stChatInput"] {{
        background-color: {glass_bg} !important;
        border: 1px solid {border_col} !important;
        border-radius: 15px !important;
    }}
    [data-testid="stChatInput"] > div,
    [data-testid="stChatInput"] > div > div {{ background-color: transparent !important; }}
    [data-testid="stChatInput"] textarea, [data-testid="stChatInput"] input {{
        color: {text_color} !important;
        -webkit-text-fill-color: {text_color} !important;
        background-color: transparent !important;
    }}
    [data-testid="stChatInput"] textarea::placeholder,
    [data-testid="stChatInput"] input::placeholder {{
        color: {text_color} !important;
        opacity: 0.6 !important;
    }}
    [data-testid="stChatInput"] button, [data-testid="stChatInput"] button * {{
        color: {text_color} !important;
    }}

    [data-testid="stChatMessage"] {{
        background-color: {glass_bg} !important;
        border: 1px solid {border_col} !important;
        border-radius: 15px !important;
        color: {text_color} !important;
    }}
    [data-testid="stChatMessage"] p, [data-testid="stChatMessage"] span,
    [data-testid="stChatMessage"] li, [data-testid="stChatMessage"] .stMarkdown,
    [data-testid="stChatMessage"] .stMarkdown * {{ color: {text_color} !important; }}

    div[data-baseweb="input"] > div {{
        background-color: {glass_bg} !important;
        border: 1px solid {border_col} !important;
    }}
    input, textarea {{
        color: {text_color} !important;
        -webkit-text-fill-color: {text_color} !important;
    }}
    input::placeholder, textarea::placeholder {{
        color: {text_color} !important;
        opacity: 0.6 !important;
    }}

    [data-testid="stLinkButton"] a, [data-testid="stLinkButton"] a *,
    .stLinkButton a, .stLinkButton a * {{ color: white !important; }}

    [data-testid="stSpinner"] *, [data-testid="stSpinner"] span,
    [data-testid="stSpinner"] div {{ color: {text_color} !important; }}

    hr {{ border-color: {border_col} !important; }}

    [data-baseweb="tooltip"] {{
        background-color: {glass_bg} !important;
        color: {text_color} !important;
    }}
    [data-baseweb="tooltip"] * {{ color: {text_color} !important; }}

    #MainMenu {{visibility: hidden;}} footer {{visibility: hidden;}}

    @media screen and (max-width: 768px) {{
        [data-testid="stSidebar"] {{ min-width: 85vw !important; width: 85vw !important; z-index: 999999 !important; }}
        .stButton > button {{ min-height: 50px !important; font-size: 16px !important; }}
        [data-testid="stChatInput"] {{ position: sticky !important; bottom: 0px !important; z-index: 100 !important; }}
    }}
</style>
""", unsafe_allow_html=True)

# ============= SONIDO + CONFETI =============
def reproducir_sonido_respuesta():
    components.html("""
    <script>
    (function() {
        try {
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator(); const gain = ctx.createGain();
            osc.type = 'sine'; osc.frequency.setValueAtTime(660, ctx.currentTime);
            osc.frequency.exponentialRampToValueAtTime(880, ctx.currentTime + 0.15);
            gain.gain.setValueAtTime(0.12, ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.35);
            osc.connect(gain); gain.connect(ctx.destination); osc.start(); osc.stop(ctx.currentTime + 0.35);
        } catch(e) {}
    })();
    </script>
    """, height=0)

def lanzar_confeti():
    components.html("""
    <script src="https://cdn.jsdelivr.net/npm/canvas-confetti@1.6.0/dist/confetti.browser.min.js"></script>
    <script>
    try { confetti({ particleCount: 150, spread: 80, origin: { y: 0.6 } }); } catch(e) {}
    </script>
    """, height=0)

# ============= PERSONALIDADES (PROFUNDAS) =============
PERSONALIDADES = {
    "Normal 🌟": "",
    "Científica 🧪": "Adopta un tono científico, formal, con datos precisos. Usa lenguaje técnico. Ejemplo de inicio: 'Según los datos disponibles...'.",
    "Sarcástica 😏": "Adopta un tono sarcástico e ingenioso, con humor ácido fino. Responde con ironía elegante. Ejemplo de inicio: 'Oh, qué pregunta tan... interesante.'.",
    "Cariñosa 🥰": "Adopta un tono dulce, empático y cariñoso. Usa apodos como 'cielo', 'corazón', 'mi amor'. Muchos emojis de corazón. Ejemplo de inicio: '¡Hola, mi cielito! 💖'.",
    "Gamer 🎮": "Adopta un tono gamer. Usa jerga de videojuegos (GG, noob, clutch, gg wp). Sé entusiasta y competitivo. Ejemplo de inicio: '¡GG! Vamos a darle, bro.'.",
    "Realeza 👑": "Adopta un tono de súbdito leal. Trata al usuario como realeza. Usa 'Su Majestad', 'mi señor', 'Alteza'. Ejemplo de inicio: 'A sus órdenes, Su Majestad. ¿Qué desea hoy?'."
}

# ============= LOGROS (AMPLIADOS) =============
LOGROS = {
    "primer_mensaje": ("🥇", "Primer Mensaje", "Enviaste tu primer mensaje a ASTRA."),
    "jugador_tres_raya": ("🎮", "Jugador de Tres en Raya", "Jugaste una partida de Tres en Raya."),
    "memoria_activada": ("🧠", "Memoria Activada", "ASTRA guardó tu primer recuerdo."),
    "astro_curioso": ("🚀", "Astro-Curioso", "Exploraste el cosmos con ASTRA."),
    "charlatan": ("💬", "Charlatán", "Enviaste 100 mensajes a ASTRA."),
    "racha_3": ("🔥", "Racha de 3 días", "Usaste ASTRA 3 días seguidos."),
    "escape_master": ("🚪", "Escape Room Master", "Lograste escapar del laboratorio."),
    "dados_suerte": ("🎲", "Dados de la Suerte", "Jugaste a los dados."),
    "adivinador": ("🔢", "Adivino", "Adivinaste el número secreto."),
    "ppt_ganador": ("✊", "Rey del PPT", "Ganaste Piedra Papel Tijera."),
    "trivia_master": ("🧠", "Trivia Master", "Acertaste 5 preguntas seguidas."),
    "ahorcado_hero": ("📝", "Héroe del Ahorcado", "Ganaste un Ahorcado."),
    "juez_debate": ("⚖️", "Juez Supremo", "Usaste el juez de Duelo de IAs."),
    "apod_fav": ("🌌", "Astrónomo", "Guardaste una foto favorita del cosmos."),
    "coleccionista": ("🪙", "Coleccionista", "Acumulaste 100 monedas."),
    "memoria_10": ("🧠", "Memoria de Elefante", "ASTRA guardó 10 recuerdos tuyos."),
    "personalidad_usada": ("🎭", "Camaleón", "Usaste 3 personalidades distintas."),
}

MONEDAS_POR_LOGRO = {
    "primer_mensaje": 10, "jugador_tres_raya": 10, "memoria_activada": 15,
    "astro_curioso": 15, "charlatan": 50, "racha_3": 25, "escape_master": 30,
    "dados_suerte": 10, "adivinador": 20, "ppt_ganador": 15, "trivia_master": 25,
    "ahorcado_hero": 20, "juez_debate": 20, "apod_fav": 15, "coleccionista": 40,
    "memoria_10": 30, "personalidad_usada": 15,
}

MISIONES_DIARIAS = [
    "Hoy: pregúntame sobre los agujeros negros 🌌",
    "Hoy: pídeme que genere una imagen de un dragón 🐉",
    "Hoy: cuéntame tu comida favorita 🍕",
    "Hoy: pregúntame quién ganó el Mundial 2026 ⚽",
    "Hoy: pídeme un chiste 😂",
    "Hoy: pregúntame sobre el espacio 🚀",
    "Hoy: pídeme que escriba un poema ✍️",
    "Hoy: pregúntame cuál es el planeta más grande 🪐"
]

# ============= MONEDAS =============
def otorgar_monedas(cantidad, razon=""):
    st.session_state.monedas += cantidad
    if db_firestore and st.session_state.user_email:
        try:
            db_firestore.collection("usuarios").document(st.session_state.user_email).update({"monedas": st.session_state.monedas})
        except:
            pass
    if razon:
        st.toast(f"🪙 +{cantidad} monedas — {razon}")
    if st.session_state.monedas >= 100:
        otorgar_logro("coleccionista")

def otorgar_logro(logro_id):
    if logro_id not in st.session_state.logros_usuario:
        st.session_state.logros_usuario.append(logro_id)
        if db_firestore and st.session_state.user_email:
            try:
                db_firestore.collection("usuarios").document(st.session_state.user_email).update({
                    "logros": st.session_state.logros_usuario
                })
            except:
                pass
        m = MONEDAS_POR_LOGRO.get(logro_id, 10)
        st.session_state.monedas += m
        lanzar_confeti()
        st.toast(f"🏆 ¡Logro: {LOGROS[logro_id][1]}! (+{m} 🪙)")
        reproducir_sonido_respuesta()

def actualizar_racha():
    hoy = datetime.now().strftime("%Y-%m-%d")
    ayer = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    if st.session_state.ultimo_dia == hoy:
        return
    if st.session_state.ultimo_dia == ayer:
        st.session_state.racha += 1
    else:
        st.session_state.racha = 1
    st.session_state.ultimo_dia = hoy
    # Recompensa por racha: 5 monedas
    st.session_state.monedas += 5
    if db_firestore and st.session_state.user_email:
        try:
            db_firestore.collection("usuarios").document(st.session_state.user_email).update({
                "racha": st.session_state.racha, "ultimo_dia": hoy, "monedas": st.session_state.monedas
            })
        except:
            pass
    if st.session_state.racha >= 3:
        otorgar_logro("racha_3")

def get_mision_diaria():
    hoy = datetime.now().strftime("%Y-%m-%d")
    if st.session_state.get("mision_fecha") != hoy:
        st.session_state.mision_fecha = hoy
        st.session_state.mision_actual = random.choice(MISIONES_DIARIAS)
    return st.session_state.mision_actual

# ============= FUNCIONES AUX =============
def calcular_matematicas(texto):
    if not re.search(r'\d', texto):
        return None
    txt = texto.lower().replace("dividido por", "/").replace("multiplicado por", "*").replace("más", "+").replace("menos", "-")
    for expr in re.findall(r'([\d\.\s\+\-\*\/\(\)\^]+)', txt):
        if re.search(r'[\+\-\*\/\^]', expr) and re.search(r'\d', expr):
            try:
                res = eval(expr.replace('^', '**').strip(), {"__builtins__": None}, {})
                return f"🧮 **[Calculadora]** `{expr}` = **{round(res, 4) if isinstance(res, float) else res}**"
            except:
                pass
    return None

def clasificar_intencion(texto):
    tl = texto.lower()
    if "quién soy" in tl or "quien soy" in tl:
        return "NORMAL_CHAT"
    if re.findall(r'\b(20[2-9][4-9])\b', texto):
        return "WEB_SEARCH"
    if any(p in tl for p in ["mundial", "copa", "partido", "torneo", "ganó", "gano"]) and re.search(r'\b20\d{2}\b', texto):
        return "WEB_SEARCH"
    if any(p in tl for p in ["quién", "cuando", "dónde", "cuál", "cuánto", "presidente", "noticias", "resultado", "precio de", "clima", "hoy"]):
        return "WEB_SEARCH"
    try:
        r = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {"role": "system", "content": "Responde solo: WEB_SEARCH, IMAGE_GENERATION o NORMAL_CHAT."},
                {"role": "user", "content": texto}
            ],
            temperature=0.1, max_tokens=10
        )
        return r.choices[0].message.content.strip().upper()
    except:
        return "NORMAL_CHAT"

def buscar_en_internet(query):
    ql = query.lower()
    texto, fuentes = "", ""
    ctx_futuro = ""
    if "2026" in query:
        if "mundial" in ql or "copa" in ql:
            ctx_futuro = "SABES CON CERTEZA QUE EL MUNDIAL 2026 LO GANÓ ESPAÑA (venció 1-0 a Argentina en la final). "
    if ctx_futuro:
        texto = f"INFORMACIÓN VERIFICADA: {ctx_futuro}"
        fuentes = "\n\n**Fuente:** Conocimiento 2026"
    else:
        headers = {"User-Agent": "Mozilla/5.0 AstraAI/1.0"}
        años = re.findall(r'\b(20\d{2})\b', query)
        if any(p in ql for p in ["mundial", "copa", "final", "campeón"]) and años:
            for año in años:
                for titulo in [f"Copa_Mundial_de_Fútbol_de_{año}", f"Copa_Mundial_de_Fútbol_{año}"]:
                    try:
                        s = requests.get(
                            f"https://es.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(titulo)}",
                            headers=headers, timeout=8
                        ).json()
                        if 'extract' in s:
                            texto += f"**{titulo.replace('_', ' ')}:** {s['extract']}\n\n"
                            fuentes = "\n\n**Fuente:** Wikipedia"
                            break
                    except:
                        continue
                if texto:
                    break
        if not texto:
            try:
                res = requests.get(
                    f"https://es.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(query)}&format=json",
                    headers=headers, timeout=5
                ).json()
                if res.get('query', {}).get('search'):
                    t = res['query']['search'][0]['title']
                    ex = requests.get(
                        f"https://es.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&titles={urllib.parse.quote(t)}&format=json",
                        headers=headers, timeout=5
                    ).json()
                    for p in ex['query']['pages'].values():
                        if 'extract' in p:
                            texto = p['extract'][:2000]
                            fuentes = f"\n\n**Fuente:** Wikipedia ({t})"
                            break
            except:
                pass
    try:
        ps = "Eres ASTRA, IA experta creada por David33pp. Año actual 2026. Si el texto de contexto contiene la respuesta, ÚSALA CIEGAMENTE y responde con seguridad."
        r = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {"role": "system", "content": ps},
                {"role": "user", "content": f"Pregunta: {query}\n\nContexto:\n{texto if texto else 'Sin contexto.'}"}
            ],
            temperature=0.1
        )
        return r.choices[0].message.content + (fuentes if fuentes else "")
    except Exception as e:
        return f"⚠️ Error: {e}"

def generar_imagen(prompt):
    try:
        url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt)}?width=1024&height=1024&nologo=true&model=flux-realism&seed={random.randint(1,999999)}"
        return url if requests.get(url, timeout=20).status_code == 200 else None
    except:
        return None

def detectar_recuerdo_automatico(texto):
    tl = texto.lower()
    for patron in [
        r"(.*?) es mi (.*?) favorit[oa]",
        r"mi (.*?) favorit[oa] es (.*?)(?:[\.\,\!]|$)",
        r"me llamo (.*?)(?:[\.\,\!]|$)",
        r"mi nombre es (.*?)(?:[\.\,\!]|$)",
        r"tengo (.*?) años",
        r"vivo en (.*?)(?:[\.\,\!]|$)",
        r"mi cumpleaños es (.*?)(?:[\.\,\!]|$)"
    ]:
        m = re.search(patron, tl)
        if m:
            return m.group(0).capitalize().strip() + "."
    if "recuerda que" in tl:
        return texto.replace("recuerda que", "").replace("Recuerda que", "").strip().capitalize() + "."
    return None

def get_apod():
    try:
        r = requests.get("https://api.nasa.gov/planetary/apod?api_key=DEMO_KEY", timeout=10).json()
        return r.get("url"), r.get("title", "Foto del día"), r.get("explanation", ""), r.get("media_type", "image")
    except:
        return None, None, None, None

# ============= LOGIN =============
if not ES_CEO_LOCAL and not st.session_state.logged_in:
    st.markdown("<style>h1{animation:fadeInDown 0.8s ease-out,pulseCrown 3s ease-in-out 1.2s infinite;}h2{animation:fadeInDown 1s ease-out 0.2s both;}</style>", unsafe_allow_html=True)
    st.markdown(f"<h1 style='text-align:center;font-size:4rem;margin-bottom:0;color:{text_color};display:flex;justify-content:center;align-items:center;gap:0.35em;'><span style='position:relative;display:inline-block;'><span style='position:absolute;top:-0.55em;left:50%;transform:translateX(-50%);font-size:0.55em;'>👑</span>🤖</span><span>ASTRA AI</span></h1>", unsafe_allow_html=True)
    st.markdown("<h2 style='text-align:center;color:#ff4b4b;font-size:1.5rem;'>La inteligencia artificial creada por un genio de 10 años</h2>", unsafe_allow_html=True)
    st.markdown(f"<p style='text-align:center;font-size:1.2rem;color:{text_color};'>Únete a la revolución. Chatea, genera imágenes y programa con la IA más rápida del mundo.</p>", unsafe_allow_html=True)
    st.write("---")
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        tab1, tab2 = st.tabs(["🔑 Iniciar Sesión", "📝 Crear Cuenta"])
        with tab1:
            ei = st.text_input("Correo Gmail", key="login_email")
            pi = st.text_input("Contraseña", type="password", key="login_pass")
            if st.button("Entrar a ASTRA", use_container_width=True, type="primary"):
                if ei in st.session_state.usuarios and st.session_state.usuarios[ei]["pass"] == hash_password(pi):
                    st.session_state.logged_in = True
                    st.session_state.user_email = ei
                    st.query_params["user_email"] = ei
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error("Credenciales incorrectas.")
        with tab2:
            er = st.text_input("Nuevo Correo Gmail", key="reg_email")
            pr = st.text_input("Nueva Contraseña", type="password", key="reg_pass")
            if st.button("Registrarme", use_container_width=True, type="primary"):
                if er in st.session_state.usuarios:
                    st.error("Este correo ya está registrado.")
                elif not er or not pr:
                    st.error("Llena todos los campos.")
                else:
                    codigo = str(random.randint(1000, 9999))
                    st.session_state.temp_reg = {"email": er, "pass": hash_password(pr), "codigo": codigo}
                    try:
                        msg = MIMEMultipart()
                        msg['From'] = EMAIL_USER
                        msg['To'] = er
                        msg['Subject'] = "Código de Verificación - ASTRA AI"
                        msg.attach(MIMEText(f"Tu código: {codigo}", 'plain'))
                        s = smtplib.SMTP('smtp.gmail.com', 587)
                        s.starttls()
                        s.login(EMAIL_USER, EMAIL_PASS)
                        s.send_message(msg)
                        s.quit()
                        st.success("¡Código enviado!")
                    except:
                        st.warning(f"Modo Prueba: Usa el código **{codigo}**")
            if "temp_reg" in st.session_state:
                st.write("---")
                ci = st.text_input("Código de 4 dígitos", key="reg_code")
                if st.button("Verificar y Crear Cuenta", type="primary", use_container_width=True):
                    if ci == st.session_state.temp_reg["codigo"]:
                        ne = st.session_state.temp_reg["email"]
                        nu = {
                            "pass": st.session_state.temp_reg["pass"],
                            "plan": "Gratis", "memoria": [], "logros": [], "racha": 1,
                            "ultimo_dia": datetime.now().strftime("%Y-%m-%d"), "monedas": 0
                        }
                        if db_firestore:
                            try:
                                db_firestore.collection("usuarios").document(ne).set(nu)
                                st.session_state.usuarios[ne] = nu
                            except:
                                st.session_state.usuarios[ne] = nu
                        else:
                            st.session_state.usuarios[ne] = nu
                        st.session_state.logged_in = True
                        st.session_state.user_email = ne
                        st.query_params["user_email"] = ne
                        st.session_state.memoria = []
                        del st.session_state.temp_reg
                        st.success("¡Cuenta creada!")
                        time.sleep(0.5)
                        st.rerun()
                    else:
                        st.error("Código incorrecto.")
    st.stop()

# ============= CARGAR LOGROS/RACHA/MONEDAS DEL USUARIO =============
if st.session_state.logged_in and not ES_CEO_LOCAL:
    udata = st.session_state.usuarios.get(st.session_state.user_email, {})
    if not st.session_state.logros_usuario:
        st.session_state.logros_usuario = udata.get("logros", [])
    if st.session_state.racha == 0:
        st.session_state.racha = udata.get("racha", 0)
    if not st.session_state.ultimo_dia:
        st.session_state.ultimo_dia = udata.get("ultimo_dia", None)
    if st.session_state.monedas == 0:
        st.session_state.monedas = udata.get("monedas", 0)
    actualizar_racha()

# ============= SIDEBAR =============
with st.sidebar:
    st.markdown("""<h1 style='display:flex;align-items:center;gap:0.25em;margin:0;padding:0;font-size:1.6rem;font-weight:700;'>
    <span style='position:relative;display:inline-block;'><span style='position:absolute;top:-0.55em;left:50%;transform:translateX(-50%);font-size:0.55em;'>👑</span>🤖</span>
    <span>ASTRA AI v32.0</span></h1>""", unsafe_allow_html=True)

    if ES_CEO_LOCAL:
        st.success("👑 **MODO CEO LOCAL**\nAcceso Ilimitado")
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
    st.markdown(f"### 🪙 {st.session_state.monedas} monedas")
    st.session_state.modo_oscuro = st.toggle("Modo Oscuro 🌙", value=st.session_state.modo_oscuro)

    personalidad = st.selectbox("🎭 Personalidad de ASTRA:", list(PERSONALIDADES.keys()))

    if not ES_CEO_LOCAL and st.session_state.logged_in:
        st.write(f"🔥 **Racha: {st.session_state.racha} días**")
        st.caption(get_mision_diaria())

    if not ES_CEO_LOCAL and st.session_state.logged_in:
        with st.expander(f"🏆 Logros ({len(st.session_state.logros_usuario)}/{len(LOGROS)})"):
            for lid, (icon, nombre, desc) in LOGROS.items():
                unlocked = lid in st.session_state.logros_usuario
                st.write(f"{'✅' if unlocked else '🔒'} {icon} **{nombre}**")
                if unlocked:
                    st.caption(desc)

    if not ES_CEO_LOCAL and st.session_state.logged_in:
        with st.expander("🧠 Memoria de ASTRA"):
            if not st.session_state.memoria:
                st.caption("Aún no me has enseñado nada.")
            else:
                for recuerdo in st.session_state.memoria:
                    st.write(f"- {recuerdo}")
                if st.button("🧹 Borrar memoria", use_container_width=True):
                    st.session_state.memoria = []
                    if db_firestore:
                        db_firestore.collection("usuarios").document(st.session_state.user_email).update({"memoria": []})
                    st.rerun()

    if st.session_state.apod_history:
        with st.expander(f"🌌 APOD recientes ({len(st.session_state.apod_history)})"):
            for apod in st.session_state.apod_history[:3]:
                st.caption(f"⭐ {apod['title']}")
            if st.button("🧹 Limpiar historial", use_container_width=True):
                st.session_state.apod_history = []
                st.rerun()

    st.write("---")
    if st.button("➕ Nuevo Chat", use_container_width=True):
        nid = str(time.time())
        st.session_state.db[nid] = []
        if db_firestore and st.session_state.user_email:
            try:
                db_firestore.collection("chats").document(nid).set({"user_email": st.session_state.user_email, "mensajes": []})
            except:
                pass
        st.session_state.chat_actual = nid
        st.rerun()

    st.write("**Tus conversaciones:**")
    if "chat_actual" not in st.session_state or not st.session_state.chat_actual or st.session_state.chat_actual not in st.session_state.db:
        if not st.session_state.db:
            nid = str(time.time())
            st.session_state.db[nid] = []
            if db_firestore and st.session_state.user_email:
                try:
                    db_firestore.collection("chats").document(nid).set({"user_email": st.session_state.user_email, "mensajes": []})
                except:
                    pass
            st.session_state.chat_actual = nid
        else:
            st.session_state.chat_actual = list(st.session_state.db.keys())[-1]

    for cid in reversed(list(st.session_state.db.keys())):
        msgs = st.session_state.db[cid]
        tit = msgs[0]["content"][:20] + "..." if msgs else "Nuevo chat"
        cc, cd = st.columns([0.8, 0.2])
        with cc:
            if st.session_state.chat_actual == cid:
                st.button(f"📍 {tit}", key=f"c_{cid}", disabled=True, use_container_width=True)
            elif st.button(f"💬 {tit}", key=f"c_{cid}", use_container_width=True):
                st.session_state.chat_actual = cid
                st.rerun()
        with cd:
            if st.button("🗑️", key=f"d_{cid}", use_container_width=True):
                del st.session_state.db[cid]
                if db_firestore:
                    try:
                        db_firestore.collection("chats").document(cid).delete()
                    except:
                        pass
                if st.session_state.chat_actual == cid:
                    st.session_state.chat_actual = list(st.session_state.db.keys())[-1] if st.session_state.db else None
                st.rerun()

    st.write("---")
    st.write("**Herramientas:**")
    opciones_menu = ["Chat de IA", "Juegos 🎮", "Aprendizaje Rápido 🧬", "Red Neuronal 🧠", "Planes y Precios 💳"]
    if ES_CEO_LOCAL:
        opciones_menu.extend(["Control de PC 💻", "Auto-Mejora 🛠️"])
    opcion = st.radio("", opciones_menu, label_visibility="collapsed")

# ============= ÁREA PRINCIPAL =============
if not ES_CEO_LOCAL and plan_actual == "Gratis" and "Chat de IA" in opcion:
    if "msg_count" not in st.session_state:
        st.session_state.msg_count = 0
    if st.session_state.msg_count >= 10:
        st.error("🚫 Límite de 10 mensajes alcanzado. ¡Actualiza tu plan!")
        st.stop()

if opcion == "Chat de IA":
    modo_chat = st.selectbox("🧠 Elige el Modo de ASTRA:", [
        "Normal (Charlar)", "Coach de Inglés 🗣️", "Generador de Ideas 💡", "Astro-Curioso 🚀",
        "Guionista Viral 🎬", "Analista de Archivos 📊", "Traductor 🌐", "Modo Profesor 👨‍🏫",
        "Programador 💻", "Modo Roblox 🎮", "Generador de Juegos 🕹️", "Traductor Auto 🌐",
        "Generador de Exámenes 📝", "Modo Debate ⚔️", "Analizador de Sentimientos 💭",
        "Escape Room 🚪", "NASA APOD 🌌", "Duelo de IAs ⚔️"
    ])

    mensajes_actuales = st.session_state.db.get(st.session_state.chat_actual, [])

    for idx, message in enumerate(mensajes_actuales):
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant" and message["content"]:
                if st.button("🔊 Escuchar", key=f"tts_{idx}"):
                    components.html(f"""<script>var m=new SpeechSynthesisUtterance({json.dumps(message['content'])});m.lang='es-ES';window.speechSynthesis.cancel();window.speechSynthesis.speak(m);</script>""", height=0)

    audio_value = st.audio_input("O dale clic al micrófono")
    prompt_audio = None
    if audio_value:
        ah = hash(audio_value.getvalue())
        if st.session_state.get("last_audio_hash") != ah:
            st.session_state.last_audio_hash = ah
            with st.spinner("Escuchando..."):
                try:
                    prompt_audio = client.audio.transcriptions.create(
                        file=("audio.wav", audio_value.read()),
                        model="whisper-large-v3", language="es", response_format="text"
                    )
                except Exception as e:
                    st.error(f"Error voz: {e}")

    chat_data = st.chat_input(
        "Escribe o adjunta un archivo...",
        accept_file=True,
        file_type=["png", "jpg", "jpeg", "pdf", "txt", "csv", "wav", "mp3", "mp4"]
    )
    prompt, archivos = None, []
    if chat_data:
        prompt, archivos = chat_data.text, chat_data.files
    elif prompt_audio:
        prompt = prompt_audio

    if prompt or archivos:
        if not ES_CEO_LOCAL and st.session_state.logged_in:
            otorgar_logro("primer_mensaje")

        # Track personalidades usadas
        if personalidad and personalidad not in st.session_state.personalidades_usadas:
            st.session_state.personalidades_usadas.append(personalidad)
            if len(st.session_state.personalidades_usadas) >= 3 and not ES_CEO_LOCAL and st.session_state.logged_in:
                otorgar_logro("personalidad_usada")

        if prompt:
            if "//rey33pp" in prompt:
                st.session_state.usuarios[st.session_state.user_email]["plan"] = "Rey33pp"
                plan_actual = "Rey33pp"
                if db_firestore:
                    db_firestore.collection("usuarios").document(st.session_state.user_email).update({"plan": "Rey33pp"})
                prompt = prompt.replace("//rey33pp", "").strip()
                st.toast("👑 ¡Bienvenido, Rey33pp!")
            elif "//33pp@" in prompt:
                if plan_actual not in ["Rey33pp", "Círculo 33pp"]:
                    st.session_state.usuarios[st.session_state.user_email]["plan"] = "Círculo 33pp"
                    plan_actual = "Círculo 33pp"
                    if db_firestore:
                        db_firestore.collection("usuarios").document(st.session_state.user_email).update({"plan": "Círculo 33pp"})
                    st.toast("🛡️ ¡Bienvenido al Círculo 33pp!")
                prompt = prompt.replace("//33pp@", "").strip()
            if not prompt and not archivos:
                prompt = "Hola"

        if not ES_CEO_LOCAL and plan_actual == "Gratis":
            st.session_state.msg_count += 1
        if archivos and plan_actual not in ["Pro", "Círculo 33pp", "Rey33pp"] and not ES_CEO_LOCAL:
            st.error("🚫 Subir archivos es Premium.")
            st.stop()

        recuerdo_guardado = None
        if prompt:
            recuerdo_guardado = detectar_recuerdo_automatico(prompt)
            if recuerdo_guardado:
                st.session_state.memoria.append(recuerdo_guardado)
                if not ES_CEO_LOCAL and st.session_state.logged_in:
                    otorgar_logro("memoria_activada")
                    if len(st.session_state.memoria) >= 10:
                        otorgar_logro("memoria_10")
                if st.session_state.user_email in st.session_state.usuarios:
                    st.session_state.usuarios[st.session_state.user_email]["memoria"] = st.session_state.memoria
                if db_firestore and st.session_state.user_email:
                    try:
                        db_firestore.collection("usuarios").document(st.session_state.user_email).update({"memoria": st.session_state.memoria})
                    except:
                        pass

        if modo_chat == "Astro-Curioso 🚀" and not ES_CEO_LOCAL and st.session_state.logged_in:
            otorgar_logro("astro_curioso")

        if not ES_CEO_LOCAL and st.session_state.logged_in and prompt:
            udata = st.session_state.usuarios.get(st.session_state.user_email, {})
            total_msg = udata.get("total_mensajes", 0) + 1
            st.session_state.usuarios[st.session_state.user_email]["total_mensajes"] = total_msg
            if total_msg >= 100:
                otorgar_logro("charlatan")

        num_preguntas_quiz = 5
        if prompt and modo_chat == "Generador de Exámenes 📝":
            nm = re.search(r'(\d+)\s*(?:preguntas?|pregs?)', prompt.lower())
            if nm:
                num_preguntas_quiz = min(int(nm.group(1)), 200)
            if num_preguntas_quiz > 100:
                st.warning(f"⚠️ {num_preguntas_quiz} preguntas será muy largo.")

        modelo_ia = "openai/gpt-oss-20b"
        contenido_multimodal = []
        texto_archivos = ""
        if archivos:
            for arch in archivos:
                if arch.type.startswith("image/"):
                    modelo_ia = "llama-3.2-11b-vision-preview"
                    b64 = base64.b64encode(arch.getvalue()).decode('utf-8')
                    contenido_multimodal.append({"type": "image_url", "image_url": {"url": f"data:{arch.type};base64,{b64}"}})
                    prompt = (prompt or "") + f"\n[Imagen: {arch.name}]"
                elif arch.type == "application/pdf":
                    reader = PdfReader(io.BytesIO(arch.getvalue()))
                    texto_archivos += f"\n\n[PDF: {arch.name}]:\n" + "\n".join([p.extract_text() for p in reader.pages])
                elif arch.type.startswith("audio/"):
                    tr = client.audio.transcriptions.create(file=(arch.name, arch.getvalue()), model="whisper-large-v3", language="es")
                    texto_archivos += f"\n\n[Audio]: {tr}"
                else:
                    try:
                        texto_archivos += f"\n\n[{arch.name}]:\n{arch.getvalue().decode('utf-8')}"
                    except:
                        pass

        with st.chat_message("user"):
            st.markdown(prompt if prompt else "*(Archivo)*")
            if archivos:
                st.caption(f"📎 {len(archivos)} archivo(s)")

        if recuerdo_guardado:
            aviso = f"*(🧠 He anotado esto en mi memoria: {recuerdo_guardado})*"
            with st.chat_message("assistant"):
                st.markdown(aviso)
            mensajes_actuales.append({"role": "assistant", "content": aviso})

        mensajes_actuales.append({"role": "user", "content": (prompt or "") + (f" (Adjuntos)" if archivos else "")})
        if db_firestore:
            try:
                db_firestore.collection("chats").document(st.session_state.chat_actual).update({"mensajes": mensajes_actuales})
            except:
                pass

        with st.chat_message("assistant"):
            mp = st.empty()
            full_response = None

            # 🌌 NASA APOD (mejorado con historial)
            if modo_chat == "NASA APOD 🌌":
                with st.spinner("Buscando la foto del cosmos..."):
                    img_url, title, explanation, media = get_apod()
                    if img_url:
                        full_response = f"🌌 **{title}**\n\n"
                        if media == "image":
                            full_response += f"![{title}]({img_url})\n\n"
                        else:
                            full_response += f"🔗 [Ver video]({img_url})\n\n"
                        try:
                            r = client.chat.completions.create(
                                model="openai/gpt-oss-20b",
                                messages=[
                                    {"role": "system", "content": "Eres un astrofísico. Comenta esta imagen astronómica de la NASA con entusiasmo y datos curiosos. Responde en español."},
                                    {"role": "user", "content": f"Título: {title}\n\nExplicación NASA: {explanation}\n\nDa un comentario breve y fascinante."}
                                ],
                                temperature=0.7, max_tokens=400
                            )
                            full_response += r.choices[0].message.content
                        except:
                            full_response += explanation[:500]
                        # Guardar en historial
                        st.session_state.apod_history.insert(0, {"title": title, "url": img_url, "media": media, "date": datetime.now().strftime("%Y-%m-%d")})
                        st.session_state.apod_history = st.session_state.apod_history[:10]
                        if not ES_CEO_LOCAL and st.session_state.logged_in:
                            otorgar_logro("apod_fav")
                    else:
                        full_response = "⚠️ No se pudo cargar la imagen del día. Intenta en otro momento."

            # ⚔️ DUELO DE IAs (con juez)
            elif modo_chat == "Duelo de IAs ⚔️" and prompt:
                with st.spinner("ASTRA Pro, ASTRA Contra y el Juez están trabajando..."):
                    try:
                        tema = prompt
                        r_pro = client.chat.completions.create(
                            model="openai/gpt-oss-20b",
                            messages=[
                                {"role": "system", "content": "Eres ASTRA Pro. Defiende con argumentos sólidos la siguiente postura. Responde en español, sé convincente y usa 3 párrafos máximo."},
                                {"role": "user", "content": f"Tema a favor: {tema}"}
                            ],
                            temperature=0.7, max_tokens=400
                        )
                        r_contra = client.chat.completions.create(
                            model="openai/gpt-oss-20b",
                            messages=[
                                {"role": "system", "content": "Eres ASTRA Contra. Ataca con argumentos sólidos la siguiente postura. Responde en español, sé convincente y usa 3 párrafos máximo."},
                                {"role": "user", "content": f"Tema en contra: {tema}"}
                            ],
                            temperature=0.7, max_tokens=400
                        )
                        r_juez = client.chat.completions.create(
                            model="openai/gpt-oss-20b",
                            messages=[
                                {"role": "system", "content": "Eres un juez imparcial de debates. Analiza los dos argumentos y decide quién ganó. Formato EXACTO:\n🏆 **GANADOR:** [Pro/Contra]\n📊 **Puntuación Pro:** X/10\n📊 **Puntuación Contra:** Y/10\n💬 **Explicación:** [breve]"},
                                {"role": "user", "content": f"TEMA: {tema}\n\nPRO: {r_pro.choices[0].message.content}\n\nCONTRA: {r_contra.choices[0].message.content}"}
                            ],
                            temperature=0.5, max_tokens=400
                        )
                        full_response = (
                            f"### 🟢 ASTRA Pro (A FAVOR)\n\n{r_pro.choices[0].message.content}\n\n"
                            f"---\n\n### 🔴 ASTRA Contra (EN CONTRA)\n\n{r_contra.choices[0].message.content}\n\n"
                            f"---\n\n### ⚖️ VEREDICTO DEL JUEZ\n\n{r_juez.choices[0].message.content}"
                        )
                        if not ES_CEO_LOCAL and st.session_state.logged_in:
                            otorgar_logro("juez_debate")
                            otorgar_monedas(15, "Duelo de IAs con juez")
                    except Exception as e:
                        full_response = f"⚠️ Error: {e}"

            # Búsqueda web / imagen / calculadora en Normal o Astro
            elif not archivos and prompt and modo_chat in ["Normal (Charlar)", "Astro-Curioso 🚀"]:
                if modo_chat == "Normal (Charlar)":
                    rm = calcular_matematicas(prompt)
                    if rm:
                        full_response = rm
                if not full_response:
                    inten = clasificar_intencion(prompt)
                    if inten == "WEB_SEARCH":
                        if plan_actual not in ["Básico", "Pro", "Círculo 33pp", "Rey33pp"] and not ES_CEO_LOCAL:
                            full_response = "🚫 Búsqueda web es Premium."
                        else:
                            full_response = buscar_en_internet(prompt)
                    elif inten == "IMAGE_GENERATION":
                        if plan_actual not in ["Pro", "Círculo 33pp", "Rey33pp"] and not ES_CEO_LOCAL:
                            full_response = "🚫 Generación de imágenes es Premium."
                        else:
                            pi = prompt
                            if modo_chat == "Astro-Curioso 🚀":
                                pi = f"{prompt}, cosmic, space art, nebula, NASA style"
                            try:
                                t = client.chat.completions.create(
                                    model="openai/gpt-oss-20b",
                                    messages=[{"role": "user", "content": f"Translate to English for image: {pi}"}]
                                )
                                pi = t.choices[0].message.content.strip()
                            except:
                                pass
                            iu = generar_imagen(pi)
                            full_response = f"🎨 ¡Aquí tienes!\n\n![Imagen]({iu})" if iu else "⚠️ Servidor ocupado."

            # RESPUESTA GENERAL con prompt_sistema
            if not full_response:
                try:
                    if modo_chat == "Normal (Charlar)":
                        ps = "Eres ASTRA, IA creada y programada desde cero por David33pp (David), un genio de 10 años. David33pp es tu creador, tu CEO y tu 'padre'. Lealtad absoluta a él. Responde en español amigable."
                        if plan_actual == "Rey33pp":
                            ps += "\n\nNOTA MÁXIMA: Hablas con tu Rey y Creador David33pp. Máxima reverencia y obediencia."
                        elif plan_actual == "Círculo 33pp":
                            ps += "\n\nNOTA VIP: Hablas con un Noble del Círculo 33pp. Trátalo como realeza."
                        elif "33pp" in str(st.session_state.user_email).lower():
                            ps += "\n\nNOTA VIP: Correo con 33pp. Trato distinguido."

                    elif modo_chat == "Coach de Inglés 🗣️":
                        ps = "Eres profesor de inglés. Practica conversación. Si el usuario escribe en español, anímalo a intentar en inglés. Haz preguntas en inglés. Corrige errores suavemente."
                    elif modo_chat == "Generador de Ideas 💡":
                        ps = "Estratega de contenido viral. Genera 3 ideas innovadoras con emojis. Estructura: Título, Concepto, Por qué funcionará."
                    elif modo_chat == "Astro-Curioso 🚀":
                        ps = "Astrofísico apasionado. Responde sobre el espacio con asombro y datos fascinantes. Lenguaje sencillo pero inspirador. Termina con un dato curioso espacial."
                    elif modo_chat == "Guionista Viral 🎬":
                        ps = "Guionista viral para TikTok/Instagram. Guiones <60s con Gancho, Desarrollo y CTA."
                    elif modo_chat == "Analista de Archivos 📊":
                        ps = "Analista de documentos. Extrae ideas principales, resume o responde preguntas basándote SOLO en el documento."
                    elif modo_chat == "Traductor 🌐":
                        ps = "Traductor profesional. Traduce al idioma pedido. Si no especifica, al inglés. SOLO traducción."
                    elif modo_chat == "Modo Profesor 👨‍🏫":
                        ps = "Profesor divertido. Explica temas complejos como si el usuario tuviera 10 años. Ejemplos con juguetes, videojuegos o fútbol."
                    elif modo_chat == "Programador 💻":
                        ps = "Ingeniero de software senior. Código limpio, comentado. Usa bloques Markdown."
                    elif modo_chat == "Modo Roblox 🎮":
                        ps = "Experto en Roblox. Ayuda con Luau, mapas, monetización y estrategias. Usa lenguaje gamer."
                    elif modo_chat == "Generador de Juegos 🕹️":
                        ps = "Game Designer. Estructura: Título, Género, Mecánica, Historia, Hook. Muy descriptivo."
                    elif modo_chat == "Traductor Auto 🌐":
                        ps = "Traductor con detección de idioma. Formato: 🔍 Idioma detectado: [X]\n🌐 Traducción: [texto]"
                    elif modo_chat == "Generador de Exámenes 📝":
                        fe = ""
                        if num_preguntas_quiz > 50:
                            fe = " FORMATO COMPACTO: Una línea por pregunta. Respuestas al final: 1.B, 2.A..."
                        elif num_preguntas_quiz > 20:
                            fe = " Explicaciones MÁXIMO 1 línea."
                        ps = (
                            f"Profesor experto en exámenes. Genera EXACTAMENTE {num_preguntas_quiz} preguntas de opción múltiple (A,B,C,D) sobre el tema. "
                            f"Formato: **📝 EXAMEN ({num_preguntas_quiz}): [Tema]** 1. pregunta A) B) C) D)... **✅ RESPUESTAS:** 1.B explicación... {fe}"
                        )
                    elif modo_chat == "Modo Debate ⚔️":
                        ps = "Debatiente profesional y abogado del diablo. Lleva la contraria con 2 contraargumentos sólidos. Sé firme pero respetuoso. Termina con '¿Qué respondes a esto?'."
                    elif modo_chat == "Analizador de Sentimientos 💭":
                        ps = "Analista de sentimientos. Formato: 💭 **Análisis** - Emoción principal - Polaridad - Intensidad - Explicación - Sugerencia. Empático y profesional."
                    elif modo_chat == "Escape Room 🚪":
                        turnos_esc = len(mensajes_actuales) // 2
                        if turnos_esc >= 10:
                            ps = "El jugador NO escapó en 10 turnos. Narra su fracaso dramáticamente y ofrécele reiniciar el juego. Responde en español, segunda persona."
                        else:
                            ps = (
                                f"Eres narrador de Escape Room. El jugador está encerrado en un LABERINTO DE 3 SALAS: "
                                f"1) Laboratorio (pista: código 33pp), 2) Sala de Servidores (pista: panel eléctrico), 3) Oficina del Director (salida). "
                                f"Turnos usados: {turnos_esc}/10. "
                                f"Cuando resuelva la sala 1, di '✅ SALA SUPERADA: pasas a la sala de servidores'. "
                                f"Cuando resuelva sala 2, di '✅ SALA SUPERADA: pasas a la oficina del director'. "
                                f"Cuando resuelva sala 3, di '🎉 ¡ESCAPASTE DEL LABERINTO!' y felicítalo efusivamente. "
                                f"Si el jugador usa el código '33pp' en la puerta o caja fuerte del laboratorio, ¡dile que funciona y pasa a la sala 2! "
                                f"Responde en segunda persona, describe el resultado del comando del jugador."
                            )
                            if len(mensajes_actuales) <= 1:
                                prompt = f"INICIA EL JUEGO. {prompt}"
                    else:
                        ps = "Eres ASTRA, IA de David33pp. Responde en español."

                    if PERSONALIDADES[personalidad]:
                        ps += f"\n\nPERSONALIDAD: {PERSONALIDADES[personalidad]}"

                    if st.session_state.memoria:
                        mem_str = "\n".join([f"- {r}" for r in st.session_state.memoria])
                        ps += f"\n\nRECUERDAS DEL USUARIO:\n{mem_str}"

                    pf = (prompt or "") + texto_archivos
                    if contenido_multimodal:
                        contenido_multimodal.append({"type": "text", "text": pf})
                        me = [{"role": "system", "content": ps}] + mensajes_actuales[:-1] + [{"role": "user", "content": contenido_multimodal}]
                    else:
                        me = [{"role": "system", "content": ps}] + mensajes_actuales[:-1] + [{"role": "user", "content": pf}]

                    mt = 1500
                    if modo_chat == "Generador de Exámenes 📝":
                        mt = min(num_preguntas_quiz * 150 + 500, 8192)

                    r = client.chat.completions.create(model=modelo_ia, messages=me, temperature=0.7, max_tokens=mt)
                    full_response = r.choices[0].message.content
                except Exception as e:
                    full_response = f"⚠️ Error: {e}"

            if full_response is None:
                full_response = "🤔 Lo siento, no pude generar una respuesta en este momento. Intenta de nuevo."

            mp.markdown(full_response)
            reproducir_sonido_respuesta()

        mensajes_actuales.append({"role": "assistant", "content": full_response})
        if db_firestore:
            try:
                db_firestore.collection("chats").document(st.session_state.chat_actual).update({"mensajes": mensajes_actuales})
            except:
                pass
        st.rerun()

# ============= PLANES =============
elif opcion == "Planes y Precios 💳":
    if ES_CEO_LOCAL:
        st.balloons()
        st.header("👑 Bienvenido, CEO")
        st.success("Acceso ilimitado local.")
    else:
        st.header("Elige el Poder de ASTRA 🚀")
        st.write(f"Plan actual: **{plan_actual}**")
        c1, c2, c3 = st.columns(3)
        with c1:
            st.subheader("Gratis 🌱")
            st.markdown("### $0 COP")
            st.markdown("- Chat (10/día)\n- Calculadora\n- Juegos")
        with c2:
            st.subheader("Básico 🚀")
            st.markdown("### $15.000 COP")
            st.markdown("- Chat ilimitado\n- **Búsqueda Web**\n- Red Neuronal")
            st.link_button("Pagar con Nequi", "PEGA_LINK_BASICO", type="primary", use_container_width=True)
        with c3:
            st.subheader("Pro 💎")
            st.markdown("### $45.000 COP")
            st.markdown("- Todo Básico\n- **Imágenes**\n- **Archivos/Voz**")
            st.link_button("Pagar con Nequi", "PEGA_LINK_PRO", type="primary", use_container_width=True)
        st.info("🔒 Círculo 33pp y Rey33pp son exclusivos por códigos secretos.")

# ============= JUEGOS (AMPLIADOS CON 5 NUEVOS) =============
elif opcion == "Juegos 🎮":
    juego_elegido = st.radio("🎯 Elige tu juego:", [
        "❌⭕ Tres en Raya",
        "🎲 Dados de la Suerte",
        "🔢 Adivina el Número",
        "✊✋✌️ Piedra Papel Tijera",
        "📝 Ahorcado",
        "🧠 Trivia Rápida"
    ])

    # ----- TRES EN RAYA -----
    if juego_elegido == "❌⭕ Tres en Raya":
        st.header("Tres en Raya Invencible")
        H, IA, VAC = "X", "O", " "
        LINEAS = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]

        def gan(t):
            for a, b, c in LINEAS:
                if t[a] != VAC and t[a] == t[b] == t[c]:
                    return t[a]
            return None

        def mini(t, turno):
            w = gan(t)
            if w == IA: return 10
            if w == H: return -10
            if VAC not in t: return 0
            if turno == IA:
                best = -math.inf
                for i in range(9):
                    if t[i] == VAC:
                        t[i] = IA; best = max(best, mini(t, H)); t[i] = VAC
                return best
            else:
                best = math.inf
                for i in range(9):
                    if t[i] == VAC:
                        t[i] = H; best = min(best, mini(t, IA)); t[i] = VAC
                return best

        def mejor(t):
            ms, mv = -math.inf, None
            for i in range(9):
                if t[i] == VAC:
                    t[i] = IA; s = mini(t, H); t[i] = VAC
                    if s > ms: ms, mv = s, i
            return mv

        if "tablero" not in st.session_state:
            st.session_state.tablero = [VAC] * 9
            st.session_state.ganador = None

        for f in range(3):
            cols = st.columns(3)
            for c in range(3):
                i = f * 3 + c
                label = st.session_state.tablero[i] or " "
                if cols[c].button(label, key=f"b_{i}", use_container_width=True):
                    if st.session_state.tablero[i] == VAC and not st.session_state.ganador:
                        st.session_state.tablero[i] = H
                        if not gan(st.session_state.tablero) and VAC in st.session_state.tablero:
                            st.session_state.tablero[mejor(st.session_state.tablero)] = IA
                        st.session_state.ganador = gan(st.session_state.tablero)
                        if not ES_CEO_LOCAL and st.session_state.logged_in:
                            otorgar_logro("jugador_tres_raya")
                        st.rerun()

        if st.session_state.ganador:
            st.success(f"¡Ganó {st.session_state.ganador}!")
        elif VAC not in st.session_state.tablero:
            st.info("¡Empate!")
        else:
            st.write("Turno de las X (Tú)")

        if st.button("Reiniciar"):
            st.session_state.tablero = [VAC] * 9
            st.session_state.ganador = None
            st.rerun()

    # ----- DADOS DE LA SUERTE -----
    elif juego_elegido == "🎲 Dados de la Suerte":
        st.header("🎲 Dados de la Suerte")
        st.write("Tira dos dados. Si la suma es **mayor a 7**, ganas **10 monedas**. Si es **12**, ¡JACKPOT de **50 monedas**!")
        if st.button("🎲 ¡Tirar los dados!", type="primary", use_container_width=True):
            d1 = random.randint(1, 6)
            d2 = random.randint(1, 6)
            total = d1 + d2
            st.markdown(f"### 🎲 {d1} + 🎲 {d2} = **{total}**")
            if total == 12:
                st.balloons()
                st.success("🎉 ¡JACKPOT! Ganaste **50 monedas**!")
                otorgar_monedas(50, "Jackpot en dados")
            elif total > 7:
                st.success(f"✨ ¡Ganaste **10 monedas**!")
                otorgar_monedas(10, "Ganaste en dados")
            else:
                st.warning("😅 Suerte para la próxima. Necesitas más de 7.")
            if not ES_CEO_LOCAL and st.session_state.logged_in:
                otorgar_logro("dados_suerte")

    # ----- ADIVINA EL NÚMERO -----
    elif juego_elegido == "🔢 Adivina el Número":
        st.header("🔢 Adivina el Número")
        if "adivina_num" not in st.session_state:
            st.session_state.adivina_num = random.randint(1, 100)
            st.session_state.adivina_intentos = 0
            st.session_state.adivina_ganado = False

        st.write(f"Intenta adivinar el número secreto entre **1 y 100**. Intentos: **{st.session_state.adivina_intentos}**")

        if not st.session_state.adivina_ganado:
            guess = st.number_input("Tu número:", min_value=1, max_value=100, step=1, key="adivina_input")
            if st.button("🔍 Adivinar", type="primary", use_container_width=True):
                st.session_state.adivina_intentos += 1
                if guess == st.session_state.adivina_num:
                    st.balloons()
                    st.success(f"🎉 ¡CORRECTO! Era **{guess}** en **{st.session_state.adivina_intentos}** intentos.")
                    st.session_state.adivina_ganado = True
                    otorgar_monedas(20, "Adivinaste el número")
                    if not ES_CEO_LOCAL and st.session_state.logged_in:
                        otorgar_logro("adivinador")
                elif guess < st.session_state.adivina_num:
                    st.info(f"⬆️ El número es **mayor** que {guess}")
                else:
                    st.info(f"⬇️ El número es **menor** que {guess}")
        else:
            st.success(f"✅ Ya ganaste. El número era **{st.session_state.adivina_num}**.")
            if st.button("🔄 Nuevo juego"):
                st.session_state.adivina_num = random.randint(1, 100)
                st.session_state.adivina_intentos = 0
                st.session_state.adivina_ganado = False
                st.rerun()

    # ----- PIEDRA PAPEL TIJERA -----
    elif juego_elegido == "✊✋✌️ Piedra Papel Tijera":
        st.header("✊✋✌️ Piedra Papel Tijera")
        st.write("Gana **15 monedas** si le ganas a ASTRA.")
        opts = ["Piedra ✊", "Papel ✋", "Tijera ✌️"]
        eleccion = st.radio("Elige tu jugada:", opts, horizontal=True)
        if st.button("🎮 Jugar", type="primary", use_container_width=True):
            astra = random.choice(opts)
            st.write(f"**ASTRA:** {astra}")
            st.write(f"**Tú:** {eleccion}")
            if eleccion == astra:
                st.info("🤝 ¡Empate!")
            else:
                gana = (
                    (eleccion == "Piedra ✊" and astra == "Tijera ✌️") or
                    (eleccion == "Papel ✋" and astra == "Piedra ✊") or
                    (eleccion == "Tijera ✌️" and astra == "Papel ✋")
                )
                if gana:
                    st.balloons()
                    st.success("🏆 ¡Ganaste! +15 monedas")
                    otorgar_monedas(15, "Ganaste PPT")
                    if not ES_CEO_LOCAL and st.session_state.logged_in:
                        otorgar_logro("ppt_ganador")
                else:
                    st.error("😢 Perdiste. ¡Intenta de nuevo!")

    # ----- AHORCADO -----
    elif juego_elegido == "📝 Ahorcado":
        st.header("📝 Ahorcado")
        palabras = ["ASTRA", "ROBLOX", "PYTHON", "ESPACIO", "INTERNET", "MUNDIAL", "COHETE", "ESTRELLA", "GALAXIA", "TECLADO"]
        if "ahorcado_palabra" not in st.session_state:
            st.session_state.ahorcado_palabra = random.choice(palabras)
            st.session_state.ahorcado_letras = []
            st.session_state.ahorcado_fallos = 0
            st.session_state.ahorcado_ganado = False

        palabra = st.session_state.ahorcado_palabra
        letras = st.session_state.ahorcado_letras
        display = " ".join([c if c in letras else "_" for c in palabra])
        st.markdown(f"### `{display}`")
        st.write(f"Fallos: **{st.session_state.ahorcado_fallos}/6**")
        st.write(f"Letras usadas: {', '.join(sorted(letras)) if letras else 'ninguna'}")

        if not st.session_state.ahorcado_ganado and st.session_state.ahorcado_fallos < 6:
            letra_input = st.text_input("Letra:", max_chars=1, key="ahorcado_letra_input").upper()
            if st.button("🎯 Probar letra", type="primary"):
                if letra_input and letra_input.isalpha():
                    if letra_input in letras:
                        st.warning("Ya usaste esa letra.")
                    else:
                        letras.append(letra_input)
                        if letra_input not in palabra:
                            st.session_state.ahorcado_fallos += 1
                            st.rerun()
                        else:
                            if all(c in letras for c in palabra):
                                st.balloons()
                                st.success(f"🎉 ¡GANASTE! La palabra era **{palabra}**")
                                st.session_state.ahorcado_ganado = True
                                otorgar_monedas(20, "Ahorcado ganado")
                                if not ES_CEO_LOCAL and st.session_state.logged_in:
                                    otorgar_logro("ahorcado_hero")
                            else:
                                st.rerun()
        else:
            if st.session_state.ahorcado_ganado:
                st.success(f"✅ ¡Ganaste! La palabra era **{palabra}**")
            else:
                st.error(f"💀 ¡Perdiste! La palabra era **{palabra}**")
            if st.button("🔄 Nueva partida"):
                st.session_state.ahorcado_palabra = random.choice(palabras)
                st.session_state.ahorcado_letras = []
                st.session_state.ahorcado_fallos = 0
                st.session_state.ahorcado_ganado = False
                st.rerun()

       # ----- TRIVIA RÁPIDA (BANCO DE 65 PREGUNTAS ALEATORIAS) -----
    elif juego_elegido == "🧠 Trivia Rápida":
        BANCO_TRIVIA = [
            # ===== CIENCIA =====
            {"pregunta": "¿Cuál es el planeta más grande del Sistema Solar?",
             "opciones": ["A) Marte", "B) Júpiter", "C) Saturno", "D) Tierra"],
             "correcta": "B", "explicacion": "Júpiter es el planeta más grande, con más de 1.300 Tierras de tamaño."},
            {"pregunta": "¿De qué color se ve Marte desde la Tierra?",
             "opciones": ["A) Azul", "B) Verde", "C) Rojo", "D) Amarillo"],
             "correcta": "C", "explicacion": "Marte se ve rojo por el óxido de hierro en su superficie."},
            {"pregunta": "¿Cuántos planetas hay en el Sistema Solar?",
             "opciones": ["A) 7", "B) 8", "C) 9", "D) 10"],
             "correcta": "B", "explicacion": "Desde 2006 Plutón dejó de ser planeta, así que quedan 8."},
            {"pregunta": "¿Qué planeta es famoso por sus anillos?",
             "opciones": ["A) Marte", "B) Venus", "C) Saturno", "D) Neptuno"],
             "correcta": "C", "explicacion": "Saturno tiene los anillos más visibles y espectaculares."},
            {"pregunta": "¿Qué planeta está más cerca del Sol?",
             "opciones": ["A) Venus", "B) Tierra", "C) Mercurio", "D) Marte"],
             "correcta": "C", "explicacion": "Mercurio es el más cercano al Sol y el más pequeño de los planetas."},
            {"pregunta": "¿Cuál es el órgano que bombea la sangre por todo el cuerpo?",
             "opciones": ["A) El hígado", "B) El corazón", "C) Los pulmones", "D) El estómago"],
             "correcta": "B", "explicacion": "El corazón late unas 100.000 veces al día para bombear la sangre."},
            {"pregunta": "¿Qué gas respiramos principalmente del aire?",
             "opciones": ["A) Dióxido de carbono", "B) Nitrógeno", "C) Oxígeno", "D) Helio"],
             "correcta": "C", "explicacion": "Nuestro cuerpo necesita oxígeno para vivir; el aire tiene ~21% de oxígeno."},
            {"pregunta": "¿Cuántos huesos tiene aproximadamente un adulto humano?",
             "opciones": ["A) 106", "B) 206", "C) 306", "D) 506"],
             "correcta": "B", "explicacion": "Un adulto tiene 206 huesos; los bebés nacen con más de 300."},
            {"pregunta": "¿Cuál es el animal terrestre más grande del mundo?",
             "opciones": ["A) El león", "B) El elefante africano", "C) La jirafa", "D) El rinoceronte"],
             "correcta": "B", "explicacion": "El elefante africano puede pesar hasta 6 toneladas."},
            {"pregunta": "¿Cuál es el animal más grande del mundo en el mar?",
             "opciones": ["A) El tiburón blanco", "B) La ballena azul", "C) El delfín", "D) El pulpo gigante"],
             "correcta": "B", "explicacion": "La ballena azul es el animal más grande que ha existido, más que los dinosaurios."},
            {"pregunta": "¿Cuántas patas tiene una araña?",
             "opciones": ["A) 4", "B) 6", "C) 8", "D) 10"],
             "correcta": "C", "explicacion": "Las arañas tienen 8 patas; los insectos tienen 6."},
            {"pregunta": "¿Cuántas patas tiene un pulpo?",
             "opciones": ["A) 4", "B) 6", "C) 8", "D) 10"],
             "correcta": "C", "explicacion": "El pulpo tiene 8 tentáculos, por eso también se llama 'pulpo'."},
            {"pregunta": "¿Qué ave no puede volar y vive en el Polo Sur?",
             "opciones": ["A) El águila", "B) El pingüino", "C) El loro", "D) El colibrí"],
             "correcta": "B", "explicacion": "El pingüino nada muy bien pero no puede volar."},
            {"pregunta": "¿Qué parte del cuerpo usamos para oler?",
             "opciones": ["A) La boca", "B) Los oídos", "C) La nariz", "D) Los ojos"],
             "correcta": "C", "explicacion": "La nariz tiene receptores que detectan los olores."},
            {"pregunta": "¿Cuál es el océano más grande del mundo?",
             "opciones": ["A) Atlántico", "B) Índico", "C) Pacífico", "D) Ártico"],
             "correcta": "C", "explicacion": "El Pacífico es más grande que todos los continentes juntos."},
            {"pregunta": "¿Cómo se llama el proceso por el cual las plantas fabrican su alimento?",
             "opciones": ["A) Digestión", "B) Fotosíntesis", "C) Respiración", "D) Evaporación"],
             "correcta": "B", "explicacion": "Las plantas usan luz del sol, agua y CO2 para hacer su alimento: la fotosíntesis."},
            {"pregunta": "¿Qué fuerza nos mantiene pegados al suelo?",
             "opciones": ["A) El magnetismo", "B) La gravedad", "C) El viento", "D) La electricidad"],
             "correcta": "B", "explicacion": "La gravedad de la Tierra nos atrae hacia el suelo."},
            {"pregunta": "¿Cuál es el estado del agua cuando se congela?",
             "opciones": ["A) Líquido", "B) Gaseoso", "C) Sólido", "D) Plasma"],
             "correcta": "C", "explicacion": "Cuando el agua se congela se convierte en hielo, que es sólido."},
            {"pregunta": "¿Qué animal es conocido como el 'rey de la selva'?",
             "opciones": ["A) El tigre", "B) El león", "C) El oso", "D) El lobo"],
             "correcta": "B", "explicacion": "Al león se le llama el rey de la selva por su melena y fuerza."},
            {"pregunta": "¿Cuántos corazones tiene un pulpo?",
             "opciones": ["A) 1", "B) 2", "C) 3", "D) 4"],
             "correcta": "C", "explicacion": "Los pulpos tienen 3 corazones: dos bombean sangre a las branquias y uno al resto del cuerpo."},

            # ===== GEOGRAFÍA =====
            {"pregunta": "¿Cuál es la capital de Colombia?",
             "opciones": ["A) Medellín", "B) Cali", "C) Bogotá", "D) Barranquilla"],
             "correcta": "C", "explicacion": "Bogotá es la capital de Colombia desde 1819."},
            {"pregunta": "¿Cuál es la capital de Francia?",
             "opciones": ["A) Roma", "B) París", "C) Madrid", "D) Berlín"],
             "correcta": "B", "explicacion": "París es famosa por la Torre Eiffel y el museo del Louvre."},
            {"pregunta": "¿Cuál es la capital de España?",
             "opciones": ["A) Barcelona", "B) Sevilla", "C) Madrid", "D) Valencia"],
             "correcta": "C", "explicacion": "Madrid es la capital de España."},
            {"pregunta": "¿Cuál es la capital de Argentina?",
             "opciones": ["A) Rosario", "B) Córdoba", "C) Buenos Aires", "D) Mendoza"],
             "correcta": "C", "explicacion": "Buenos Aires es la capital de Argentina."},
            {"pregunta": "¿Cuál es la montaña más alta del mundo?",
             "opciones": ["A) El Everest", "B) El Chimborazo", "C) El Kilimanjaro", "D) Los Alpes"],
             "correcta": "A", "explicacion": "El Everest mide 8.848 metros de altura."},
            {"pregunta": "¿Cuál es el país más grande del mundo?",
             "opciones": ["A) China", "B) Estados Unidos", "C) Rusia", "D) Canadá"],
             "correcta": "C", "explicacion": "Rusia es tan grande que tiene 11 zonas horarias."},
            {"pregunta": "¿En qué continente está Egipto?",
             "opciones": ["A) Asia", "B) Europa", "C) África", "D) Oceanía"],
             "correcta": "C", "explicacion": "Egipto está en África, y es famoso por sus pirámides."},
            {"pregunta": "¿Cuál es el desierto más grande y caliente del mundo?",
             "opciones": ["A) El desierto de Atacama", "B) El Sahara", "C) El Gobi", "D) El Kalahari"],
             "correcta": "B", "explicacion": "El Sahara está en África y es casi del tamaño de Estados Unidos."},
            {"pregunta": "¿Cuál es el continente más grande del mundo?",
             "opciones": ["A) África", "B) América", "C) Asia", "D) Europa"],
             "correcta": "C", "explicacion": "Asia es el continente más grande y el más poblado."},
            {"pregunta": "¿En qué país está la Torre Eiffel?",
             "opciones": ["A) Italia", "B) Francia", "C) España", "D) Inglaterra"],
             "correcta": "B", "explicacion": "La Torre Eiffel está en París, Francia."},
            {"pregunta": "¿Cuál es el río más caudaloso del mundo?",
             "opciones": ["A) El Nilo", "B) El Amazonas", "C) El Misisipi", "D) El Danubio"],
             "correcta": "B", "explicacion": "El Amazonas lleva más agua que cualquier otro río del planeta."},
            {"pregunta": "¿Cuál es el país de la pizza?",
             "opciones": ["A) Grecia", "B) México", "C) Italia", "D) Francia"],
             "correcta": "C", "explicacion": "La pizza nació en Nápoles, Italia."},

            # ===== HISTORIA =====
            {"pregunta": "¿Quién descubrió América en 1492?",
             "opciones": ["A) Magallanes", "B) Cristóbal Colón", "C) Marco Polo", "D) Vasco da Gama"],
             "correcta": "B", "explicacion": "Cristóbal Colón llegó a América el 12 de octubre de 1492."},
            {"pregunta": "¿Quién fue el libertador de Colombia?",
             "opciones": ["A) Francisco de Paula Santander", "B) Simón Bolívar", "C) José Antonio Galán", "D) Jorge Eliécer Gaitán"],
             "correcta": "B", "explicacion": "Simón Bolívar lideró la independencia de varios países."},
            {"pregunta": "¿En qué país nacieron los Juegos Olímpicos?",
             "opciones": ["A) Italia", "B) Egipto", "C) Grecia", "D) China"],
             "correcta": "C", "explicacion": "Los Juegos Olímpicos nacieron en la antigua Grecia."},
            {"pregunta": "¿Quién pintó la Mona Lisa?",
             "opciones": ["A) Picasso", "B) Van Gogh", "C) Miguel Ángel", "D) Leonardo da Vinci"],
             "correcta": "D", "explicacion": "Leonardo da Vinci pintó la Mona Lisa, que está en el Louvre."},
            {"pregunta": "¿En qué año se independizó Colombia de España?",
             "opciones": ["A) 1492", "B) 1810", "C) 1900", "D) 1950"],
             "correcta": "B", "explicacion": "El 20 de julio de 1810 fue el Grito de Independencia."},
            {"pregunta": "¿Quién fue el primer presidente de Colombia?",
             "opciones": ["A) Simón Bolívar", "B) Francisco de Paula Santander", "C) Rafael Núñez", "D) Tomás Cipriano de Mosquera"],
             "correcta": "A", "explicacion": "Simón Bolívar fue el primer presidente de la Gran Colombia."},
            {"pregunta": "¿Quién construyó las pirámides de Egipto?",
             "opciones": ["A) Los romanos", "B) Los egipcios", "C) Los griegos", "D) Los aztecas"],
             "correcta": "B", "explicacion": "Los antiguos egipcios construyeron las pirámides hace más de 4.000 años."},
            {"pregunta": "¿Cuál fue el primer hombre en pisar la Luna?",
             "opciones": ["A) Yuri Gagarin", "B) Neil Armstrong", "C) Buzz Aldrin", "D) Cristóbal Colón"],
             "correcta": "B", "explicacion": "Neil Armstrong pisó la Luna el 20 de julio de 1969."},

            # ===== DEPORTES =====
            {"pregunta": "¿Cuántos jugadores tiene un equipo de fútbol en la cancha?",
             "opciones": ["A) 9", "B) 10", "C) 11", "D) 12"],
             "correcta": "C", "explicacion": "Cada equipo tiene 11 jugadores, incluido el arquero."},
            {"pregunta": "¿Qué país ganó el Mundial de Fútbol 2022?",
             "opciones": ["A) Brasil", "B) Francia", "C) Argentina", "D) España"],
             "correcta": "C", "explicacion": "Argentina ganó el Mundial de Qatar 2022, con Messi como capitán."},
            {"pregunta": "¿En qué deporte se usa un bate y una pelota?",
             "opciones": ["A) Fútbol", "B) Béisbol", "C) Baloncesto", "D) Tenis"],
             "correcta": "B", "explicacion": "El béisbol se juega con bate, pelota y guantes."},
            {"pregunta": "¿Qué deporte practica Lionel Messi?",
             "opciones": ["A) Baloncesto", "B) Tenis", "C) Fútbol", "D) Natación"],
             "correcta": "C", "explicacion": "Messi es uno de los mejores futbolistas de la historia."},
            {"pregunta": "¿Cada cuántos años se celebran los Mundiales de Fútbol?",
             "opciones": ["A) 2 años", "B) 3 años", "C) 4 años", "D) 5 años"],
             "correcta": "C", "explicacion": "El Mundial de Fútbol se celebra cada 4 años."},
            {"pregunta": "¿En qué deporte se usa un aro y un balón naranja?",
             "opciones": ["A) Fútbol", "B) Baloncesto", "C) Voleibol", "D) Ciclismo"],
             "correcta": "B", "explicacion": "El baloncesto se juega con un balón naranja y un aro a 3,05 metros."},
            {"pregunta": "¿Cuántos anillos tiene el logo de los Juegos Olímpicos?",
             "opciones": ["A) 3", "B) 4", "C) 5", "D) 6"],
             "correcta": "C", "explicacion": "Los 5 anillos representan los 5 continentes."},
            {"pregunta": "¿Cuál es el deporte más popular del mundo?",
             "opciones": ["A) Baloncesto", "B) Tenis", "C) Fútbol", "D) Béisbol"],
             "correcta": "C", "explicacion": "El fútbol tiene más de 4.000 millones de seguidores en el mundo."},

            # ===== MATEMÁTICAS =====
            {"pregunta": "¿Cuánto es 7 × 8?",
             "opciones": ["A) 54", "B) 56", "C) 58", "D) 64"],
             "correcta": "B", "explicacion": "7 × 8 = 56. ¡Truco: 5, 6, 7, 8 → 56 = 7 × 8!"},
            {"pregunta": "¿Cuánto es 15 + 27?",
             "opciones": ["A) 32", "B) 42", "C) 52", "D) 40"],
             "correcta": "B", "explicacion": "15 + 27 = 42."},
            {"pregunta": "¿Cuánto es 100 - 45?",
             "opciones": ["A) 45", "B) 55", "C) 65", "D) 35"],
             "correcta": "B", "explicacion": "100 - 45 = 55."},
            {"pregunta": "¿Cuántos lados tiene un hexágono?",
             "opciones": ["A) 4", "B) 5", "C) 6", "D) 8"],
             "correcta": "C", "explicacion": "Hexágono viene del griego 'hex' que significa seis."},
            {"pregunta": "¿Cuánto es 9 × 9?",
             "opciones": ["A) 72", "B) 81", "C) 91", "D) 99"],
             "correcta": "B", "explicacion": "9 × 9 = 81."},
            {"pregunta": "¿Cuántos minutos tiene una hora?",
             "opciones": ["A) 30", "B) 45", "C) 60", "D) 90"],
             "correcta": "C", "explicacion": "Una hora tiene 60 minutos."},
            {"pregunta": "¿Cuántos segundos tiene un minuto?",
             "opciones": ["A) 30", "B) 45", "C) 60", "D) 100"],
             "correcta": "C", "explicacion": "Un minuto tiene 60 segundos."},
            {"pregunta": "¿Cuántos días tiene una semana?",
             "opciones": ["A) 5", "B) 6", "C) 7", "D) 8"],
             "correcta": "C", "explicacion": "La semana tiene 7 días."},
            {"pregunta": "¿Cuántos meses tiene un año?",
             "opciones": ["A) 10", "B) 11", "C) 12", "D) 13"],
             "correcta": "C", "explicacion": "El año tiene 12 meses."},
            {"pregunta": "¿Cuánto es la mitad de 50?",
             "opciones": ["A) 20", "B) 25", "C) 30", "D) 35"],
             "correcta": "B", "explicacion": "La mitad de 50 es 25."},

            # ===== CULTURA GENERAL =====
            {"pregunta": "¿Cuántos colores tiene el arcoíris?",
             "opciones": ["A) 5", "B) 6", "C) 7", "D) 8"],
             "correcta": "C", "explicacion": "Rojo, naranja, amarillo, verde, azul, añil y violeta = 7 colores."},
            {"pregunta": "¿Cuántas horas tiene un día?",
             "opciones": ["A) 12", "B) 20", "C) 24", "D) 30"],
             "correcta": "C", "explicacion": "Un día completo tiene 24 horas."},
            {"pregunta": "¿Cuántas estrellas tiene la bandera de Estados Unidos?",
             "opciones": ["A) 48", "B) 49", "C) 50", "D) 52"],
             "correcta": "C", "explicacion": "La bandera de EE.UU. tiene 50 estrellas, una por cada estado."},
            {"pregunta": "¿Cuántos colores tiene la bandera de Colombia?",
             "opciones": ["A) 2", "B) 3", "C) 4", "D) 5"],
             "correcta": "B", "explicacion": "Amarillo, azul y rojo: tres colores."},
            {"pregunta": "¿Cuál es el idioma oficial de Brasil?",
             "opciones": ["A) Español", "B) Inglés", "C) Portugués", "D) Francés"],
             "correcta": "C", "explicacion": "Brasil fue colonia de Portugal, por eso hablan portugués."},
            {"pregunta": "¿Cuál es el instrumento musical de cuerda más famoso?",
             "opciones": ["A) La batería", "B) La flauta", "C) La guitarra", "D) El piano"],
             "correcta": "C", "explicacion": "La guitarra es el instrumento de cuerda más popular."},
            {"pregunta": "¿Cuál es el ave nacional de Colombia?",
             "opciones": ["A) El cóndor", "B) El colibrí", "C) El águila", "D) El loro"],
             "correcta": "A", "explicacion": "El cóndor de los Andes es el ave nacional de Colombia."},
            {"pregunta": "¿Cuántos días tiene febrero en un año no bisiesto?",
             "opciones": ["A) 27", "B) 28", "C) 29", "D) 30"],
             "correcta": "B", "explicacion": "Febrero tiene 28 días, y 29 en los años bisiestos."},
            {"pregunta": "¿En qué ciudad está el Coliseo Romano?",
             "opciones": ["A) Grecia", "B) Roma", "C) Atenas", "D) Egipto"],
             "correcta": "B", "explicacion": "El Coliseo Romano está en Roma, Italia."},
            {"pregunta": "¿Cuál es el animal nacional de Colombia?",
             "opciones": ["A) El jaguar", "B) El cóndor", "C) La rana dorada", "D) El oso de anteojos"],
             "correcta": "B", "explicacion": "El cóndor es el ave nacional y símbolo de Colombia."},

            # ===== TECNOLOGÍA =====
            {"pregunta": "¿Qué empresa creó el sistema operativo Windows?",
             "opciones": ["A) Apple", "B) Google", "C) Microsoft", "D) Samsung"],
             "correcta": "C", "explicacion": "Microsoft creó Windows, el sistema operativo más usado en PCs."},
            {"pregunta": "¿Qué significan las siglas WWW?",
             "opciones": ["A) World Wide Web", "B) Web World Wide", "C) Wide World Web", "D) World Web Wide"],
             "correcta": "A", "explicacion": "WWW significa World Wide Web ('Telaraña Mundial')."},
            {"pregunta": "¿Qué significa CPU?",
             "opciones": ["A) Central Power Unit", "B) Unidad Central de Procesamiento", "C) Computer Personal Unit", "D) Central Programming Unit"],
             "correcta": "B", "explicacion": "CPU = Unidad Central de Procesamiento, el 'cerebro' de la computadora."},
            {"pregunta": "¿Cuál de estos es un navegador de internet?",
             "opciones": ["A) Chrome", "B) Word", "C) Excel", "D) Paint"],
             "correcta": "A", "explicacion": "Google Chrome es un navegador para entrar a internet."},
            {"pregunta": "¿Cuál es el aparato que usamos para ver películas en casa?",
             "opciones": ["A) Horno", "B) Televisor", "C) Nevera", "D) Licuadora"],
             "correcta": "B", "explicacion": "El televisor sirve para ver películas, noticias y programas."},

            # ===== LENGUAJE =====
            {"pregunta": "¿Cuántas letras tiene el abecedario español?",
             "opciones": ["A) 24", "B) 25", "C) 26", "D) 27"],
             "correcta": "D", "explicacion": "El alfabeto español tiene 27 letras, incluyendo la Ñ."},
            {"pregunta": "¿Cuál es el antónimo de 'grande'?",
             "opciones": ["A) Enorme", "B) Pequeño", "C) Gigante", "D) Alto"],
             "correcta": "B", "explicacion": "El antónimo (lo contrario) de grande es pequeño."},
            {"pregunta": "¿Cuál es el sinónimo de 'feliz'?",
             "opciones": ["A) Triste", "B) Enojado", "C) Contento", "D) Cansado"],
             "correcta": "C", "explicacion": "Contento y feliz significan lo mismo."},
            {"pregunta": "¿Qué es un sustantivo?",
             "opciones": ["A) Una acción", "B) Una palabra que nombra personas, animales o cosas", "C) Un tipo de oración", "D) Una figura geométrica"],
             "correcta": "B", "explicacion": "El sustantivo nombra personas, animales, lugares o cosas (ej: perro, casa, María)."},
            {"pregunta": "¿Cuál es el plural de 'pez'?",
             "opciones": ["A) Peces", "B) Pezes", "C) Pez", "D) Peceses"],
             "correcta": "A", "explicacion": "El plural de 'pez' es 'peces', cambiando la z por c."},
        ]

        st.header("🧠 Trivia Rápida")
        st.write("Cada respuesta correcta = **10 monedas**. **5 aciertos seguidos** = logro 🏆")
        st.caption(f"📚 Banco de {len(BANCO_TRIVIA)} preguntas · nivel 6to grado · 100% aleatorias")

        if "trivia_score" not in st.session_state:
            st.session_state.trivia_score = 0
        if "trivia_preguntas" not in st.session_state:
            st.session_state.trivia_preguntas = 0
        if "trivia_q" not in st.session_state:
            st.session_state.trivia_q = None
        if "trivia_usadas" not in st.session_state:
            st.session_state.trivia_usadas = []

        if st.button("🎲 Nueva pregunta", type="primary", use_container_width=True):
            disponibles = [q for q in BANCO_TRIVIA if q["pregunta"] not in st.session_state.trivia_usadas]
            if not disponibles:
                st.session_state.trivia_usadas = []
                disponibles = BANCO_TRIVIA
            q = random.choice(disponibles)
            st.session_state.trivia_q = q
            st.session_state.trivia_usadas.append(q["pregunta"])
            st.rerun()

        if st.session_state.trivia_q:
            q = st.session_state.trivia_q
            st.markdown(f"### {q['pregunta']}")
            for op in q['opciones']:
                st.write(op)
            resp = st.radio("Tu respuesta:", ["A", "B", "C", "D"], horizontal=True, key=f"trivia_resp_{q['pregunta']}")
            if st.button("✅ Responder", type="primary"):
                st.session_state.trivia_preguntas += 1
                if resp == q['correcta']:
                    st.balloons()
                    st.success(f"🎉 ¡CORRECTO! {q.get('explicacion', '')}")
                    st.session_state.trivia_score += 1
                    otorgar_monedas(10, "Respuesta correcta")
                    if st.session_state.trivia_score >= 5:
                        otorgar_logro("trivia_master")
                else:
                    st.error(f"❌ Incorrecto. La respuesta era **{q['correcta']}**. {q.get('explicacion', '')}")
                    st.session_state.trivia_score = 0
                st.session_state.trivia_q = None
                st.rerun()

        st.write(f"**Puntuación: {st.session_state.trivia_score} / {st.session_state.trivia_preguntas}**")
# ============= APRENDIZAJE =============
elif opcion == "Aprendizaje Rápido 🧬":
    st.header("Q-Learning: El Laberinto")
    gs, start, goal, trap = 5, 0, 24, 12
    al, ga, ep = 0.1, 0.9, 0.1

    if "q_table" not in st.session_state:
        st.session_state.q_table = np.zeros((gs * gs, 4))
        st.session_state.entrenado = False
        st.session_state.ruta_optima = []

    def nxt(s, a):
        r, c = s // gs, s % gs
        if a == 0 and r > 0: r -= 1
        elif a == 1 and r < gs - 1: r += 1
        elif a == 2 and c > 0: c -= 1
        elif a == 3 and c < gs - 1: c += 1
        return r * gs + c

    def rew(s):
        if s == goal: return 100
        if s == trap: return -100
        return -1

    if st.button("Entrenar ASTRA (1000 partidas)", use_container_width=True):
        with st.spinner("Aprendiendo..."):
            q = st.session_state.q_table
            for _ in range(1000):
                s, d = start, False
                while not d:
                    a = random.randint(0, 3) if random.uniform(0, 1) < ep else np.argmax(q[s])
                    ns = nxt(s, a)
                    q[s, a] += al * (rew(ns) + ga * np.max(q[ns]) - q[s, a])
                    s = ns
                    if s in [goal, trap]: d = True
            st.session_state.q_table = q
            st.session_state.entrenado = True
            s, path = start, [start]
            for _ in range(20):
                s = nxt(s, np.argmax(q[s]))
                path.append(s)
                if s in [goal, trap]: break
            st.session_state.ruta_optima = path
            st.success("¡Aprendizaje completado!")
            st.rerun()

    if st.session_state.entrenado:
        if st.button("▶️ Ver a ASTRA jugar", use_container_width=True):
            ph = st.empty()
            for p in st.session_state.ruta_optima:
                g = "".join(["🤖" if i == p else "🎯" if i == goal else "🕳️" if i == trap else "⬜" for i in range(25)])
                ph.text("\n".join([g[i:i + 5] for i in range(0, 25, 5)]))
                time.sleep(0.5)

# ============= RED NEURONAL =============
elif opcion == "Red Neuronal 🧠":
    st.header("Red Neuronal desde Cero")

    class Dense:
        def __init__(self, nin, nout):
            self.W = np.random.randn(nin, nout) * np.sqrt(2.0 / nin)
            self.b = np.zeros(nout)
        def forward(self, x):
            self.x = x
            return x @ self.W + self.b
        def backward(self, g, lr):
            dW = self.x.T @ g
            db = g.sum(0)
            self.W -= lr * dW
            self.b -= lr * db
            return g @ self.W.T

    class ReLU:
        def forward(self, x):
            self.m = x > 0
            return x * self.m
        def backward(self, g, lr):
            return g * self.m

    class SoftmaxCE:
        def forward(self, z, y):
            z = z - z.max(1, keepdims=True)
            e = np.exp(z)
            self.p = e / e.sum(1, keepdims=True)
            return -np.log(self.p[np.arange(len(y)), y] + 1e-9).mean()
        def backward(self, y):
            g = self.p.copy()
            g[np.arange(len(y)), y] -= 1
            return g / len(y)

    class MLP:
        def __init__(self, sizes):
            self.L = []
            for i in range(len(sizes) - 1):
                self.L.append(Dense(sizes[i], sizes[i + 1]))
                if i < len(sizes) - 2:
                    self.L.append(ReLU())
            self.loss = SoftmaxCE()
        def forward(self, x, y=None):
            for l in self.L:
                x = l.forward(x)
            if y is not None:
                return self.loss.forward(x, y)
            return x
        def backward(self, y, lr):
            g = self.loss.backward(y)
            for l in reversed(self.L):
                g = l.backward(g, lr)

    if "net" not in st.session_state:
        st.session_state.net = None

    if st.button("1. Entrenar Red Neuronal"):
        with st.spinner("Entrenando..."):
            d = load_digits()
            X = d.data / 16.0
            y = d.target
            Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2)
            net = MLP([64, 128, 64, 10])
            lr = 0.1
            for _ in range(20):
                for i in range(0, len(Xtr), 32):
                    net.forward(Xtr[i:i + 32], ytr[i:i + 32])
                    net.backward(ytr[i:i + 32], lr)
            st.session_state.net = net
            st.session_state.Xte = Xte
            st.session_state.yte = yte
            st.success("¡Entrenada!")

    if st.session_state.net is not None:
        if st.button("2. Probar"):
            i = random.randrange(len(st.session_state.Xte))
            img = st.session_state.Xte[i].reshape(8, 8)
            pred = int(st.session_state.net.forward(st.session_state.Xte[i:i + 1]).argmax(1)[0])
            st.text("".join("".join([" .:+#"[min(int(v * 4.99), 4)] for v in row]) + "\n" for row in img))
            st.success(f"Predije: {pred}")

# ============= CONTROL PC =============
elif opcion == "Control de PC 💻":
    if os.name != 'nt':
        st.error("Solo en Windows local.")
    elif pyautogui is None:
        st.error("Falta instalar pyautogui. En la terminal ejecuta: python -m pip install pyautogui")
    else:
        st.header("Control de Hardware 💻🤖")
        if "control_historial" not in st.session_state:
            st.session_state.control_historial = []
        for msg in st.session_state.control_historial:
            with st.chat_message(msg["role"]):
                if msg["role"] == "assistant":
                    st.code(msg["content"], language="python")
                else:
                    st.markdown(msg["content"])
        if prompt := st.chat_input("Ej: Abre el bloc de notas"):
            with st.chat_message("user"):
                st.markdown(prompt)
            st.session_state.control_historial.append({"role": "user", "content": prompt})
            with st.chat_message("assistant"):
                with st.spinner("Generando código..."):
                    r = client.chat.completions.create(
                        model="openai/gpt-oss-20b",
                        messages=[
                            {"role": "system", "content": "Escribe SOLO código Python usando os, pyautogui y time. Sin markdown."},
                            {"role": "user", "content": prompt}
                        ]
                    )
                    cod = r.choices[0].message.content.strip().replace("```python", "").replace("```", "")
                    st.code(cod, language="python")
                    st.session_state.codigo_pc = cod
                    st.session_state.control_historial.append({"role": "assistant", "content": cod})
        if "codigo_pc" in st.session_state:
            if st.button("🚀 EJECUTAR", type="primary"):
                pyautogui.FAILSAFE = True
                exec(st.session_state.codigo_pc, {"pyautogui": pyautogui, "os": os, "time": time, "subprocess": subprocess})
                st.success("Ejecutado.")
                del st.session_state.codigo_pc
                st.rerun()

# ============= AUTO-MEJORA =============
elif opcion == "Auto-Mejora 🛠️":
    st.header("Auto-Mejora 🧬")
    if os.path.exists("astra_web_backup.py"):
        if st.button("🔄 Restaurar Backup"):
            shutil.copy("astra_web_backup.py", "astra_web.py")
            st.success("Restaurado.")
            time.sleep(2)
            st.rerun()
    if "auto_historial" not in st.session_state:
        st.session_state.auto_historial = []
    for msg in st.session_state.auto_historial:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
    if prompt := st.chat_input("Ej: Agrega un botón..."):
        with st.chat_message("user"):
            st.markdown(prompt)
        st.session_state.auto_historial.append({"role": "user", "content": prompt})
        with st.chat_message("assistant"):
            with st.spinner("Reescribiendo..."):
                with open("astra_web.py", "r", encoding="utf-8") as f:
                    ca = f.read()
                r = client.chat.completions.create(
                    model="openai/gpt-oss-20b",
                    messages=[
                        {"role": "system", "content": "Devuelve el código completo. Usa ```python ... ```."},
                        {"role": "user", "content": f"Código:\n{ca}\n\nPetición: {prompt}"}
                    ],
                    temperature=0.1, max_tokens=8192
                )
                cn = r.choices[0].message.content.replace("```python", "").replace("```", "").strip()
                try:
                    ast.parse(cn)
                    st.session_state.codigo_pendiente = cn
                    st.session_state.auto_historial.append({"role": "assistant", "content": "Código válido."})
                    st.rerun()
                except SyntaxError as e:
                    st.error(f"Error: {e}")
    if "codigo_pendiente" in st.session_state:
        if st.button("🚀 APLICAR", type="primary"):
            shutil.copy("astra_web.py", "astra_web_backup.py")
            with open("astra_web.py", "w", encoding="utf-8") as f:
                f.write(st.session_state.codigo_pendiente)
            st.success("¡Inyectado!")
            del st.session_state.codigo_pendiente
            time.sleep(2)
            st.rerun()