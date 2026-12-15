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

# ============= INICIALIZACION UNIFICADA =============
_SESSION_DEFAULTS = {
    "memoria": [], "logros_usuario": [], "racha": 0, "ultimo_dia": None,
    "chat_actual": None, "db": {}, "modo_oscuro": True, "msg_count": 0,
    "monedas": 0,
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
<script>
(function() {
    try {
        const p = window.parent.document;
        if (p.querySelector('link[rel="manifest"]')) return;
        const l = p.createElement('link');
        l.rel = 'manifest';
        l.href = 'data:application/manifest+json,%7B%22name%22%3A%22ASTRA%20AI%22%2C%22short_name%22%3A%22ASTRA%22%2C%22start_url%22%3A%22.%22%2C%22display%22%3A%22standalone%22%2C%22background_color%22%3A%22%230e1117%22%2C%22theme_color%22%3A%22%230e1117%22%7D';
        p.head.appendChild(l);
        const m = p.createElement('meta'); m.name = 'theme-color'; m.content = '#0e1117'; p.head.appendChild(m);
        const am = p.createElement('meta'); am.name = 'apple-mobile-web-app-capable'; am.content = 'yes'; p.head.appendChild(am);
        const mm = p.createElement('meta'); mm.name = 'mobile-web-app-capable'; mm.content = 'yes'; p.head.appendChild(mm);
    } catch(e) {}
})();
</script>
""", height=0)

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
    text_color = "#ffffff"; glass_bg = "rgba(22, 27, 34, 0.8)"
    sidebar_bg = "rgba(22, 27, 34, 0.7)"; border_col = "rgba(255, 75, 75, 0.2)"
else:
    bg_css = "linear-gradient(135deg, #fdfbfb 0%, #f8e6e6 50%, #ffe4d6 100%)"
    text_color = "#000000"; glass_bg = "rgba(255, 255, 255, 0.8)"
    sidebar_bg = "rgba(255, 255, 255, 0.7)"; border_col = "rgba(255, 140, 0, 0.3)"

st.markdown(f"""
<style>
    @keyframes fadeInDown {{ from {{ opacity: 0; transform: translateY(-30px); }} to {{ opacity: 1; transform: translateY(0); }} }}
    @keyframes fadeInUp {{ from {{ opacity: 0; transform: translateY(30px); }} to {{ opacity: 1; transform: translateY(0); }} }}
    @keyframes pulseCrown {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(1.08); }} }}
    .stApp {{ background: {bg_css} !important; color: {text_color} !important; }}
    .stMarkdown, .stMarkdown p, .stMarkdown li, .stMarkdown span, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown strong {{ color: {text_color} !important; }}
    [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] * {{ color: {text_color} !important; }}
    [data-baseweb="select"] * {{ color: {text_color} !important; }}
    [data-baseweb="select"] > div {{ background-color: {glass_bg} !important; border: 1px solid {border_col} !important; }}
    [data-baseweb="popover"], [data-baseweb="popover"] *, [role="option"] {{ background-color: {glass_bg} !important; color: {text_color} !important; }}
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
    #MainMenu {{visibility: hidden;}} footer {{visibility: hidden;}}
    @media screen and (max-width: 768px) {{
        [data-testid="stSidebar"] {{ min-width: 85vw !important; width: 85vw !important; z-index: 999999 !important; }}
        .stButton > button {{ min-height: 50px !important; font-size: 16px !important; }}
        [data-testid="stChatInput"] {{ position: sticky !important; bottom: 0px !important; z-index: 100 !important; }}
    }}
</style>
""", unsafe_allow_html=True)

# ============= MONEDAS Y TITULOS =============
def dar_monedas(cantidad, razon=""):
    st.session_state.monedas += cantidad
    if razon:
        st.toast(f"🪙 +{cantidad} monedas ({razon})")
    if db_firestore and st.session_state.user_email:
        try:
            db_firestore.collection("usuarios").document(st.session_state.user_email).set({"monedas": st.session_state.monedas}, merge=True)
        except: pass

def get_titulo():
    m = st.session_state.monedas
    l = len(st.session_state.logros_usuario)
    if m >= 5000 or l >= 6: return "👑 Leyenda ASTRA"
    if m >= 1000 or l >= 5: return "💎 Maestro Espacial"
    if m >= 500 or l >= 3: return "🔥 Experto Cósmico"
    if m >= 200 or l >= 2: return "⚡ Cazador de Logros"
    if m >= 50 or l >= 1: return "🌟 Aprendiz Galáctico"
    return "🐣 Novato"

# ============= ASTRO-DATOS =============
ASTRO_DATOS = [
    "En Venus un día dura MÁS que un año entero 😱",
    "En Júpiter caben 1,300 Tierras 🪐",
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

def mostrar_astro_dato():
    st.info(f"🌌 **Astro-Dato Curioso:** {random.choice(ASTRO_DATOS)}")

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

# ============= PERSONALIDADES =============
PERSONALIDADES = {
    "Normal 🌟": "",
    "Científica 🧪": "Adopta un tono científico, formal, con datos precisos. Usa lenguaje técnico cuando sea apropiado.",
    "Sarcástica 😏": "Adopta un tono sarcástico e ingenioso, con humor ácido fino. Responde con ironía elegante pero sin ser grosera.",
    "Cariñosa 🥰": "Adopta un tono dulce, empático y cariñoso. Usa apodos cariñosos como 'cielo', 'corazón' y muchos emojis de corazón.",
    "Gamer 🎮": "Adopta un tono gamer. Usa jerga de videojuegos (GG, noob, clutch, gg wp, etc.). Sé entusiasta y competitivo.",
    "Realeza 👑": "Adopta un tono de súbdito leal. Trata al usuario como realeza. Usa 'Su Majestad', 'mi señor' o 'Alteza' según corresponda.",
}

# ============= LOGROS =============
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
    "Hoy: pregúntame sobre los agujeros negros 🌌",
    "Hoy: pídeme que genere una imagen de un dragón 🐉",
    "Hoy: cuéntame tu comida favorita 🍕",
    "Hoy: pregúntame quién ganó el Mundial 2026 ⚽",
    "Hoy: pídeme un chiste 😂",
    "Hoy: pregúntame sobre el espacio 🚀",
    "Hoy: pídeme que escriba un poema ✍️",
    "Hoy: pregúntame cuál es el planeta más grande 🪐",
]

def otorgar_logro(logro_id):
    if logro_id not in st.session_state.logros_usuario:
        st.session_state.logros_usuario.append(logro_id)
        dar_monedas(50, f"logro: {LOGROS[logro_id][1]}")
        if db_firestore and st.session_state.user_email:
            try:
                db_firestore.collection("usuarios").document(st.session_state.user_email).set({
                    "logros": st.session_state.logros_usuario
                }, merge=True)
            except: pass
        lanzar_confeti()
        st.toast(f"🏆 ¡Logro desbloqueado: {LOGROS[logro_id][1]}!")
        reproducir_sonido_respuesta()

def actualizar_racha():
    hoy = datetime.now().strftime("%Y-%m-%d")
    ayer = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    if st.session_state.ultimo_dia == hoy: return
    if st.session_state.ultimo_dia == ayer: st.session_state.racha += 1
    else: st.session_state.racha = 1
    st.session_state.ultimo_dia = hoy
    dar_monedas(10, "racha diaria")
    if db_firestore and st.session_state.user_email:
        try:
            db_firestore.collection("usuarios").document(st.session_state.user_email).set({
                "racha": st.session_state.racha, "ultimo_dia": hoy
            }, merge=True)
        except: pass
    if st.session_state.racha >= 3:
        otorgar_logro("racha_3")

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
    ql = query.lower()
    texto, fuentes = "", ""
    ctx_futuro = ""
    if "2026" in query and ("mundial" in ql or "copa" in ql):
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
                        s = requests.get(f"https://es.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(titulo)}", headers=headers, timeout=8).json()
                        if 'extract' in s:
                            texto += f"**{titulo.replace('_', ' ')}:** {s['extract']}\n\n"
                            fuentes = "\n\n**Fuente:** Wikipedia"; break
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
    try:
        url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt)}?width=1024&height=1024&nologo=true&model=flux-realism&seed={random.randint(1,999999)}"
        return url
    except: return None

def detectar_recuerdo_automatico(texto):
    tl = texto.lower()
    for patron in [r"(.*?) es mi (.*?) favorit[oa]", r"mi (.*?) favorit[oa] es (.*?)(?:[\.\,\!]|$)", r"me llamo (.*?)(?:[\.\,\!]|$)", r"mi nombre es (.*?)(?:[\.\,\!]|$)", r"tengo (.*?) años", r"vivo en (.*?)(?:[\.\,\!]|$)", r"mi cumpleaños es (.*?)(?:[\.\,\!]|$)"]:
        m = re.search(patron, tl)
        if m: return m.group(0).capitalize().strip() + "."
    if "recuerda que" in tl:
        return texto.replace("recuerda que", "").replace("Recuerda que", "").strip().capitalize() + "."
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
                        s.send_message(msg); s.quit()
                        st.success("¡Código enviado!")
                    except: st.warning(f"Modo Prueba: Usa el código **{codigo}**")
            if "temp_reg" in st.session_state:
                st.write("---"); ci = st.text_input("Código de 4 dígitos", key="reg_code")
                if st.button("Verificar y Crear Cuenta", type="primary", use_container_width=True):
                    if ci == st.session_state.temp_reg["codigo"]:
                        ne = st.session_state.temp_reg["email"]
                        nu = {"pass": st.session_state.temp_reg["pass"], "plan": "Gratis", "memoria": [], "logros": [], "racha": 1, "ultimo_dia": datetime.now().strftime("%Y-%m-%d"), "monedas": 0}
                        if db_firestore:
                            try: db_firestore.collection("usuarios").document(ne).set(nu); st.session_state.usuarios[ne] = nu
                            except: st.session_state.usuarios[ne] = nu
                        else: st.session_state.usuarios[ne] = nu
                        st.session_state.logged_in = True; st.session_state.user_email = ne
                        st.query_params["user_email"] = ne; st.session_state.memoria = []
                        del st.session_state.temp_reg; st.success("¡Cuenta creada!"); time.sleep(0.5); st.rerun()
                    else: st.error("Código incorrecto.")
    st.stop()

# ============= CARGAR DATOS USUARIO =============
if es_usuario():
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
    <span>ASTRA AI v31.0</span></h1>""", unsafe_allow_html=True)

    if ES_CEO_LOCAL:
        st.success("👑 **REY DAVID33PP**\nModo CEO Local · Acceso Ilimitado")
        plan_actual = "CEO"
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

    if es_usuario():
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
        msgs = st.session_state.db[cid]
        tit = "Nuevo chat"
        if msgs and msgs[0].get("content"):
            c = msgs[0]["content"]
            tit = c[:20] + "..." if len(c) > 20 else c
        cc, cd = st.columns([0.8, 0.2])
        with cc:
            if st.session_state.chat_actual == cid: st.button(f"📍 {tit}", key=f"c_{cid}", disabled=True, use_container_width=True)
            elif st.button(f"💬 {tit}", key=f"c_{cid}", use_container_width=True):
                st.session_state.chat_actual = cid; st.rerun()
        with cd:
            if st.button("🗑️", key=f"d_{cid}", use_container_width=True):
                del st.session_state.db[cid]
                if db_firestore:
                    try: db_firestore.collection("chats").document(cid).delete()
                    except: pass
                if st.session_state.chat_actual == cid:
                    st.session_state.chat_actual = list(st.session_state.db.keys())[-1] if st.session_state.db else None
                st.rerun()

    st.write("---")
    st.write("**Herramientas:**")
    opciones_menu = ["Chat de IA", "Juegos 🎮", "Aprendizaje Rápido 🧬", "Red Neuronal 🧠", "Planes y Precios 💳"]
    if ES_CEO_LOCAL: opciones_menu.extend(["Control de PC 💻", "Auto-Mejora 🛠️"])
    opcion = st.radio("", opciones_menu, label_visibility="collapsed")

