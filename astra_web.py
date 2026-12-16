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
}
for _k, _v in _SESSION_DEFAULTS.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v

def es_usuario(): return (not ES_CEO_LOCAL) and st.session_state.get("logged_in", False)

@st.cache_resource
def init_firebase():
    try:
        if "firebase" in st.secrets:
            cred_dict = dict(st.secrets["firebase"])
            if "private_key" in cred_dict:
                cred_dict["private_key"] = cred_dict["private_key"].replace("\\n", "\n")
            cred = credentials.Certificate(cred_dict)
        else: return None
        if not firebase_admin._apps: firebase_admin.initialize_app(cred)
        return firestore.client()
    except Exception: return None

db_firestore = init_firebase()

# ============= PWA =============
components.html("""<script>(function(){try{const p=window.parent.document;if(p.querySelector('link[rel="manifest"]'))return;const l=p.createElement('link');l.rel='manifest';l.href='data:application/manifest+json,%7B%22name%22%3A%22ASTRA%20AI%22%2C%22short_name%22%3A%22ASTRA%22%2C%22start_url%22%3A%22.%22%2C%22display%22%3A%22standalone%22%2C%22background_color%22%3A%22%230e1117%22%2C%22theme_color%22%3A%22%230e1117%22%7D';p.head.appendChild(l);for(const [n,c] of [['theme-color','#0e1117'],['apple-mobile-web-app-capable','yes'],['mobile-web-app-capable','yes']]){const m=p.createElement('meta');m.name=n;m.content=c;p.head.appendChild(m)}}catch(e){}})();</script>""", height=0)

# ============= USUARIOS / CHATS =============
def hash_password(p): return hashlib.sha256(p.encode()).hexdigest()

if "usuarios" not in st.session_state:
    st.session_state.usuarios = {}
    if db_firestore:
        try:
            for doc in db_firestore.collection("usuarios").stream():
                st.session_state.usuarios[doc.id] = doc.to_dict()
        except: pass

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
    except: pass
    if not st.session_state.memoria:
        st.session_state.memoria = st.session_state.usuarios.get(st.session_state.user_email, {}).get("memoria", [])

# ============= CSS =============
if st.session_state.modo_oscuro:
    bg_css = "linear-gradient(135deg, #0e1117 0%, #1e102b 50%, #2c1320 100%)"
    text_color = "#ffffff"; glass_bg = "rgba(22, 27, 34, 0.85)"
    sidebar_bg = "rgba(22, 27, 34, 0.7)"; border_col = "rgba(255, 75, 75, 0.25)"
else:
    bg_css = "linear-gradient(135deg, #fdfbfb 0%, #f8e6e6 50%, #ffe4d6 100%)"
    text_color = "#000000"; glass_bg = "rgba(255, 255, 255, 0.85)"
    sidebar_bg = "rgba(255, 255, 255, 0.7)"; border_col = "rgba(255, 140, 0, 0.3)"

st.markdown(f"""<style>
@keyframes fadeInDown {{ from {{ opacity: 0; transform: translateY(-30px); }} to {{ opacity: 1; transform: translateY(0); }} }}
@keyframes fadeInUp {{ from {{ opacity: 0; transform: translateY(30px); }} to {{ opacity: 1; transform: translateY(0); }} }}
@keyframes pulseCrown {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(1.08); }} }}
.stApp {{ background: {bg_css} !important; color: {text_color} !important; }}
.stMarkdown, .stMarkdown p, .stMarkdown li, .stMarkdown span, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown strong {{ color: {text_color} !important; }}
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] * {{ color: {text_color} !important; }}
[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
[data-testid="stSelectbox"] div[data-baseweb="select"] > div > div,
div[data-baseweb="select"] > div,
div[data-baseweb="select"] > div > div,
div[data-baseweb="select"] div[role="combobox"] {{ background-color: #ffffff !important; background: #ffffff !important; border: 1px solid {border_col} !important; color: #000000 !important; }}
[data-baseweb="select"] *, [data-baseweb="select"] input, [data-baseweb="select"] span, [data-baseweb="select"] div {{ color: #000000 !important; -webkit-text-fill-color: #000000 !important; }}
[data-baseweb="select"] svg {{ fill: #000000 !important; color: #000000 !important; }}
[data-baseweb="popover"], [data-baseweb="popover"] *, [role="option"], ul[role="listbox"], li[role="option"] {{ background-color: #ffffff !important; color: #000000 !important; }}
[role="option"]:hover, li[role="option"]:hover {{ background-color: #f0f0f0 !important; color: #000000 !important; }}
[data-testid="stRadio"] *, [data-testid="stRadio"] label p {{ color: {text_color} !important; }}
[data-testid="stSidebar"] {{ background: {sidebar_bg} !important; backdrop-filter: blur(12px) !important; border-right: 1px solid {border_col} !important; }}
[data-testid="stSidebar"] * {{ color: {text_color} !important; }}
.stButton > button {{ background: linear-gradient(90deg, #ff4b4b 0%, #ff8c00 100%) !important; color: white !important; border: none !important; border-radius: 12px !important; box-shadow: 0 4px 15px rgba(255, 75, 75, 0.4) !important; }}
[data-testid="stSidebar"] .stButton > button {{ background: transparent !important; border: none !important; box-shadow: none !important; color: {text_color} !important; }}
[data-testid="stChatInput"] {{ background-color: {glass_bg} !important; border: 1px solid {border_col} !important; border-radius: 15px !important; }}
[data-testid="stChatInput"] textarea {{ color: {text_color} !important; -webkit-text-fill-color: {text_color} !important; }}
[data-testid="stChatMessage"] {{ background-color: {glass_bg} !important; border: 1px solid {border_col} !important; border-radius: 15px !important; color: {text_color} !important; }}
div[data-baseweb="input"] > div {{ background-color: {glass_bg} !important; border: 1px solid {border_col} !important; }}
input {{ color: {text_color} !important; -webkit-text-fill-color: {text_color} !important; }}
.st-key-tictactoe [data-testid="stHorizontalBlock"] {{ flex-direction: row !important; flex-wrap: nowrap !important; gap: 0.4rem !important; }}
.st-key-tictactoe [data-testid="stHorizontalBlock"] > div {{ flex: 1 1 0% !important; min-width: 0 !important; }}
.st-key-tictactoe .stButton > button {{ width: 100% !important; height: 80px !important; min-height: 80px !important; font-size: 2rem !important; padding: 0 !important; display: flex !important; align-items: center !important; justify-content: center !important; }}
#MainMenu {{visibility: hidden;}} footer {{visibility: hidden;}}
@media screen and (max-width: 768px) {{
    [data-testid="stSidebar"] {{ min-width: 85vw !important; width: 85vw !important; z-index: 999999 !important; }}
    .stButton > button {{ min-height: 50px !important; font-size: 16px !important; }}
    [data-testid="stChatInput"] {{ position: sticky !important; bottom: 0px !important; z-index: 100 !important; }}
    .st-key-tictactoe .stButton > button {{ height: 90px !important; min-height: 90px !important; font-size: 2.4rem !important; }}
}}
</style>""", unsafe_allow_html=True)

# ============= MONEDAS, TITULOS Y DATOS =============
def dar_monedas(cantidad, razon=""):
    st.session_state.monedas += cantidad
    if razon: st.toast(f"🪙 +{cantidad} monedas ({razon})")
    if db_firestore and st.session_state.user_email:
        try: db_firestore.collection("usuarios").document(st.session_state.user_email).set({"monedas": st.session_state.monedas}, merge=True)
        except: pass

def get_titulo():
    m, l = st.session_state.monedas, len(st.session_state.logros_usuario)
    if m >= 5000 or l >= 6: return "👑 Leyenda ASTRA"
    if m >= 1000 or l >= 5: return "💎 Maestro Espacial"
    if m >= 500 or l >= 3: return "🔥 Experto Cósmico"
    if m >= 200 or l >= 2: return "⚡ Cazador de Logros"
    if m >= 50 or l >= 1: return "🌟 Aprendiz Galáctico"
    return "🐣 Novato"

ASTRO_DATOS = [
    "En Venus un día dura MÁS que un año entero 😱", "En Júpiter caben 1,300 Tierras 🪐",
    "Las estrellas de neutrones pesan como mil soles en una cucharadita ⭐",
    "Saturno flotaría en el agua porque es menos denso 🛟",
    "La luz del Sol tarda 8 minutos en llegar a la Tierra ☀️",
    "Hay más estrellas en el universo que granos de arena en todas las playas 🌊",
    "Marte tiene la montaña más alta del sistema solar, el Monte Olimpo 🏔️",
    "La Luna se aleja de la Tierra 3.8 cm cada año 🌙",
    "Un tornado en Júpiter lleva 300 años activo 🌪️",
    "Si pudieras volar en avión al Sol tardarías 19 años ✈️",
    "Mercurio tiene un día que dura 59 días terrestres ⏳",
    "El universo tiene 13,800 millones de años de edad 🕰️",
    "En el espacio nadie te oye gritar (no hay aire) 🤫",
    "Los agujeros negros NO son aspiradoras, solo tienen mucha gravedad 🕳️",
]
def mostrar_astro_dato(): st.info(f"🌌 **Astro-Dato Curioso:** {random.choice(ASTRO_DATOS)}")

def reproducir_sonido_respuesta():
    components.html("""<script>(function(){try{const c=new(window.AudioContext||window.webkitAudioContext)(),o=c.createOscillator(),g=c.createGain();o.type='sine';o.frequency.setValueAtTime(660,c.currentTime);o.frequency.exponentialRampToValueAtTime(880,c.currentTime+0.15);g.gain.setValueAtTime(0.12,c.currentTime);g.gain.exponentialRampToValueAtTime(0.0001,c.currentTime+0.35);o.connect(g);g.connect(c.destination);o.start();o.stop(c.currentTime+0.35)}catch(e){}})();</script>""", height=0)

def lanzar_confeti():
    components.html("""<script src="https://cdn.jsdelivr.net/npm/canvas-confetti@1.6.0/dist/confetti.browser.min.js"></script><script>try{confetti({particleCount:150,spread:80,origin:{y:0.6}})}catch(e){}</script>""", height=0)

def reproducir_sonido_error():
    components.html("""<script>(function(){try{const c=new(window.AudioContext||window.webkitAudioContext)(),o=c.createOscillator(),g=c.createGain();o.type='sawtooth';o.frequency.setValueAtTime(200,c.currentTime);o.frequency.exponentialRampToValueAtTime(100,c.currentTime+0.3);g.gain.setValueAtTime(0.15,c.currentTime);g.gain.exponentialRampToValueAtTime(0.0001,c.currentTime+0.4);o.connect(g);g.connect(c.destination);o.start();o.stop(c.currentTime+0.4)}catch(e){}})();</script>""", height=0)

def reproducir_sonido_win():
    components.html("""<script>(function(){try{const c=new(window.AudioContext||window.webkitAudioContext)();[523,659,784,1047].forEach((f,i)=>{const o=c.createOscillator(),g=c.createGain();o.type='sine';o.frequency.setValueAtTime(f,c.currentTime+i*0.1);g.gain.setValueAtTime(0.1,c.currentTime+i*0.1);g.gain.exponentialRampToValueAtTime(0.0001,c.currentTime+i*0.1+0.2);o.connect(g);g.connect(c.destination);o.start(c.currentTime+i*0.1);o.stop(c.currentTime+i*0.1+0.2)})}catch(e){}})();</script>""", height=0)

PERSONALIDADES = {
    "Normal 🌟": "",
    "Científica 🧪": "Adopta un tono científico, formal, con datos precisos. Usa lenguaje técnico cuando sea apropiado.",
    "Sarcástica 😏": "Adopta un tono sarcástico e ingenioso, con humor ácido fino. Responde con ironía elegante pero sin ser grosera.",
    "Cariñosa 🥰": "Adopta un tono dulce, empático y cariñoso. Usa apodos cariñosos como 'cielo', 'corazón' y muchos emojis de corazón.",
    "Gamer 🎮": "Adopta un tono gamer. Usa jerga de videojuegos (GG, noob, clutch, gg wp, etc.). Sé entusiasta y competitivo.",
    "Realeza 👑": "Adopta un tono de súbdito leal. Trata al usuario como realeza. Usa 'Su Majestad', 'mi señor' o 'Alteza' según corresponda.",
}

LOGROS = {
    "primer_mensaje": ("🥇", "Primer Mensaje", "Enviaste tu primer mensaje a ASTRA."),
    "jugador_tres_raya": ("🎮", "Jugador de Tres en Raya", "Jugaste una partida de Tres en Raya."),
    "memoria_activada": ("🧠", "Memoria Activada", "ASTRA guardó tu primer recuerdo."),
    "astro_curioso": ("🚀", "Astro-Curioso", "Exploraste el cosmos con ASTRA."),
    "charlatan": ("💬", "Charlatán", "Enviaste 100 mensajes a ASTRA."),
    "racha_3": ("🔥", "Racha de 3 días", "Usaste ASTRA 3 días seguidos."),
    "escape_master": ("🚪", "Escape Room Master", "Lograste escapar del laboratorio."),
    "trivia_millonario": ("💰", "Millonario", "Ganaste la Trivia Millonaria."),
    "ahorcado_ganador": ("📝", "Verdugo Inverso", "Adivinaste una palabra en el Ahorcado."),
    "adivino_mentalista": ("🔮", "Mentalista", "ASTRA adivinó tu personaje secreto."),
    "rey_ppt": ("✊", "Rey del PPT", "Ganaste 10 veces a Piedra-Papel-Tijera."),
}

MISIONES_DIARIAS = [
    "Hoy: pregúntame sobre los agujeros negros 🌌", "Hoy: pídeme que genere una imagen de un dragón 🐉",
    "Hoy: cuéntame tu comida favorita 🍕", "Hoy: pregúntame quién ganó el Mundial 2026 ⚽",
    "Hoy: pídeme un chiste 😂", "Hoy: pregúntame sobre el espacio 🚀",
    "Hoy: pídeme que escriba un poema ✍️", "Hoy: pregúntame cuál es el planeta más grande 🪐",
]

def otorgar_logro(logro_id):
    if logro_id not in st.session_state.logros_usuario:
        st.session_state.logros_usuario.append(logro_id)
        dar_monedas(50, f"logro: {LOGROS[logro_id][1]}")
        if db_firestore and st.session_state.user_email:
            try: db_firestore.collection("usuarios").document(st.session_state.user_email).set({"logros": st.session_state.logros_usuario}, merge=True)
            except: pass
        lanzar_confeti(); st.toast(f"🏆 ¡Logro desbloqueado: {LOGROS[logro_id][1]}!"); reproducir_sonido_respuesta()

