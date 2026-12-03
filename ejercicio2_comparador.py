"""
Ejercicio 2: Asistente de Programación con Streamlit
App web que envía un prompt a 3 APIs especializadas en código
y muestra las respuestas con formato de programación.
"""

import os
import time
import importlib

# Cargar el SDK de Groq dinámicamente para que el analizador no marque la
# importación cuando la dependencia aún no está instalada.
try:
    Groq = importlib.import_module("groq").Groq
except (ImportError, AttributeError):
    Groq = None

# Cargar Streamlit dinámicamente para evitar advertencias del analizador cuando
# la dependencia todavía no está instalada en el entorno seleccionado.
try:
    st = importlib.import_module("streamlit")
except ImportError as exc:
    raise ImportError(
        "Falta instalar Streamlit. Ejecuta: pip install streamlit"
    ) from exc

# Cargar dotenv de forma opcional para que la aplicación pueda iniciar aunque
# python-dotenv no esté instalado.
try:
    load_dotenv = importlib.import_module("dotenv").load_dotenv
except (ImportError, AttributeError):
    def load_dotenv(*args, **kwargs):
        return False

# El SDK de OpenAI también se utiliza para OpenRouter y Mistral.
# Se importa dinámicamente para que la aplicación pueda iniciar aunque aún
# no esté instalada esa dependencia.
try:
    OpenAI = importlib.import_module("openai").OpenAI
except (ImportError, AttributeError):
    OpenAI = None

# Cargar las API keys desde el archivo .env
load_dotenv()

# Configurar la página de Streamlit
st.set_page_config(
    page_title="Asistente de Programación IA",
    page_icon="💻",
    layout="wide"
)

# ==========================================
# 1. INICIALIZACIÓN DE LA MEMORIA (SESSION STATE)
# ==========================================
if "resultados" not in st.session_state:
    st.session_state.resultados = {}

# Título de la app
st.title("💻 Asistente de Programación con IA")
st.markdown(
    "Envía tu solicitud de desarrollo a 3 modelos especializados en código "
    "y compara las soluciones en tiempo real"
)

# Barra lateral con controles
st.sidebar.header("⚙️ Configuración")

# ---- EXPLICACIÓN DE STREAMLIT ----
with st.sidebar.expander("📖 ¿Qué es Streamlit?", expanded=False):
    st.markdown("""
    **Streamlit** es un framework de Python que permite crear aplicaciones web interactivas 
    sin necesidad de saber HTML, CSS ni JavaScript. Todo se escribe en Python puro.
    
    **Cómo funciona:**
    1. Escribes tu código Python
    2. Streamlit lo convierte automáticamente en una app web
    3. Se ejecuta en tu navegador (localhost:8501)
    
    **Ventajas:**
    - Solo necesitas Python
    - Se instala con `pip install streamlit`
    - Se ejecuta con `streamlit run archivo.py`
    - Se actualiza en tiempo real al guardar
    - Es gratis y de código abierto
    - Perfecto para prototipos y demos de IA
    """)

# ---- GUÍA DE LA BARRA SUPERIOR DE STREAMLIT ----
with st.sidebar.expander("🎛️ Guía de la barra superior de Streamlit", expanded=False):
    st.markdown("""
    **La barra superior de Streamlit tiene estos botones (en inglés):**
    
    **🔄 Rerun (R)** - *Reejecutar*
    - Recarga toda la aplicación desde cero
    - Atajo de teclado: Presiona la tecla **R**
    
    **🔄 Auto rerun** - *Reejecutar automáticamente*
    - La app se recarga sola cada vez que guardas cambios en el código
    
    **🧹 Clear cache (C)** - *Limpiar caché*
    - Borra datos almacenados. Atajo: tecla **C**
    
    **🖨️ Print** - *Imprimir*
    - Abre el diálogo de impresión del navegador
    
    **🎥 Record screen** - *Grabar pantalla*
    - Graba un video de lo que estás haciendo en la app
    
    **🚀 Deploy** - *Desplegar/Publicar*
    - Opciones para publicar tu app en internet (Streamlit Community Cloud, Hugging Face, etc.)
    """)

# ==========================================
# NUEVAS PESTAÑAS DE CONTEXTO AGREGADAS
# ==========================================

