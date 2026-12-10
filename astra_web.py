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
from pypdf import PdfReader
import numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from duckduckgo_search import DDGS
import subprocess

# ============================================================
# 👑 DETECCIÓN DE MODO CEO (Local Windows vs Nube)
# ============================================================
ES_CEO_LOCAL = (os.name == 'nt')

# Intentar importar pyautogui (solo funcionará en local)
try:
    import pyautogui
except ImportError:
    pyautogui = None

# ============================================================
# 🔐 SISTEMA DE SEGURIDAD PARA LA CLAVE
# ============================================================
try:
    API_KEY = st.secrets["GROQ_API_KEY"]
except:
    API_KEY = "PEGA_TU_CLAVE_AQUI" # 👈 VUELVE A PONER TU API KEY AQUÍ

client = Groq(api_key=API_KEY)

st.set_page_config(page_title="ASTRA AI", page_icon="🤖", layout="wide", initial_sidebar_state="expanded")

# ---------- SISTEMA DE GUARDADO MULTI-CHAT ----------
ARCHIVO_DB = "chats_db.json"

def cargar_db():
    if os.path.exists(ARCHIVO_DB):
        try:
            with open(ARCHIVO_DB, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}
    return {}

def guardar_db(db):
    with open(ARCHIVO_DB, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=4)

if "db" not in st.session_state:
    st.session_state.db = cargar_db()

# ============================================================
# 🧮 CALCULADORA SEGURA E INTELIGENTE
# ============================================================
def calcular_matematicas(texto):
    if not re.search(r'\d', texto): return None
    txt = texto.lower()
    txt = txt.replace("dividido por", " / ").replace("dividido entre", " / ").replace("dividido", " / ")
    txt = txt.replace("multiplicado por", " * ").replace("por", " * ")
    txt = txt.replace("más", " + ").replace("sumado a", " + ")
    txt = txt.replace("menos", " - ").replace("restado a", " - ")
    patron = r'([\d\.\s\+\-\*\/\(\)\^]+)'
    coincidencias = re.findall(patron, txt)
    for expr in coincidencias:
        expr = expr.strip()
        if re.search(r'[\+\-\*\/\^]', expr) and re.search(r'\d', expr):
            try:
                expr_eval = expr.replace('^', '**')
                resultado = eval(expr_eval, {"__builtins__": None}, {})
                if isinstance(resultado, float): resultado = round(resultado, 4)
                return f"🧮 **[Calculadora interna]** La expresión es `{expr}`. El resultado exacto es **{resultado}**."
            except Exception:
                pass
    return None

# ============================================================
# 🧠 CLASIFICADOR DE INTENCIONES
# ============================================================
def clasificar_intencion(texto):
    texto_lower = texto.lower()
    años = re.findall(r'\b(20[2-9][4-9])\b', texto)
    if años: return "WEB_SEARCH"

    deportes = ["mundial", "copa", "final", "campeón", "campeon", "ganó", "gano", "partido", "torneo"]
    if any(p in texto_lower for p in deportes) and re.search(r'\b20\d{2}\b', texto):
        return "WEB_SEARCH"

    palabras_clave_web = ["quién", "quien", "cuándo", "cuando", "dónde", "donde", "cuál", "cual", 
                          "cuánto", "cuanto", "presidente", "noticias", "resultado", 
                          "capital de", "precio de", "clima", "hoy", "ayer"]
    if any(palabra in texto_lower for palabra in palabras_clave_web):
        return "WEB_SEARCH"

    prompt_sistema = """Eres un clasificador de intenciones. Lee el mensaje del usuario y clasifícalo en UNA de estas categorías:
    - WEB_SEARCH: Si el usuario pregunta por eventos actuales, noticias, datos en tiempo real, personajes famosos, deportes, o pide explícitamente buscar en internet.
    - IMAGE_GENERATION: Si el usuario pide dibujar, crear una imagen, foto, ilustración, o pintar algo.
    - NORMAL_CHAT: Cualquier otra pregunta, saludo, código, o conversación general.
    Responde ÚNICAMENTE con la palabra de la categoría. Sin explicaciones. No uses puntos ni comillas."""
    
    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {"role": "system", "content": prompt_sistema},
                {"role": "user", "content": texto}
            ],
            temperature=0.1, max_tokens=10
        )
        intencion = response.choices[0].message.content.strip().upper()
        if "WEB_SEARCH" in intencion: return "WEB_SEARCH"
        if "IMAGE_GENERATION" in intencion: return "IMAGE_GENERATION"
        return "NORMAL_CHAT"
    except:
        return "NORMAL_CHAT"

