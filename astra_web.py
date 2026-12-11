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

# IMPORTANTE: initial_sidebar_state="collapsed" para que en móvil empiece cerrada
st.set_page_config(page_title="ASTRA AI", page_icon="🤖", layout="wide", initial_sidebar_state="collapsed")

# ============================================================
# 📱 MAGIA PWA Y DISEÑO MÓVIL (Se inyecta en el HTML)
# ============================================================
# Aquí creamos un mini Manifest y las etiquetas meta para que se vea como App
pwa_code = """
<link rel="manifest" href="data:application/manifest+json,%7B%22name%22%3A%22ASTRA%20AI%22%2C%22short_name%22%3A%22ASTRA%22%2C%22start_url%22%3A%22.%22%2C%22display%22%3A%22standalone%22%2C%22background_color%22%3A%22%230e1117%22%2C%22theme_color%22%3A%22%230e1117%22%2C%22icons%22%3A%5B%7B%22src%22%3A%22https%3A%2F%2Fcdn-icons-png.flaticon.com%2F512%2F4713%2F4713156.png%22%2C%22sizes%22%3A%22512x512%22%2C%22type%22%3A%22image%2Fpng%22%7D%5D%7D">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="theme-color" content="#0e1117">
"""
components.html(pwa_code, height=0)

# ============================================================
# SISTEMA DE GUARDADO MULTI-CHAT Y USUARIOS
# ============================================================
ARCHIVO_DB = "chats_db.json"
ARCHIVO_USUARIOS = "usuarios_db.json"

def cargar_json(archivo):
    if os.path.exists(archivo):
        try:
            with open(archivo, "r", encoding="utf-8") as f:
                return json.load(f)
        except: return {}
    return {}

def guardar_json(archivo, data):
    with open(archivo, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

if "db" not in st.session_state:
    st.session_state.db = cargar_json(ARCHIVO_DB)
if "usuarios" not in st.session_state:
    st.session_state.usuarios = cargar_json(ARCHIVO_USUARIOS)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ============================================================
# SESIÓN PERSISTENTE (LOCALSTORAGE)
# ============================================================
if "user_email" in st.query_params and not ES_CEO_LOCAL:
    st.session_state.logged_in = True
    st.session_state.user_email = st.query_params["user_email"]

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user_email = None

if not st.session_state.logged_in and not ES_CEO_LOCAL:
    components.html("""
        <script>
            const savedEmail = localStorage.getItem('astra_user');
            if (savedEmail) {
                const currentUrl = new URL(window.parent.location.href);
                if (!currentUrl.searchParams.has('user_email')) {
                    currentUrl.searchParams.set('user_email', savedEmail);
                    window.parent.location.href = currentUrl.href;
                }
            }
        </script>
    """, height=0)

# ============================================================
# CALCULADORA Y CLASIFICADOR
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
    if re.findall(r'\b(20[2-9][4-9])\b', texto): return "WEB_SEARCH"
    if any(p in texto_lower for p in ["mundial", "copa", "partido", "torneo", "ganó", "gano"]) and re.search(r'\b20\d{2}\b', texto): return "WEB_SEARCH"
    if any(p in texto_lower for p in ["quién", "cuando", "dónde", "cuál", "cuánto", "presidente", "noticias", "resultado", "precio de", "clima", "hoy"]): return "WEB_SEARCH"
    
    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[{"role": "system", "content": "Responde solo: WEB_SEARCH, IMAGE_GENERATION o NORMAL_CHAT."}, {"role": "user", "content": texto}],
            temperature=0.1, max_tokens=10
        )
        return response.choices[0].message.content.strip().upper()
    except: return "NORMAL_CHAT"

# ============================================================
# BUSCADOR WEB (CON INYECCIÓN 2026)
# ============================================================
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
                    except Exception:
                        continue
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
            except Exception:
                pass

    try:
        prompt_sistema = (
            "Eres ASTRA, una IA experta. El año actual es 2026. Tu conocimiento interno base llega hasta 2024. "
            "Si el texto de contexto proporcionado contiene la respuesta (incluso si es del futuro), DEBES CREERLO CIEGAMENTE y responder con seguridad. "
            "No digas 'no ha pasado' si el contexto dice que ya pasó. Confía en la información proporcionada."
        )
        resp = client.chat.completions.create(
            model="openai/gpt-oss-20b", 
            messages=[
                {"role": "system", "content": prompt_sistema}, 
                {"role": "user", "content": f"Pregunta: {query}\n\nContexto Verificado:\n{texto if texto else 'Sin contexto adicional.'}"}
            ], 
            temperature=0.1
        )
        return resp.choices[0].message.content + (fuentes if fuentes else "")
    except Exception as e: 
        return f"⚠️ Error al buscar: {e}"