# ---- GUÍA DE TEMPERATURAS ----
with st.sidebar.expander("🌡️ Guía de Temperaturas y Sugerencias", expanded=False):
    st.markdown("""
    La **temperatura** controla el nivel de aleatoriedad y creatividad del modelo al generar texto.
    
    - **0.0 - 0.2 (Muy Baja)**: 
      - *Comportamiento*: Respuestas altamente precisas, deterministas y predecibles.
      - *Sugerencia de uso*: Generación de código, corrección de bugs, extracción de datos, matemáticas o cualquier tarea que requiera exactitud absoluta.
    
    - **0.3 - 0.5 (Baja-Media)**: 
      - *Comportamiento*: Balance entre precisión y fluidez natural.
      - *Sugerencia de uso*: Refactorización de código, explicaciones técnicas, documentación y asistencia general de programación.
    
    - **0.6 - 0.8 (Media-Alta)**: 
      - *Comportamiento*: Mayor diversidad en las respuestas, más "creativo".
      - *Sugerencia de uso*: Lluvia de ideas para nombres de variables, generación de casos de prueba (test cases) variados, o redacción creativa.
    
    - **0.9 - 1.0+ (Muy Alta)**: 
      - *Comportamiento*: Respuestas muy diversas e impredecibles. Alto riesgo de "alucinaciones" (inventar datos).
      - *Sugerencia de uso*: Ideación de proyectos, escritura de poesía, o cuando necesitas soluciones completamente fuera de lo convencional.
    
    💡 **Regla de oro para código**: Mantén la temperatura entre **0.1 y 0.3** para evitar que el modelo invente funciones o librerías que no existen.
    """)

# ---- GUÍA DE TOKENS ----
with st.sidebar.expander("📊 Guía de Límites de Tokens y Sugerencias", expanded=False):
    st.markdown("""
    Un **token** es la unidad básica de texto que procesa la IA. En español, 1 token equivale aproximadamente a **0.75 palabras**.
    
    El parámetro `Max Tokens` establece el **límite absoluto** de longitud de la respuesta. Si el modelo necesita más espacio del permitido, el código se cortará abruptamente.
    
    - **~500 tokens** (≈ 375 palabras): 
      - *Sugerencia*: Funciones cortas, scripts simples, respuestas rápidas o correcciones de un solo bloque de código.
    
    - **~1000 - 1500 tokens** (≈ 750 - 1100 palabras): 
      - *Sugerencia*: Clases medianas, endpoints de API completos, explicaciones detalladas con ejemplos.
    
    - **~2000 - 3000 tokens** (≈ 1500 - 2200 palabras): 
      - *Sugerencia*: Archivos completos, algoritmos complejos con comentarios extensos, o tutoriales paso a paso.
    
    - **~4000 tokens** (≈ 3000+ palabras): 
      - *Sugerencia*: Estructuras de proyectos completas, boilerplate de aplicaciones, o documentación técnica extensa.
    
    ⚠️ **Advertencia**: Solicitar el máximo de tokens (4000) en cada consulta hará que las respuestas tarden más en generarse y consuman más recursos. Úsalo solo cuando esperes una respuesta verdaderamente larga.
    """)

# ==========================================
# FIN DE NUEVAS PESTAÑAS
# ==========================================

st.sidebar.markdown("---")

# ---- TEMPERATURA ----
st.sidebar.markdown("### 🌡️ Temperatura")
temperature = st.sidebar.slider(
    "Temperatura", 0.0, 1.0, 0.2, 0.1,
    help="Valores bajos (0.1-0.3) dan respuestas más exactas, ideales para código."
)

# ---- MAX TOKENS ----
st.sidebar.markdown("### 📊 Tokens Máximos")
max_tokens = st.sidebar.slider(
    "Tokens Máximos", 500, 4000, 2000, 100,
    help="Define la cantidad máxima de texto. 2000-4000 es ideal para código completo."
)

st.sidebar.markdown("---")

# ---- TIPO DE SOLUCIÓN ----
st.sidebar.markdown("### 🎯 Tipo de Solución")

suggestions = {
    "🌐 Desarrollo Web (Frontend/Backend)": "Crea una landing page responsive con HTML, CSS y JavaScript que tenga un formulario de contacto con validación",
    "🔧 API REST / Backend": "Crea una API REST en Python con FastAPI que gestione usuarios (CRUD) con autenticación JWT y documentación automática",
    "🗄️ Base de Datos / SQL": "Diseña un esquema de base de datos para un sistema de e-commerce con usuarios, productos, pedidos y relaciones",
    "📊 Ciencia de Datos / ML": "Escribe un script en Python que cargue un CSV, limpie los datos faltantes y entrene un modelo de clasificación con scikit-learn",
    "📱 App Móvil": "Crea un componente de lista en React Native que muestre productos con imágenes, precios y botón de agregar al carrito",
    "🐛 Depuración de Código": "Tengo este código [pegar código] y me da este error [pegar error]. ¿Cómo lo arreglo con manejo de excepciones?",
    "📝 Explicación de Conceptos": "Explica cómo funciona el patrón de diseño MVC con un ejemplo práctico completo en Python",
    "🏗️ Arquitectura de Software": "Diseña la arquitectura de microservicios para una plataforma de streaming de video, incluyendo comunicación entre servicios",
    "✨ Otro": "Escribe una función en Python que..."
}