# ============================================================
# 🌐 BUSCADOR WEB BLINDADO
# ============================================================
def buscar_en_internet(query):
    texto_web = ""
    fuentes = ""
    
    try:
        search_url = f"https://es.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(query)}&format=json"
        search_res = requests.get(search_url, timeout=8).json()
        
        if search_res.get('query', {}).get('search'):
            titulo = search_res['query']['search'][0]['title']
            extract_url = f"https://es.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&titles={urllib.parse.quote(titulo)}&format=json"
            extract_res = requests.get(extract_url, timeout=8).json()
            
            pages = extract_res.get('query', {}).get('pages', {})
            for page_id, page_data in pages.items():
                if 'extract' in page_data and page_data['extract']:
                    texto_web = page_data['extract'][:2000]
                    fuentes = f"\n\n**Fuente:** Wikipedia ({titulo})"
                    break
    except Exception:
        pass

    if not texto_web:
        try:
            query_ddg = f"site:fifa.com OR site:wikipedia.org {query}"
            with DDGS() as ddgs:
                resultados = list(ddgs.text(query_ddg, max_results=3, region='es-es', safesearch='off'))
                if resultados:
                    for res in resultados:
                        texto_web += f"**{res['title']}**\n{res['body']}\n\n"
                    fuentes = "\n\n**Fuentes (Web):**\n" + "\n".join([f"- {r['title']}" for r in resultados])
        except Exception:
            pass

    if not texto_web:
        try:
            with DDGS() as ddgs:
                resultados = list(ddgs.text(query, max_results=6, region='es-es', safesearch='off'))
                palabras_clave = ["mundial", "copa", "fútbol", "ganador", "campeón", "campeon", "final", "penales", "argentina", "españa"]
                for res in resultados:
                    if any(p in res['title'].lower() or p in res['body'].lower() for p in palabras_clave):
                        texto_web += f"**{res['title']}**\n{res['body']}\n\n"
                if texto_web:
                    fuentes = "\n\n**Fuentes (Web):**\n(Resultados filtrados de internet)"
        except Exception:
            pass

    if not texto_web:
        texto_web = "No se encontraron resultados actualizados en la web."

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {"role": "system", "content": "Eres ASTRA. Responde en español de forma clara y directa. DEBES basarte **exclusivamente** en los resultados de búsqueda proporcionados. Si los resultados contienen la respuesta, úsala sin dudar. Si no hay resultados, indica que no tienes información actualizada. NO inventes datos de tu conocimiento interno si contradicen los resultados de la búsqueda."},
                {"role": "user", "content": f"Pregunta: {query}\n\nResultados de búsqueda:\n{texto_web}"}
            ],
            temperature=0.1, max_tokens=800
        )
        return response.choices[0].message.content + fuentes
    except Exception as e:
        return f"⚠️ Error al procesar la información: {e}"

# ============================================================
# 🎨 GENERADOR DE IMÁGENES
# ============================================================
def generar_imagen(prompt):
    try:
        prompt_codificado = urllib.parse.quote(prompt)
        semilla = random.randint(1, 999999)
        image_url = f"https://image.pollinations.ai/prompt/{prompt_codificado}?width=1024&height=1024&nologo=true&model=flux-realism&seed={semilla}&enhance=true"
        for _ in range(3):
            respuesta = requests.get(image_url, timeout=30)
            if respuesta.status_code == 200: return image_url
            time.sleep(3)
        return None
    except Exception:
        return None

# ============================================================
# BARRA LATERAL
# ============================================================
with st.sidebar:
    st.title("🤖 ASTRA AI v15.0")
    
    # 👑 Insignia de CEO
    if ES_CEO_LOCAL:
        st.success("👑 **MODO CEO ACTIVADO**\nAcceso Total e Ilimitado")
    else:
        st.info("🌐 **MODO WEB**\nPlan Gratuito (Prueba)")
        
    st.write("---")

    if "modo_oscuro" not in st.session_state: st.session_state.modo_oscuro = True
    st.session_state.modo_oscuro = st.toggle("Modo Oscuro 🌙", value=st.session_state.modo_oscuro)
    st.write("---")
    
    if st.button("➕ Nuevo Chat", use_container_width=True):
        nuevo_id = str(time.time())
        st.session_state.db[nuevo_id] = []
        st.session_state.chat_actual = nuevo_id
        guardar_db(st.session_state.db)
        st.rerun()
        
    st.write("**Tus conversaciones:**")
    
    if "chat_actual" not in st.session_state or not st.session_state.chat_actual or st.session_state.chat_actual not in st.session_state.db:
        if not st.session_state.db:
            nuevo_id = str(time.time())
            st.session_state.db[nuevo_id] = []
            guardar_db(st.session_state.db)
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
            if st.button("🗑️", key=f"del_{chat_id}", use_container_width=True, help="Eliminar chat"):
                del st.session_state.db[chat_id]
                guardar_db(st.session_state.db)
                if st.session_state.chat_actual == chat_id:
                    if st.session_state.db: st.session_state.chat_actual = list(st.session_state.db.keys())[-1]
                    else: st.session_state.chat_actual = None
                st.rerun()
                
    st.write("---")
    st.write("**Herramientas:**")
    
    # Menú dinámico (CEO tiene todo, Web tiene restricciones)
    if ES_CEO_LOCAL:
        opciones_menu = ["Chat de IA", "Juegos 🎮", "Aprendizaje Rápido 🧬", "Red Neuronal 🧠", "Control de PC 💻", "Planes y Precios 💳", "Auto-Mejora 🛠️"]
    else:
        opciones_menu = ["Chat de IA", "Juegos 🎮", "Aprendizaje Rápido 🧬", "Red Neuronal 🧠", "Planes y Precios 💳"]
    opcion = st.radio("", opciones_menu, label_visibility="collapsed")

