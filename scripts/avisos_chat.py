"""Aviso diario del chat secreto (lo ejecuta GitHub Actions todos los días a las 10:00 a. m. de Colombia).

Revisa los 8 chats en Firestore y, a quien tenga mensajes SIN LEER que lleguen después de su último aviso,
le envía UN correo con la plantilla de EmailJS reutilizada del sorteo. El correo nunca dice quién escribió.

Datos privados (se guardan como Secrets del repositorio, nunca en el código):
  FIREBASE_SERVICE_ACCOUNT  contenido del archivo JSON de la cuenta de servicio de Firebase
  EMAILJS_PRIVATE_KEY       Private Key de EmailJS (Account > General)
  PAREJAS_CHAT              JSON {"quien regala": "a quien le regala", ...}

⚠️ Los registros de GitHub Actions son públicos: este script NUNCA imprime nombres, correos ni parejas.

Modos (variable MODO):
  real    avisa a la familia (es el que usa la tarea programada)
  prueba  envía un solo correo al organizador con cuántas personas tienen mensajes sin leer,
          y no marca a nadie como avisado
"""
import datetime
import json
import os
import sys

import firebase_admin
import requests
from firebase_admin import credentials, firestore

# Valores públicos: son los mismos de index.html
EMAILJS_PUBLIC_KEY = "7QYQQLtJAtbll1gS8"
EMAILJS_SERVICE_ID = "service_8ds6axn"
EMAILJS_TEMPLATE_AVISO = "template_6p3w9ov"   # la plantilla del sorteo, reutilizada para los avisos
ENLACE = "https://mmantilla258.github.io/santa-secret/"
ORGANIZADOR = "Alejandro"
CORREOS_FIJOS = {"Alejandro": "mmantilla258@gmail.com"}   # igual que CORREOS_FIJOS en index.html

COLOMBIA = datetime.timezone(datetime.timedelta(hours=-5))
ULTIMO_DIA_AVISOS = datetime.date(2026, 12, 21)   # el chat cierra el 20 de diciembre a las 11:59 p. m.
NUNCA = datetime.datetime(2000, 1, 1, tzinfo=datetime.timezone.utc)


def secreto(nombre):
    valor = os.environ.get(nombre, "").strip()
    if not valor:
        sys.exit(f"Falta el Secret {nombre} en GitHub (Settings > Secrets and variables > Actions).")
    return valor


def hora(documento, campo):
    """Fecha guardada en un documento, o NUNCA si no existe."""
    if not documento.exists:
        return NUNCA
    return documento.to_dict().get(campo) or NUNCA


def enviar_correo(clave_privada, para, nombre):
    respuesta = requests.post(
        "https://api.emailjs.com/api/v1.0/email/send",
        json={
            "service_id": EMAILJS_SERVICE_ID,
            "template_id": EMAILJS_TEMPLATE_AVISO,
            "user_id": EMAILJS_PUBLIC_KEY,
            "accessToken": clave_privada,
            "template_params": {"to_email": para, "to_name": nombre, "enlace": ENLACE},
        },
        timeout=30,
    )
    return respuesta.status_code == 200, respuesta.status_code


def main():
    modo = os.environ.get("MODO", "prueba").strip() or "prueba"
    hoy = datetime.datetime.now(COLOMBIA).date()
    if modo == "real" and hoy > ULTIMO_DIA_AVISOS:
        print("El chat ya cerró: no se envían más avisos.")
        return

    parejas = json.loads(secreto("PAREJAS_CHAT"))          # quien regala -> a quien le regala
    santa_de = {recibe: regala for regala, recibe in parejas.items()}
    clave_emailjs = secreto("EMAILJS_PRIVATE_KEY")
    cuenta = credentials.Certificate(json.loads(secreto("FIREBASE_SERVICE_ACCOUNT")))
    firebase_admin.initialize_app(cuenta)
    db = firestore.client()

    # 1) Quién tiene mensajes sin leer, y desde cuándo (el más reciente)
    sin_leer = {}   # nombre -> fecha del mensaje sin leer más reciente
    for receptor in parejas.values():
        chat = db.collection("chats").document(receptor)
        leido_amigo = hora(chat.collection("estado").document("amigo").get(), "leidoHasta")
        leido_santa = hora(chat.collection("estado").document("santa").get(), "leidoHasta")
        for mensaje in chat.collection("mensajes").stream():
            datos = mensaje.to_dict()
            fecha = datos.get("fecha")
            if not fecha:
                continue
            if datos.get("de") == "santa" and fecha > leido_amigo:
                destinatario = receptor                    # su Santa le escribió
            elif datos.get("de") == "amigo" and fecha > leido_santa:
                destinatario = santa_de[receptor]          # su amigo secreto le respondió
            else:
                continue
            sin_leer[destinatario] = max(sin_leer.get(destinatario, NUNCA), fecha)

    # 2) Solo se avisa si hay mensajes sin leer más nuevos que el último aviso (no se repite lo mismo cada día)
    avisos = db.collection("avisos")   # sin reglas para la página: solo este script lo lee y escribe
    por_avisar = [n for n, fecha in sin_leer.items() if fecha > hora(avisos.document(n).get(), "ultimo")]
    print(f"Personas con mensajes sin leer: {len(sin_leer)}. Para avisar hoy: {len(por_avisar)}.")

    if modo != "real":
        ok, codigo = enviar_correo(clave_emailjs, CORREOS_FIJOS[ORGANIZADOR],
                                   f"PRUEBA - hoy se avisaría a {len(por_avisar)} persona(s)")
        print("Correo de prueba enviado al organizador." if ok else f"Falló el correo de prueba (código {codigo}).")
        sys.exit(0 if ok else 1)

    # 3) Enviar los avisos
    enviados, fallidos = 0, 0
    for nombre in por_avisar:
        correo = CORREOS_FIJOS.get(nombre)
        if not correo:
            doc_correo = db.collection("correos").document(nombre).get()
            correo = doc_correo.to_dict().get("correo") if doc_correo.exists else ""
        if not correo:
            fallidos += 1
            continue
        ok, codigo = enviar_correo(clave_emailjs, correo, nombre)
        if ok:
            enviados += 1
            avisos.document(nombre).set({"ultimo": firestore.SERVER_TIMESTAMP})
        else:
            fallidos += 1
            print(f"Un correo falló (código {codigo}).")
    print(f"Avisos enviados: {enviados}. Fallidos: {fallidos}.")
    sys.exit(1 if fallidos else 0)


if __name__ == "__main__":
    main()