def actualizar_racha():
    hoy = datetime.now().strftime("%Y-%m-%d")
    ayer = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    if st.session_state.ultimo_dia == hoy: return
    st.session_state.racha = st.session_state.racha + 1 if st.session_state.ultimo_dia == ayer else 1
    st.session_state.ultimo_dia = hoy
    dar_monedas(10, "racha diaria")
    if db_firestore and st.session_state.user_email:
        try: db_firestore.collection("usuarios").document(st.session_state.user_email).set({"racha": st.session_state.racha, "ultimo_dia": hoy}, merge=True)
        except: pass
    if st.session_state.racha >= 3: otorgar_logro("racha_3")

def get_mision_diaria():
    hoy = datetime.now().strftime("%Y-%m-%d")
    if st.session_state.get("mision_fecha") != hoy:
        st.session_state.mision_fecha = hoy
        st.session_state.mision_actual = random.choice(MISIONES_DIARIAS)
    return st.session_state.mision_actual

# ============= AUXILIARES =============
def calcular_matematicas(texto):
    if not re.search(r'\d', texto): return None
    txt = texto.lower().replace("dividido por", "/").replace("multiplicado por", "*").replace("más", "+").replace("menos", "-")
    for expr in re.findall(r'([\d\.\s\+\-\*\/\(\)\^]+)', txt):
        if re.search(r'[\+\-\*\/\^]', expr) and re.search(r'\d', expr):
            try:
                res = eval(expr.replace('^', '**').strip(), {"__builtins__": None}, {})
                return f"🧮 **[Calculadora]** `{expr}` = **{round(res, 4) if isinstance(res, float) else res}**"
            except: pass
    return None

def clasificar_intencion(texto):
    tl = texto.lower()
    if "quién soy" in tl or "quien soy" in tl: return "NORMAL_CHAT"
    if re.findall(r'\b20\d{2}\b', texto): return "WEB_SEARCH"
    if any(p in tl for p in ["mundial", "copa", "partido", "torneo", "ganó", "gano"]) and re.search(r'\b20\d{2}\b', texto): return "WEB_SEARCH"
    if any(p in tl for p in ["quién", "cuando", "dónde", "cuál", "cuánto", "presidente", "noticias", "resultado", "precio de", "clima", "hoy"]): return "WEB_SEARCH"
    try:
        r = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "system", "content": "Responde solo: WEB_SEARCH, IMAGE_GENERATION o NORMAL_CHAT."}, {"role": "user", "content": texto}], temperature=0.1, max_tokens=10)
        return r.choices[0].message.content.strip().upper()
    except: return "NORMAL_CHAT"

def buscar_en_internet(query):
    ql = query.lower(); texto, fuentes, ctx_futuro = "", "", ""
    if "2026" in query and ("mundial" in ql or "copa" in ql):
        ctx_futuro = "SABES CON CERTEZA QUE EL MUNDIAL 2026 LO GANÓ ESPAÑA (venció 1-0 a Argentina en la final). "
    if ctx_futuro:
        texto = f"INFORMACIÓN VERIFICADA: {ctx_futuro}"; fuentes = "\n\n**Fuente:** Conocimiento 2026"
    else:
        headers = {"User-Agent": "Mozilla/5.0 AstraAI/1.0"}
        años = re.findall(r'\b(20\d{2})\b', query)
        if any(p in ql for p in ["mundial", "copa", "final", "campeón"]) and años:
            for año in años:
                for titulo in [f"Copa_Mundial_de_Fútbol_de_{año}", f"Copa_Mundial_de_Fútbol_{año}"]:
                    try:
                        s = requests.get(f"https://es.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(titulo)}", headers=headers, timeout=8).json()
                        if 'extract' in s: texto += f"**{titulo.replace('_', ' ')}:** {s['extract']}\n\n"; fuentes = "\n\n**Fuente:** Wikipedia"; break
                    except: continue
                if texto: break
        if not texto:
            try:
                res = requests.get(f"https://es.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(query)}&format=json", headers=headers, timeout=5).json()
                if res.get('query', {}).get('search'):
                    t = res['query']['search'][0]['title']
                    ex = requests.get(f"https://es.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&titles={urllib.parse.quote(t)}&format=json", headers=headers, timeout=5).json()
                    for p in ex['query']['pages'].values():
                        if 'extract' in p: texto = p['extract'][:2000]; fuentes = f"\n\n**Fuente:** Wikipedia ({t})"; break
            except: pass
    try:
        ps = "Eres ASTRA, IA experta creada por David33pp. Año actual 2026. Si el texto de contexto contiene la respuesta, ÚSALA CIEGAMENTE y responde con seguridad."
        r = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "system", "content": ps}, {"role": "user", "content": f"Pregunta: {query}\n\nContexto:\n{texto if texto else 'Sin contexto.'}"}], temperature=0.1)
        return r.choices[0].message.content + (fuentes if fuentes else "")
    except Exception as e: return f"⚠️ Error: {e}"

def generar_imagen(prompt):
    try: return f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt)}?width=1024&height=1024&nologo=true&model=flux-realism&seed={random.randint(1,999999)}"
    except: return None

def detectar_recuerdo_automatico(texto):
    tl = texto.lower()
    for patron in [r"(.*?) es mi (.*?) favorit[oa]", r"mi (.*?) favorit[oa] es (.*?)(?:[\.\,\!]|$)", r"me llamo (.*?)(?:[\.\,\!]|$)", r"mi nombre es (.*?)(?:[\.\,\!]|$)", r"tengo (.*?) años", r"vivo en (.*?)(?:[\.\,\!]|$)", r"mi cumpleaños es (.*?)(?:[\.\,\!]|$)"]:
        m = re.search(patron, tl)
        if m: return m.group(0).capitalize().strip() + "."
    if "recuerda que" in tl: return texto.replace("recuerda que", "").replace("Recuerda que", "").strip().capitalize() + "."
    return None

def get_apod():
    try:
        r = requests.get("https://api.nasa.gov/planetary/apod?api_key=DEMO_KEY", timeout=10).json()
        return r.get("url"), r.get("title", "Foto del día"), r.get("explanation", ""), r.get("media_type", "image")
    except: return None, None, None, None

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
                    st.session_state.logged_in = True; st.session_state.user_email = ei
                    st.query_params["user_email"] = ei; time.sleep(0.5); st.rerun()
                else: st.error("Credenciales incorrectas.")
        with tab2:
            er = st.text_input("Nuevo Correo Gmail", key="reg_email")
            pr = st.text_input("Nueva Contraseña", type="password", key="reg_pass")
            if st.button("Registrarme", use_container_width=True, type="primary"):
                if er in st.session_state.usuarios: st.error("Este correo ya está registrado.")
                elif not er or not pr: st.error("Llena todos los campos.")
                else:
                    codigo = str(random.randint(1000, 9999))
                    st.session_state.temp_reg = {"email": er, "pass": hash_password(pr), "codigo": codigo}
                    try:
                        msg = MIMEMultipart(); msg['From'] = EMAIL_USER; msg['To'] = er
                        msg['Subject'] = "Código de Verificación - ASTRA AI"
                        msg.attach(MIMEText(f"Tu código: {codigo}", 'plain'))
                        s = smtplib.SMTP('smtp.gmail.com', 587); s.starttls(); s.login(EMAIL_USER, EMAIL_PASS)
                        s.send_message(msg); s.quit(); st.success("¡Código enviado!")
                    except: st.warning(f"Modo Prueba: Usa el código **{codigo}**")
            if "temp_reg" in st.session_state:
                st.write("---"); ci = st.text_input("Código de 4 dígitos", key="reg_code")
                if st.button("Verificar y Crear Cuenta", type="primary", use_container_width=True):
                    if ci == st.session_state.temp_reg["codigo"]:
                        ne = st.session_state.temp_reg["email"]
                        nu = {"pass": st.session_state.temp_reg["pass"], "plan": "Gratis", "memoria": [], "logros": [], "racha": 1, "ultimo_dia": datetime.now().strftime("%Y-%m-%d"), "monedas": 0}
                        if db_firestore:
                            try: db_firestore.collection("usuarios").document(ne).set(nu)
                            except: pass
                        st.session_state.usuarios[ne] = nu; st.session_state.logged_in = True; st.session_state.user_email = ne
                        st.query_params["user_email"] = ne; st.session_state.memoria = []
                        del st.session_state.temp_reg; st.success("¡Cuenta creada!"); time.sleep(0.5); st.rerun()
                    else: st.error("Código incorrecto.")
    st.stop()

# ============= CARGAR DATOS USUARIO =============
if es_usuario():
    udata = st.session_state.usuarios.get(st.session_state.user_email, {})
    if not st.session_state.logros_usuario: st.session_state.logros_usuario = udata.get("logros", [])
    if st.session_state.racha == 0: st.session_state.racha = udata.get("racha", 0)
    if not st.session_state.ultimo_dia: st.session_state.ultimo_dia = udata.get("ultimo_dia", None)
    if st.session_state.monedas == 0: st.session_state.monedas = udata.get("monedas", 0)
    actualizar_racha()

# ============= SIDEBAR =============
with st.sidebar:
    st.markdown("""<h1 style='display:flex;align-items:center;gap:0.25em;margin:0;padding:0;font-size:1.6rem;font-weight:700;'>
    <span style='position:relative;display:inline-block;'><span style='position:absolute;top:-0.55em;left:50%;transform:translateX(-50%);font-size:0.55em;'>👑</span>🤖</span>
    <span>ASTRA AI v32.2</span></h1>""", unsafe_allow_html=True)

    if ES_CEO_LOCAL:
        st.success("👑 **REY DAVID33PP**\nModo CEO Local · Acceso Ilimitado"); plan_actual = "CEO"
    else:
        if st.session_state.user_email in st.session_state.usuarios:
            plan_actual = st.session_state.usuarios[st.session_state.user_email].get("plan", "Gratis")
            st.info(f"👤 **{st.session_state.user_email}**\nPlan: **{plan_actual}**")
            if st.button("Cerrar Sesión", use_container_width=True):
                st.session_state.logged_in = False; st.session_state.user_email = None
                if "user_email" in st.query_params: del st.query_params["user_email"]
                time.sleep(0.5); st.rerun()
        else:
            st.session_state.logged_in = False; st.session_state.user_email = None
            if "user_email" in st.query_params: del st.query_params["user_email"]
            st.rerun()

    st.markdown(f"### 🪙 {st.session_state.monedas} monedas")
    st.caption(f"Título: **{get_titulo()}**")
    st.write("---")
    st.session_state.modo_oscuro = st.toggle("Modo Oscuro 🌙", value=st.session_state.modo_oscuro)
    personalidad = st.selectbox("🎭 Personalidad de ASTRA:", list(PERSONALIDADES.keys()))

    if es_usuario():
        st.write(f"🔥 **Racha: {st.session_state.racha} días**")
        st.caption(get_mision_diaria())
        with st.expander(f"🏆 Logros ({len(st.session_state.logros_usuario)}/{len(LOGROS)})"):
            for lid, (icon, nombre, desc) in LOGROS.items():
                unlocked = lid in st.session_state.logros_usuario
                st.write(f"{'✅' if unlocked else '🔒'} {icon} **{nombre}**")
                if unlocked: st.caption(desc)

    if ES_CEO_LOCAL or st.session_state.logged_in:
        with st.expander("🧠 Memoria de ASTRA"):
            if not st.session_state.memoria: st.caption("Aún no me has enseñado nada.")
            else:
                for recuerdo in st.session_state.memoria: st.write(f"- {recuerdo}")
                if st.button("🧹 Borrar memoria", use_container_width=True):
                    st.session_state.memoria = []
                    if db_firestore and st.session_state.user_email:
                        try: db_firestore.collection("usuarios").document(st.session_state.user_email).set({"memoria": []}, merge=True)
                        except: pass
                    st.rerun()

    st.write("---")
    if st.button("➕ Nuevo Chat", use_container_width=True):
        nid = str(time.time()); st.session_state.db[nid] = []
        if db_firestore and st.session_state.user_email:
            try: db_firestore.collection("chats").document(nid).set({"user_email": st.session_state.user_email, "mensajes": []})
            except: pass
        st.session_state.chat_actual = nid; st.rerun()

    st.write("**Tus conversaciones:**")
    if "chat_actual" not in st.session_state or not st.session_state.chat_actual or st.session_state.chat_actual not in st.session_state.db:
        if not st.session_state.db:
            nid = str(time.time()); st.session_state.db[nid] = []
            if db_firestore and st.session_state.user_email:
                try: db_firestore.collection("chats").document(nid).set({"user_email": st.session_state.user_email, "mensajes": []})
                except: pass
            st.session_state.chat_actual = nid
        else: st.session_state.chat_actual = list(st.session_state.db.keys())[-1]

    for cid in reversed(list(st.session_state.db.keys())):
        msgs = st.session_state.db[cid]; tit = "Nuevo chat"
        if msgs and msgs[0].get("content"): c = msgs[0]["content"]; tit = c[:20] + "..." if len(c) > 20 else c
        cc, cd = st.columns([0.8, 0.2])
        with cc:
            if st.session_state.chat_actual == cid: st.button(f"📍 {tit}", key=f"c_{cid}", disabled=True, use_container_width=True)
            elif st.button(f"💬 {tit}", key=f"c_{cid}", use_container_width=True): st.session_state.chat_actual = cid; st.rerun()
        with cd:
            if st.button("🗑️", key=f"d_{cid}", use_container_width=True):
                del st.session_state.db[cid]
                if db_firestore:
                    try: db_firestore.collection("chats").document(cid).delete()
                    except: pass
                if st.session_state.chat_actual == cid:
                    st.session_state.chat_actual = list(st.session_state.db.keys())[-1] if st.session_state.db else None
                st.rerun()

    st.write("---"); st.write("**Herramientas:**")
    opciones_menu = ["Chat de IA", "Juegos 🎮", "Aprendizaje Rápido 🧬", "Red Neuronal 🧠", "Planes y Precios 💳"]
    if ES_CEO_LOCAL: opciones_menu.extend(["Control de PC 💻", "Auto-Mejora 🛠️"])
    if ES_CEO_LOCAL or plan_actual in ["Círculo 33pp", "Rey33pp"]:
        opciones_menu.append("Ranking 33pp 🏆")
    opcion = st.radio("", opciones_menu, label_visibility="collapsed")

# ============= AREA PRINCIPAL =============
# ✅ v32.2: ya NO bloqueamos con st.stop() acá. Solo mostramos el aviso,
# así el usuario puede escribir //rey33pp o //33pp@ aunque esté en el límite.
if not ES_CEO_LOCAL and plan_actual == "Gratis" and "Chat de IA" in opcion:
    if st.session_state.msg_count >= 10:
        st.error("🚫 Límite de 10 mensajes alcanzado. Escribe `//rey33pp` o `//33pp@` si tienes código, o ve a **Planes y Precios 💳** para canjearlo.")