# ============================================================
# DISEÑO DINÁMICO (CSS)
# ============================================================
if st.session_state.modo_oscuro:
    bg_color, text_color, sidebar_bg, input_bg, border_color, msg_bg = "#0e1117", "#ffffff", "#161b22", "#161b22", "#30363d", "#161b22"
else:
    bg_color, text_color, sidebar_bg, input_bg, border_color, msg_bg = "#ffffff", "#000000", "#f0f2f6", "#ffffff", "#d1d5db", "#f9f9f9"

st.markdown(f"""
<style>
    .stApp {{ background-color: {bg_color} !important; color: {text_color} !important; }}
    [data-testid="stSidebar"] {{ background-color: {sidebar_bg} !important; border-right: 1px solid {border_color} !important; }}
    [data-testid="stSidebar"] * {{ color: {text_color} !important; }}
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] .stButton > button {{
        background-color: transparent !important; border: none !important; box-shadow: none !important;
    }}
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] .stButton > button p {{ font-size: 20px; }}
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] .stButton > button:hover {{
        background-color: {border_color} !important; border-radius: 5px;
    }}
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] .stButton > button:hover p {{ color: #ff4b4b !important; }}
    [data-testid="stChatInput"] {{ background-color: {input_bg} !important; border: 1px solid {border_color} !important; }}
    [data-testid="stChatInput"] div {{ background-color: {input_bg} !important; }}
    [data-testid="stChatInput"] textarea {{ color: {text_color} !important; -webkit-text-fill-color: {text_color} !important; caret-color: {text_color} !important; }}
    [data-testid="stChatInput"] textarea::placeholder {{ color: gray !important; -webkit-text-fill-color: gray !important; }}
    [data-testid="stChatMessage"] {{ background-color: {msg_bg} !important; border: 1px solid {border_color} !important; border-radius: 10px; color: {text_color} !important; }}
    [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] {{ display: block !important; visibility: visible !important; color: {text_color} !important; background-color: {sidebar_bg} !important; }}
    #MainMenu {{visibility: hidden;}} footer {{visibility: hidden;}}
</style>
""", unsafe_allow_html=True)

# ============================================================
# ÁREA PRINCIPAL
# ============================================================

