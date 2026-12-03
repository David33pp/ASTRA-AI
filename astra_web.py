# ============================================================
# 🌐 BUSCADOR WEB BLINDADO (v13.5 - Búsqueda por API de acción)
# ============================================================
def buscar_en_internet(query):
    texto_web = ""
    fuentes = ""
    
    # 🔧 1. Intentar Wikipedia usando su API de acción (más fiable)
    try:
        # Primero, buscar el título correcto del artículo
        search_url = f"https://es.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(query)}&format=json"
        search_res = requests.get(search_url, timeout=8).json()
        
        if search_res.get('query', {}).get('search'):
            titulo = search_res['query']['search'][0]['title']
            
            # Ahora, obtener el extracto de ese título
            extract_url = f"https://es.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&titles={urllib.parse.quote(titulo)}&format=json"
            extract_res = requests.get(extract_url, timeout=8).json()
            
            pages = extract_res.get('query', {}).get('pages', {})
            for page_id, page_data in pages.items():
                if 'extract' in page_data and page_data['extract']:
                    texto_web = page_data['extract']
                    fuentes = f"\n\n**Fuente:** Wikipedia ({titulo})"
                    break
    except Exception:
        pass

    # 🔧 2. Si Wikipedia falla, usar DuckDuckGo pero forzando sitios oficiales
    if not texto_web:
        try:
            # Construir una consulta que solo busque en FIFA o Wikipedia
            query_ddg = f"site:fifa.com OR site:wikipedia.org {query}"
            with DDGS() as ddgs:
                resultados = list(ddgs.text(query_ddg, max_results=3, region='es-es', safesearch='off'))
                if resultados:
                    for res in resultados:
                        texto_web += f"**{res['title']}**\n{res['body']}\n\n"
                    fuentes = "\n\n**Fuentes (Web):**\n" + "\n".join([f"- {r['title']}" for r in resultados])
        except Exception:
            pass

    # 🔧 3. Si aún no hay nada, buscar en DuckDuckGo normal pero filtrar por palabras clave
    if not texto_web:
        try:
            with DDGS() as ddgs:
                resultados = list(ddgs.text(query, max_results=6, region='es-es', safesearch='off'))
                palabras_clave = ["mundial", "copa", "fútbol", "ganador", "campeón", "campeon", "final", "penales", "argentina", "españa"]
                for res in resultados:
                    titulo_lower = res['title'].lower()
                    body_lower = res['body'].lower()
                    if any(p in titulo_lower or p in body_lower for p in palabras_clave):
                        texto_web += f"**{res['title']}**\n{res['body']}\n\n"
                if texto_web:
                    fuentes = "\n\n**Fuentes (Web):**\n" + "\n".join([f"- {r['title']}" for r in resultados if any(p in r['title'].lower() or p in r['body'].lower() for p in palabras_clave)])
        except Exception:
            pass

    # 4. Si definitivamente no hay resultados, avisar
    if not texto_web:
        texto_web = "No se encontraron resultados actualizados en la web."

    # 5. Pedirle al modelo que responda basándose en los resultados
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