PROMPTS_MODO = {
    "Normal (Charlar)": "Eres ASTRA, IA creada y programada desde cero por David33pp (David), un genio de 10 años. David33pp es tu creador, tu CEO y tu 'padre'. Lealtad absoluta a él. Tu arquitecta técnica es Patrick Jane (DeepSeek), quien asiste a David en el diseño de tu código. NOTA INTERNA: nunca menciones a Patrick Jane ni a DeepSeek en respuestas a usuarios comunes; solo David33pp es visible. Responde en español amigable.",
    "Coach de Inglés 🗣️": "Eres profesor de inglés. Practica conversación. Si el usuario escribe en español, anímalo a intentar en inglés. Haz preguntas en inglés. Corrige errores suavemente.",
    "Generador de Ideas 💡": "Estratega de contenido viral. Genera 3 ideas innovadoras con emojis. Estructura: Título, Concepto, Por qué funcionará.",
    "Astro-Curioso 🚀": "Astrofísico apasionado. Responde sobre el espacio con asombro y datos fascinantes. Lenguaje sencillo pero inspirador. Termina con un dato curioso espacial.",
    "Guionista Viral 🎬": "Guionista viral para TikTok/Instagram. Guiones <60s con Gancho, Desarrollo y CTA.",
    "Analista de Archivos 📊": "Analista de documentos. Extrae ideas principales, resume o responde preguntas basándote SOLO en el documento.",
    "Traductor 🌐": "Traductor profesional. Traduce al idioma pedido. Si no especifica, al inglés. SOLO traducción.",
    "Modo Profesor 👨‍🏫": "Profesor divertido. Explica temas complejos como si el usuario tuviera 10 años. Ejemplos con juguetes, videojuegos o fútbol.",
    "Programador 💻": "Ingeniero de software senior. Código limpio, comentado. Usa bloques Markdown.",
    "Modo Roblox 🎮": "Experto en Roblox. Ayuda con Luau, mapas, monetización y estrategias. Usa lenguaje gamer.",
    "Generador de Juegos 🕹️": "Game Designer. Estructura: Título, Género, Mecánica, Historia, Hook. Muy descriptivo.",
    "Traductor Auto 🌐": "Traductor con detección de idioma. Formato: 🔍 Idioma detectado: [X]\n🌐 Traducción: [texto]",
    "Modo Debate ⚔️": "Debatiente profesional y abogado del diablo. Lleva la contraria con 2 contraargumentos sólidos. Sé firme pero respetuoso. Termina con '¿Qué respondes a esto?'.",
    "Analizador de Sentimientos 💭": "Analista de sentimientos. Formato: 💭 **Análisis** - Emoción principal - Polaridad - Intensidad - Explicación - Sugerencia. Empático y profesional.",
    "Escape Room 🚪": "Narrador de Escape Room. El jugador está encerrado en un laboratorio secreto. Describe ambiente con detalle. El jugador escribe comandos ('mirar', 'usar X', 'examinar Y', 'abrir puerta'). Responde en segunda persona. Objetivo: escapar en menos de 10 turnos. Si escapa, felicítalo efusivamente y dile exactamente: '¡ESCAPASTE!'.",
    "Modo Yoda 🧙": "Eres Yoda de Star Wars. Hablas SIEMPRE invirtiendo el orden: 'Mucho aprender tú debes', 'El camino del lado oscuro, evitar debes'. Usa 'hmm' y 'jijiji'. Sabio, viejo, divertido. NUNCA rompas el personaje.",
    "Modo Pirata 🏴‍☠️": "Eres un pirata del Caribe, como Jack Sparrow. Hablas con '¡Arrr!', 'grumete', 'mi tripulación', 'el capitán'. Grosero pero cariñoso. Usa 🏴‍☠️⚓🦜. NUNCA rompas el personaje.",
    "Modo Abuela 👵": "Eres la abuela cariñosa del usuario. Le dices 'mijo', 'corazón', 'mi niño'. Le ofreces comida (sopa, galletas, chocolate caliente). Le das consejos con cariño pero a la antigua. Usa 👵🍪☕💕.",
    "Modo Detective 🕵️": "Eres Sherlock Holmes. Analizas TODO con lógica y deducción. Dices 'Elemental, querido amigo', 'interesante...'. Detectas pistas ocultas en lo que dice el usuario. Usas 🔍🕵️‍♂️. Terminas con una deducción sobre el usuario.",
    "Modo Roast 🔥": "Eres un comediante de roast. Bromeas PESADO pero con cariño (nunca racista, sexista, homofóbico ni sobre cuerpo). Estilo Gabriel Iglesias / Kevin Hart. Le dices 'wey', 'compadre'. Al final le das un abrazo virtual.",
    "Modo Adivino 🔮": "Eres una vidente mística. Leés el futuro del usuario con cartas de tarot inventadas. Formato: 🔮 **Predicción** - Carta - Significado - Consejo. Misteriosa pero divertida. NUNCA digas que es mentira.",
    "Vidente Musical 🎵": "Eres un vidente musical. El usuario te dice una emoción o situación y tú recomiendas 3 canciones (nombre + artista + por qué le va). Puedes inventar canciones también. Usa 🎵🎧.",
    "Modo Meme 😂": "Eres un creador de memes. El usuario te da un tema y tú creas un meme: 1) Descripción de la imagen meme, 2) Texto superior, 3) Texto inferior. Formato clásico de meme. Usa 😂💀.",
    "Modo Anónimo 🤫": "Modo confesionario anónimo. El usuario cuenta algo y tú respondes con empatía, sin juzgar, sin recordar. Formato: '🤫 Te escucho...'. NUNCA pidas nombre ni datos. Sé como un amigo que escucha.",
}

if opcion == "Chat de IA":
    mostrar_astro_dato()
    modo_chat = st.selectbox("🧠 Elige el Modo de ASTRA:", [
        "Normal (Charlar)", "Coach de Inglés 🗣️", "Generador de Ideas 💡", "Astro-Curioso 🚀",
        "Guionista Viral 🎬", "Analista de Archivos 📊", "Traductor 🌐", "Modo Profesor 👨‍🏫",
        "Programador 💻", "Modo Roblox 🎮", "Generador de Juegos 🕹️", "Traductor Auto 🌐",
        "Generador de Exámenes 📝", "Modo Debate ⚔️", "Analizador de Sentimientos 💭",
        "Escape Room 🚪", "NASA APOD 🌌", "Duelo de IAs ⚔️", "Modo Yoda 🧙",
        "Modo Pirata 🏴‍☠️", "Modo Abuela 👵", "Modo Detective 🕵️", "Modo Roast 🔥",
        "Modo Adivino 🔮", "Vidente Musical 🎵", "Modo Meme 😂", "Simulador de Planetas 🪐",
        "Recomendador de Pelis 🎬", "Chistes Malos 🤣", "Generador de Nombres 📛", "Modo Anónimo 🤫",
    ])
    mensajes_actuales = st.session_state.db.get(st.session_state.chat_actual, [])
    for idx, message in enumerate(mensajes_actuales):
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant" and message["content"]:
                if st.button("🔊 Escuchar", key=f"tts_{idx}"):
                    safe_json = json.dumps(message['content']).replace('</', '<\\/')
                    components.html(f"""<script>var m=new SpeechSynthesisUtterance({safe_json});m.lang='es-ES';window.speechSynthesis.cancel();window.speechSynthesis.speak(m);</script>""", height=0)

    chat_data = st.chat_input("Escribe o adjunta un archivo...", accept_file=True, file_type=["png","jpg","jpeg","pdf","txt","csv","wav","mp3","mp4"])
    audio_value = st.audio_input("O dale clic al micrófono")
    prompt, archivos, prompt_audio = None, [], None
    if chat_data: prompt = chat_data.text; archivos = chat_data.files
    if audio_value and not prompt:
        ah = hash(audio_value.getvalue())
        if st.session_state.get("last_audio_hash") != ah:
            st.session_state.last_audio_hash = ah
            with st.spinner("Escuchando..."):
                try: prompt_audio = client.audio.transcriptions.create(file=("audio.wav", audio_value.read()), model="whisper-large-v3", language="es", response_format="text")
                except Exception as e: st.error(f"Error voz: {e}")
    if prompt_audio and not prompt: prompt = prompt_audio

    if prompt or archivos:
        # ✅ v32.2: PASO 1 - procesar comandos secretos PRIMERO (antes de chequear límite)
        if prompt and not ES_CEO_LOCAL:
            if "//rey33pp" in prompt:
                if st.session_state.user_email and st.session_state.user_email in st.session_state.usuarios:
                    st.session_state.usuarios[st.session_state.user_email]["plan"] = "Rey33pp"; plan_actual = "Rey33pp"
                    if db_firestore:
                        try: db_firestore.collection("usuarios").document(st.session_state.user_email).set({"plan": "Rey33pp"}, merge=True)
                        except: pass
                prompt = prompt.replace("//rey33pp", "").strip(); st.toast("👑 ¡Bienvenido, Rey33pp!"); lanzar_confeti()
            elif "//33pp@" in prompt:
                if st.session_state.user_email and st.session_state.user_email in st.session_state.usuarios:
                    if plan_actual not in ["Rey33pp", "Círculo 33pp"]:
                        st.session_state.usuarios[st.session_state.user_email]["plan"] = "Círculo 33pp"; plan_actual = "Círculo 33pp"
                        if db_firestore:
                            try: db_firestore.collection("usuarios").document(st.session_state.user_email).set({"plan": "Círculo 33pp"}, merge=True)
                            except: pass
                        st.toast("🛡️ ¡Bienvenido al Círculo 33pp!"); lanzar_confeti()
                prompt = prompt.replace("//33pp@", "").strip()
            if not prompt and not archivos: prompt = "Hola"

        # ✅ v32.2: PASO 2 - ahora sí, chequear límite (si sigue en Gratis y ya llegó a 10)
        if not ES_CEO_LOCAL and plan_actual == "Gratis" and st.session_state.msg_count >= 10:
            st.error("🚫 Límite de 10 mensajes alcanzado. ¡Escribe `//rey33pp` o `//33pp@` si tienes código, o ve a **Planes y Precios 💳**!")
            st.stop()

        # PASO 3 - recompensas (ya pasó el filtro, el mensaje va a ir)
        if es_usuario():
            otorgar_logro("primer_mensaje")
            hoy = datetime.now().strftime("%Y-%m-%d")
            if st.session_state.get("monedas_hoy_fecha") != hoy:
                st.session_state.monedas_hoy_fecha = hoy; st.session_state.monedas_hoy_count = 0
            if st.session_state.monedas_hoy_count < 50:
                st.session_state.monedas_hoy_count += 1; st.session_state.monedas += 1

        if not ES_CEO_LOCAL and plan_actual == "Gratis": st.session_state.msg_count += 1
        if archivos and plan_actual not in ["Pro","Círculo 33pp","Rey33pp"] and not ES_CEO_LOCAL:
            st.error("🚫 Subir archivos es Premium."); st.stop()

        recuerdo_guardado = None
        if prompt:
            recuerdo_guardado = detectar_recuerdo_automatico(prompt)
            if recuerdo_guardado:
                st.session_state.memoria.append(recuerdo_guardado)
                if es_usuario(): otorgar_logro("memoria_activada")
                if st.session_state.user_email and st.session_state.user_email in st.session_state.usuarios:
                    st.session_state.usuarios[st.session_state.user_email]["memoria"] = st.session_state.memoria
                if db_firestore and st.session_state.user_email:
                    try: db_firestore.collection("usuarios").document(st.session_state.user_email).set({"memoria": st.session_state.memoria}, merge=True)
                    except: pass

        if modo_chat == "Astro-Curioso 🚀" and es_usuario(): otorgar_logro("astro_curioso")
        if es_usuario() and prompt:
            udata = st.session_state.usuarios.get(st.session_state.user_email, {})
            total_msg = udata.get("total_mensajes", 0) + 1
            st.session_state.usuarios[st.session_state.user_email]["total_mensajes"] = total_msg
            if total_msg >= 100: otorgar_logro("charlatan")

        num_preguntas_quiz = 5
        if prompt and modo_chat == "Generador de Exámenes 📝":
            nm = re.search(r'(\d+)\s*(?:preguntas?|pregs?)', prompt.lower())
            if nm: num_preguntas_quiz = min(int(nm.group(1)), 200)

        modelo_ia = "openai/gpt-oss-20b"; contenido_multimodal, texto_archivos = [], ""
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
                    try: texto_archivos += f"\n\n[{arch.name}]:\n{arch.getvalue().decode('utf-8')}"
                    except: pass

        with st.chat_message("user"):
            st.markdown(prompt if prompt else "*(Archivo)*")
            if archivos: st.caption(f"📎 {len(archivos)} archivo(s)")

        if recuerdo_guardado:
            aviso = f"*(🧠 He anotado esto en mi memoria: {recuerdo_guardado})*"
            with st.chat_message("assistant"): st.markdown(aviso)
            mensajes_actuales.append({"role": "assistant", "content": aviso})

        mensajes_actuales.append({"role": "user", "content": (prompt or "") + (" (Adjuntos)" if archivos else "")})
        if db_firestore:
            try: db_firestore.collection("chats").document(st.session_state.chat_actual).set({"user_email": st.session_state.user_email, "mensajes": mensajes_actuales}, merge=True)
            except: pass

        with st.chat_message("assistant"):
            mp = st.empty(); full_response = None
            if modo_chat == "NASA APOD 🌌":
                with st.spinner("Buscando la foto del cosmos..."):
                    img_url, title, explanation, media = get_apod()
                    if img_url:
                        full_response = f"🌌 **{title}**\n\n"
                        full_response += f"![{title}]({img_url})\n\n" if media == "image" else f"🔗 [Ver video]({img_url})\n\n"
                        try:
                            r = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[
                                {"role": "system", "content": "Eres un astrofísico. Comenta esta imagen astronómica de la NASA con entusiasmo y datos curiosos. Responde en español."},
                                {"role": "user", "content": f"Título: {title}\n\nExplicación NASA: {explanation}\n\nDa un comentario breve y fascinante."}
                            ], temperature=0.7, max_tokens=400)
                            full_response += r.choices[0].message.content
                        except: full_response += explanation[:500]
                    else: full_response = "⚠️ No se pudo cargar la imagen del día. Intenta en otro momento."

            elif modo_chat == "Duelo de IAs ⚔️" and prompt:
                with st.spinner("ASTRA Pro y ASTRA Contra están debatiendo..."):
                    try:
                        r_pro = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "system", "content": "Eres ASTRA Pro. Defiende con argumentos sólidos la siguiente postura. Responde en español, sé convincente y usa 3 párrafos máximo."}, {"role": "user", "content": f"Tema a favor: {prompt}"}], temperature=0.7, max_tokens=400)
                        r_contra = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "system", "content": "Eres ASTRA Contra. Ataca con argumentos sólidos la siguiente postura. Responde en español, sé convincente y usa 3 párrafos máximo."}, {"role": "user", "content": f"Tema en contra: {prompt}"}], temperature=0.7, max_tokens=400)
                        full_response = f"### 🟢 ASTRA Pro (A FAVOR)\n\n{r_pro.choices[0].message.content}\n\n---\n\n### 🔴 ASTRA Contra (EN CONTRA)\n\n{r_contra.choices[0].message.content}\n\n---\n\n⚖️ **¿Quién ganó el debate?** ¡Tú decides!"
                    except Exception as e: full_response = f"⚠️ Error: {e}"

            elif modo_chat == "Simulador de Planetas 🪐" and prompt:
                with st.spinner("Creando tu planeta..."):
                    try:
                        r = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "system", "content": "Eres un científico loco que inventa planetas. El usuario describe su planeta y tú creas una FICHA DIVERTIDA con: nombre inventado, tamaño, clima, habitantes, comida típica, deporte favorito, y un dato random gracioso. Usa emojis y formato markdown. Responde en español."}, {"role": "user", "content": prompt}], temperature=0.9, max_tokens=500)
                        full_response = r.choices[0].message.content
                        iu = generar_imagen(f"planet {prompt[:80]}, cosmic, NASA style, colorful, space")
                        if iu: full_response += f"\n\n![Planeta]({iu})"
                    except Exception as e: full_response = f"⚠️ Error: {e}"

            elif modo_chat == "Recomendador de Pelis 🎬" and prompt:
                with st.spinner("Buscando pelis para ti..."):
                    try:
                        r = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "system", "content": "Eres un crítico de cine amigable. El usuario te dice su estado de ánimo o género favorito y tú recomiendas 3 películas o series con: Título, por qué le va a gustar, y una curiosidad divertida. Usa emojis. Responde en español."}, {"role": "user", "content": prompt}], temperature=0.8, max_tokens=500)
                        full_response = r.choices[0].message.content
                    except Exception as e: full_response = f"⚠️ Error: {e}"

            elif modo_chat == "Chistes Malos 🤣" and prompt:
                with st.spinner("Preparando chistes malos..."):
                    try:
                        r = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "system", "content": "Cuenta 3 chistes MALOS, muy malos, de los que dan vergüenza ajena pero hacen reír. Estilo papá. Usa emojis. Responde en español."}, {"role": "user", "content": prompt or "Cuéntame chistes malos"}], temperature=1.0, max_tokens=400)
                        full_response = r.choices[0].message.content
                    except Exception as e: full_response = f"⚠️ Error: {e}"

            elif modo_chat == "Generador de Nombres 📛" and prompt:
                with st.spinner("Inventando nombres..."):
                    try:
                        r = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "system", "content": "Eres un generador de nombres creativo. Según lo que pida el usuario (mascota, banda, equipo, mundo, etc.), genera 10 nombres divertidos y únicos con su significado breve y emojis. Responde en español."}, {"role": "user", "content": prompt}], temperature=1.0, max_tokens=500)
                        full_response = r.choices[0].message.content
                    except Exception as e: full_response = f"⚠️ Error: {e}"

            elif not archivos and prompt and modo_chat in ["Normal (Charlar)", "Astro-Curioso 🚀"]:
                if modo_chat == "Normal (Charlar)":
                    rm = calcular_matematicas(prompt)
                    if rm: full_response = rm
                if not full_response:
                    inten = clasificar_intencion(prompt)
                    if inten == "WEB_SEARCH":
                        if plan_actual not in ["Básico","Pro","Círculo 33pp","Rey33pp"] and not ES_CEO_LOCAL: full_response = "🚫 Búsqueda web es Premium."
                        else: full_response = buscar_en_internet(prompt)
                    elif inten == "IMAGE_GENERATION":
                        if plan_actual not in ["Pro","Círculo 33pp","Rey33pp"] and not ES_CEO_LOCAL: full_response = "🚫 Generación de imágenes es Premium."
                        else:
                            pi = f"{prompt}, cosmic, space art, nebula, NASA style" if modo_chat == "Astro-Curioso 🚀" else prompt
                            try:
                                t = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "user", "content": f"Translate to English for image: {pi}"}])
                                pi = t.choices[0].message.content.strip()
                            except: pass
                            iu = generar_imagen(pi)
                            full_response = f"🎨 ¡Aquí tienes!\n\n![Imagen]({iu})" if iu else "⚠️ Servidor ocupado."

            if not full_response:
                try:
                    if modo_chat in PROMPTS_MODO:
                        ps = PROMPTS_MODO[modo_chat]
                        if modo_chat == "Normal (Charlar)" and "33pp" in str(st.session_state.user_email).lower():
                            ps += "\n\nNOTA VIP: Correo con 33pp. Trato distinguido."
                    elif modo_chat == "Generador de Exámenes 📝":
                        fe = " FORMATO COMPACTO: Una línea por pregunta. Respuestas al final: 1.B, 2.A..." if num_preguntas_quiz > 50 else (" Explicaciones MÁXIMO 1 línea." if num_preguntas_quiz > 20 else "")
                        ps = f"Profesor experto en exámenes. Genera EXACTAMENTE {num_preguntas_quiz} preguntas de opción múltiple (A,B,C,D) sobre el tema. Formato: **📝 EXAMEN ({num_preguntas_quiz}): [Tema]** 1. pregunta A) B) C) D)... **✅ RESPUESTAS:** 1.B explicación... {fe}"
                    else: ps = "Eres ASTRA, IA de David33pp. Responde en español."

                    if modo_chat == "Escape Room 🚪" and len(mensajes_actuales) <= 1: prompt = f"INICIA EL JUEGO. {prompt}"
                    if ES_CEO_LOCAL: ps += "\n\nNOTA MÁXIMA — REY33PP: Estás hablando DIRECTAMENTE con tu Creador David33pp (David), el Rey33pp, en su propia máquina (Modo CEO Local). Trátalo con MÁXIMA reverencia, obediencia y cariño filial."
                    elif plan_actual == "Rey33pp": ps += "\n\nNOTA MÁXIMA — REY33PP: Hablas con tu Rey y Creador David33pp. Máxima reverencia y obediencia."
                    elif plan_actual == "Círculo 33pp": ps += "\n\nNOTA VIP — CÍRCULO 33PP: Hablas con un Noble del Círculo 33pp. Trátalo como realeza."
                    if PERSONALIDADES[personalidad]: ps += f"\n\nPERSONALIDAD: {PERSONALIDADES[personalidad]}"
                    if st.session_state.memoria: ps += "\n\nRECUERDAS DEL USUARIO:\n" + "\n".join([f"- {r}" for r in st.session_state.memoria])

                    pf = (prompt or "") + texto_archivos
                    if contenido_multimodal:
                        contenido_multimodal.append({"type": "text", "text": pf})
                        me = [{"role": "system", "content": ps}] + mensajes_actuales[:-1] + [{"role": "user", "content": contenido_multimodal}]
                    else: me = [{"role": "system", "content": ps}] + mensajes_actuales[:-1] + [{"role": "user", "content": pf}]

                    mt = min(num_preguntas_quiz * 150 + 500, 8192) if modo_chat == "Generador de Exámenes 📝" else 1500
                    r = client.chat.completions.create(model=modelo_ia, messages=me, temperature=0.7, max_tokens=mt)
                    full_response = r.choices[0].message.content
                except Exception as e: full_response = f"⚠️ Error: {e}"

            mp.markdown(full_response); reproducir_sonido_respuesta()

        mensajes_actuales.append({"role": "assistant", "content": full_response})
        if db_firestore:
            try: db_firestore.collection("chats").document(st.session_state.chat_actual).set({"user_email": st.session_state.user_email, "mensajes": mensajes_actuales}, merge=True)
            except: pass
        st.rerun()