if opcion == "Chat de IA":
    mensajes_actuales = st.session_state.db[st.session_state.chat_actual]
    
    for idx, message in enumerate(mensajes_actuales):
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant" and message["content"]:
                if st.button("🔊 Escuchar", key=f"tts_{idx}"):
                    texto_seguro = json.dumps(message["content"])
                    js_code = f"""
                    <script>
                        var msg = new SpeechSynthesisUtterance({texto_seguro});
                        msg.lang = 'es-ES';
                        window.speechSynthesis.cancel();
                        window.speechSynthesis.speak(msg);
                    </script>
                    """
                    components.html(js_code, height=0)

    audio_value = st.audio_input("O dale clic al micrófono para hablarle a ASTRA")
    prompt_audio = None
    if audio_value:
        audio_hash = hash(audio_value.getvalue())
        if st.session_state.get("last_audio_hash") != audio_hash:
            st.session_state.last_audio_hash = audio_hash
            with st.spinner("Escuchando tu voz..."):
                try:
                    transcription = client.audio.transcriptions.create(
                        file=("audio.wav", audio_value.read()), model="whisper-large-v3", language="es", response_format="text"
                    )
                    prompt_audio = transcription
                except Exception as e:
                    st.error(f"⚠️ Error de conexión con la IA de voz: {e}")

    chat_data = st.chat_input("Escribe o adjunta un archivo a ASTRA...", accept_file=True, file_type=["png", "jpg", "jpeg", "pdf", "txt", "csv", "wav", "mp3", "mp4"])
    prompt = None
    archivos = []
    if chat_data:
        prompt = chat_data.text
        archivos = chat_data.files
    elif prompt_audio:
        prompt = prompt_audio

    if prompt or archivos:
        modelo_ia = "openai/gpt-oss-20b"
        contenido_multimodal = []
        texto_archivos = ""

        if archivos:
            for archivo in archivos:
                if archivo.type.startswith("image/"):
                    modelo_ia = "llama-3.2-11b-vision-preview"
                    base64_image = base64.b64encode(archivo.getvalue()).decode('utf-8')
                    contenido_multimodal.append({"type": "image_url", "image_url": {"url": f"data:{archivo.type};base64,{base64_image}"}})
                    prompt = (prompt or "") + f"\n[El usuario ha adjuntado una imagen: {archivo.name}]"
                elif archivo.type == "application/pdf":
                    reader = PdfReader(io.BytesIO(archivo.getvalue()))
                    texto_pdf = "\n".join([page.extract_text() for page in reader.pages])
                    texto_archivos += f"\n\n[Contenido del PDF '{archivo.name}']:\n{texto_pdf}"
                elif archivo.type.startswith("audio/"):
                    with st.spinner("Escuchando el audio adjunto..."):
                        transcripcion = client.audio.transcriptions.create(
                            file=(archivo.name, archivo.getvalue()), model="whisper-large-v3", language="es", response_format="text"
                        )
                        texto_archivos += f"\n\n[Transcripción del audio '{archivo.name}']:\n{transcripcion}"
                elif archivo.type.startswith("video/"):
                    texto_archivos += f"\n\n[El usuario adjuntó un video '{archivo.name}'. Nota: No puedo ver videos, pero sí imágenes, textos o audios]."
                else:
                    try:
                        texto_archivos += f"\n\n[Contenido del archivo '{archivo.name}']:\n{archivo.getvalue().decode('utf-8')}"
                    except:
                        texto_archivos += f"\n\n[El archivo '{archivo.name}' no pudo ser leído]"

        with st.chat_message("user"):
            st.markdown(prompt if prompt else "*(Archivo adjunto)*")
            if archivos:
                st.caption(f"📎 {len(archivos)} archivo(s) adjunto(s): {', '.join([a.name for a in archivos])}")
        
        texto_para_historial = (prompt or "") + (f" (Adjuntos: {', '.join([a.name for a in archivos])})" if archivos else "")
        mensajes_actuales.append({"role": "user", "content": texto_para_historial})
        guardar_db(st.session_state.db)

        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            full_response = None
            
            if not archivos and prompt:
                res_mate = calcular_matematicas(prompt)
                if res_mate:
                    full_response = res_mate
                else:
                    with st.spinner("Analizando intención..."):
                        intencion = clasificar_intencion(prompt)
                    
                    if intencion == "WEB_SEARCH":
                        with st.spinner("Buscando en fuentes oficiales..."):
                            full_response = buscar_en_internet(prompt)
                    elif intencion == "IMAGE_GENERATION":
                        with st.spinner("Pintando tu imagen... (tarda 5-10s)"):
                            try:
                                trad = client.chat.completions.create(
                                    model="openai/gpt-oss-20b",
                                    messages=[{"role": "user", "content": f"Translate this to English for an image generator, just output the translation, nothing else: {prompt}"}],
                                    temperature=0.1
                                )
                                prompt_img_en = trad.choices[0].message.content.strip()
                            except:
                                prompt_img_en = prompt

                            image_url = generar_imagen(prompt_img_en)
                            if image_url:
                                full_response = f"🎨 ¡Aquí tienes lo que pediste!\n\n![Imagen generada]({image_url})"
                            else:
                                full_response = "⚠️ El servidor de imágenes está ocupado. Intenta de nuevo en unos segundos."

            if full_response:
                message_placeholder.markdown(full_response)
            else:
                try:
                    prompt_final = (prompt or "") + texto_archivos
                    if contenido_multimodal:
                        contenido_multimodal.append({"type": "text", "text": prompt_final})
                        mensajes_envio = [{"role": "system", "content": "Eres ASTRA, una IA amigable. Responde en español."}] + mensajes_actuales[:-1] + [{"role": "user", "content": contenido_multimodal}]
                    else:
                        mensajes_envio = [{"role": "system", "content": "Eres ASTRA, una IA amigable. Responde en español."}] + mensajes_actuales[:-1] + [{"role": "user", "content": prompt_final}]

                    response = client.chat.completions.create(
                        model=modelo_ia,
                        messages=mensajes_envio,
                        temperature=0.7, max_tokens=1000
                    )
                    full_response = response.choices[0].message.content
                except Exception as e:
                    full_response = f"⚠️ Error de conexión con el cerebro: {e}"
                message_placeholder.markdown(full_response)
        
        mensajes_actuales.append({"role": "assistant", "content": full_response})
        guardar_db(st.session_state.db)
        st.rerun()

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
    elif VAC not in st.session_state.tablero: st.info("¡Es un empate!")
    else: st.write("Turno de las X (Tú)")
    if st.button("Reiniciar Juego"):
        st.session_state.tablero = [VAC] * 9
        st.session_state.ganador = None
        st.rerun()