system_prompts = {
    "🌐 Desarrollo Web (Frontend/Backend)": "Eres un desarrollador frontend/backend senior con 15 años de experiencia. Proporciona código limpio, responsive, accesible y siguiendo las mejores prácticas.",
    "🔧 API REST / Backend": "Eres un desarrollador backend senior con 15 años de experiencia creando APIs RESTful robustas. Proporciona código con validación, manejo de errores y documentación clara.",
    "🗄️ Base de Datos / SQL": "Eres un DBA senior con 15 años de experiencia. Proporciona esquemas normalizados, queries eficientes y explicaciones claras.",
    "📊 Ciencia de Datos / ML": "Eres un científico de datos senior. Proporciona código limpio con pandas, numpy, scikit-learn y explicaciones de los pasos.",
    "📱 App Móvil": "Eres un desarrollador móvil senior. Proporciona código optimizado, responsive y siguiendo las guías de diseño de cada plataforma.",
    "🐛 Depuración de Código": "Eres un experto en depuración. Analiza el código cuidadosamente, identifica la causa raíz y proporciona soluciones con manejo de errores robusto.",
    "📝 Explicación de Conceptos": "Eres un educador técnico senior. Usa analogías, ejemplos prácticos y diagramas cuando sea necesario para facilitar la comprensión.",
    "🏗️ Arquitectura de Software": "Eres un arquitecto de software senior. Proporciona diagramas, justificaciones de decisiones técnicas y considera escalabilidad y seguridad.",
    "✨ Otro": ""
}

task_type = st.sidebar.selectbox(
    "Selecciona el tipo de desarrollo",
    list(suggestions.keys()),
    help="Cada categoría tiene un System Prompt especializado."
)

st.sidebar.markdown("---")

# Inicializar session_state para el prompt
if "prompt_suggestion" not in st.session_state:
    st.session_state.prompt_suggestion = ""

st.markdown("### 📝 Describe tu solicitud de desarrollo:")

if st.button("💡 Usar sugerencia", use_container_width=False):
    st.session_state.prompt_suggestion = suggestions[task_type]

user_prompt = st.text_area(
    "Prompt",
    value=st.session_state.prompt_suggestion,
    height=150,
    placeholder=suggestions[task_type],
    help="Sé específico: indica lenguaje, framework, requisitos y contexto."
)

# ---- INPUT PARA SYSTEM PROMPT PERSONALIZADO ----
custom_system_prompt = None
if task_type == "✨ Otro":
    st.markdown("### 🎨 System Prompt Personalizado")
    custom_system_prompt = st.text_area(
        "System Prompt",
        height=100,
        placeholder="Ej: Eres un experto en ciberseguridad con 15 años de experiencia...",
        help="Define el rol y expertise del modelo."
    )