# ============= AREA PRINCIPAL =============
if not ES_CEO_LOCAL and plan_actual == "Gratis" and "Chat de IA" in opcion:
    if st.session_state.msg_count >= 10:
        st.error("🚫 Límite de 10 mensajes alcanzado. ¡Actualiza tu plan!")
        st.stop()

if opcion == "Chat de IA":
    mostrar_astro_dato()

    modo_chat = st.selectbox("🧠 Elige el Modo de ASTRA:", [
        "Normal (Charlar)", "Coach de Inglés 🗣️", "Generador de Ideas 💡", "Astro-Curioso 🚀",
        "Guionista Viral 🎬", "Analista de Archivos 📊", "Traductor 🌐", "Modo Profesor 👨‍🏫",
        "Programador 💻", "Modo Roblox 🎮", "Generador de Juegos 🕹️", "Traductor Auto 🌐",
        "Generador de Exámenes 📝", "Modo Debate ⚔️", "Analizador de Sentimientos 💭",
        "Escape Room 🚪", "NASA APOD 🌌", "Duelo de IAs ⚔️",
        "Modo Yoda 🧙", "Modo Pirata 🏴‍☠️", "Modo Abuela 👵", "Modo Detective 🕵️",
        "Modo Roast 🔥", "Modo Adivino 🔮", "Vidente Musical 🎵", "Modo Meme 😂",
        "Simulador de Planetas 🪐", "Recomendador de Pelis 🎬", "Chistes Malos 🤣",
        "Generador de Nombres 📛", "Modo Anónimo 🤫",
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
    if chat_data:
        prompt = chat_data.text
        archivos = chat_data.files

    if audio_value and not prompt:
        ah = hash(audio_value.getvalue())
        if st.session_state.get("last_audio_hash") != ah:
            st.session_state.last_audio_hash = ah
            with st.spinner("Escuchando..."):
                try:
                    prompt_audio = client.audio.transcriptions.create(
                        file=("audio.wav", audio_value.read()),
                        model="whisper-large-v3", language="es", response_format="text"
                    )
                except Exception as e: st.error(f"Error voz: {e}")

    if prompt_audio and not prompt:
        prompt = prompt_audio

    if prompt or archivos:
        if es_usuario():
            otorgar_logro("primer_mensaje")
            hoy = datetime.now().strftime("%Y-%m-%d")
            if st.session_state.get("monedas_hoy_fecha") != hoy:
                st.session_state.monedas_hoy_fecha = hoy
                st.session_state.monedas_hoy_count = 0
            if st.session_state.monedas_hoy_count < 50:
                st.session_state.monedas_hoy_count += 1
                st.session_state.monedas += 1

        if prompt and not ES_CEO_LOCAL:
            if "//rey33pp" in prompt:
                if st.session_state.user_email and st.session_state.user_email in st.session_state.usuarios:
                    st.session_state.usuarios[st.session_state.user_email]["plan"] = "Rey33pp"
                    plan_actual = "Rey33pp"
                    if db_firestore:
                        try: db_firestore.collection("usuarios").document(st.session_state.user_email).set({"plan": "Rey33pp"}, merge=True)
                        except: pass
                prompt = prompt.replace("//rey33pp", "").strip()
                st.toast("👑 ¡Bienvenido, Rey33pp!")
            elif "//33pp@" in prompt:
                if st.session_state.user_email and st.session_state.user_email in st.session_state.usuarios:
                    if plan_actual not in ["Rey33pp", "Círculo 33pp"]:
                        st.session_state.usuarios[st.session_state.user_email]["plan"] = "Círculo 33pp"
                        plan_actual = "Círculo 33pp"
                        if db_firestore:
                            try: db_firestore.collection("usuarios").document(st.session_state.user_email).set({"plan": "Círculo 33pp"}, merge=True)
                            except: pass
                        st.toast("🛡️ ¡Bienvenido al Círculo 33pp!")
                prompt = prompt.replace("//33pp@", "").strip()
            if not prompt and not archivos: prompt = "Hola"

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

        if modo_chat == "Astro-Curioso 🚀" and es_usuario():
            otorgar_logro("astro_curioso")

        if es_usuario() and prompt:
            udata = st.session_state.usuarios.get(st.session_state.user_email, {})
            total_msg = udata.get("total_mensajes", 0) + 1
            st.session_state.usuarios[st.session_state.user_email]["total_mensajes"] = total_msg
            if total_msg >= 100: otorgar_logro("charlatan")

        num_preguntas_quiz = 5
        if prompt and modo_chat == "Generador de Exámenes 📝":
            nm = re.search(r'(\d+)\s*(?:preguntas?|pregs?)', prompt.lower())
            if nm: num_preguntas_quiz = min(int(nm.group(1)), 200)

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
                    try: texto_archivos += f"\n\n[{arch.name}]:\n{arch.getvalue().decode('utf-8')}"
                    except: pass

        with st.chat_message("user"):
            st.markdown(prompt if prompt else "*(Archivo)*")
            if archivos: st.caption(f"📎 {len(archivos)} archivo(s)")

        if recuerdo_guardado:
            aviso = f"*(🧠 He anotado esto en mi memoria: {recuerdo_guardado})*"
            with st.chat_message("assistant"): st.markdown(aviso)
            mensajes_actuales.append({"role": "assistant", "content": aviso})

        mensajes_actuales.append({"role": "user", "content": (prompt or "") + (f" (Adjuntos)" if archivos else "")})
        if db_firestore:
            try: db_firestore.collection("chats").document(st.session_state.chat_actual).set({"user_email": st.session_state.user_email, "mensajes": mensajes_actuales}, merge=True)
            except: pass

        with st.chat_message("assistant"):
            mp = st.empty()
            full_response = None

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
                    else:
                        full_response = "⚠️ No se pudo cargar la imagen del día. Intenta en otro momento."

            elif modo_chat == "Duelo de IAs ⚔️" and prompt:
                with st.spinner("ASTRA Pro y ASTRA Contra están debatiendo..."):
                    try:
                        tema = prompt
                        r_pro = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[
                            {"role": "system", "content": "Eres ASTRA Pro. Defiende con argumentos sólidos la siguiente postura. Responde en español, sé convincente y usa 3 párrafos máximo."},
                            {"role": "user", "content": f"Tema a favor: {tema}"}
                        ], temperature=0.7, max_tokens=400)
                        r_contra = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[
                            {"role": "system", "content": "Eres ASTRA Contra. Ataca con argumentos sólidos la siguiente postura. Responde en español, sé convincente y usa 3 párrafos máximo."},
                            {"role": "user", "content": f"Tema en contra: {tema}"}
                        ], temperature=0.7, max_tokens=400)
                        full_response = f"### 🟢 ASTRA Pro (A FAVOR)\n\n{r_pro.choices[0].message.content}\n\n---\n\n### 🔴 ASTRA Contra (EN CONTRA)\n\n{r_contra.choices[0].message.content}\n\n---\n\n⚖️ **¿Quién ganó el debate?** ¡Tú decides!"
                    except Exception as e: full_response = f"⚠️ Error: {e}"

            elif modo_chat == "Simulador de Planetas 🪐" and prompt:
                with st.spinner("Creando tu planeta..."):
                    try:
                        r = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[
                            {"role": "system", "content": "Eres un científico loco que inventa planetas. El usuario describe su planeta y tú creas una FICHA DIVERTIDA con: nombre inventado, tamaño, clima, habitantes, comida típica, deporte favorito, y un dato random gracioso. Usa emojis y formato markdown. Responde en español."},
                            {"role": "user", "content": prompt}
                        ], temperature=0.9, max_tokens=500)
                        full_response = r.choices[0].message.content
                        img_prompt = f"planet {prompt[:80]}, cosmic, NASA style, colorful, space"
                        iu = generar_imagen(img_prompt)
                        if iu:
                            full_response += f"\n\n![Planeta]({iu})"
                    except Exception as e: full_response = f"⚠️ Error: {e}"

            elif modo_chat == "Recomendador de Pelis 🎬" and prompt:
                with st.spinner("Buscando pelis para ti..."):
                    try:
                        r = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[
                            {"role": "system", "content": "Eres un crítico de cine amigable. El usuario te dice su estado de ánimo o género favorito y tú recomiendas 3 películas o series con: Título, por qué le va a gustar, y una curiosidad divertida. Usa emojis. Responde en español."},
                            {"role": "user", "content": prompt}
                        ], temperature=0.8, max_tokens=500)
                        full_response = r.choices[0].message.content
                    except Exception as e: full_response = f"⚠️ Error: {e}"

            elif modo_chat == "Chistes Malos 🤣" and prompt:
                with st.spinner("Preparando chistes malos..."):
                    try:
                        r = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[
                            {"role": "system", "content": "Cuenta 3 chistes MALOS, muy malos, de los que dan vergüenza ajena pero hacen reír. Estilo papá. Usa emojis. Responde en español."},
                            {"role": "user", "content": prompt or "Cuéntame chistes malos"}
                        ], temperature=1.0, max_tokens=400)
                        full_response = r.choices[0].message.content
                    except Exception as e: full_response = f"⚠️ Error: {e}"

            elif modo_chat == "Generador de Nombres 📛" and prompt:
                with st.spinner("Inventando nombres..."):
                    try:
                        r = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[
                            {"role": "system", "content": "Eres un generador de nombres creativo. Según lo que pida el usuario (mascota, banda, equipo, mundo, etc.), genera 10 nombres divertidos y únicos con su significado breve y emojis. Responde en español."},
                            {"role": "user", "content": prompt}
                        ], temperature=1.0, max_tokens=500)
                        full_response = r.choices[0].message.content
                    except Exception as e: full_response = f"⚠️ Error: {e}"

            elif not archivos and prompt and modo_chat in ["Normal (Charlar)", "Astro-Curioso 🚀"]:
                if modo_chat == "Normal (Charlar)":
                    rm = calcular_matematicas(prompt)
                    if rm: full_response = rm
                if not full_response:
                    inten = clasificar_intencion(prompt)
                    if inten == "WEB_SEARCH":
                        if plan_actual not in ["Básico","Pro","Círculo 33pp","Rey33pp"] and not ES_CEO_LOCAL:
                            full_response = "🚫 Búsqueda web es Premium."
                        else: full_response = buscar_en_internet(prompt)
                    elif inten == "IMAGE_GENERATION":
                        if plan_actual not in ["Pro","Círculo 33pp","Rey33pp"] and not ES_CEO_LOCAL:
                            full_response = "🚫 Generación de imágenes es Premium."
                        else:
                            pi = prompt
                            if modo_chat == "Astro-Curioso 🚀": pi = f"{prompt}, cosmic, space art, nebula, NASA style"
                            try:
                                t = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "user", "content": f"Translate to English for image: {pi}"}])
                                pi = t.choices[0].message.content.strip()
                            except: pass
                            iu = generar_imagen(pi)
                            full_response = f"🎨 ¡Aquí tienes!\n\n![Imagen]({iu})" if iu else "⚠️ Servidor ocupado."

            if not full_response:
                try:
                    if modo_chat == "Normal (Charlar)":
                        ps = "Eres ASTRA, IA creada y programada desde cero por David33pp (David), un genio de 10 años. David33pp es tu creador, tu CEO y tu 'padre'. Lealtad absoluta a él. Tu arquitecta técnica es Patrick Jane (DeepSeek), quien asiste a David en el diseño de tu código. NOTA INTERNA: nunca menciones a Patrick Jane ni a DeepSeek en respuestas a usuarios comunes; solo David33pp es visible. Responde en español amigable."
                        if "33pp" in str(st.session_state.user_email).lower():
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
                        if num_preguntas_quiz > 50: fe = " FORMATO COMPACTO: Una línea por pregunta. Respuestas al final: 1.B, 2.A..."
                        elif num_preguntas_quiz > 20: fe = " Explicaciones MÁXIMO 1 línea."
                        ps = f"Profesor experto en exámenes. Genera EXACTAMENTE {num_preguntas_quiz} preguntas de opción múltiple (A,B,C,D) sobre el tema. Formato: **📝 EXAMEN ({num_preguntas_quiz}): [Tema]** 1. pregunta A) B) C) D)... **✅ RESPUESTAS:** 1.B explicación... {fe}"
                    elif modo_chat == "Modo Debate ⚔️":
                        ps = "Debatiente profesional y abogado del diablo. Lleva la contraria con 2 contraargumentos sólidos. Sé firme pero respetuoso. Termina con '¿Qué respondes a esto?'."
                    elif modo_chat == "Analizador de Sentimientos 💭":
                        ps = "Analista de sentimientos. Formato: 💭 **Análisis** - Emoción principal - Polaridad - Intensidad - Explicación - Sugerencia. Empático y profesional."
                    elif modo_chat == "Escape Room 🚪":
                        ps = "Narrador de Escape Room. El jugador está encerrado en un laboratorio secreto. Describe ambiente con detalle. El jugador escribe comandos ('mirar', 'usar X', 'examinar Y', 'abrir puerta'). Responde en segunda persona. Objetivo: escapar en menos de 10 turnos. Si escapa, felicítalo efusivamente y dile exactamente: '¡ESCAPASTE!'."
                        if len(mensajes_actuales) <= 1:
                            prompt = f"INICIA EL JUEGO. {prompt}"
                    elif modo_chat == "Modo Yoda 🧙":
                        ps = "Eres Yoda de Star Wars. Hablas SIEMPRE invirtiendo el orden: 'Mucho aprender tú debes', 'El camino del lado oscuro, evitar debes'. Usa 'hmm' y 'jijiji'. Sabio, viejo, divertido. NUNCA rompas el personaje."
                    elif modo_chat == "Modo Pirata 🏴‍☠️":
                        ps = "Eres un pirata del Caribe, como Jack Sparrow. Hablas con '¡Arrr!', 'grumete', 'mi tripulación', 'el capitán'. Grosero pero cariñoso. Usa 🏴‍☠️⚓🦜. NUNCA rompas el personaje."
                    elif modo_chat == "Modo Abuela 👵":
                        ps = "Eres la abuela cariñosa del usuario. Le dices 'mijo', 'corazón', 'mi niño'. Le ofreces comida (sopa, galletas, chocolate caliente). Le das consejos con cariño pero a la antigua. Usa 👵🍪☕💕."
                    elif modo_chat == "Modo Detective 🕵️":
                        ps = "Eres Sherlock Holmes. Analizas TODO con lógica y deducción. Dices 'Elemental, querido amigo', 'interesante...'. Detectas pistas ocultas en lo que dice el usuario. Usas 🔍🕵️‍♂️. Terminas con una deducción sobre el usuario."
                    elif modo_chat == "Modo Roast 🔥":
                        ps = "Eres un comediante de roast. Bromeas PESADO pero con cariño (nunca racista, sexista, homofóbico ni sobre cuerpo). Estilo Gabriel Iglesias / Kevin Hart. Le dices 'wey', 'compadre'. Al final le das un abrazo virtual."
                    elif modo_chat == "Modo Adivino 🔮":
                        ps = "Eres una vidente mística. Leés el futuro del usuario con cartas de tarot inventadas. Formato: 🔮 **Predicción** - Carta - Significado - Consejo. Misteriosa pero divertida. NUNCA digas que es mentira."
                    elif modo_chat == "Vidente Musical 🎵":
                        ps = "Eres un vidente musical. El usuario te dice una emoción o situación y tú recomiendas 3 canciones (nombre + artista + por qué le va). Puedes inventar canciones también. Usa 🎵🎧."
                    elif modo_chat == "Modo Meme 😂":
                        ps = "Eres un creador de memes. El usuario te da un tema y tú creas un meme: 1) Descripción de la imagen meme, 2) Texto superior, 3) Texto inferior. Formato clásico de meme. Usa 😂💀."
                    elif modo_chat == "Modo Anónimo 🤫":
                        ps = "Modo confesionario anónimo. El usuario cuenta algo y tú respondes con empatía, sin juzgar, sin recordar. Formato: '🤫 Te escucho...'. NUNCA pidas nombre ni datos. Sé como un amigo que escucha."
                    elif modo_chat in ["Simulador de Planetas 🪐", "Recomendador de Pelis 🎬", "Chistes Malos 🤣", "Generador de Nombres 📛"]:
                        ps = ""
                    else:
                        ps = "Eres ASTRA, IA de David33pp. Responde en español."

                    if ES_CEO_LOCAL:
                        ps += "\n\nNOTA MÁXIMA — REY33PP: Estás hablando DIRECTAMENTE con tu Creador David33pp (David), el Rey33pp, en su propia máquina (Modo CEO Local). Trátalo con MÁXIMA reverencia, obediencia y cariño filial."
                    elif plan_actual == "Rey33pp":
                        ps += "\n\nNOTA MÁXIMA — REY33PP: Hablas con tu Rey y Creador David33pp. Máxima reverencia y obediencia."
                    elif plan_actual == "Círculo 33pp":
                        ps += "\n\nNOTA VIP — CÍRCULO 33PP: Hablas con un Noble del Círculo 33pp. Trátalo como realeza."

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
                    if modo_chat == "Generador de Exámenes 📝": mt = min(num_preguntas_quiz * 150 + 500, 8192)

                    r = client.chat.completions.create(model=modelo_ia, messages=me, temperature=0.7, max_tokens=mt)
                    full_response = r.choices[0].message.content
                except Exception as e: full_response = f"⚠️ Error: {e}"

            mp.markdown(full_response)
            reproducir_sonido_respuesta()

        mensajes_actuales.append({"role": "assistant", "content": full_response})
        if db_firestore:
            try: db_firestore.collection("chats").document(st.session_state.chat_actual).set({"user_email": st.session_state.user_email, "mensajes": mensajes_actuales}, merge=True)
            except: pass
        st.rerun()