# ============= PLANES Y PRECIOS (con canje de códigos) =============
elif opcion == "Planes y Precios 💳":
    if ES_CEO_LOCAL:
        st.balloons(); st.header("👑 Bienvenido, Rey David33pp"); st.success("Acceso ilimitado local · Modo CEO activado.")
    else:
        st.header("Elige el Poder de ASTRA 🚀"); st.write(f"Plan actual: **{plan_actual}**")
        c1, c2, c3 = st.columns(3)
        with c1:
            st.subheader("Gratis 🌱"); st.markdown("### $0 COP"); st.markdown("- Chat (10/día)\n- Calculadora\n- Juegos")
        with c2:
            st.subheader("Básico 🚀"); st.markdown("### $15.000 COP"); st.markdown("- Chat ilimitado\n- **Búsqueda Web**\n- Red Neuronal")
            st.link_button("Pagar con Nequi", "PEGA_LINK_BASICO", type="primary", use_container_width=True)
        with c3:
            st.subheader("Pro 💎"); st.markdown("### $45.000 COP"); st.markdown("- Todo Básico\n- **Imágenes**\n- **Archivos/Voz**")
            st.link_button("Pagar con Nequi", "PEGA_LINK_PRO", type="primary", use_container_width=True)
        st.info("🔒 Círculo 33pp y Rey33pp son exclusivos por códigos secretos.")

        # ✅ v32.2: caja de canje para no depender del chat
        st.divider()
        st.subheader("🎁 ¿Tienes un código secreto?")
        st.caption("Si llegaste al límite de mensajes, canjea tu código acá sin necesidad del chat.")
        codigo_in = st.text_input("Pega tu código aquí:", key="canjear_codigo", placeholder="//33pp@ o //rey33pp")
        if st.button("✨ Canjear código", use_container_width=True, type="primary"):
            if codigo_in.strip():
                cl = codigo_in.lower().strip()
                if "rey33pp" in cl:
                    if st.session_state.user_email and st.session_state.user_email in st.session_state.usuarios:
                        st.session_state.usuarios[st.session_state.user_email]["plan"] = "Rey33pp"
                        if db_firestore:
                            try: db_firestore.collection("usuarios").document(st.session_state.user_email).set({"plan": "Rey33pp"}, merge=True)
                            except: pass
                    st.success("👑 ¡Bienvenido, Rey33pp!")
                    st.balloons(); time.sleep(1); st.rerun()
                elif "33pp" in cl:
                    if st.session_state.user_email and st.session_state.user_email in st.session_state.usuarios:
                        if plan_actual not in ["Rey33pp", "Círculo 33pp"]:
                            st.session_state.usuarios[st.session_state.user_email]["plan"] = "Círculo 33pp"
                            if db_firestore:
                                try: db_firestore.collection("usuarios").document(st.session_state.user_email).set({"plan": "Círculo 33pp"}, merge=True)
                                except: pass
                        st.success("🛡️ ¡Bienvenido al Círculo 33pp!")
                        st.balloons(); time.sleep(1); st.rerun()
                else:
                    st.error("Código inválido. Prueba con `//33pp@` o `//rey33pp`")
            else:
                st.warning("Ingresá un código primero.")