elif opcion == "Aprendizaje Rápido 🧬":
    st.header("Aprendizaje por Refuerzo (Q-Learning) 🤖🎮")
    st.write("""
    Aquí ASTRA **no tiene reglas programadas**. Aprenderá a resolver el **Laberinto** por ensayo y error.
    - 🧍 Ella empieza arriba a la izquierda.
    - 🎯 Tiene que llegar abajo a la derecha.
    - 🕳️ Hay un hoyo en el medio. Si cae, pierde.
    """)

    grid_size = 5
    start = 0
    goal = 24
    trap = 12 

    alpha = 0.1      
    gamma = 0.9      
    epsilon = 0.1    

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

    if st.button("🧠 Entrenar a ASTRA (Rápido)", use_container_width=True):
        with st.spinner("ASTRA está jugando miles de partidas para aprender..."):
            q_table = st.session_state.q_table
            for episode in range(1000):
                state = start
                done = False
                while not done:
                    if random.uniform(0, 1) < epsilon:
                        action = random.randint(0, 3)
                    else:
                        action = np.argmax(q_table[state])
                    
                    next_state = get_next_state(state, action)
                    reward = get_reward(next_state)
                    
                    q_table[state, action] = q_table[state, action] + alpha * (reward + gamma * np.max(q_table[next_state]) - q_table[state, action])
                    
                    state = next_state
                    
                    if state == goal or state == trap:
                        done = True
            
            st.session_state.q_table = q_table
            st.session_state.entrenado = True
            
            state = start
            path = [state]
            for _ in range(20): 
                action = np.argmax(q_table[state])
                state = get_next_state(state, action)
                path.append(state)
                if state == goal or state == trap:
                    break
            st.session_state.ruta_optima = path
            st.success("¡Entrenamiento completado! ASTRA ya sabe cómo resolverlo.")
            st.rerun()

    if st.session_state.entrenado:
        st.write("---")
        st.subheader("🗺️ Así ve el laberinto (Mapa):")
        
        grid_html = ""
        for i in range(grid_size * grid_size):
            if i == start: grid_html += "🧍"
            elif i == goal: grid_html += "🎯"
            elif i == trap: grid_html += "🕳️"
            elif i in st.session_state.ruta_optima and i != start and i != goal: grid_html += "👣"
            else: grid_html += "⬜"
            
            if (i + 1) % grid_size == 0: grid_html += "\n"
            
        st.text(grid_html)

        st.write("---")
        st.subheader("🤖 Demostración: ASTRA jugando con lo que aprendió")
        if st.button("▶️ Ver a ASTRA jugar", use_container_width=True):
            placeholder = st.empty()
            estado_actual = start
            for paso in st.session_state.ruta_optima:
                grid_animado = ""
                for i in range(grid_size * grid_size):
                    if i == paso: grid_animado += "🤖"
                    elif i == goal: grid_animado += "🎯"
                    elif i == trap: grid_animado += "🕳️"
                    else: grid_animado += "⬜"
                    if (i + 1) % grid_size == 0: grid_animado += "\n"
                
                placeholder.text(grid_animado)
                time.sleep(0.5)
            
            if st.session_state.ruta_optima[-1] == goal:
                placeholder.text(grid_animado)
                st.success("¡ASTRA llegó a la meta usando su propia inteligencia! 🎉")
            else:
                placeholder.text(grid_animado)
                st.error("ASTRA cayó en la trampa. ¡Necesita más entrenamiento! 🕳️")