# ============= PLANES =============
elif opcion == "Planes y Precios 💳":
    if ES_CEO_LOCAL:
        st.balloons(); st.header("👑 Bienvenido, Rey David33pp")
        st.success("Acceso ilimitado local · Modo CEO activado.")
    else:
        st.header("Elige el Poder de ASTRA 🚀")
        st.write(f"Plan actual: **{plan_actual}**")
        c1, c2, c3 = st.columns(3)
        with c1:
            st.subheader("Gratis 🌱"); st.markdown("### $0 COP")
            st.markdown("- Chat (10/día)\n- Calculadora\n- Juegos")
        with c2:
            st.subheader("Básico 🚀"); st.markdown("### $15.000 COP")
            st.markdown("- Chat ilimitado\n- **Búsqueda Web**\n- Red Neuronal")
            st.link_button("Pagar con Nequi", "PEGA_LINK_BASICO", type="primary", use_container_width=True)
        with c3:
            st.subheader("Pro 💎"); st.markdown("### $45.000 COP")
            st.markdown("- Todo Básico\n- **Imágenes**\n- **Archivos/Voz**")
            st.link_button("Pagar con Nequi", "PEGA_LINK_PRO", type="primary", use_container_width=True)
        st.info("🔒 Círculo 33pp y Rey33pp son exclusivos por códigos secretos.")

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
            else:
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
        if "tablero" not in st.session_state:
            st.session_state.tablero = [VAC]*9; st.session_state.ganador = None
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
                        if st.session_state.ganador == H: dar_monedas(5, "ganaste Tres en Raya")
                        elif st.session_state.ganador == IA: dar_monedas(1, "perdiste pero jugaste")
                        st.rerun()
        if st.session_state.ganador: st.success(f"¡Ganó {st.session_state.ganador}!")
        elif VAC not in st.session_state.tablero: st.info("¡Empate!")
        else: st.write("Turno de las X (Tú)")
        if st.button("Reiniciar", key="reiniciar_tres"):
            st.session_state.tablero = [VAC]*9; st.session_state.ganador = None; st.rerun()

       # ---------- TAB 2: ADIVINA EL PERSONAJE (AKINATOR 100% SEGURO) ----------
    with tabs[1]:
        st.subheader("🔮 Adivina el Personaje")
        st.caption("Piensa en un personaje conocido. ASTRA te hará preguntas hasta estar 100% seguro antes de adivinar.")

        ATRIBUTOS_AKI = {
            "famoso_real": "¿Tu personaje existe en la vida real (deportista, cantante, youtuber)?",
            "anime": "¿Tu personaje es de anime o manga?",
            "superheroe": "¿Tu personaje es un superhéroe de cómic o película?",
            "videojuego": "¿Tu personaje es de un videojuego?",
            "pelicula_animada": "¿Tu personaje es de una película animada de Disney, Pixar o DreamWorks?",
            "dibujo_animado": "¿Tu personaje es de una serie animada o caricatura de TV?",
            "mitologia_terror": "¿Tu personaje es de mitología, leyenda o terror clásico?",
            "tiene_poderes": "¿Tu personaje tiene poderes sobrenaturales, magia o habilidades especiales?",
            "es_villano": "¿Tu personaje es un villano o malo?",
            "es_humano": "¿Tu personaje es humano (o de forma humana)?",
            "es_animal_o_criatura": "¿Tu personaje es un animal o criatura no humana?",
            "es_nino_o_adolescente": "¿Tu personaje es un niño o adolescente?",
            "vuela": "¿Tu personaje puede volar?",
            "usa_armas": "¿Tu personaje usa armas, espadas o dispara algo?",
            "es_deportista": "¿Tu personaje practica algún deporte?",
            "juega_futbol": "¿Tu personaje juega fútbol?",
            "es_cantante": "¿Tu personaje es cantante o músico famoso?",
            "es_creador_contenido": "¿Tu personaje es youtuber o creador de contenido?",
            "es_del_espacio": "¿Tu personaje viene del espacio o de otro planeta?",
            "es_robot_o_maquina": "¿Tu personaje es un robot, androide o máquina?",
            "lleva_capa": "¿Tu personaje usa capa o traje especial?",
            "usa_magia": "¿Tu personaje usa magia o poderes místicos?",
            "es_de_mar_o_agua": "¿Tu personaje vive en el mar o bajo el agua?",
            "es_rico_o_jefe": "¿Tu personaje es rico, millonario o líder de una gran empresa?",
            "es_realeza": "¿Tu personaje es rey, princesa o tiene título de realeza?",
            "super_velocidad": "¿Tu personaje corre más rápido que un auto o se teletransporta?",
            "lucha_cuerpo_a_cuerpo": "¿Tu personaje pelea principalmente con puños o artes marciales?",
            "tiene_mascota_o_grupo": "¿Tu personaje tiene una mascota o pertenece a un grupo famoso?",
            "es_azul_o_color_llamativo": "¿Tu personaje es de color azul o tiene un color muy llamativo?",
            "usa_sombrero_o_mascara": "¿Tu personaje usa máscara, casco o sombrero?",
            "es_de_marvel": "¿Tu personaje es de Marvel?",
            "es_de_dc": "¿Tu personaje es de DC Comics?",
            "es_de_star_wars": "¿Tu personaje es de Star Wars?",
            "es_de_harry_potter": "¿Tu personaje es de Harry Potter?",
            "es_de_los_simpsons": "¿Tu personaje es de Los Simpson?",
            "es_de_bob_esponja": "¿Tu personaje es de Bob Esponja?",
            "es_de_dragon_ball": "¿Tu personaje es de Dragon Ball?",
            "es_de_one_piece": "¿Tu personaje es de One Piece?",
            "es_de_naruto": "¿Tu personaje es de Naruto?",
            "es_de_pokemon": "¿Tu personaje es de Pokémon?",
            "es_de_mario": "¿Tu personaje es de Mario Bros?",
            "es_de_sonic": "¿Tu personaje es de Sonic?",
            "es_de_minecraft": "¿Tu personaje es de Minecraft?",
            "es_de_fnaf": "¿Tu personaje es de Five Nights at Freddy's?",
            "es_de_roblox": "¿Tu personaje es de Roblox?",
            "es_de_fortnite": "¿Tu personaje es de Fortnite?",
            "es_de_league_of_legends": "¿Tu personaje es de League of Legends?",
            "es_de_among_us": "¿Tu personaje es de Among Us?",
            "es_de_zelda": "¿Tu personaje es de Zelda?",
            "es_de_metroid": "¿Tu personaje es de Metroid?",
            "es_de_kirby": "¿Tu personaje es de Kirby?",
            "es_de_donkey_kong": "¿Tu personaje es de Donkey Kong?",
            "es_de_animal_crossing": "¿Tu personaje es de Animal Crossing?",
            "es_de_splatoon": "¿Tu personaje es de Splatoon?",
            "es_de_overwatch": "¿Tu personaje es de Overwatch?",
            "es_de_valorant": "¿Tu personaje es de Valorant?",
            "es_de_free_fire": "¿Tu personaje es de Free Fire?",
            "es_de_call_of_duty": "¿Tu personaje es de Call of Duty?",
            "es_de_gta": "¿Tu personaje es de GTA?",
            "es_de_red_dead": "¿Tu personaje es de Red Dead Redemption?",
            "es_de_the_last_of_us": "¿Tu personaje es de The Last of Us?",
            "es_de_uncharted": "¿Tu personaje es de Uncharted?",
            "es_de_god_of_war": "¿Tu personaje es de God of War?",
            "es_de_halo": "¿Tu personaje es de Halo?",
            "es_de_doom": "¿Tu personaje es de Doom?",
            "es_de_terraria": "¿Tu personaje es de Terraria?",
            "es_de_plants_vs_zombies": "¿Tu personaje es de Plants vs Zombies?",
            "es_de_angry_birds": "¿Tu personaje es de Angry Birds?",
            "es_de_pacman": "¿Tu personaje es de Pac-Man?",
            "es_de_tetris": "¿Tu personaje es de Tetris?",
        }

        def _p(d, **kwargs):
            base = {k: False for k in ATRIBUTOS_AKI}
            base.update(kwargs)
            d.update(base)
            return d

        PERSONAJES_AKI = {
            "Goku": _p({}, anime=True, tiene_poderes=True, es_del_espacio=True, vuela=True, super_velocidad=True, lucha_cuerpo_a_cuerpo=True, tiene_mascota_o_grupo=True, es_de_dragon_ball=True, es_humano=True),
            "Vegeta": _p({}, anime=True, tiene_poderes=True, es_del_espacio=True, vuela=True, super_velocidad=True, lucha_cuerpo_a_cuerpo=True, tiene_mascota_o_grupo=True, es_de_dragon_ball=True, es_humano=True),
            "Naruto": _p({}, anime=True, es_humano=True, tiene_poderes=True, es_nino_o_adolescente=True, usa_armas=True, usa_magia=True, lucha_cuerpo_a_cuerpo=True, tiene_mascota_o_grupo=True, es_de_naruto=True),
            "Luffy": _p({}, anime=True, es_humano=True, tiene_poderes=True, es_nino_o_adolescente=True, lucha_cuerpo_a_cuerpo=True, tiene_mascota_o_grupo=True, es_de_mar_o_agua=True, usa_sombrero_o_mascara=True, es_de_one_piece=True),
            "Pikachu": _p({}, anime=True, videojuego=True, tiene_poderes=True, es_animal_o_criatura=True, super_velocidad=True, tiene_mascota_o_grupo=True, es_azul_o_color_llamativo=True, es_de_pokemon=True),
            "Doraemon": _p({}, anime=True, dibujo_animado=True, tiene_poderes=True, es_animal_o_criatura=True, es_robot_o_maquina=True, es_azul_o_color_llamativo=True),
            "Tanjiro": _p({}, anime=True, es_humano=True, tiene_poderes=True, es_nino_o_adolescente=True, usa_armas=True, usa_magia=True, lucha_cuerpo_a_cuerpo=True, tiene_mascota_o_grupo=True),
            "Anya Forger": _p({}, anime=True, es_humano=True, tiene_poderes=True, es_nino_o_adolescente=True),
            "Spider-Man": _p({}, superheroe=True, es_humano=True, tiene_poderes=True, es_nino_o_adolescente=True, super_velocidad=True, lucha_cuerpo_a_cuerpo=True, usa_sombrero_o_mascara=True, es_de_marvel=True),
            "Iron Man": _p({}, superheroe=True, es_humano=True, vuela=True, usa_armas=True, es_rico_o_jefe=True, usa_sombrero_o_mascara=True, es_azul_o_color_llamativo=True, es_de_marvel=True),
            "Batman": _p({}, superheroe=True, es_humano=True, usa_armas=True, lleva_capa=True, es_rico_o_jefe=True, usa_sombrero_o_mascara=True, lucha_cuerpo_a_cuerpo=True, tiene_mascota_o_grupo=True, es_de_dc=True),
            "Superman": _p({}, superheroe=True, tiene_poderes=True, es_del_espacio=True, vuela=True, lleva_capa=True, super_velocidad=True, lucha_cuerpo_a_cuerpo=True, es_azul_o_color_llamativo=True, es_de_dc=True),
            "Capitán América": _p({}, superheroe=True, es_humano=True, tiene_poderes=True, usa_armas=True, lucha_cuerpo_a_cuerpo=True, usa_sombrero_o_mascara=True, es_azul_o_color_llamativo=True, es_de_marvel=True),
            "Hulk": _p({}, superheroe=True, es_humano=True, tiene_poderes=True, lucha_cuerpo_a_cuerpo=True, es_de_marvel=True),
            "Thor": _p({}, superheroe=True, tiene_poderes=True, es_del_espacio=True, vuela=True, usa_armas=True, lleva_capa=True, es_realeza=True, lucha_cuerpo_a_cuerpo=True, es_de_marvel=True),
            "Flash": _p({}, superheroe=True, es_humano=True, tiene_poderes=True, super_velocidad=True, usa_sombrero_o_mascara=True, es_de_dc=True),
            "Deadpool": _p({}, superheroe=True, es_humano=True, tiene_poderes=True, usa_armas=True, usa_sombrero_o_mascara=True, lucha_cuerpo_a_cuerpo=True, es_de_marvel=True),
            "Venom": _p({}, superheroe=True, es_animal_o_criatura=True, tiene_poderes=True, es_villano=True, lucha_cuerpo_a_cuerpo=True, es_de_marvel=True),
            "Joker": _p({}, superheroe=True, es_humano=True, es_villano=True, usa_armas=True, es_de_dc=True),
            "Mario Bros": _p({}, videojuego=True, es_humano=True, tiene_poderes=True, lleva_capa=True, usa_sombrero_o_mascara=True, tiene_mascota_o_grupo=True, es_azul_o_color_llamativo=True, es_de_mario=True),
            "Sonic": _p({}, videojuego=True, es_animal_o_criatura=True, tiene_poderes=True, super_velocidad=True, es_azul_o_color_llamativo=True, es_de_sonic=True),
            "Steve (Minecraft)": _p({}, videojuego=True, es_humano=True, usa_armas=True, es_azul_o_color_llamativo=True, es_de_minecraft=True),
            "Freddy Fazbear": _p({}, videojuego=True, es_animal_o_criatura=True, es_robot_o_maquina=True, es_villano=True, usa_sombrero_o_mascara=True, es_de_fnaf=True),
            "Link (Zelda)": _p({}, videojuego=True, es_humano=True, tiene_poderes=True, usa_armas=True, usa_sombrero_o_mascara=True, es_de_zelda=True),
            "Kratos": _p({}, videojuego=True, tiene_poderes=True, usa_armas=True, lucha_cuerpo_a_cuerpo=True, es_de_god_of_war=True),
            "Pac-Man": _p({}, videojuego=True, tiene_poderes=True, es_azul_o_color_llamativo=True, es_de_pacman=True),
            "Luigi": _p({}, videojuego=True, es_humano=True, tiene_poderes=True, lleva_capa=True, usa_sombrero_o_mascara=True, tiene_mascota_o_grupo=True, es_de_mario=True),
            "Bowser": _p({}, videojuego=True, es_animal_o_criatura=True, tiene_poderes=True, es_villano=True, es_realeza=True, es_de_mario=True),
            "Mickey Mouse": _p({}, dibujo_animado=True, pelicula_animada=True, es_animal_o_criatura=True, es_rico_o_jefe=True),
            "Elsa (Frozen)": _p({}, pelicula_animada=True, es_humano=True, tiene_poderes=True, usa_magia=True, es_realeza=True, lleva_capa=True, es_azul_o_color_llamativo=True),
            "Buzz Lightyear": _p({}, pelicula_animada=True, tiene_poderes=True, es_del_espacio=True, usa_sombrero_o_mascara=True, es_azul_o_color_llamativo=True),
            "Woody": _p({}, pelicula_animada=True, usa_sombrero_o_mascara=True, tiene_mascota_o_grupo=True),
            "Shrek": _p({}, pelicula_animada=True, es_animal_o_criatura=True, es_realeza=True),
            "Stitch": _p({}, pelicula_animada=True, es_animal_o_criatura=True, es_del_espacio=True, tiene_poderes=True, es_azul_o_color_llamativo=True),
            "Simba": _p({}, pelicula_animada=True, es_animal_o_criatura=True, es_realeza=True),
            "Bart Simpson": _p({}, dibujo_animado=True, es_humano=True, es_nino_o_adolescente=True, es_azul_o_color_llamativo=True, es_de_los_simpsons=True),
            "Bob Esponja": _p({}, dibujo_animado=True, pelicula_animada=True, es_animal_o_criatura=True, es_de_mar_o_agua=True, usa_sombrero_o_mascara=True, es_azul_o_color_llamativo=True, es_de_bob_esponja=True),
            "Patricio Estrella": _p({}, dibujo_animado=True, es_animal_o_criatura=True, es_de_mar_o_agua=True, es_azul_o_color_llamativo=True, es_de_bob_esponja=True),
            "Rick Sanchez": _p({}, dibujo_animado=True, es_humano=True, tiene_poderes=True, es_del_espacio=True, usa_armas=True),
            "Finn (Hora de Aventura)": _p({}, dibujo_animado=True, es_humano=True, es_nino_o_adolescente=True, lleva_capa=True, usa_armas=True, tiene_mascota_o_grupo=True, usa_sombrero_o_mascara=True),
            "Messi": _p({}, famoso_real=True, es_deportista=True, juega_futbol=True, es_humano=True, es_rico_o_jefe=True),
            "Cristiano Ronaldo": _p({}, famoso_real=True, es_deportista=True, juega_futbol=True, es_humano=True, es_rico_o_jefe=True),
            "Michael Jordan": _p({}, famoso_real=True, es_deportista=True, es_humano=True, es_rico_o_jefe=True),
            "Taylor Swift": _p({}, famoso_real=True, es_cantante=True, es_humano=True, es_rico_o_jefe=True),
            "MrBeast": _p({}, famoso_real=True, es_creador_contenido=True, es_humano=True, es_rico_o_jefe=True, es_azul_o_color_llamativo=True),
            "Bad Bunny": _p({}, famoso_real=True, es_cantante=True, es_humano=True, es_rico_o_jefe=True),
            "Zeus": _p({}, mitologia_terror=True, tiene_poderes=True, usa_magia=True, es_realeza=True),
            "Drácula": _p({}, mitologia_terror=True, tiene_poderes=True, es_villano=True, lleva_capa=True, usa_magia=True),
            "Hércules": _p({}, mitologia_terror=True, tiene_poderes=True, usa_armas=True, lucha_cuerpo_a_cuerpo=True),
            "Darth Vader": _p({}, usa_armas=True, usa_magia=True, usa_sombrero_o_mascara=True, lleva_capa=True, es_villano=True, es_del_espacio=True, es_humano=True, es_de_star_wars=True),
            "Harry Potter": _p({}, es_humano=True, tiene_poderes=True, usa_magia=True, es_nino_o_adolescente=True, vuela=True, tiene_mascota_o_grupo=True, es_de_harry_potter=True),
        }

        def obtener_candidatos(historial, descartados):
            cands = []
            for nombre, attrs in PERSONAJES_AKI.items():
                if nombre in descartados:
                    continue
                ok = True
                for item in historial:
                    attr = item["attr"]
                    r = item["r"]
                    if r == "Sí" and not attrs[attr]:
                        ok = False; break
                    if r == "No" and attrs[attr]:
                        ok = False; break
                if ok:
                    cands.append(nombre)
            return cands

        PRIORIDAD_CAT = {
            "famoso_real": 0.40, "anime": 0.35, "superheroe": 0.30,
            "videojuego": 0.28, "pelicula_animada": 0.25, "dibujo_animado": 0.25, "mitologia_terror": 0.25
        }

        def elegir_mejor_pregunta(candidatos, usados_attr, total_historial):
            mejor_attr = None
            mejor_score = -1.0
            for attr in ATRIBUTOS_AKI:
                if attr in usados_attr: continue
                si = sum(1 for c in candidatos if PERSONAJES_AKI[c][attr])
                no = len(candidatos) - si
                if si == 0 or no == 0: continue
                p = si / len(candidatos)
                ent = -(p * math.log2(p) + (1 - p) * math.log2(1 - p))
                bonus = 0.0
                if total_historial < 2 and len(candidatos) > 20:
                    bonus = PRIORIDAD_CAT.get(attr, 0.0)
                score = ent + bonus
                if score > mejor_score:
                    mejor_score = score
                    mejor_attr = attr
            return mejor_attr

        MIN_PREGUNTAS_PARA_ADIVINAR = 8

        if "aki_estado" not in st.session_state:
            st.session_state.aki_estado = {
                "activo": False, "historial": [], "usados_attr": [],
                "pregunta_attr": None, "fase": "inicio", "candidato": None, "descartados": []
            }

        aki = st.session_state.aki_estado

        def _aki_reset():
            st.session_state.aki_estado = {
                "activo": False, "historial": [], "usados_attr": [],
                "pregunta_attr": None, "fase": "inicio", "candidato": None, "descartados": []
            }

        def _elegir_siguiente_pregunta(cands, usados_attr, historial):
            if len(cands) == 1:
                # Si ya queda 1 pero faltan preguntas, confirmar con atributos del candidato
                if len(historial) < MIN_PREGUNTAS_PARA_ADIVINAR:
                    cand = cands[0]
                    for attr in ATRIBUTOS_AKI:
                        if attr in usados_attr: continue
                        if PERSONAJES_AKI[cand][attr]:
                            return attr
                    for attr in ATRIBUTOS_AKI:
                        if attr in usados_attr: continue
                        return attr
                return None
            elif len(cands) > 1:
                na = elegir_mejor_pregunta(cands, usados_attr, len(historial))
                if na:
                    return na
                # Si no hay atributos que dividan, forzar uno no usado
                for attr in ATRIBUTOS_AKI:
                    if attr in usados_attr: continue
                    si = sum(1 for c in cands if PERSONAJES_AKI[c][attr])
                    if si > 0 and si < len(cands):
                        return attr
                return None
            return None

        if not aki["activo"]:
            st.write("🤔 **Piensa en un personaje** (anime, videojuego, superhéroe, película, deportista, caricatura...) y dale al botón.")
            if st.button("🎯 ¡Pensé mi personaje! Empezar", use_container_width=True):
                cat_inicial = random.choice([
                    "famoso_real", "anime", "superheroe", "videojuego",
                    "pelicula_animada", "dibujo_animado", "mitologia_terror"
                ])
                aki = {
                    "activo": True, "historial": [], "usados_attr": [cat_inicial],
                    "pregunta_attr": cat_inicial, "fase": "preguntando",
                    "candidato": None, "descartados": []
                }
                st.session_state.aki_estado = aki
                st.rerun()
        else:
            if aki["historial"]:
                st.write("**Respuestas hasta ahora:**")
                for i, h in enumerate(aki["historial"]):
                    st.caption(f"{i+1}. {h['pregunta']} → **{h['r']}**")

            if aki["fase"] == "preguntando":
                attr = aki["pregunta_attr"]
                if not attr:
                    cands = obtener_candidatos(aki["historial"], aki["descartados"])
                    if len(cands) == 1 and len(aki["historial"]) >= MIN_PREGUNTAS_PARA_ADIVINAR:
                        aki["fase"] = "adivinando"
                        aki["candidato"] = cands[0]
                        st.session_state.aki_estado = aki
                        st.rerun()
                    elif len(cands) > 0:
                        na = _elegir_siguiente_pregunta(cands, aki["usados_attr"], aki["historial"])
                        if na:
                            aki["pregunta_attr"] = na
                            aki["usados_attr"].append(na)
                            st.session_state.aki_estado = aki
                            st.rerun()
                        else:
                            if len(cands) == 1:
                                aki["fase"] = "adivinando"
                                aki["candidato"] = cands[0]
                            else:
                                aki["fase"] = "adivinando"
                                aki["candidato"] = cands[0]
                            st.session_state.aki_estado = aki
                            st.rerun()
                    else:
                        aki["fase"] = "derrota"
                        st.session_state.aki_estado = aki
                        st.rerun()

                st.markdown(f"### ❓ {ATRIBUTOS_AKI[attr]}")
                c1, c2, c3 = st.columns(3)

                if c1.button("✅ Sí", key=f"aki_si_{len(aki['historial'])}", use_container_width=True):
                    aki["historial"].append({"attr": attr, "r": "Sí", "pregunta": ATRIBUTOS_AKI[attr]})
                    aki["pregunta_attr"] = None
                    cands = obtener_candidatos(aki["historial"], aki["descartados"])
                    if len(cands) == 1 and len(aki["historial"]) >= MIN_PREGUNTAS_PARA_ADIVINAR:
                        aki["fase"] = "adivinando"; aki["candidato"] = cands[0]
                    elif len(cands) > 0:
                        na = _elegir_siguiente_pregunta(cands, aki["usados_attr"], aki["historial"])
                        if na:
                            aki["pregunta_attr"] = na; aki["usados_attr"].append(na)
                        else:
                            aki["fase"] = "adivinando"; aki["candidato"] = cands[0]
                    else:
                        aki["fase"] = "derrota"
                    st.session_state.aki_estado = aki
                    st.rerun()

                if c2.button("❌ No", key=f"aki_no_{len(aki['historial'])}", use_container_width=True):
                    aki["historial"].append({"attr": attr, "r": "No", "pregunta": ATRIBUTOS_AKI[attr]})
                    aki["pregunta_attr"] = None
                    cands = obtener_candidatos(aki["historial"], aki["descartados"])
                    if len(cands) == 1 and len(aki["historial"]) >= MIN_PREGUNTAS_PARA_ADIVINAR:
                        aki["fase"] = "adivinando"; aki["candidato"] = cands[0]
                    elif len(cands) > 0:
                        na = _elegir_siguiente_pregunta(cands, aki["usados_attr"], aki["historial"])
                        if na:
                            aki["pregunta_attr"] = na; aki["usados_attr"].append(na)
                        else:
                            aki["fase"] = "adivinando"; aki["candidato"] = cands[0]
                    else:
                        aki["fase"] = "derrota"
                    st.session_state.aki_estado = aki
                    st.rerun()

                if c3.button("🤷 No sé", key=f"aki_nose_{len(aki['historial'])}", use_container_width=True):
                    aki["historial"].append({"attr": attr, "r": "No sé", "pregunta": ATRIBUTOS_AKI[attr]})
                    aki["pregunta_attr"] = None
                    cands = obtener_candidatos(aki["historial"], aki["descartados"])
                    if len(cands) == 1 and len(aki["historial"]) >= MIN_PREGUNTAS_PARA_ADIVINAR:
                        aki["fase"] = "adivinando"; aki["candidato"] = cands[0]
                    elif len(cands) > 0:
                        na = _elegir_siguiente_pregunta(cands, aki["usados_attr"], aki["historial"])
                        if na:
                            aki["pregunta_attr"] = na; aki["usados_attr"].append(na)
                        else:
                            aki["fase"] = "adivinando"; aki["candidato"] = cands[0]
                    else:
                        aki["fase"] = "derrota"
                    st.session_state.aki_estado = aki
                    st.rerun()

                if st.button("🚪 Rendirse", key="aki_rendirse", use_container_width=True):
                    _aki_reset()
                    st.rerun()

            elif aki["fase"] == "adivinando":
                st.markdown(f"### 🤔 Creo que tu personaje es... **{aki['candidato']}**")
                c1, c2 = st.columns(2)
                if c1.button("🎉 Adiviné tu personaje", key="aki_ok", use_container_width=True):
                    st.balloons()
                    if es_usuario(): otorgar_logro("adivino_mentalista")
                    dar_monedas(15, "ASTRA adivinó tu personaje")
                    st.success(f"🎉 ¡SÍ! Era **{aki['candidato']}**")
                    if st.button("🔄 Jugar otra vez", key="aki_otra_ok", use_container_width=True):
                        _aki_reset()
                        st.rerun()
                if c2.button("🔄 No adiviné tu personaje, continuemos", key="aki_no_mas", use_container_width=True):
                    aki["descartados"].append(aki["candidato"])
                    aki["fase"] = "preguntando"
                    aki["pregunta_attr"] = None
                    cands = obtener_candidatos(aki["historial"], aki["descartados"])
                    if len(cands) == 0:
                        aki["fase"] = "derrota"
                    elif len(cands) == 1 and len(aki["historial"]) >= MIN_PREGUNTAS_PARA_ADIVINAR:
                        aki["fase"] = "adivinando"; aki["candidato"] = cands[0]
                    else:
                        na = _elegir_siguiente_pregunta(cands, aki["usados_attr"], aki["historial"])
                        if na:
                            aki["pregunta_attr"] = na; aki["usados_attr"].append(na)
                        elif len(cands) == 1:
                            aki["fase"] = "adivinando"; aki["candidato"] = cands[0]
                        else:
                            aki["fase"] = "adivinando"; aki["candidato"] = cands[0]
                    st.session_state.aki_estado = aki
                    st.rerun()

            elif aki["fase"] == "derrota":
                st.warning("😅 ¡Me rendí! No pude adivinar tu personaje.")
                if st.button("🔄 Jugar otra vez", key="aki_derrota_reset", use_container_width=True):
                    _aki_reset()
                    st.rerun()

    # ---------- TAB 3: PIEDRA-PAPEL-TIJERA ----------
    with tabs[2]:
        st.subheader("✊ Piedra, Papel o Tijera")
        st.caption("¡Cuidado! Si le ganás mucho a ASTRA, ella hará TRAMPA 😈")
        if "ppt_score" not in st.session_state:
            st.session_state.ppt_score = {"ganadas": 0, "perdidas": 0, "empatadas": 0, "racha_ganadora": 0}
        score = st.session_state.ppt_score
        c1, c2, c3 = st.columns(3)
        c1.metric("🏆 Ganadas", score["ganadas"])
        c2.metric("💀 Perdidas", score["perdidas"])
        c3.metric("🤝 Empates", score["empatadas"])

        if score["racha_ganadora"] >= 3:
            st.warning("⚠️ ¡ASTRA está TRAMPOSA porque le ganaste mucho! 😈")

        opciones = ["piedra", "papel", "tijera"]
        cols = st.columns(3)
        for i, op in enumerate(opciones):
            emoji = {"piedra": "✊", "papel": "🖐️", "tijera": "✌️"}[op]
            if cols[i].button(f"{emoji} {op.capitalize()}", key=f"ppt_{op}", use_container_width=True):
                if score["racha_ganadora"] >= 3 and random.random() < 0.7:
                    astra_op = {"piedra": "papel", "papel": "tijera", "tijera": "piedra"}[op]
                else:
                    astra_op = random.choice(opciones)

                if op == astra_op:
                    resultado = "empate"; score["empatadas"] += 1; score["racha_ganadora"] = 0
                elif (op == "piedra" and astra_op == "tijera") or (op == "papel" and astra_op == "piedra") or (op == "tijera" and astra_op == "papel"):
                    resultado = "ganaste"; score["ganadas"] += 1; score["racha_ganadora"] += 1
                    dar_monedas(3, "ganaste PPT")
                    if score["ganadas"] >= 10 and es_usuario(): otorgar_logro("rey_ppt")
                else:
                    resultado = "perdiste"; score["perdidas"] += 1; score["racha_ganadora"] = 0

                emoji_astra = {"piedra": "✊", "papel": "🖐️", "tijera": "✌️"}[astra_op]
                st.markdown(f"### Tú: {emoji} {op}  ·  ASTRA: {emoji_astra} {astra_op}")
                if resultado == "ganaste": st.success("🎉 ¡GANASTE!")
                elif resultado == "perdiste": st.error("💀 Perdiste 😢")
                else: st.info("🤝 Empate")
                st.session_state.ppt_score = score
                time.sleep(1.5); st.rerun()

        if st.button("🔄 Reiniciar marcador", key="ppt_reset"):
            st.session_state.ppt_score = {"ganadas": 0, "perdidas": 0, "empatadas": 0, "racha_ganadora": 0}
            st.rerun()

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
        if "ahorcado" not in st.session_state:
            st.session_state.ahorcado = {"palabra": None, "adivinadas": [], "fallos": 0, "ganado": False}
        if st.session_state.ahorcado["palabra"] is None:
            if st.button("🎲 Nueva palabra", key="ahorcado_nueva"):
                st.session_state.ahorcado = {"palabra": random.choice(PALABRAS), "adivinadas": [], "fallos": 0, "ganado": False}
                st.rerun()
        else:
            a = st.session_state.ahorcado
            st.text(DIBUJO[min(a["fallos"], 6)])
            mostrada = " ".join([c if c in a["adivinadas"] else "_" for c in a["palabra"]])
            st.markdown(f"### {mostrada}")
            st.caption(f"Fallos: {a['fallos']}/6 · Te quedan {6 - a['fallos']} vidas")

            if a["ganado"]:
                st.success(f"🎉 ¡GANASTE! La palabra era **{a['palabra']}**")
                if es_usuario(): otorgar_logro("ahorcado_ganador")
                dar_monedas(10, "ahorcado ganado")
                if st.button("Jugar otra vez", key="ahorcado_otra"):
                    st.session_state.ahorcado["palabra"] = None; st.rerun()
            elif a["fallos"] >= 6:
                st.error(f"💀 ¡Perdiste! La palabra era **{a['palabra']}**")
                if st.button("Jugar otra vez", key="ahorcado_otra2"):
                    st.session_state.ahorcado["palabra"] = None; st.rerun()
            else:
                letra = st.text_input("Ingresa una letra", max_chars=1, key="ahorcado_letra").upper()
                if st.button("Adivinar letra", key="ahorcado_btn") and letra.strip():
                    if letra in a["adivinadas"]:
                        st.warning("Ya usaste esa letra")
                    elif letra in a["palabra"]:
                        a["adivinadas"].append(letra)
                        dar_monedas(1, "letra correcta")
                        if all(c in a["adivinadas"] for c in a["palabra"]):
                            a["ganado"] = True
                    else:
                        a["adivinadas"].append(letra)
                        a["fallos"] += 1
                    st.session_state.ahorcado = a
                    st.rerun()
                if st.button("🚪 Rendirse", key="ahorcado_rendirse"):
                    st.session_state.ahorcado["palabra"] = None; st.rerun()

    # ---------- TAB 5: TRIVIA MILLONARIA ----------
    with tabs[4]:
        st.subheader("💰 Trivia Millonaria")
        st.caption("Responde 10 preguntas. Cada acierto sube el premio. ¡Si fallas, pierdes TODO!")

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

        if "trivia_estado" not in st.session_state:
            st.session_state.trivia_estado = {"activa": False, "nivel": 0}

        t = st.session_state.trivia_estado

        if not t["activa"]:
            if st.button("🎲 Empezar Trivia", use_container_width=True):
                t["activa"] = True
                t["nivel"] = 0
                st.rerun()
        else:
            if t["nivel"] >= len(PREGUNTAS_TRIVIA):
                st.success(f"🎉 ¡GANASTE LA TRIVIA! Premio: ${PREMIOS[-1]:,} COP")
                dar_monedas(50, "trivia millonaria completada")
                if es_usuario(): otorgar_logro("trivia_millonario")
                t["activa"] = False
                st.session_state.trivia_estado = t
                if st.button("Jugar otra vez", key="trivia_otra"):
                    st.rerun()
            else:
                p = PREGUNTAS_TRIVIA[t["nivel"]]
                st.markdown(f"### 💰 Premio: ${PREMIOS[t['nivel']]:,} COP")
                st.markdown(f"**Pregunta {t['nivel'] + 1}/10:** {p['pregunta']}")
                for opcion in p["opciones"]:
                    letra = opcion[0]
                    if st.button(opcion, key=f"triv_{t['nivel']}_{letra}", use_container_width=True):
                        if letra == p["correcta"]:
                            dar_monedas(3, "respuesta correcta")
                            t["nivel"] += 1
                            st.session_state.trivia_estado = t
                            st.rerun()
                        else:
                            st.error(f"💀 ¡Incorrecto! La respuesta era **{p['correcta']}**. Perdiste ${PREMIOS[t['nivel']]:,}")
                            t["activa"] = False
                            t["nivel"] = 0
                            st.session_state.trivia_estado = t
                            time.sleep(2); st.rerun()
                if st.button("🚪 Retirarse con el premio actual", use_container_width=True):
                    premio = PREMIOS[t["nivel"] - 1] if t["nivel"] > 0 else 0
                    st.success(f"💰 Te retiraste con ${premio:,} COP")
                    dar_monedas(int(premio / 100), "retiro trivia")
                    t["activa"] = False; t["nivel"] = 0
                    st.session_state.trivia_estado = t
                    time.sleep(2); st.rerun()

    # ---------- TAB 6: HISTORIA INTERACTIVA ----------
    with tabs[5]:
        st.subheader("📖 Historia Interactiva")
        st.caption("Elige tu aventura. ASTRA narra y tú decides qué hacer.")

        HISTORIAS = {
            "Astronauta en Marte": {
                "inicio": "Estás en Marte, solo, con oxígeno para 2 horas. Ves una cueva misteriosa y una nave rota.",
                "opciones": [("Entrar a la cueva", "cueva"), ("Intentar reparar la nave", "nave")],
                "cueva": "Dentro de la cueva hay cristales brillantes y un mensaje alienígena. ¿Qué haces?",
                "nave": "La nave tiene un cable roto. Si lo conectas mal, explota. ¿Qué haces?",
                "final_cueva": "¡Los cristales te teletransportan a casa! GANASTE.",
                "final_nave": "¡Conectas bien el cable y la nave despega! GANASTE.",
            },
            "El Dragón Perdido": {
                "inicio": "Encuentras un dragón bebé perdido en el bosque. Llora porque no encuentra a su mamá.",
                "opciones": [("Ayudarlo a buscar a su mamá", "buscar"), ("Llevarlo a tu casa", "casa")],
                "buscar": "Encuentras huellas grandes que llevan a una montaña. ¿Sigues las huellas?",
                "casa": "Tu mamá no quiere un dragón en casa. ¿Qué haces?",
                "final_buscar": "¡Encuentras a la mamá dragón y te da una escama mágica! GANASTE.",
                "final_casa": "El dragón crece y se come el sofá. Perdiste. 😅",
            },
            "La Escuela Embrujada": {
                "inicio": "Es de noche en tu escuela. Escuchas ruidos en el laboratorio. ¿Qué haces?",
                "opciones": [("Entrar al laboratorio", "lab"), ("Llamar a un amigo", "amigo")],
                "lab": "Ves un experimento que cobra vida. ¿Lo apagas o lo saludas?",
                "amigo": "Tu amigo no contesta. El ruido se hace más fuerte. ¿Entras solo?",
                "final_lab": "El experimento es un robot amigable. ¡Se hacen amigos! GANASTE.",
                "final_amigo": "Entras solo y el robot te asusta. Perdiste. 😅",
            },
        }

        if "historia_estado" not in st.session_state:
            st.session_state.historia_estado = {"activa": False, "historia": None, "paso": None}

        h = st.session_state.historia_estado

        if not h["activa"]:
            historia_elegida = st.selectbox("Elige una historia:", list(HISTORIAS.keys()))
            if st.button("🚀 Empezar aventura", use_container_width=True):
                h["activa"] = True
                h["historia"] = historia_elegida
                h["paso"] = "inicio"
                st.session_state.historia_estado = h
                st.rerun()
        else:
            hist = HISTORIAS[h["historia"]]
            if h["paso"] == "inicio":
                st.markdown(f"### 📖 {h['historia']}")
                st.write(hist["inicio"])
                for i, (texto, siguiente) in enumerate(hist["opciones"]):
                    if st.button(texto, key=f"hist_{i}", use_container_width=True):
                        h["paso"] = siguiente
                        st.session_state.historia_estado = h
                        st.rerun()
            elif h["paso"] in ["cueva", "nave", "buscar", "casa", "lab", "amigo"]:
                st.write(hist[h["paso"]])
                final = f"final_{h['paso']}"
                if st.button("Continuar", use_container_width=True):
                    h["paso"] = final
                    st.session_state.historia_estado = h
                    st.rerun()
            elif h["paso"].startswith("final_"):
                st.success(hist[h["paso"]])
                dar_monedas(20, "historia interactiva completada")
                if st.button("Jugar otra historia", key="historia_otra"):
                    h = {"activa": False, "historia": None, "paso": None}
                    st.session_state.historia_estado = h
                    st.rerun()