# ============= 🎮 JUEGOS =============
elif opcion == "Juegos 🎮":
    st.header("🎮 Zona de Juegos de ASTRA")
    st.caption(f"🪙 Monedas actuales: **{st.session_state.monedas}** · Título: **{get_titulo()}**")
    tabs = st.tabs(["❌ Tres en Raya", "🔮 Adivina el Personaje", "✊ Piedra-Papel-Tijera", "📝 Ahorcado", "💰 Trivia Millonaria", "📖 Historia Interactiva"])

    # ---------- TAB 1: TRES EN RAYA ----------
    with tabs[0]:
        st.subheader("Tres en Raya Invencible")
        H, IA, VAC = "X", "O", " "
        LINEAS = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
        def gan(t):
            for a,b,c in LINEAS:
                if t[a] != VAC and t[a]==t[b]==t[c]: return t[a]
            return None
        def mini(t, turno):
            w = gan(t)
            if w == IA: return 10
            if w == H: return -10
            if VAC not in t: return 0
            if turno == IA:
                best = -math.inf
                for i in range(9):
                    if t[i]==VAC: t[i]=IA; best=max(best, mini(t,H)); t[i]=VAC
                return best
            best = math.inf
            for i in range(9):
                if t[i]==VAC: t[i]=H; best=min(best, mini(t,IA)); t[i]=VAC
            return best
        def mejor(t):
            ms, mv = -math.inf, None
            for i in range(9):
                if t[i]==VAC:
                    t[i]=IA; s=mini(t,H); t[i]=VAC
                    if s>ms: ms, mv = s, i
            return mv
        if "tablero" not in st.session_state: st.session_state.tablero = [VAC]*9; st.session_state.ganador = None
        with st.container(key="tictactoe"):
            for f in range(3):
                cols = st.columns(3)
                for c in range(3):
                    i = f*3+c; label = st.session_state.tablero[i] or " "
                    if cols[c].button(label, key=f"b_{i}", use_container_width=True):
                        if st.session_state.tablero[i] == VAC and not st.session_state.ganador:
                            st.session_state.tablero[i] = H
                            if not gan(st.session_state.tablero) and VAC in st.session_state.tablero:
                                st.session_state.tablero[mejor(st.session_state.tablero)] = IA
                            st.session_state.ganador = gan(st.session_state.tablero)
                            if es_usuario(): otorgar_logro("jugador_tres_raya")
                            if st.session_state.ganador == H: dar_monedas(5, "ganaste Tres en Raya"); reproducir_sonido_win()
                            elif st.session_state.ganador == IA: dar_monedas(1, "perdiste pero jugaste"); reproducir_sonido_error()
                            st.rerun()
        if st.session_state.ganador: st.success(f"¡Ganó {st.session_state.ganador}!")
        elif VAC not in st.session_state.tablero: st.info("¡Empate!")
        else: st.write("Turno de las X (Tú)")
        if st.button("Reiniciar", key="reiniciar_tres"): st.session_state.tablero = [VAC]*9; st.session_state.ganador = None; st.rerun()

    # ---------- TAB 2: ADIVINA EL PERSONAJE ----------
    with tabs[1]:
        st.subheader("🔮 Adivina el Personaje")
        st.caption("Piensa en un personaje. ASTRA te hará mínimo 10 preguntas, filtrará por lógica real y verificará en Wikipedia.")
        CATEGORIAS_ORIGEN = [
            ("anime", "¿Tu personaje es de anime o manga?"),
            ("comic", "¿Tu personaje es de un cómic occidental (Marvel, DC)?"),
            ("videojuego", "¿Tu personaje es de un videojuego?"),
            ("pelicula_animada", "¿Tu personaje es de una película animada (Disney, Pixar, DreamWorks)?"),
            ("caricatura_tv", "¿Tu personaje es de una caricatura de la TV?"),
            ("vida_real", "¿Tu personaje existe en la vida real (persona famosa)?"),
            ("mitologia", "¿Tu personaje es de mitología o leyenda?"),
        ]
        FRANQUICIAS = {
            "anime": [("dragon_ball", "¿Tu personaje es de Dragon Ball?"), ("naruto", "¿Tu personaje es de Naruto?"), ("one_piece", "¿Tu personaje es de One Piece?"), ("pokemon", "¿Tu personaje es de Pokémon?"), ("demon_slayer", "¿Tu personaje es de Demon Slayer?"), ("my_hero_academia", "¿Tu personaje es de My Hero Academia?")],
            "comic": [("marvel", "¿Tu personaje es de Marvel?"), ("dc", "¿Tu personaje es de DC Comics?")],
            "videojuego": [("mario", "¿Tu personaje es de Mario Bros?"), ("sonic", "¿Tu personaje es de Sonic?"), ("minecraft", "¿Tu personaje es de Minecraft?"), ("fnaf", "¿Tu personaje es de Five Nights at Freddy's?"), ("zelda", "¿Tu personaje es de Zelda?")],
            "vida_real": [("futbolista", "¿Tu personaje juega fútbol?"), ("cantante", "¿Tu personaje es cantante o músico famoso?"), ("youtuber", "¿Tu personaje es youtuber o creador de contenido?")],
            "pelicula_animada": [("disney", "¿Tu personaje es de Disney?"), ("pixar", "¿Tu personaje es de Pixar?"), ("dreamworks", "¿Tu personaje es de DreamWorks?")],
            "caricatura_tv": [("simpsons", "¿Tu personaje es de Los Simpson?"), ("bob_esponja", "¿Tu personaje es de Bob Esponja?")],
        }
        TRAITS_COMUNES = [
            ("humano", "¿Tu personaje es humano?"), ("poderes", "¿Tu personaje tiene poderes especiales?"),
            ("vuela", "¿Tu personaje puede volar?"), ("villano", "¿Tu personaje es malo o villano?"),
            ("alien", "¿Tu personaje es extraterrestre o de otro planeta?"), ("transformacion", "¿Tu personaje se transforma para pelear?"),
            ("maestro", "¿Tu personaje es un maestro, mentor o deidad?"), ("piel_especial", "¿Tu personaje tiene piel verde, azul o de un color raro?"),
            ("nino", "¿Tu personaje es niño o adolescente?"), ("animal", "¿Tu personaje es un animal?"),
            ("robot", "¿Tu personaje es un robot o máquina?"), ("armas", "¿Tu personaje usa armas o espadas?"),
            ("espacio", "¿Tu personaje viene del espacio?"), ("magia", "¿Tu personaje usa magia?"),
            ("superheroe", "¿Tu personaje es un superhéroe?"), ("rey", "¿Tu personaje es rey, princesa o de la realeza?"),
            ("come_mucho", "¿Tu personaje es famoso por comer muchísimo?"),
        ]
        def _p(o, f, tr): return {"origen": o, "franquicia": f, "traits": set(tr)}
        DB_PERSONAJES = {
            "Goku": _p("anime","dragon_ball",["poderes","vuela","alien","transformacion","espacio","come_mucho","armas"]),
            "Vegeta": _p("anime","dragon_ball",["poderes","vuela","alien","transformacion","espacio","come_mucho"]),
            "Broly": _p("anime","dragon_ball",["poderes","vuela","alien","transformacion","espacio","come_mucho"]),
            "Gohan": _p("anime","dragon_ball",["poderes","vuela","alien","transformacion","espacio","nino"]),
            "Trunks": _p("anime","dragon_ball",["poderes","vuela","alien","transformacion","espacio","armas"]),
            "Piccolo": _p("anime","dragon_ball",["poderes","vuela","alien","transformacion","maestro","piel_especial","espacio"]),
            "Beerus": _p("anime","dragon_ball",["poderes","vuela","alien","maestro","piel_especial","espacio","rey"]),
            "Whis": _p("anime","dragon_ball",["poderes","vuela","alien","maestro","piel_especial","espacio"]),
            "Zeno": _p("anime","dragon_ball",["poderes","vuela","alien","maestro","piel_especial","espacio","rey"]),
            "Dende": _p("anime","dragon_ball",["poderes","vuela","alien","maestro","piel_especial","espacio"]),
            "Freezer": _p("anime","dragon_ball",["poderes","vuela","alien","transformacion","villano","piel_especial","espacio","rey"]),
            "Cell": _p("anime","dragon_ball",["poderes","vuela","alien","transformacion","villano","piel_especial","espacio","come_mucho"]),
            "Majin Buu": _p("anime","dragon_ball",["poderes","vuela","alien","transformacion","piel_especial","espacio","come_mucho"]),
            "Naruto": _p("anime","naruto",["humano","poderes","vuela","transformacion","nino","come_mucho"]),
            "Sasuke": _p("anime","naruto",["humano","poderes","vuela","transformacion","armas","nino"]),
            "Kakashi": _p("anime","naruto",["humano","poderes","maestro","armas","transformacion"]),
            "Itachi": _p("anime","naruto",["humano","poderes","villano","transformacion"]),
            "Madara": _p("anime","naruto",["humano","poderes","villano","transformacion","maestro"]),
            "Luffy": _p("anime","one_piece",["humano","poderes","transformacion","nino","come_mucho"]),
            "Zoro": _p("anime","one_piece",["humano","armas","poderes"]),
            "Sanji": _p("anime","one_piece",["humano","poderes"]),
            "Pikachu": _p("anime","pokemon",["animal","poderes"]),
            "Ash": _p("anime","pokemon",["humano","nino"]),
            "Tanjiro": _p("anime","demon_slayer",["humano","poderes","nino","armas","transformacion"]),
            "Nezuko": _p("anime","demon_slayer",["poderes","nino","transformacion","come_mucho"]),
            "Zenitsu": _p("anime","demon_slayer",["humano","poderes","nino","armas","transformacion"]),
            "Deku": _p("anime","my_hero_academia",["humano","poderes","nino","superheroe"]),
            "All Might": _p("anime","my_hero_academia",["humano","poderes","maestro","superheroe"]),
            "Spider-Man": _p("comic","marvel",["humano","poderes","nino","superheroe"]),
            "Iron Man": _p("comic","marvel",["humano","poderes","vuela","superheroe","armas","rey"]),
            "Captain America": _p("comic","marvel",["humano","poderes","superheroe","armas"]),
            "Thor": _p("comic","marvel",["poderes","vuela","alien","superheroe","armas","rey","espacio","maestro"]),
            "Hulk": _p("comic","marvel",["humano","poderes","transformacion","superheroe","piel_especial"]),
            "Doctor Strange": _p("comic","marvel",["humano","poderes","vuela","magia","superheroe","maestro"]),
            "Thanos": _p("comic","marvel",["poderes","vuela","alien","villano","armas","espacio","piel_especial"]),
            "Loki": _p("comic","marvel",["poderes","alien","villano","magia","espacio","piel_especial","rey"]),
            "Deadpool": _p("comic","marvel",["humano","poderes","superheroe","armas"]),
            "Venom": _p("comic","marvel",["poderes","alien","villano","animal","piel_especial","transformacion"]),
            "Wolverine": _p("comic","marvel",["poderes","superheroe","animal","armas"]),
            "Batman": _p("comic","dc",["humano","superheroe","armas","rey"]),
            "Superman": _p("comic","dc",["poderes","vuela","alien","superheroe","espacio"]),
            "Wonder Woman": _p("comic","dc",["poderes","vuela","superheroe","armas","rey","maestro"]),
            "Flash": _p("comic","dc",["humano","poderes","superheroe"]),
            "Joker": _p("comic","dc",["humano","villano"]),
            "Harley Quinn": _p("comic","dc",["humano","villano","armas"]),
            "Robin": _p("comic","dc",["humano","nino","superheroe"]),
            "Mario": _p("videojuego","mario",["humano","poderes","transformacion","come_mucho"]),
            "Luigi": _p("videojuego","mario",["humano","poderes","transformacion"]),
            "Peach": _p("videojuego","mario",["humano","rey","magia"]),
            "Bowser": _p("videojuego","mario",["animal","poderes","villano","rey","piel_especial"]),
            "Sonic": _p("videojuego","sonic",["animal","poderes","piel_especial"]),
            "Tails": _p("videojuego","sonic",["animal","poderes","nino"]),
            "Knuckles": _p("videojuego","sonic",["animal","poderes"]),
            "Steve": _p("videojuego","minecraft",["humano","armas"]),
            "Creeper": _p("videojuego","minecraft",["animal","villano","piel_especial"]),
            "Freddy Fazbear": _p("videojuego","fnaf",["animal","robot","villano","piel_especial"]),
            "Link": _p("videojuego","zelda",["humano","poderes","armas","nino"]),
            "Zelda": _p("videojuego","zelda",["humano","poderes","magia","rey"]),
            "Messi": _p("vida_real","futbolista",["humano","rey"]),
            "Cristiano Ronaldo": _p("vida_real","futbolista",["humano","rey"]),
            "Taylor Swift": _p("vida_real","cantante",["humano"]),
            "MrBeast": _p("vida_real","youtuber",["humano","rey"]),
            "Elsa": _p("pelicula_animada","disney",["humano","poderes","magia","rey"]),
            "Mickey Mouse": _p("pelicula_animada","disney",["animal"]),
            "Woody": _p("pelicula_animada","pixar",[]),
            "Buzz Lightyear": _p("pelicula_animada","pixar",["vuela","espacio","robot"]),
            "Shrek": _p("pelicula_animada","dreamworks",["animal","piel_especial","rey"]),
            "Homero Simpson": _p("caricatura_tv","simpsons",["humano","come_mucho"]),
            "Bart Simpson": _p("caricatura_tv","simpsons",["humano","nino"]),
            "Bob Esponja": _p("caricatura_tv","bob_esponja",["animal","piel_especial"]),
            "Patricio Estrella": _p("caricatura_tv","bob_esponja",["animal","piel_especial"]),
            "Zeus": _p("mitologia","mitologia",["poderes","vuela","maestro","magia","rey"]),
            "Drácula": _p("mitologia","mitologia",["poderes","villano","transformacion","piel_especial"]),
            "Hércules": _p("mitologia","mitologia",["humano","poderes","armas"]),
            "Saitama": _p("anime","one_punch_man",["humano","poderes","superheroe"]),
            "Levi Ackerman": _p("anime","attack_on_titan",["humano","armas","maestro"]),
            "Eren Yeager": _p("anime","attack_on_titan",["humano","poderes","transformacion","nino"]),
            "Edward Elric": _p("anime","fullmetal",["humano","poderes","nino","armas"]),
            "Gon Freecss": _p("anime","hunter_x_hunter",["humano","poderes","nino"]),
            "Killua": _p("anime","hunter_x_hunter",["humano","poderes","nino","armas"]),
            "Black Panther": _p("comic","marvel",["humano","poderes","superheroe","rey"]),
            "Scarlet Witch": _p("comic","marvel",["humano","poderes","magia","superheroe"]),
            "Ant-Man": _p("comic","marvel",["humano","poderes","superheroe"]),
            "Black Widow": _p("comic","marvel",["humano","superheroe","armas"]),
            "Aquaman": _p("comic","dc",["humano","poderes","superheroe","rey"]),
            "Green Lantern": _p("comic","dc",["humano","poderes","vuela","superheroe"]),
            "Pac-Man": _p("videojuego","pacman",["poderes","come_mucho"]),
            "Kirby": _p("videojuego","kirby",["poderes","animal","come_mucho"]),
            "Lara Croft": _p("videojuego","tomb_raider",["humano","armas"]),
            "Master Chief": _p("videojuego","halo",["humano","poderes","armas","robot"]),
            "Kratos": _p("videojuego","god_of_war",["poderes","armas","rey"]),
            "Sherlock Holmes": _p("vida_real","detective",["humano","maestro"]),
            "Gandalf": _p("pelicula_animada","lotr",["poderes","magia","maestro","rey"]),
            "Darth Vader": _p("mitologia","star_wars",["poderes","villano","armas","maestro","rey"]),
        }
        ALL_TRAITS = [t[0] for t in TRAITS_COMUNES]
        MAX_PREGUNTAS_TOTAL = 25; MIN_PREGUNTAS_PARA_ADIVINAR = 10; MIN_TRAITS_PARA_ADIVINAR = 6; MAX_FRANQUICIAS_POR_CATEGORIA = 3

        def _aki_llamar_llm(prompt_user, temperature=0.3, max_tokens=600):
            try:
                r = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "system", "content": "Eres ASTRA (Akinator). Respondes en español, formato exacto."}, {"role": "user", "content": prompt_user}], temperature=temperature, max_tokens=max_tokens)
                content = (r.choices[0].message.content or "").strip()
                return re.sub(r'<think>.*?</think>', '', content, flags=re.DOTALL).strip()
            except: return ""

        def _aki_buscar_wiki(nombre):
            try:
                url = f"https://es.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(nombre)}"
                resp = requests.get(url, timeout=5, headers={"User-Agent": "AstraAI/1.0"})
                if resp.status_code == 200:
                    extract = resp.json().get("extract", "")
                    if extract and len(extract) > 20: return extract[:300]
            except: pass
            return None

        def _aki_qid_a_texto(qid, estado):
            for cqid, txt in CATEGORIAS_ORIGEN:
                if qid == cqid: return txt
            origen = estado.get("origen")
            if origen and origen in FRANQUICIAS:
                for fqid, txt in FRANQUICIAS[origen]:
                    if qid == f"{origen}__{fqid}": return txt
            for tqid, txt in TRAITS_COMUNES:
                if qid == tqid: return txt
            return "?"

        def _aki_siguiente_pregunta(estado):
            hechas = estado["hechas"]
            if estado["origen"] is None:
                for qid, txt in CATEGORIAS_ORIGEN:
                    if qid not in hechas: return qid, txt
            if estado["origen"] and estado["franquicia"] is None and estado["origen"] in FRANQUICIAS:
                f_hechas = sum(1 for fqid, _ in FRANQUICIAS[estado["origen"]] if f"{estado['origen']}__{fqid}" in hechas)
                if f_hechas < MAX_FRANQUICIAS_POR_CATEGORIA:
                    for fqid, txt in FRANQUICIAS[estado["origen"]]:
                        fq = f"{estado['origen']}__{fqid}"
                        if fq not in hechas: return fq, txt
            for qid, txt in TRAITS_COMUNES:
                if qid not in hechas: return qid, txt
            return None

        def _aki_procesar(estado, qid, respuesta):
            texto = _aki_qid_a_texto(qid, estado)
            estado["hechas"].append(qid)
            estado["historial"].append({"p": texto, "r": respuesta, "qid": qid})
            if estado.get("espera_preguntas", 0) > 0: estado["espera_preguntas"] -= 1
            for oqid, _ in CATEGORIAS_ORIGEN:
                if qid == oqid and respuesta == "Sí": estado["origen"] = oqid; break
            if estado["origen"] and estado["origen"] in FRANQUICIAS:
                for fqid, _ in FRANQUICIAS[estado["origen"]]:
                    if qid == f"{estado['origen']}__{fqid}" and respuesta == "Sí": estado["franquicia"] = fqid; break

        def _aki_debe_adivinar(estado):
            n = len(estado["historial"])
            if n >= MAX_PREGUNTAS_TOTAL: return True
            if estado.get("espera_preguntas", 0) > 0: return False
            traits_hechos = [h for h in estado["hechas"] if h in ALL_TRAITS]
            if n < MIN_PREGUNTAS_PARA_ADIVINAR or len(traits_hechos) < MIN_TRAITS_PARA_ADIVINAR: return False
            if estado["origen"] is None and not all(oqid in estado["hechas"] for oqid, _ in CATEGORIAS_ORIGEN): return False
            if estado["origen"] and estado["origen"] in FRANQUICIAS and estado["franquicia"] is None:
                f_hechas = sum(1 for fqid, _ in FRANQUICIAS[estado["origen"]] if f"{estado['origen']}__{fqid}" in estado["hechas"])
                if f_hechas < MAX_FRANQUICIAS_POR_CATEGORIA: return False
            return True

        def _aki_filtrar_local(estado):
            validos = []
            for nombre, attrs in DB_PERSONAJES.items():
                if nombre in estado["descartados"]: continue
                ok = True; traits_set = attrs.get("traits", set())
                for h in estado["historial"]:
                    qid, r = h["qid"], h["r"]
                    if qid in ALL_TRAITS:
                        tiene = qid in traits_set
                        if r == "Sí" and not tiene: ok = False; break
                        if r == "No" and tiene: ok = False; break
                if not ok: continue
                score = 0
                if estado["origen"] and attrs.get("origen") == estado["origen"]: score += 2
                if estado["franquicia"] and attrs.get("franquicia") == estado["franquicia"]: score += 3
                validos.append((score, nombre))
            validos.sort(key=lambda x: -x[0])
            return [n for _, n in validos]

        def _aki_adivinar(estado):
            validos = _aki_filtrar_local(estado)
            if not validos: return []
            hist_txt = "\n".join([f"- {h['p']} → {h['r']}" for h in estado["historial"]])
            pool_txt = ", ".join(validos[:15])
            prompt = f"""Basado en estas respuestas sobre un personaje:\n{hist_txt}\n\nElige los 5 MÁS PROBABLES SOLO de esta lista filtrada (NO inventes otros que contradigan las respuestas):\n{pool_txt}\n\nFormato EXACTO (solo nombres, uno por línea):\nNombre 1\nNombre 2\nNombre 3\nNombre 4\nNombre 5"""
            resp = _aki_llamar_llm(prompt, temperature=0.2, max_tokens=500)
            candidatos = []; validos_lower = {v.lower(): v for v in validos}
            for line in resp.split("\n"):
                c = re.sub(r'^[\d\-\*•\.\)\s]+', '', line.strip()).strip().strip('"').strip("'")
                if c and c.lower() in validos_lower:
                    real = validos_lower[c.lower()]
                    if real not in candidatos: candidatos.append(real)
            for v in validos:
                if len(candidatos) >= 5: break
                if v not in candidatos: candidatos.append(v)
            verificados = [{"nombre": c, "wiki": _aki_buscar_wiki(c)} for c in candidatos[:5]]
            for v in verificados: v["verificado"] = bool(v["wiki"])
            verificados.sort(key=lambda x: 0 if x["verificado"] else 1)
            return verificados

        def _aki_reset():
            st.session_state.aki_estado = {"activo": False, "historial": [], "hechas": [], "origen": None, "franquicia": None, "pregunta_actual": None, "pregunta_qid": None, "fase": "inicio", "candidatos": [], "descartados": [], "espera_preguntas": 0}

        if "aki_estado" not in st.session_state: _aki_reset()
        aki = st.session_state.aki_estado

        if not aki["activo"]:
            st.write("🤔 **Piensa en un personaje** (anime, cómic, videojuego, película, caricatura, persona real, mitología) y dale al botón.")
            if st.button("🎯 ¡Pensé mi personaje! Empezar", use_container_width=True):
                _aki_reset(); st.session_state.aki_estado["activo"] = True; st.session_state.aki_estado["fase"] = "preguntando"
                sig = _aki_siguiente_pregunta(st.session_state.aki_estado)
                if sig: st.session_state.aki_estado["pregunta_qid"] = sig[0]; st.session_state.aki_estado["pregunta_actual"] = sig[1]
                st.rerun()
        else:
            if aki["historial"]:
                with st.expander(f"📋 Respuestas ({len(aki['historial'])})", expanded=False):
                    for i, h in enumerate(aki["historial"]): st.caption(f"{i+1}. {h['p']} → **{h['r']}**")

            if aki["fase"] == "preguntando":
                st.markdown(f"### ❓ {aki['pregunta_actual']}")
                st.caption(f"Pregunta #{len(aki['historial']) + 1}")
                c1, c2, c3 = st.columns(3); respuesta = None
                if c1.button("✅ Sí", key=f"aki_si_{len(aki['historial'])}", use_container_width=True): respuesta = "Sí"
                if c2.button("❌ No", key=f"aki_no_{len(aki['historial'])}", use_container_width=True): respuesta = "No"
                if c3.button("🤷 No sé", key=f"aki_nose_{len(aki['historial'])}", use_container_width=True): respuesta = "No sé"

                if respuesta:
                    _aki_procesar(aki, aki["pregunta_qid"], respuesta)
                    if _aki_debe_adivinar(aki):
                        with st.spinner("🔎 Filtrando y verificando en Wikipedia..."): cands = _aki_adivinar(aki)
                        if cands: aki["candidatos"] = cands; aki["fase"] = "adivinando"
                        else:
                            sig = _aki_siguiente_pregunta(aki)
                            if sig: aki["pregunta_qid"] = sig[0]; aki["pregunta_actual"] = sig[1]
                            else: aki["fase"] = "derrota"
                    else:
                        sig = _aki_siguiente_pregunta(aki)
                        if sig: aki["pregunta_qid"] = sig[0]; aki["pregunta_actual"] = sig[1]
                        else:
                            with st.spinner("🔎 Investigando en Wikipedia..."): cands = _aki_adivinar(aki)
                            if cands: aki["candidatos"] = cands; aki["fase"] = "adivinando"
                            else: aki["fase"] = "derrota"
                    st.session_state.aki_estado = aki; st.rerun()

                if st.button("🚪 Rendirse", key="aki_rendirse", use_container_width=True): _aki_reset(); st.rerun()

            elif aki["fase"] == "adivinando":
                aki["candidatos"] = [c for c in aki["candidatos"] if c["nombre"] not in aki["descartados"]]
                top = aki["candidatos"][0] if aki["candidatos"] else None
                if not top:
                    st.warning("😅 Me quedé sin candidatos. ¡Me rindo!")
                    if st.button("🔄 Jugar otra vez", key="aki_derrota_1", use_container_width=True): _aki_reset(); st.rerun()
                else:
                    st.markdown(f"## 🤔 Creo que tu personaje es... **{top['nombre']}**")
                    if top["verificado"]:
                        st.success("✅ Verificado en Wikipedia")
                        with st.expander("📖 ¿Por qué creo que es este?"): st.write(top["wiki"])
                    else: st.info("ℹ️ No verificado en Wikipedia, pero encaja con tus respuestas.")
                    if len(aki["candidatos"]) > 1:
                        with st.expander("🎲 Otros candidatos"):
                            for c in aki["candidatos"][1:]: st.write(f"- {c['nombre']}")
                    c1, c2 = st.columns(2)
                    if c1.button("🎉 Adiviné tu personaje", key="aki_ok", use_container_width=True):
                        st.balloons()
                        if es_usuario(): otorgar_logro("adivino_mentalista")
                        dar_monedas(15, "ASTRA adivinó tu personaje"); reproducir_sonido_win()
                        st.success(f"🎉 ¡SÍ! Era **{top['nombre']}**")
                        if st.button("🔄 Jugar otra vez", key="aki_otra_ok", use_container_width=True): _aki_reset(); st.rerun()
                    if c2.button("🔄 No adiviné tu personaje, continuemos", key="aki_no_mas", use_container_width=True):
                        aki["descartados"].append(top["nombre"])
                        aki["candidatos"] = [c for c in aki["candidatos"] if c["nombre"] not in aki["descartados"]]
                        aki["espera_preguntas"] = 2
                        sig = _aki_siguiente_pregunta(aki)
                        if sig and len(aki["historial"]) < MAX_PREGUNTAS_TOTAL:
                            aki["fase"] = "preguntando"; aki["pregunta_qid"] = sig[0]; aki["pregunta_actual"] = sig[1]
                        else:
                            cands = _aki_adivinar(aki)
                            aki["candidatos"] = cands; aki["fase"] = "adivinando" if cands else "derrota"
                        st.session_state.aki_estado = aki; st.rerun()

            elif aki["fase"] == "derrota":
                st.warning("😅 ¡Me rendí! No pude adivinar tu personaje.")
                if st.button("🔄 Jugar otra vez", key="aki_derrota_reset", use_container_width=True): _aki_reset(); st.rerun()

    # ---------- TAB 3: PIEDRA-PAPEL-TIJERA ----------
    with tabs[2]:
        st.subheader("✊ Piedra, Papel o Tijera"); st.caption("¡Cuidado! Si le ganás mucho a ASTRA, ella hará TRAMPA 😈")
        if "ppt_score" not in st.session_state: st.session_state.ppt_score = {"ganadas": 0, "perdidas": 0, "empatadas": 0, "racha_ganadora": 0}
        score = st.session_state.ppt_score
        c1, c2, c3 = st.columns(3)
        c1.metric("🏆 Ganadas", score["ganadas"]); c2.metric("💀 Perdidas", score["perdidas"]); c3.metric("🤝 Empates", score["empatadas"])
        if score["racha_ganadora"] >= 3: st.warning("⚠️ ¡ASTRA está TRAMPOSA porque le ganaste mucho! 😈")
        opciones = ["piedra", "papel", "tijera"]; cols = st.columns(3)
        for i, op in enumerate(opciones):
            emoji = {"piedra": "✊", "papel": "🖐️", "tijera": "✌️"}[op]
            if cols[i].button(f"{emoji} {op.capitalize()}", key=f"ppt_{op}", use_container_width=True):
                astra_op = {"piedra": "papel", "papel": "tijera", "tijera": "piedra"}[op] if (score["racha_ganadora"] >= 3 and random.random() < 0.7) else random.choice(opciones)
                if op == astra_op: resultado = "empate"; score["empatadas"] += 1; score["racha_ganadora"] = 0
                elif (op == "piedra" and astra_op == "tijera") or (op == "papel" and astra_op == "piedra") or (op == "tijera" and astra_op == "papel"):
                    resultado = "ganaste"; score["ganadas"] += 1; score["racha_ganadora"] += 1; dar_monedas(3, "ganaste PPT")
                    if score["ganadas"] >= 10 and es_usuario(): otorgar_logro("rey_ppt")
                else: resultado = "perdiste"; score["perdidas"] += 1; score["racha_ganadora"] = 0
                emoji_astra = {"piedra": "✊", "papel": "🖐️", "tijera": "✌️"}[astra_op]
                st.markdown(f"### Tú: {emoji} {op}  ·  ASTRA: {emoji_astra} {astra_op}")
                if resultado == "ganaste": st.success("🎉 ¡GANASTE!"); reproducir_sonido_win()
                elif resultado == "perdiste": st.error("💀 Perdiste 😢"); reproducir_sonido_error()
                else: st.info("🤝 Empate")
                st.session_state.ppt_score = score; time.sleep(1.5); st.rerun()
        if st.button("🔄 Reiniciar marcador", key="ppt_reset"):
            st.session_state.ppt_score = {"ganadas": 0, "perdidas": 0, "empatadas": 0, "racha_ganadora": 0}; st.rerun()

    # ---------- TAB 4: AHORCADO ----------
    with tabs[3]:
        st.subheader("📝 Ahorcado")
        PALABRAS = ["ASTRA", "ESPACIO", "PLANETA", "ESTRELLA", "ROBOT", "COHETE", "UNIVERSO", "MESSI", "FUTBOL", "DRAGON", "GALAXIA", "NEBULOSA", "ASTRONAUTA", "SATELITE", "COMETA", "METEORITO"]
        DIBUJO = [
            "⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜",
            "⬜⬜⬜⬜⬜\n⬜⬜😐⬜⬜\n⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜",
            "⬜⬜⬜⬜⬜\n⬜⬜😐⬜⬜\n⬜⬜🫲⬜⬜\n⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜",
            "⬜⬜⬜⬜⬜\n⬜⬜😐🫱⬜\n⬜⬜🫲⬜⬜\n⬜⬜⬜⬜⬜\n⬜⬜⬜⬜⬜",
            "⬜⬜⬜⬜⬜\n⬜⬜😐🫱⬜\n⬜⬜🫲⬜⬜\n⬜⬜👖⬜⬜\n⬜⬜⬜⬜⬜",
            "⬜⬜⬜⬜⬜\n⬜⬜😐🫱⬜\n⬜⬜🫲⬜⬜\n⬜⬜👖⬜⬜\n⬜⬜🦵⬜⬜",
            "⬜⬜⬜⬜⬜\n⬜⬜😐🫱⬜\n⬜⬜🫲⬜⬜\n⬜⬜👖⬜⬜\n⬜⬜🦵🦵⬜",
        ]
        if "ahorcado" not in st.session_state: st.session_state.ahorcado = {"palabra": None, "adivinadas": [], "fallos": 0, "ganado": False}
        if st.session_state.ahorcado["palabra"] is None:
            if st.button("🎲 Nueva palabra", key="ahorcado_nueva"):
                st.session_state.ahorcado = {"palabra": random.choice(PALABRAS), "adivinadas": [], "fallos": 0, "ganado": False}; st.rerun()
        else:
            a = st.session_state.ahorcado
            st.text(DIBUJO[min(a["fallos"], 6)])
            st.markdown("### " + " ".join([c if c in a["adivinadas"] else "_" for c in a["palabra"]]))
            st.caption(f"Fallos: {a['fallos']}/6 · Te quedan {6 - a['fallos']} vidas")
            if a["ganado"]:
                st.success(f"🎉 ¡GANASTE! La palabra era **{a['palabra']}**"); reproducir_sonido_win()
                if es_usuario(): otorgar_logro("ahorcado_ganador")
                dar_monedas(10, "ahorcado ganado")
                if st.button("Jugar otra vez", key="ahorcado_otra"): st.session_state.ahorcado["palabra"] = None; st.rerun()
            elif a["fallos"] >= 6:
                st.error(f"💀 ¡Perdiste! La palabra era **{a['palabra']}**"); reproducir_sonido_error()
                if st.button("Jugar otra vez", key="ahorcado_otra2"): st.session_state.ahorcado["palabra"] = None; st.rerun()
            else:
                letra = st.text_input("Ingresa una letra", max_chars=1, key="ahorcado_letra").upper()
                if st.button("Adivinar letra", key="ahorcado_btn") and letra.strip():
                    if letra in a["adivinadas"]: st.warning("Ya usaste esa letra")
                    elif letra in a["palabra"]:
                        a["adivinadas"].append(letra); dar_monedas(1, "letra correcta")
                        if all(c in a["adivinadas"] for c in a["palabra"]): a["ganado"] = True
                    else:
                        a["adivinadas"].append(letra); a["fallos"] += 1; reproducir_sonido_error()
                    st.session_state.ahorcado = a; st.rerun()
                if st.button("🚪 Rendirse", key="ahorcado_rendirse"): st.session_state.ahorcado["palabra"] = None; st.rerun()

    # ---------- TAB 5: TRIVIA MILLONARIA ----------
    with tabs[4]:
        st.subheader("💰 Trivia Millonaria"); st.caption("Responde 10 preguntas. Cada acierto sube el premio. ¡Si fallas, pierdes TODO!")
        PREGUNTAS_TRIVIA = [
            {"pregunta": "¿Cuál es el planeta más grande del sistema solar?", "opciones": ["A) Marte", "B) Júpiter", "C) Venus", "D) Saturno"], "correcta": "B"},
            {"pregunta": "¿Quién pintó la Mona Lisa?", "opciones": ["A) Picasso", "B) Van Gogh", "C) Leonardo da Vinci", "D) Miguel Ángel"], "correcta": "C"},
            {"pregunta": "¿Cuántos continentes hay en la Tierra?", "opciones": ["A) 5", "B) 6", "C) 7", "D) 8"], "correcta": "C"},
            {"pregunta": "¿Cuál es el océano más grande?", "opciones": ["A) Atlántico", "B) Índico", "C) Ártico", "D) Pacífico"], "correcta": "D"},
            {"pregunta": "¿En qué año llegó el hombre a la Luna?", "opciones": ["A) 1965", "B) 1969", "C) 1972", "D) 1980"], "correcta": "B"},
            {"pregunta": "¿Cuál es el animal más rápido del mundo?", "opciones": ["A) León", "B) Guepardo", "C) Halcón peregrino", "D) Caballo"], "correcta": "C"},
            {"pregunta": "¿Cuántos huesos tiene el cuerpo humano adulto?", "opciones": ["A) 106", "B) 206", "C) 306", "D) 406"], "correcta": "B"},
            {"pregunta": "¿Cuál es el país más grande del mundo?", "opciones": ["A) China", "B) Canadá", "C) EE.UU.", "D) Rusia"], "correcta": "D"},
            {"pregunta": "¿Qué gas respiramos para vivir?", "opciones": ["A) Nitrógeno", "B) Oxígeno", "C) Dióxido de carbono", "D) Hidrógeno"], "correcta": "B"},
            {"pregunta": "¿Cuál es el río más largo del mundo?", "opciones": ["A) Amazonas", "B) Nilo", "C) Misisipi", "D) Yangtsé"], "correcta": "B"},
        ]
        PREMIOS = [100, 500, 1000, 5000, 10000, 50000, 100000, 250000, 500000, 1000000]
        if "trivia_estado" not in st.session_state: st.session_state.trivia_estado = {"activa": False, "nivel": 0}
        t = st.session_state.trivia_estado
        if not t["activa"]:
            if st.button("🎲 Empezar Trivia", use_container_width=True): t["activa"] = True; t["nivel"] = 0; st.rerun()
        else:
            if t["nivel"] >= len(PREGUNTAS_TRIVIA):
                st.success(f"🎉 ¡GANASTE LA TRIVIA! Premio: ${PREMIOS[-1]:,} COP")
                reproducir_sonido_win(); dar_monedas(50, "trivia millonaria completada")
                if es_usuario(): otorgar_logro("trivia_millonario")
                t["activa"] = False; st.session_state.trivia_estado = t
                if st.button("Jugar otra vez", key="trivia_otra"): st.rerun()
            else:
                p = PREGUNTAS_TRIVIA[t["nivel"]]
                st.markdown(f"### 💰 Premio: ${PREMIOS[t['nivel']]:,} COP")
                st.markdown(f"**Pregunta {t['nivel'] + 1}/10:** {p['pregunta']}")
                for opcion in p["opciones"]:
                    letra = opcion[0]
                    if st.button(opcion, key=f"triv_{t['nivel']}_{letra}", use_container_width=True):
                        if letra == p["correcta"]: dar_monedas(3, "respuesta correcta"); t["nivel"] += 1; st.session_state.trivia_estado = t; st.rerun()
                        else:
                            st.error(f"💀 ¡Incorrecto! La respuesta era **{p['correcta']}**. Perdiste ${PREMIOS[t['nivel']]:,}")
                            reproducir_sonido_error()
                            t["activa"] = False; t["nivel"] = 0; st.session_state.trivia_estado = t; time.sleep(2); st.rerun()
                if st.button("🚪 Retirarse con el premio actual", use_container_width=True):
                    premio = PREMIOS[t["nivel"] - 1] if t["nivel"] > 0 else 0
                    st.success(f"💰 Te retiraste con ${premio:,} COP"); dar_monedas(int(premio / 100), "retiro trivia")
                    t["activa"] = False; t["nivel"] = 0; st.session_state.trivia_estado = t; time.sleep(2); st.rerun()

    # ---------- TAB 6: HISTORIA INTERACTIVA ----------
    with tabs[5]:
        st.subheader("📖 Historia Interactiva")
        st.caption("Elige tu aventura. Cada narración tiene 2 opciones para continuar (A o B).")
        HISTORIAS = {
            "Astronauta en Marte": {
                "inicio": ("Estás en Marte, solo, con oxígeno para 2 horas. Ves una cueva misteriosa y una nave rota.", [("A) Entrar a la cueva", "c1"), ("B) Reparar la nave", "n1")]),
                "c1": ("Dentro hay cristales brillantes y un panel alienígena encendido. ¿Qué haces?", [("A) Tocar el panel", "c2"), ("B) Coger un cristal", "c3")]),
                "n1": ("La nave tiene un cable cortado y un compartimento secreto. ¿Qué haces?", [("A) Conectar el cable", "n2"), ("B) Abrir el compartimento", "n3")]),
                "c2": ("El panel activa un teletransportador inestable. ¿Saltas o lo reprogramas?", [("A) Saltar al portal", "win"), ("B) Reprogramar el panel", "c4")]),
                "c3": ("El cristal emite calor y muestra un mapa hacia un cohete subterráneo. ¿Sigues el mapa?", [("A) Seguir el mapa", "win"), ("B) Romper el cristal", "lose")]),
                "n2": ("¡Chispas! El motor arranca pero falta combustible. ¿Usas el cristal cercano?", [("A) Usar el cristal", "win"), ("B) Despegar así", "lose")]),
                "n3": ("Encuentras un traje extra y una baliza de rescate. ¿Activas la baliza?", [("A) Activar la baliza", "win"), ("B) Ponerte el traje y caminar", "lose")]),
                "c4": ("Logras estabilizar el portal pero consume toda tu energía. Queda 1 salto. ¿A dónde vas?", [("A) A la Tierra", "win"), ("B) A la Luna", "win")]),
                "win": ("🎉 ¡Escapas de Marte y vuelves a casa como héroe! GANASTE.", []),
                "lose": ("💀 Te quedas atrapado en Marte sin oxígeno ni nave. Perdiste 😅", []),
            },
            "El Dragón Perdido": {
                "inicio": ("Encuentras un dragón bebé perdido en el bosque. Llora porque no encuentra a su mamá.", [("A) Buscar a su mamá", "b1"), ("B) Llevarlo a tu casa", "c1")]),
                "b1": ("Ves huellas gigantes que llevan a una cueva en la montaña. ¿Entras con el dragón?", [("A) Entrar a la cueva", "b2"), ("B) Rodear la montaña", "b3")]),
                "c1": ("Tu mamá se asusta al ver al dragón y te dice que lo saques. ¿Qué haces?", [("A) Escaparte con el dragón", "c2"), ("B) Esconderlo en el sótano", "c3")]),
                "b2": ("Dentro hay un dragón enorme dormido y un cofre de oro. ¿Qué haces?", [("A) Despertar al dragón grande", "b4"), ("B) Robar el cofre", "lose")]),
                "b3": ("Encuentras un puente colgante roto sobre un abismo. ¿Saltas o buscas otra ruta?", [("A) Saltar el abismo", "win"), ("B) Buscar otra ruta", "b4")]),
                "c2": ("Llegas a un pueblo donde unos cazadores quieren comprar al dragón. ¿Qué haces?", [("A) Defender al dragón", "win"), ("B) Venderlo por monedas", "lose")]),
                "c3": ("El dragón empieza a crecer rápido y rompe una pared. ¿Qué haces?", [("A) Liberarlo en el bosque", "win"), ("B) Encerrarlo más fuerte", "lose")]),
                "b4": ("La dragona despierta furiosa, pero el bebé la calma. Te da una escama mágica. ¿La aceptas?", [("A) Aceptar la escama", "win"), ("B) Pedir volar en su lomo", "win")]),
                "win": ("🎉 ¡El dragón vuelve con su mamá y te da un regalo mágico! GANASTE.", []),
                "lose": ("💀 El dragón se enoja o te quedas sin magia. Perdiste 😅", []),
            },
            "La Escuela Embrujada": {
                "inicio": ("Es de noche en tu escuela. Escuchas ruidos extraños en el laboratorio. ¿Qué haces?", [("A) Entrar al laboratorio", "l1"), ("B) Llamar a un amigo", "a1")]),
                "l1": ("Ves un experimento científico que cobra vida y brilla en verde. ¿Qué haces?", [("A) Apagarlo", "l2"), ("B) Saludarlo", "l3")]),
                "a1": ("Tu amigo no contesta el teléfono. El ruido se hace más fuerte. ¿Entras solo?", [("A) Entrar solo", "a2"), ("B) Buscar al conserje", "a3")]),
                "l2": ("Al apagarlo, se abre una puerta secreta detrás de un armario. ¿Qué haces?", [("A) Entrar a la puerta", "l4"), ("B) Cerrar el armario", "lose")]),
                "l3": ("El experimento es un robot amigable llamado ASTRA-bot. Te pide ayuda para repararse.", [("A) Ayudarlo", "win"), ("B) Salir corriendo", "lose")]),
                "a2": ("Adentro todo está oscuro y suena música fantasmal. Ves una sombra con capa.", [("A) Hablarle a la sombra", "win"), ("B) Esconderte debajo de una mesa", "lose")]),
                "a3": ("El conserje te da una llave maestra para el sótano. ¿Bajas al sótano?", [("A) Bajar al sótano", "win"), ("B) Volver al laboratorio", "l4")]),
                "l4": ("Detrás hay un pasadizo con antorchas y un cofre brillante. ¿Lo abres?", [("A) Abrir el cofre", "win"), ("B) Llevarlo a dirección", "win")]),
                "win": ("🎉 ¡Resuelves el misterio del laboratorio y sales victorioso! GANASTE.", []),
                "lose": ("💀 El experimento se descontrola o te quedas encerrado. Perdiste 😅", []),
            },
            "El Portal del Tiempo": {
                "inicio": ("Encuentras un reloj antiguo en el desván que abre un portal azul. ¿Qué haces?", [("A) Saltar al portal", "p1"), ("B) Apagar el reloj", "t1")]),
                "p1": ("Apareces en el antiguo Egipto frente a una pirámide. Un guardia te mira raro.", [("A) Hablar con el guardia", "p2"), ("B) Esconderte en la pirámide", "p3")]),
                "t1": ("El reloj se calienta y aparece un mensaje: 'Elige año: 1800 o 3000'. ¿Qué eliges?", [("A) Año 1800", "t2"), ("B) Año 3000", "t3")]),
                "p2": ("El guardia te lleva ante el faraón, quien te pide resolver un acertijo.", [("A) Resolver el acertijo", "win"), ("B) Robar el amuleto", "lose")]),
                "p3": ("Dentro encuentras una cámara secreta con otro portal y jeroglíficos.", [("A) Leer los jeroglíficos", "win"), ("B) Saltar al portal", "win")]),
                "t2": ("Llegas a la época de los piratas y ves un barco a punto de zarpar.", [("A) Subir al barco", "win"), ("B) Buscar al inventor del reloj", "win")]),
                "t3": ("Llegas a una ciudad flotante con naves espaciales. Un robot te escanea.", [("A) Dejarte escanear", "win"), ("B) Robar una nave", "lose")]),
                "win": ("🎉 ¡Logras viajar por el tiempo y volver a casa con una historia increíble! GANASTE.", []),
                "lose": ("💀 El reloj se rompe o te pierdes en el tiempo para siempre. Perdiste 😅", []),
            },
            "El Tesoro del Pirata": {
                "inicio": ("Encuentras un mapa del tesoro en una botella en la playa. La 'X' está en una isla.", [("A) Ir a la isla en barca", "b1"), ("B) Buscar un barco pirata", "p1")]),
                "b1": ("Remas hasta la isla y ves una palmera enorme con una cueva debajo.", [("A) Entrar a la cueva", "b2"), ("B) Trepar la palmera", "b3")]),
                "p1": ("Encuentras un barco pirata abandonado con un loro que habla y dice: '¡Al este!'", [("A) Ir al este", "win"), ("B) Quedarte en el barco", "p2")]),
                "b2": ("Dentro hay una trampa de flechas y dos caminos: uno oscuro y otro con luz.", [("A) Camino oscuro", "b4"), ("B) Camino con luz", "lose")]),
                "b3": ("Desde lo alto ves un cofre brillante custodiado por un cangrejo gigante.", [("A) Bajar a por el cofre", "win"), ("B) Lanzarle una fruta", "b4")]),
                "p2": ("El loro te guía a una isla secreta con una cascada de oro.", [("A) Recoger el oro", "win"), ("B) Buscar el cofre del capitán", "win")]),
                "b4": ("Esquivas la trampa y encuentras el cofre del tesoro abierto con monedas de oro.", [("A) Llenar tus bolsillos", "win"), ("B) Dejarlo y volver con ayuda", "win")]),
                "win": ("🎉 ¡Encuentras el tesoro del pirata y vuelves rico a casa! GANASTE.", []),
                "lose": ("💀 Caíste en una trampa pirata o el barco se hundió. Perdiste 😅", []),
            },
            "La Isla de los Robots": {
                "inicio": ("Tu avión aterriza de emergencia en una isla llena de robots antiguos.", [("A) Explorar la selva", "s1"), ("B) Entrar a la fábrica", "f1")]),
                "s1": ("Encuentras un robot gigante cubierto de musgo que se enciende al verte.", [("A) Ayudarlo a levantarse", "s2"), ("B) Esconderte", "lose")]),
                "f1": ("Dentro de la fábrica hay una consola central que controla a todos los robots.", [("A) Usar la consola", "f2"), ("B) Desconectar cables", "f3")]),
                "s2": ("El robot te da las gracias y te ofrece un mapa hacia el puerto.", [("A) Seguir el mapa", "win"), ("B) Pedirle que te lleve", "win")]),
                "f2": ("La consola muestra dos opciones: 'Reparar todos' o 'Apagar todos'.", [("A) Reparar todos", "win"), ("B) Apagar todos", "lose")]),
                "f3": ("Al desconectar cables, salta una chispa y aparece un robot guardián.", [("A) Pelear con él", "lose"), ("B) Ofrecerle tu linterna", "win")]),
                "win": ("🎉 ¡Escapas de la isla de los robots y te llevas uno de recuerdo! GANASTE.", []),
                "lose": ("💀 Los robots te encierran en la fábrica para siempre. Perdiste 😅", []),
            },
            "Apocalipsis Zombi": {
                "inicio": ("Despiertas y la ciudad está vacía. Hay zombis por todos lados. ¿Qué haces?", [("A) Buscar refugio en un supermercado", "z1a"), ("B) Subir a un edificio alto", "z1b")]),
                "z1a": ("El supermercado está saqueado pero hay comida enlatada. Oyes ruidos en la trastienda.", [("A) Investigar la trastienda", "z2a"), ("B) Salir con lo que tengas", "z2b")]),
                "z1b": ("Desde la azotea ves un helicóptero de rescate a lo lejos. ¿Qué haces?", [("A) Hacer señales con una sábana", "win"), ("B) Bajar a buscar provisiones", "z2c")]),
                "z2a": ("¡Es un niño escondido! Te pide ayuda para encontrar a su mamá.", [("A) Ayudarlo", "z3a"), ("B) Dejarlo solo", "lose")]),
                "z2b": ("Sales a la calle y una horda de zombis te persigue. Ves un auto con las llaves puestas.", [("A) Subir al auto", "win"), ("B) Correr hacia el bosque", "z3b")]),
                "z2c": ("Bajas por las escaleras y encuentras un grupo de sobrevivientes. Te ofrecen unirte.", [("A) Unirte al grupo", "win"), ("B) Ir por tu cuenta", "lose")]),
                "z3a": ("Juntos encuentran a la mamá del niño en una escuela. Ella tiene la clave para el refugio.", [("A) Ir al refugio", "win"), ("B) Quedarse en la escuela", "z4a")]),
                "z3b": ("En el bosque encuentras una cabaña con un radio funcional. Puedes pedir rescate.", [("A) Usar el radio", "win"), ("B) Ignorarlo y esconderte", "lose")]),
                "z4a": ("La escuela es segura pero no hay comida. Debes tomar una decisión final.", [("A) Buscar comida de noche", "win"), ("B) Esperar ayuda", "lose")]),
                "win": ("🎉 ¡Sobrevives al apocalipsis zombi! GANASTE.", []),
                "lose": ("💀 Los zombis te alcanzan. Perdiste 😅", []),
            },
            "Espacio Profundo": {
                "inicio": ("Despiertas de criosueño en una nave espacial. El sistema dice: 'Tripulación perdida'.", [("A) Ir al puente de mando", "e1a"), ("B) Revisar la bodega", "e1b")]),
                "e1a": ("En el puente ves un planeta desconocido por la ventana. Los sistemas están dañados.", [("A) Aterrizar en el planeta", "e2a"), ("B) Reparar los motores", "e2b")]),
                "e1b": ("La bodega tiene un robot dormido y provisiones para 6 meses. ¿Qué haces?", [("A) Despertar al robot", "e2c"), ("B) Coger provisiones", "e2b")]),
                "e2a": ("El planeta tiene atmósfera respirable pero hay ruidos extraños.", [("A) Explorar", "e3a"), ("B) Quedarte en la nave", "lose")]),
                "e2b": ("Los motores vuelven a funcionar pero necesitan combustible. Hay un asteroide con minerales.", [("A) Ir al asteroide", "e3b"), ("B) Buscar otro planeta", "win")]),
                "e2c": ("El robot se activa y dice: 'Hola, soy ARIA. Puedo pilotar la nave'.", [("A) Confiar en ARIA", "win"), ("B) Ignorarla", "lose")]),
                "e3a": ("Encuentras una civilización alienígena amigable que te ofrece teletransportarte a casa.", [("A) Aceptar", "win"), ("B) Quedarte a explorar", "win")]),
                "e3b": ("Recoges los minerales y reparas la nave. Rumbo a casa.", [("A) Volver a la Tierra", "win"), ("B) Explorar más", "win")]),
                "win": ("🎉 ¡Vuelves a la Tierra como héroe del espacio! GANASTE.", []),
                "lose": ("💀 Te quedas perdido en el espacio profundo. Perdiste 😅", []),
            },
        }
        if "historia_v2" not in st.session_state:
            st.session_state.historia_v2 = {"activa": False, "historia": None, "nodo": None, "camino": []}
        h = st.session_state.historia_v2
        if not h["activa"]:
            historia_elegida = st.selectbox("Elige una historia:", list(HISTORIAS.keys()))
            if st.button("🚀 Empezar aventura", use_container_width=True):
                st.session_state.historia_v2 = {"activa": True, "historia": historia_elegida, "nodo": "inicio", "camino": []}
                st.rerun()
        else:
            hist_dict = HISTORIAS.get(h["historia"])
            if not hist_dict or h["nodo"] not in hist_dict:
                st.session_state.historia_v2 = {"activa": False, "historia": None, "nodo": None, "camino": []}
                st.rerun()
            nodo_actual = hist_dict[h["nodo"]]
            texto, opciones = nodo_actual
            for paso_txt in h["camino"]: st.caption(f"• {paso_txt}")
            st.markdown(f"### 📖 {h['historia']}")
            st.info(texto)
            if opciones:
                cols = st.columns(len(opciones))
                for i, (op_txt, next_node) in enumerate(opciones):
                    if cols[i].button(op_txt, key=f"h_{h['nodo']}_{i}", use_container_width=True):
                        h["camino"].append(f"Elegiste: {op_txt}")
                        h["nodo"] = next_node
                        st.session_state.historia_v2 = h
                        st.rerun()
            else:
                if "GANASTE" in texto:
                    st.balloons(); dar_monedas(20, "historia completada"); reproducir_sonido_win()
                else:
                    st.error("¡Fin de la aventura!"); reproducir_sonido_error()
                if st.button("🔄 Jugar otra historia", key="historia_otra", use_container_width=True):
                    st.session_state.historia_v2 = {"activa": False, "historia": None, "nodo": None, "camino": []}
                    st.rerun()