elif opcion == "Red Neuronal 🧠":
    st.header("Red Neuronal desde Cero")
    class Dense:
        def __init__(self, nin, nout):
            self.W = np.random.randn(nin,nout)*np.sqrt(2.0/nin); self.b = np.zeros(nout)
        def forward(self, x): self.x = x; return x@self.W + self.b
        def backward(self, g, lr):
            dW = self.x.T@g; db = g.sum(0); self.W -= lr*dW; self.b -= lr*db; return g@self.W.T
    class ReLU:
        def forward(self, x): self.m = x>0; return x*self.m
        def backward(self, g, lr): return g*self.m
    class SoftmaxCE:
        def forward(self, z, y):
            z = z - z.max(1, keepdims=True); e = np.exp(z)
            self.p = e/e.sum(1, keepdims=True); return -np.log(self.p[np.arange(len(y)), y]+1e-9).mean()
        def backward(self, y):
            g = self.p.copy(); g[np.arange(len(y)), y] -= 1; return g/len(y)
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
    if st.button("1. Entrenar Red Neuronal (Tarda 15s)"):
        with st.spinner("Entrenando..."):
            d = load_digits(); X = d.data/16.0; y = d.target
            Xtr,Xte,ytr,yte = train_test_split(X, y, test_size=0.2, random_state=42)
            net = MLP([64,128,64,10]); lr = 0.1
            for _ in range(20):
                p = np.random.permutation(len(Xtr)); Xs, ys = Xtr[p], ytr[p]
                for i in range(0, len(Xs), 32):
                    net.forward(Xs[i:i+32], ys[i:i+32]); net.backward(ys[i:i+32], lr)
            acc = (net.forward(Xte).argmax(1) == yte).mean()
            st.session_state.net = net; st.session_state.Xte = Xte; st.session_state.yte = yte
            st.success(f"¡Entrenada! Precisión: {acc*100:.1f}%")
    if st.session_state.net is not None:
        if st.button("2. Clasificar un número al azar"):
            i = random.randrange(len(st.session_state.Xte)); img = st.session_state.Xte[i].reshape(8,8)
            chars = " .:+#"; dibujo = "".join("".join(chars[min(int(v*4.99), 4)] for v in row) + "\n" for row in img)
            pred = int(st.session_state.net.forward(st.session_state.Xte[i:i+1]).argmax(1)[0]); real = int(st.session_state.yte[i])
            st.code(dibujo, language="text")
            if pred == real: st.success(f"Predije **{pred}** (Real era **{real}**) ✅")
            else: st.error(f"Predije **{pred}** (Real era **{real}**) ❌")

# ============================================================
# NUEVO MÓDULO: PLANES Y PRECIOS (SaaS)
# ============================================================
elif opcion == "Planes y Precios 💳":
    if ES_CEO_LOCAL:
        st.balloons() # ¡Fiesta de globos para el CEO!
        st.header("👑 Bienvenido, CEO")
        st.success("Como estás ejecutando ASTRA en tu PC local, **no necesitas pagar nada**. Tienes acceso ilimitado a todas las funciones, presentes y futuras.")
        st.write("Esta página solo es visible para los usuarios de la web que quieren comprar tus planes.")
    else:
        st.header("Elige el Poder de ASTRA 🚀")
        st.write("Desbloquea todo el potencial de tu Inteligencia Artificial con nuestros planes diseñados para ti.")
        
        st.write("---")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.subheader("Gratis 🌱")
            st.markdown("### $0 COP")
            st.write("Para probar el poder de ASTRA.")
            st.markdown("- Chat básico (10 msgs/día)\n- Calculadora\n- Juegos")
            st.button("Empezar Gratis", use_container_width=True, key="btn_free")
            
        with col2:
            st.subheader("Básico 🚀")
            st.markdown("### $15.000 COP")
            st.write("Para estudiantes y curiosos.")
            st.markdown("- Chat Ilimitado\n- Búsqueda Web\n- Red Neuronal\n- Historia completa")
            if st.button("Comprar Básico", type="primary", use_container_width=True, key="btn_basic"):
                st.info("💳 Integración de pagos en camino...")

        with col3:
            st.subheader("Pro 💎")
            st.markdown("### $45.000 COP")
            st.write("El poder completo de la IA.")
            st.markdown("- Todo el plan Básico\n- **Generación de imágenes**\n- **Lectura de PDFs**\n- **Entrada de voz**")
            if st.button("Comprar Pro", type="primary", use_container_width=True, key="btn_pro"):
                st.info("💳 Integración de pagos en camino...")

        with col4:
            st.subheader("CEO Ultra 👑")
            st.markdown("### $100.000 COP")
            st.write("Para verdaderos jefes.")
            st.markdown("- Todo el plan Pro\n- **Control de PC** (Local)\n- **Auto-Mejora**\n- Acceso VIP al código fuente")
            if st.button("Comprar Ultra", type="primary", use_container_width=True, key="btn_ultra"):
                st.info("💳 Integración de pagos en camino...")

        st.write("---")
        
        st.subheader("❓ Preguntas Frecuentes")
        with st.expander("¿Cómo puedo pagar?"):
            st.write("Muy pronto integraremos pasarelas de pago colombianas como **Wompi** (Bancolombia), **MercadoPago** o **Nequi** para que pagues fácil y seguro.")
        with st.expander("¿Qué pasa si no pago?"):
            st.write("Tu cuenta vuelve automáticamente al Plan Gratis. No pierdes tus chats, solo pierdes acceso a las funciones premium hasta que vuelvas a pagar.")