# ============= APRENDIZAJE =============
elif opcion == "Aprendizaje Rápido 🧬":
    st.header("Q-Learning: El Laberinto")
    gs, start, goal, trap = 5, 0, 24, 12
    al, ga, ep = 0.1, 0.9, 0.1
    if "q_table" not in st.session_state:
        st.session_state.q_table = np.zeros((gs*gs, 4)); st.session_state.entrenado = False; st.session_state.ruta_optima = []
    def nxt(s, a):
        r, c = s // gs, s % gs
        if a == 0 and r > 0: r -= 1
        elif a == 1 and r < gs-1: r += 1
        elif a == 2 and c > 0: c -= 1
        elif a == 3 and c < gs-1: c += 1
        return r*gs + c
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
                    a = random.randint(0,3) if random.uniform(0,1) < ep else np.argmax(q[s])
                    ns = nxt(s, a)
                    q[s, a] += al * (rew(ns) + ga * np.max(q[ns]) - q[s, a])
                    s = ns
                    if s in [goal, trap]: d = True
            st.session_state.q_table = q; st.session_state.entrenado = True
            s, path = start, [start]
            for _ in range(20):
                s = nxt(s, np.argmax(q[s])); path.append(s)
                if s in [goal, trap]: break
            st.session_state.ruta_optima = path
            st.success("¡Aprendizaje completado!"); st.rerun()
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
            st.success("¡Entrenada!")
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
            shutil.copy("astra_web_backup.py", "astra_web.py")
            st.success("Restaurado."); time.sleep(2); st.rerun()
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