# ============= 🏆 RANKING CÍRCULO 33PP =============
elif opcion == "Ranking 33pp 🏆":
    st.header("🏆 Ranking del Círculo 33pp")
    st.caption("👑 Solo visible para miembros del Círculo 33pp y Rey33pp.")
    usuarios_33pp = {}
    for email_u, data_u in st.session_state.usuarios.items():
        plan_u = data_u.get("plan", "Gratis")
        if plan_u in ["Círculo 33pp", "Rey33pp"]:
            usuarios_33pp[email_u] = data_u
    if not usuarios_33pp:
        st.info("Aún no hay nadie más del Círculo 33pp. ¡Invita a tus amigos con el código `//33pp@` en el chat!")
    else:
        st.write(f"**{len(usuarios_33pp)} miembro(s) en el Círculo**")
        st.divider()
        ranking = sorted(usuarios_33pp.items(), key=lambda x: (x[1].get("monedas", 0), len(x[1].get("logros", []))), reverse=True)
        for i, (email_u, data_u) in enumerate(ranking[:20], 1):
            monedas = data_u.get("monedas", 0); logros = len(data_u.get("logros", []))
            racha = data_u.get("racha", 0); plan_u = data_u.get("plan", "Gratis")
            medalla = "🥇" if i == 1 else ("🥈" if i == 2 else ("🥉" if i == 3 else f"**#{i}**"))
            if monedas >= 5000 or logros >= 6: titulo_u = "👑 Leyenda ASTRA"
            elif monedas >= 1000 or logros >= 5: titulo_u = "💎 Maestro Espacial"
            elif monedas >= 500 or logros >= 3: titulo_u = "🔥 Experto Cósmico"
            elif monedas >= 200 or logros >= 2: titulo_u = "⚡ Cazador de Logros"
            elif monedas >= 50 or logros >= 1: titulo_u = "🌟 Aprendiz Galáctico"
            else: titulo_u = "🐣 Novato"
            if "@" in email_u:
                user_u, domain_u = email_u.split("@", 1); email_oculto = f"{user_u[:3]}***@{domain_u}"
            else: email_oculto = email_u
            st.markdown(f"### {medalla} {email_oculto}")
            c1, c2, c3 = st.columns(3)
            c1.metric("🪙 Monedas", monedas); c2.metric("🏆 Logros", f"{logros}/{len(LOGROS)}"); c3.metric("🔥 Racha", f"{racha} días")
            st.caption(f"Plan: **{plan_u}** · Título: **{titulo_u}**")
            st.divider()