# ============================================================
# MÓDULO 4: CONTROL DE PC 💻
# ============================================================
elif opcion == "Control de PC 💻":
    if os.name != 'nt':
        st.error("Acceso denegado. El control de hardware solo funciona en la PC local del creador (Windows).")
    elif pyautogui is None:
        st.error("⚠️ Falta instalar la librería. Abre tu CMD y escribe: `pip install pyautogui`")
    else:
        st.header("Interfaz de Control de Hardware 💻🤖")
        st.write("Dale una orden a ASTRA. Ella escribirá el código para controlar el ratón, el teclado o abrir programas.")
        st.warning("⚠️ **Precaución:** ASTRA moverá tu ratón real. Revisa siempre el código antes de darle a 'Ejecutar'.")

        if "control_historial" not in st.session_state:
            st.session_state.control_historial = []

        for msg in st.session_state.control_historial:
            with st.chat_message(msg["role"]):
                if msg["role"] == "assistant" and "```python" in msg["content"]:
                    codigo_mostrar = msg["content"].split("```python")[1].split("```")[0].strip()
                    st.markdown("He generado este plan de acción:")
                    st.code(codigo_mostrar, language="python")
                else:
                    st.markdown(msg["content"])

        if prompt := st.chat_input("Ej: Abre el bloc de notas y escribe 'Hola mundo'"):
            with st.chat_message("user"):
                st.markdown(prompt)
            st.session_state.control_historial.append({"role": "user", "content": prompt})

            with st.chat_message("assistant"):
                with st.spinner("ASTRA calculando movimientos a velocidad luz..."):
                    prompt_sistema = """Eres un robot de ejecución. Tu ÚNICO trabajo es escribir código Python.
                    NO des explicaciones, NO des instrucciones, NO uses tablas ni texto extra.
                    Usa `os.system('calc.exe')` para abrir la calculadora.
                    Usa `os.system('notepad.exe')` para abrir el bloc de notas.
                    Usa `os.system('start chrome')` para abrir Chrome.
                    Usa `pyautogui.write('texto', interval=0.05)` para escribir.
                    Usa `pyautogui.moveTo(x, y, duration=0.5)` para mover el ratón.
                    
                    REGLAS ESTRICTAS:
                    1. Devuelve ÚNICAMENTE el código.
                    2. No uses bloques markdown (```python).
                    3. Asume que `pyautogui`, `os` y `time` ya están importados.
                    4. **CRÍTICO**: Si vas a escribir texto, PRIMERO abre el programa, luego pon `time.sleep(3)` para que el usuario pueda hacer clic en la ventana, y SOLO ENTONCES escribe.
                    5. **CRÍTICO**: Si el usuario ya tiene el programa abierto, solo enfócate en escribir o mover el ratón.
                    """
                    
                    try:
                        response = client.chat.completions.create(
                            model="openai/gpt-oss-20b",
                            messages=[
                                {"role": "system", "content": prompt_sistema},
                                {"role": "user", "content": prompt}
                            ],
                            temperature=0.1, max_tokens=300
                        )
                        codigo_generado = response.choices[0].message.content.strip().replace("```python", "").replace("```", "")
                        
                        st.markdown("He preparado este código para ejecutarlo en tu PC:")
                        st.code(codigo_generado, language="python")
                        
                        st.session_state.codigo_pc_pendiente = codigo_generado
                        st.session_state.control_historial.append({"role": "assistant", "content": f"```python\n{codigo_generado}\n```"})
                        
                    except Exception as e:
                        st.error(f"Error generando el plan: {e}")

        if "codigo_pc_pendiente" in st.session_state and st.session_state.codigo_pc_pendiente:
            st.write("---")
            col1, col2 = st.columns(2)
            with col1:
                if st.button("🚀 EJECUTAR EN MI PC", type="primary", use_container_width=True):
                    try:
                        pyautogui.FAILSAFE = True # Botón de pánico: mueve el ratón a la esquina superior izquierda para detener
                        contexto = {"pyautogui": pyautogui, "os": os, "time": time, "subprocess": subprocess}
                        exec(st.session_state.codigo_pc_pendiente, contexto)
                        st.success("✅ ¡Orden ejecutada! Mira tu pantalla.")
                        st.session_state.control_historial.append({"role": "assistant", "content": "✅ He ejecutado la orden en tu hardware."})
                        del st.session_state.codigo_pc_pendiente
                        time.sleep(2)
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ Error al ejecutar en el sistema: {e}")
            with col2:
                if st.button("❌ Cancelar", use_container_width=True):
                    del st.session_state.codigo_pc_pendiente
                    st.session_state.control_historial.append({"role": "assistant", "content": "❌ Orden cancelada por el CEO."})
                    st.rerun()