# ==========================================
# 2. LÓGICA DE EJECUCIÓN (Solo al hacer clic en el botón)
# ==========================================
if st.button("🚀 Solicitar Solución a las 3 APIs", type="primary", use_container_width=True):

    if not user_prompt.strip():
        st.warning("⚠️ Por favor describe tu solicitud")
    else:
        # Determinar el system prompt
        if task_type == "✨ Otro" and custom_system_prompt and custom_system_prompt.strip():
            system_prompt = custom_system_prompt
        else:
            system_prompt = system_prompts.get(task_type, "Eres un desarrollador de software senior con 15 años de experiencia.")

        # Limpiar resultados anteriores antes de generar nuevos
        st.session_state.resultados = {}
        st.info("⏳ Consultando a los modelos, por favor espera...")

        # --- 1. OPENROUTER ---
        try:
            if OpenAI is None:
                raise ImportError("Falta instalar 'openai'. Ejecuta: pip install openai")
            start_time = time.time()
            client = OpenAI(api_key=os.getenv("OPENROUTER_API_KEY"), base_url="https://openrouter.ai/api/v1")
            response = client.chat.completions.create(
                model="cohere/north-mini-code:free",
                messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                temperature=temperature, max_tokens=max_tokens
            )
            st.session_state.resultados["openrouter"] = {
                "answer": response.choices[0].message.content,
                "tokens": response.usage.total_tokens,
                "elapsed": time.time() - start_time,
                "error": None
            }
        except Exception as e:
            st.session_state.resultados["openrouter"] = {"error": str(e)}

        # --- 2. MISTRAL ---
        try:
            if OpenAI is None:
                raise ImportError("Falta instalar 'openai'. Ejecuta: pip install openai")
            start_time = time.time()
            client = OpenAI(api_key=os.getenv("MISTRAL_API_KEY"), base_url="https://api.mistral.ai/v1")
            response = client.chat.completions.create(
                model="codestral-latest",
                messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                temperature=temperature, max_tokens=max_tokens
            )
            st.session_state.resultados["mistral"] = {
                "answer": response.choices[0].message.content,
                "tokens": response.usage.total_tokens,
                "elapsed": time.time() - start_time,
                "error": None
            }
        except Exception as e:
            st.session_state.resultados["mistral"] = {"error": str(e)}

        # --- 3. GROQ ---
        try:
            if Groq is None:
                raise ImportError("Falta instalar 'groq'. Ejecuta: pip install groq")
            start_time = time.time()
            client = Groq(api_key=os.getenv("GROQ_API_KEY"))
            response = client.chat.completions.create(
                model="qwen/qwen3.8-27b",
                messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                temperature=temperature, max_tokens=max_tokens
            )
            st.session_state.resultados["groq"] = {
                "answer": response.choices[0].message.content,
                "tokens": response.usage.total_tokens,
                "elapsed": time.time() - start_time,
                "error": None
            }
        except Exception as e:
            st.session_state.resultados["groq"] = {"error": str(e)}
            
        st.success("✅ ¡Respuestas generadas y guardadas exitosamente!")

# ==========================================
# 3. LÓGICA DE VISUALIZACIÓN (Persistente, fuera del botón)
# ==========================================
if st.session_state.resultados:
    
    # --- Selector de Diseño de Vista ---
    st.markdown("### 📐 Diseño de visualización de respuestas")
    view_layout = st.radio(
        "Selecciona cómo quieres ver las respuestas:",
        ["Lado a lado (3 columnas)", "Apilado (Ancho completo, ideal para código)"],
        horizontal=True,
        help="El modo 'Apilado' muestra cada respuesta en todo el ancho de la pantalla, haciendo las ventanas de código mucho más grandes y legibles."
    )
    st.markdown("---")

    # --- Función de visualización con Expander (lee desde la memoria) ---
    def display_response(model_name, key):
        st.markdown(f"#### {model_name}")
        data = st.session_state.resultados.get(key)
        
        if not data:
            return
            
        if data.get("error"):
            st.error(f"❌ Error: {data['error']}")
            return

        st.success(f"✅ {data['elapsed']:.2f}s | {data['tokens']} tokens")
        
        # EL EXPANDER PERMITE CONTRAER/EXPANDIR LA VENTANA RECTANGULARMENTE
        with st.expander("🔍 Expandir / Contraer respuesta", expanded=True):
            answer = data["answer"]
            if "```" in answer:
                parts = answer.split("```")
                for i, part in enumerate(parts):
                    if i % 2 == 0:
                        if part.strip():
                            st.markdown(part)
                    else:
                        lines = part.split("\n", 1)
                        lang = lines[0].strip() if lines else ""
                        code = lines[1] if len(lines) > 1 else part
                        st.code(code, language=lang if lang else "python")
            else:
                st.markdown(answer)

    # --- Renderizado según el diseño elegido ---
    if view_layout == "Lado a lado (3 columnas)":
        col1, col2, col3 = st.columns(3)
        with col1:
            display_response("🌐 OpenRouter (Cohere North Mini Code)", "openrouter")
        with col2:
            display_response("🧠 Mistral AI (Codestral)", "mistral")
        with col3:
            display_response("⚡ Groq (qwen/qwen3.8-27b)", "groq")
    else:
        # Modo apilado: ocupa todo el ancho disponible
        display_response("🌐 OpenRouter (Cohere North Mini Code)", "openrouter")
        st.divider()
        display_response("🧠 Mistral AI (Codestral)", "mistral")
        st.divider()
        display_response("⚡ Groq (qwen/qwen3.8-27b)", "groq")

# Footer de la app
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #888;'>
        <p>💡 <strong>Consejos para mejores resultados:</strong></p>
        <p>Sé específico con el lenguaje, framework y requisitos | Temperatura baja (0.1-0.3) para código preciso</p>
        <p>Desarrollado con IA Generativa - OpenRouter, Mistral AI y Groq</p>
    </div>
    """,
    unsafe_allow_html=True
)