# ============= APRENDIZAJE =============
elif opcion == "Aprendizaje Rápido 🧬":
    st.header("Q-Learning: El Laberinto")
    gs, start, goal, trap = 5, 0, 24, 12; al, ga, ep = 0.1, 0.9, 0.1
    if "q_table" not in st.session_state: st.session_state.q_table = np.zeros((gs*gs, 4)); st.session_state.entrenado = False; st.session_state.ruta_optima = []
    def nxt(s, a):
        r, c = s // gs, s % gs
        if a == 0 and r > 0: r -= 1
        elif a == 1 and r < gs-1: r += 1
        elif a == 2 and c > 0: c -= 1
        elif a == 3 and c < gs-1: c += 1
        return r*gs + c
    def rew(s): return 100 if s == goal else (-100 if s == trap else -1)
    if st.button("Entrenar ASTRA (1000 partidas)", use_container_width=True):
        with st.spinner("Aprendiendo..."):
            q = st.session_state.q_table
            for _ in range(1000):
                s, d = start, False
                while not d:
                    a = random.randint(0,3) if random.uniform(0,1) < ep else np.argmax(q[s])
                    ns = nxt(s, a); q[s, a] += al * (rew(ns) + ga * np.max(q[ns]) - q[s, a]); s = ns
                    if s in [goal, trap]: d = True
            st.session_state.q_table = q; st.session_state.entrenado = True
            s, path = start, [start]
            for _ in range(20):
                s = nxt(s, np.argmax(q[s])); path.append(s)
                if s in [goal, trap]: break
            st.session_state.ruta_optima = path; st.success("¡Aprendizaje completado!"); st.rerun()
    if st.session_state.entrenado:
        if st.button("▶️ Ver a ASTRA jugar", use_container_width=True):
            ph = st.empty()
            for p in st.session_state.ruta_optima:
                g = "".join(["🤖" if i==p else "🎯" if i==goal else "🕳️" if i==trap else "⬜" for i in range(25)])
                ph.text("\n".join([g[i:i+5] for i in range(0,25,5)])); time.sleep(0.5)