# ============================================================
# MÓDULO 5: AUTO-MEJORA
# ============================================================
elif opcion == "Auto-Mejora 🛠️":
    if os.name != 'nt':
        st.error("Acceso denegado. Función exclusiva del creador.")
    else:
        st.header("Laboratorio de Auto-Mejora 🧬")
        st.write("Pídele a ASTRA que modifique su propio código. El sistema verificará que no haya errores antes de guardarlo.")
        
        if os.path.exists("astra_web_backup.py"):
            if st.button("🔄 Restaurar desde Backup (Si algo sale mal)", type="secondary"):
                shutil.copy("astra_web_backup.py", "astra_web.py")
                st.success("¡Código restaurado a la versión anterior! Reiniciando...")
                time.sleep(2)
                st.rerun()
        
        st.write("---")

        def validar_codigo(codigo):
            try:
                ast.parse(codigo)
                return True, ""
            except SyntaxError as e:
                return False, f"Error en línea {e.lineno}: {e.msg}"

        if "auto_historial" not in st.session_state:
            st.session_state.auto_historial = []

        for msg in st.session_state.auto_historial:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        if prompt := st.chat_input("Ej: Agrega un botón para tirar un dado..."):
            with st.chat_message("user"):
                st.markdown(prompt)
            st.session_state.auto_historial.append({"role": "user", "content": prompt})

            with st.chat_message("assistant"):
                with st.spinner("ASTRA está reescribiendo su propio ADN (código)..."):
                    with open("astra_web.py", "r", encoding="utf-8") as f:
                        codigo_actual = f.read()
                    
                    prompt_sistema = """Eres un programador experto en Python y Streamlit.
                    El usuario te pedirá modificaciones para su app.
                    DEBES devolver el CÓDIGO COMPLETO Y ACTUALIZADO del archivo.
                    NO omitas partes del código con comentarios como "# ... resto del código ...".
                    Escribe TODO el archivo desde la primera línea hasta la última.
                    Usa bloques de código Markdown (```python ... ```)."""
                    
                    mensajes_ia = [{"role": "system", "content": prompt_sistema}]
                    mensajes_ia.extend(st.session_state.auto_historial)
                    mensajes_ia.append({"role": "system", "content": f"Aquí está el código actual:\n\n{codigo_actual}"})
                    
                    try:
                        response = client.chat.completions.create(
                            model="openai/gpt-oss-20b",
                            messages=mensajes_ia,
                            temperature=0.1, max_tokens=8192 
                        )
                        respuesta_ia = response.choices[0].message.content
                        
                        codigo_nuevo = respuesta_ia.replace("```python", "").replace("```", "").strip()
                        
                        es_valido, error_msg = validar_codigo(codigo_nuevo)
                        
                        if es_valido:
                            st.success("✅ El código nuevo es sintácticamente perfecto.")
                            st.session_state.codigo_pendiente = codigo_nuevo
                            st.session_state.auto_historial.append({"role": "assistant", "content": "He generado una actualización de mi código. ¡El botón para aplicarla está justo debajo!"})
                            st.rerun()
                        else:
                            st.error(f"❌ ASTRA cometió un error de sintaxis: {error_msg}. No se ha guardado nada.")
                            st.write("Código rechazado (borrador):")
                            st.code(codigo_nuevo, language="python")
                            st.session_state.auto_historial.append({"role": "assistant", "content": f"❌ Cometí un error de sintaxis en la línea {error_msg}. He fallado."})
                            
                    except Exception as e:
                        st.error(f"⚠️ Error de conexión o de longitud: {e}")

        if "codigo_pendiente" in st.session_state and st.session_state.codigo_pendiente:
            with st.container():
                st.write("---")
                st.warning("⚠️ ASTRA ha generado una actualización de su código. ¿Deseas aplicarla?")
                if st.button("🚀 APLICAR CAMBIOS Y REINICIAR ASTRA 🚀", type="primary", use_container_width=True):
                    shutil.copy("astra_web.py", "astra_web_backup.py")
                    with open("astra_web.py", "w", encoding="utf-8") as f:
                        f.write(st.session_state.codigo_pendiente)
                    st.success("¡Código inyectado con éxito! Reiniciando en 2 segundos...")
                    del st.session_state.codigo_pendiente
                    st.session_state.auto_historial = []
                    time.sleep(2)
                    st.rerun()