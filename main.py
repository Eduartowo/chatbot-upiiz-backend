import json
import unicodedata
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
from fastapi.middleware.cors import CORSMiddleware

# Inicializamos la aplicación
app = FastAPI(
    title="Chatbot UPIIZ API",
    description="Backend para el sistema de recomendación vocacional"
)
# ==========================================
# 2. CONFIGURACIÓN DE CORS (El Cadenero)
# ==========================================
app.add_middleware(
    CORSMiddleware,

    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


with open("base_conocimiento.json", "r", encoding="utf-8") as file:
    base_conocimiento = json.load(file)

with open("base_conocimiento.json", "r", encoding="utf-8") as file:
    base_conocimiento = json.load(file)

# ==========================================
# MODELOS DE DATOS (Las "Interfaces" para Angular)
# ==========================================
class MensajePregunta(BaseModel):
    texto: str

class RespuestaTest(BaseModel):
    idPregunta: str
    inciso: str

class TestCompleto(BaseModel):
    respuestas: List[RespuestaTest]

# ==========================================
# ENDPOINT 1: NLP BÁSICO (Preguntas Frecuentes)
# ==========================================
@app.post("/api/chat")
def responder_faq(mensaje: MensajePregunta):
    # Limpiamos el texto: minúsculas y sin acentos usando unicodedata
    texto_limpio = unicodedata.normalize('NFKD', mensaje.texto.lower()).encode('ASCII', 'ignore').decode('utf-8')

    mejor_intencion = None
    max_coincidencias = 0

    # Aplicamos la sumatoria de coincidencias de palabras clave
    for faq in base_conocimiento["preguntas_frecuentes"]:
        coincidencias = 0
        for palabra in faq["palabras_clave"]:
            if palabra in texto_limpio:
                coincidencias += 1

        if coincidencias > max_coincidencias:
            max_coincidencias = coincidencias
            mejor_intencion = faq

    # Evaluamos los resultados
    if max_coincidencias == 0 or not mejor_intencion:
        return {"respuesta": "No te entendí bien. ¿Me lo puedes preguntar de otra forma, o prefieres que iniciemos el test vocacional?"}

    return {"respuesta": mejor_intencion["respuesta_bot"]}

# ==========================================
# ENDPOINT 3: MANDAR LAS PREGUNTAS AL FRONTEND
# ==========================================
@app.get("/api/preguntas")
def obtener_preguntas():
    return base_conocimiento["preguntas_perfil"]
# ==========================================
# ENDPOINT 2: MOTOR DE REGLAS (Test Vocacional)
# ==========================================

@app.post("/api/evaluar")
def evaluar_perfil(test: TestCompleto):
    # Tablero inicial
    puntajes = {
        "Inteligencia Artificial": 0,
        "Sistemas Computacionales": 0,
        "Mecatrónica": 0,
        "Ambiental": 0,
        "Alimentos": 0,
        "Metalúrgica": 0
    }

    alerta_redireccion = None

    # Iteramos sobre las respuestas del aspirante
    for respuesta in test.respuestas:
        # Buscamos la pregunta en el JSON
        pregunta = next((p for p in base_conocimiento["preguntas_perfil"] if p["id"] == respuesta.idPregunta), None)

        if pregunta:
            # Buscamos la opción seleccionada
            opcion_elegida = next((o for o in pregunta["opciones"] if o["inciso"] == respuesta.inciso), None)

            if opcion_elegida:
                # REGLA MATEMÁTICA: Sumamos los pesos
                for carrera, peso in opcion_elegida["pesos"].items():
                    if carrera in puntajes:
                        puntajes[carrera] += peso

                # REGLAS DURAS: Verificamos saltos excluyentes
                if opcion_elegida.get("redireccion_inmediata"):
                    alerta_redireccion = f"El aspirante mostró una inclinación excluyente hacia: {opcion_elegida['redireccion_inmediata']}"

    # Retornamos el diagnóstico final
    return {
        "puntajesFinales": puntajes,
        "observacionCritica": alerta_redireccion or "Perfil evaluado sin desvíos abruptos."
    }