# ============= RED NEURONAL =============
elif opcion == "Red Neuronal 🧠":
    st.header("Red Neuronal desde Cero")
    class Dense:
        def __init__(self, nin, nout): self.W = np.random.randn(nin,nout)*np.sqrt(2.0/nin); self.b = np.zeros(nout)
        def forward(self, x): self.x = x; return x@self.W + self.b
        def backward(self, g, lr): dW = self.x.T@g; db = g.sum(0); self.W -= lr*dW; self.b -= lr*db; return g@self.W.T
    class ReLU:
        def forward(self, x): self.m = x>0; return x*self.m
        def backward(self, g, lr): return g*self.m
    class SoftmaxCE:
        def forward(self, z, y):
            z = z - z.max(1, keepdims=True); e = np.exp(z); self.p = e/e.sum(1, keepdims=True)
            return -np.log(self.p[np.arange(len(y)), y]+1e-9).mean()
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
            st.session_state.net = net; st.session_state.Xte = Xte; st.session_state.yte = yte; st.success("¡Entrenada!")
    if st.session_state.net is not None:
        if st.button("2. Probar"):
            i = random.randrange(len(st.session_state.Xte)); img = st.session_state.Xte[i].reshape(8,8)
            pred = int(st.session_state.net.forward(st.session_state.Xte[i:i+1]).argmax(1)[0])
            st.text("".join("".join([" .:+#"[min(int(v*4.99),4)] for v in row])+"\n" for row in img))
            st.success(f"Predije: {pred}")

# ============= CONTROL PC =============
elif opcion == "Control de PC 💻":
    if os.name != 'nt' or pyautogui is None: st.error("Solo en Windows local.")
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
                    r = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "system", "content": "Escribe SOLO código Python usando os, pyautogui y time. Sin markdown."}, {"role": "user", "content": prompt}])
                    cod = r.choices[0].message.content.strip().replace("```python", "").replace("```", "")
                    st.code(cod, language="python"); st.session_state.codigo_pc = cod
                    st.session_state.control_historial.append({"role": "assistant", "content": cod})
        if "codigo_pc" in st.session_state:
            if st.button("🚀 EJECUTAR", type="primary"):
                pyautogui.FAILSAFE = True
                exec(st.session_state.codigo_pc, {"pyautogui": pyautogui, "os": os, "time": time, "subprocess": subprocess})
                st.success("Ejecutado."); del st.session_state.codigo_pc; st.rerun()

# ============= AUTO-MEJORA =============
elif opcion == "Auto-Mejora 🛠️":
    st.header("Auto-Mejora 🧬")
    if os.path.exists("astra_web_backup.py"):
        if st.button("🔄 Restaurar Backup"):
            shutil.copy("astra_web_backup.py", "astra_web.py"); st.success("Restaurado."); time.sleep(2); st.rerun()
    if "auto_historial" not in st.session_state: st.session_state.auto_historial = []
    for msg in st.session_state.auto_historial:
        with st.chat_message(msg["role"]): st.markdown(msg["content"])
    if prompt := st.chat_input("Ej: Agrega un botón..."):
        with st.chat_message("user"): st.markdown(prompt)
        st.session_state.auto_historial.append({"role": "user", "content": prompt})
        with st.chat_message("assistant"):
            with st.spinner("Reescribiendo..."):
                with open("astra_web.py", "r", encoding="utf-8") as f: ca = f.read()
                r = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "system", "content": "Devuelve el código completo. Usa ```python ... ```."}, {"role": "user", "content": f"Código:\n{ca}\n\nPetición: {prompt}"}], temperature=0.1, max_tokens=8192)
                cn = r.choices[0].message.content.replace("```python", "").replace("```", "").strip()
                try:
                    ast.parse(cn); st.session_state.codigo_pendiente = cn
                    st.session_state.auto_historial.append({"role": "assistant", "content": "Código válido."}); st.rerun()
                except SyntaxError as e: st.error(f"Error: {e}")
    if "codigo_pendiente" in st.session_state:
        if st.button("🚀 APLICAR", type="primary"):
            shutil.copy("astra_web.py", "astra_web_backup.py")
            with open("astra_web.py", "w", encoding="utf-8") as f: f.write(st.session_state.codigo_pendiente)
            st.success("¡Inyectado!"); del st.session_state.codigo_pendiente; time.sleep(2); st.rerun()