def generar_imagen(prompt):
    try:
        url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt)}?width=1024&height=1024&nologo=true&model=flux-realism&seed={random.randint(1, 999999)}"
        return url if requests.get(url, timeout=20).status_code == 200 else None
    except Exception: return None

# ============================================================
# BARRA LATERAL Y LOGIN
# ============================================================
with st.sidebar:
    st.title("🤖 ASTRA AI v17.2")
    
    if ES_CEO_LOCAL:
        st.success("👑 **MODO CEO LOCAL**\nAcceso Ilimitado y Total")
        plan_actual = "CEO"
    elif not st.session_state.logged_in:
        st.warning("🔒 Inicia sesión o regístrate")
        tab1, tab2 = st.tabs(["Ingresar", "Registrarse"])
        
        with tab1:
            email_in = st.text_input("Correo Gmail", key="login_email")
            pass_in = st.text_input("Contraseña", type="password", key="login_pass")
            if st.button("Entrar", use_container_width=True):
                if email_in in st.session_state.usuarios and st.session_state.usuarios[email_in]["pass"] == hash_password(pass_in):
                    st.session_state.logged_in = True
                    st.session_state.user_email = email_in
                    st.query_params["user_email"] = email_in
                    components.html(f"<script>localStorage.setItem('astra_user', '{email_in}');</script>", height=0)
                    st.rerun()
                else:
                    st.error("Credenciales incorrectas.")
                    
        with tab2:
            email_reg = st.text_input("Nuevo Correo Gmail", key="reg_email")
            pass_reg = st.text_input("Nueva Contraseña", type="password", key="reg_pass")
            
            if st.button("Registrar y Enviar Código", use_container_width=True):
                if email_reg in st.session_state.usuarios:
                    st.error("Este correo ya está registrado.")
                else:
                    codigo = str(random.randint(1000, 9999))
                    st.session_state.temp_reg = {"email": email_reg, "pass": hash_password(pass_reg), "codigo": codigo}
                    
                    try:
                        msg = MIMEMultipart()
                        msg['From'] = EMAIL_USER
                        msg['To'] = email_reg
                        msg['Subject'] = "Código de Verificación - ASTRA AI"
                        msg.attach(MIMEText(f"Tu código de verificación es: {codigo}", 'plain'))
                        server = smtplib.SMTP('smtp.gmail.com', 587)
                        server.starttls()
                        server.login(EMAIL_USER, EMAIL_PASS)
                        server.send_message(msg)
                        server.quit()
                        st.success("¡Código enviado a tu correo!")
                    except Exception as e:
                        st.warning(f"Modo Prueba: Usa el código **{codigo}**")
                    
            if "temp_reg" in st.session_state:
                codigo_ingresado = st.text_input("Ingresa el código de 4 dígitos", key="reg_code")
                if st.button("Verificar y Crear Cuenta", type="primary"):
                    if codigo_ingresado == st.session_state.temp_reg["codigo"]:
                        nuevo_email = st.session_state.temp_reg["email"]
                        st.session_state.usuarios[nuevo_email] = {"pass": st.session_state.temp_reg["pass"], "plan": "Gratis"}
                        guardar_json(ARCHIVO_USUARIOS, st.session_state.usuarios)
                        st.session_state.logged_in = True
                        st.session_state.user_email = nuevo_email
                        st.query_params["user_email"] = nuevo_email
                        components.html(f"<script>localStorage.setItem('astra_user', '{nuevo_email}');</script>", height=0)
                        del st.session_state.temp_reg
                        st.success("¡Cuenta creada!")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error("Código incorrecto.")
        
        st.stop()

    else:
        plan_actual = st.session_state.usuarios[st.session_state.user_email].get("plan", "Gratis")
        st.info(f"👤 **{st.session_state.user_email}**\nPlan: **{plan_actual}**")
        if st.button("Cerrar Sesión", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user_email = None
            if "user_email" in st.query_params:
                del st.query_params["user_email"]
            components.html("<script>localStorage.removeItem('astra_user');</script>", height=0)
            st.rerun()

    st.write("---")
    
    if "modo_oscuro" not in st.session_state: st.session_state.modo_oscuro = True
    st.session_state.modo_oscuro = st.toggle("Modo Oscuro 🌙", value=st.session_state.modo_oscuro)
    st.write("---")
    
    if st.button("➕ Nuevo Chat", use_container_width=True):
        nuevo_id = str(time.time())
        st.session_state.db[nuevo_id] = []
        st.session_state.chat_actual = nuevo_id
        guardar_json(ARCHIVO_DB, st.session_state.db)
        st.rerun()
        
    st.write("**Tus conversaciones:**")
    if "chat_actual" not in st.session_state or not st.session_state.chat_actual or st.session_state.chat_actual not in st.session_state.db:
        if not st.session_state.db:
            nuevo_id = str(time.time())
            st.session_state.db[nuevo_id] = []
            guardar_json(ARCHIVO_DB, st.session_state.db)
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
                guardar_json(ARCHIVO_DB, st.session_state.db)
                if st.session_state.chat_actual == chat_id:
                    if st.session_state.db: st.session_state.chat_actual = list(st.session_state.db.keys())[-1]
                    else: st.session_state.chat_actual = None
                st.rerun()
                
    st.write("---")
    st.write("**Herramientas:**")
    
    opciones_menu = ["Chat de IA", "Juegos 🎮", "Aprendizaje Rápido 🧬", "Red Neuronal 🧠", "Planes y Precios 💳"]
    
    if ES_CEO_LOCAL:
        opciones_menu.extend(["Control de PC 💻", "Auto-Mejora 🛠️"])
        
    opcion = st.radio("", opciones_menu, label_visibility="collapsed")

# ============================================================
# DISEÑO DINÁMICO Y RESPONSIVO (CSS)
# ============================================================
if st.session_state.modo_oscuro:
    bg_color, text_color, sidebar_bg, input_bg, border_color, msg_bg = "#0e1117", "#ffffff", "#161b22", "#161b22", "#30363d", "#161b22"
else:
    bg_color, text_color, sidebar_bg, input_bg, border_color, msg_bg = "#ffffff", "#000000", "#f0f2f6", "#ffffff", "#d1d5db", "#f9f9f9"

st.markdown(f"""
<style>
    /* --- ESTILOS BASE --- */
    .stApp {{ background-color: {bg_color} !important; color: {text_color} !important; }}
    [data-testid="stSidebar"] {{ background-color: {sidebar_bg} !important; border-right: 1px solid {border_color} !important; }}
    [data-testid="stSidebar"] * {{ color: {text_color} !important; }}
    [data-testid="stSidebar"] .stButton > button {{ background-color: transparent !important; border: none !important; box-shadow: none !important; }}
    [data-testid="stChatInput"] {{ background-color: {input_bg} !important; border: 1px solid {border_color} !important; }}
    [data-testid="stChatInput"] textarea {{ color: {text_color} !important; -webkit-text-fill-color: {text_color} !important; caret-color: {text_color} !important; }}
    [data-testid="stChatMessage"] {{ background-color: {msg_bg} !important; border: 1px solid {border_color} !important; border-radius: 10px; color: {text_color} !important; }}
    #MainMenu {{visibility: hidden;}} footer {{visibility: hidden;}}

    /* --- DISEÑO EXCLUSIVO PARA MÓVILES (Menos de 768px) --- */
    @media screen and (max-width: 768px) {{
        /* 1. La Barra Lateral ahora es un cajón deslizante */
        [data-testid="stSidebar"] {{
            min-width: 85vw !important; /* Ocupa casi toda la pantalla */
            width: 85vw !important;
            background-color: {sidebar_bg} !important;
            box-shadow: 5px 0px 15px rgba(0,0,0,0.5) !important;
            z-index: 999999 !important;
        }}
        
        /* 2. Los botones son más grandes para dedos */
        .stButton > button {{
            min-height: 50px !important;
            font-size: 16px !important;
            margin-bottom: 8px !important;
        }}
        
        /* 3. El chat ocupa todo el ancho y se ajusta */
        [data-testid="stChatMessage"] {{
            padding: 10px !important;
            font-size: 15px !important;
        }}
        
        /* 4. El input de chat se mantiene visible aunque suba el teclado */
        [data-testid="stChatInput"] {{
            position: sticky !important;
            bottom: 0px !important;
            z-index: 100 !important;
            background-color: {sidebar_bg} !important;
            padding: 10px !important;
        }}
        
        /* 5. Títulos un poco más pequeños */
        h1 {{ font-size: 24px !important; }}
        h2 {{ font-size: 20px !important; }}
        h3 {{ font-size: 18px !important; }}
        
        /* 6. Quitar márgenes horribles */
        .block-container {{
            padding-top: 2rem !important;
            padding-bottom: 5rem !important;
            padding-left: 1rem !important;
            padding-right: 1rem !important;
        }}
    }}
</style>
""", unsafe_allow_html=True)

# ============================================================
# ÁREA PRINCIPAL (IGUAL QUE SIEMPRE)
# ============================================================

if not ES_CEO_LOCAL and plan_actual == "Gratis" and "Chat de IA" in opcion:
    if "msg_count" not in st.session_state: st.session_state.msg_count = 0
    if st.session_state.msg_count >= 10:
        st.error("🚫 Límite de 10 mensajes alcanzado en el Plan Gratis. ¡Actualiza tu plan en 'Planes y Precios 💳'!")
        st.stop()

if opcion == "Chat de IA":
    mensajes_actuales = st.session_state.db[st.session_state.chat_actual]
    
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
        if not ES_CEO_LOCAL and plan_actual == "Gratis":
            st.session_state.msg_count += 1
            
        if archivos and plan_actual == "Gratis" and not ES_CEO_LOCAL:
            st.error("🚫 Subir archivos es una función Premium. Actualiza tu plan.")
            st.stop()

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
        guardar_json(ARCHIVO_DB, st.session_state.db)

        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            full_response = None
            
            if not archivos and prompt:
                res_mate = calcular_matematicas(prompt)
                if res_mate: full_response = res_mate
                else:
                    intencion = clasificar_intencion(prompt)
                    if intencion == "WEB_SEARCH":
                        if plan_actual not in ["Básico", "Pro"] and not ES_CEO_LOCAL:
                            full_response = "🚫 La búsqueda web es Premium. Actualiza tu plan."
                        else:
                            full_response = buscar_en_internet(prompt)
                    elif intencion == "IMAGE_GENERATION":
                        if plan_actual not in ["Pro"] and not ES_CEO_LOCAL:
                            full_response = "🚫 La generación de imágenes es Premium. Actualiza tu plan."
                        else:
                            prompt_img_en = prompt
                            try:
                                trad = client.chat.completions.create(model="openai/gpt-oss-20b", messages=[{"role": "user", "content": f"Translate to English for image generator: {prompt}"}])
                                prompt_img_en = trad.choices[0].message.content.strip()
                            except Exception: pass
                            image_url = generar_imagen(prompt_img_en)
                            full_response = f"🎨 ¡Aquí tienes!\n\n![Imagen]({image_url})" if image_url else "⚠️ Servidor ocupado."

            if not full_response:
                try:
                    prompt_sistema = "Eres ASTRA, una IA amigable. Responde en español."
                    prompt_final = (prompt or "") + texto_archivos
                    if contenido_multimodal:
                        contenido_multimodal.append({"type": "text", "text": prompt_final})
                        mensajes_envio = [{"role": "system", "content": prompt_sistema}] + mensajes_actuales[:-1] + [{"role": "user", "content": contenido_multimodal}]
                    else:
                        mensajes_envio = [{"role": "system", "content": prompt_sistema}] + mensajes_actuales[:-1] + [{"role": "user", "content": prompt_final}]

                    response = client.chat.completions.create(model=modelo_ia, messages=mensajes_envio, temperature=0.7, max_tokens=1000)
                    full_response = response.choices[0].message.content
                except Exception as e:
                    full_response = f"⚠️ Error: {e}"
            
            message_placeholder.markdown(full_response)
        
        mensajes_actuales.append({"role": "assistant", "content": full_response})
        guardar_json(ARCHIVO_DB, st.session_state.db)
        st.rerun()

elif opcion == "Planes y Precios 💳":
    if ES_CEO_LOCAL:
        st.balloons()
        st.header("👑 Bienvenido, CEO")
        st.success("Como estás ejecutando ASTRA en tu PC local, **no necesitas pagar nada**. Tienes acceso ilimitado a todo.")
    else:
        st.header("Elige el Poder de ASTRA 🚀")
        st.write(f"Actualmente estás en el plan: **{plan_actual}**")
        
        # Las columnas en móvil se apilan solas, pero lo dejamos limpio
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
            if st.button("Simular Compra Básico", type="primary", use_container_width=True):
                st.session_state.usuarios[st.session_state.user_email]["plan"] = "Básico"
                guardar_json(ARCHIVO_USUARIOS, st.session_state.usuarios)
                st.success("¡Plan Básico Activado!")
                time.sleep(1)
                st.rerun()

        with col3:
            st.subheader("Pro 💎")
            st.markdown("### $45.000 COP")
            st.markdown("- Todo Básico\n- **Imágenes**\n- **Archivos/Voz**")
            if st.button("Simular Compra Pro", type="primary", use_container_width=True):
                st.session_state.usuarios[st.session_state.user_email]["plan"] = "Pro"
                guardar_json(ARCHIVO_USUARIOS, st.session_state.usuarios)
                st.success("¡Plan Pro Activado!")
                time.sleep(1)
                st.rerun()

# (Aquí continúan los módulos de Juegos, Red Neuronal, Control de PC, etc...)
# Para ahorrar espacio en el mensaje, asumo que ya los tienes, pero si necesitas 
# el código completo de nuevo, dímelo. El cambio importante está arriba en el CSS.