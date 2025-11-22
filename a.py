#!/usr/bin/env python3
import subprocess
import re
import sys
import datetime
import signal
import os
import time
from pynput import keyboard

# Variable global
current_process = None

def get_resolution():
    try:
        output = subprocess.check_output("xdpyinfo | grep dimensions", shell=True).decode("utf-8")
        match = re.search(r"(\d+x\d+)", output)
        if match: return match.group(1)
        else: return "1920x1080"
    except: return "1920x1080"

def get_audio_monitor():
    try:
        sink = subprocess.check_output("pactl get-default-sink", shell=True).decode("utf-8").strip()
        return f"{sink}.monitor"
    except:
        print("[!] Audio default.")
        return "default"

def start_recording():
    global current_process
    
    res = get_resolution()
    audio_source = get_audio_monitor()
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"Flow_N100_GPU_{timestamp}.mkv"

    print("="*60)
    print(f" PERFIL: INTEL N100 (ACELERACIÓN GPU - DRIVER iHD)")
    print(f" VIDEO: {res}")
    print(f" AUDIO: {audio_source}")
    print("="*60)
    print("🔴 GRABANDO... (Ctrl+Space para detener)")
    
    try: subprocess.run(['notify-send', '-t', '1000', '🔴 Grabando GPU'])
    except: pass

    # CONFIGURAMOS EL ENTORNO PARA FORZAR EL DRIVER NUEVO
    my_env = os.environ.copy()
    my_env["LIBVA_DRIVER_NAME"] = "iHD"  # <--- ESTO SOLUCIONA TU ERROR

    cmd = [
        "ffmpeg",
        "-y",
        # Inicializar dispositivo VAAPI
        "-vaapi_device", "/dev/dri/renderD128",
        
        "-f", "x11grab",
        "-thread_queue_size", "4096",
        "-video_size", res,
        "-framerate", "30", 
        "-i", ":0.0",
        
        "-f", "pulse",
        "-thread_queue_size", "4096",
        "-i", audio_source,
        
        # Filtros para subir a la GPU
        "-vf", "format=nv12,hwupload",
        
        # Codificador por Hardware
        "-c:v", "h264_vaapi",
        "-qp", "26", # Calidad constante (26 está bien)
        
        # Audio
        "-c:a", "libopus",
        "-b:a", "192k",
        "-vbr", "on",
        
        filename
    ]

    try:
        # Pasamos 'env=my_env' para que FFmpeg lea la variable del driver
        current_process = subprocess.Popen(cmd, env=my_env, start_new_session=True)
    except Exception as e:
        print(f"[!] Error FFmpeg: {e}")
        current_process = None

def stop_recording():
    global current_process
    if current_process:
        print("\n[!] Deteniendo...")
        try:
            current_process.send_signal(signal.SIGINT)
            current_process.wait()
            print("✅ Guardado.")
            try: subprocess.run(['notify-send', '-t', '1000', '✅ Guardado'])
            except: pass
        except:
            current_process.kill()
        current_process = None

def on_activate():
    if current_process is None: start_recording()
    else: stop_recording()

if __name__ == "__main__":
    print("--- GRABADOR INTEL N100 (GPU iHD) ---")
    print("Presiona [Ctrl + c] para empezar.")
    
    with keyboard.GlobalHotKeys({'<ctrl>+c': on_activate}) as h:
        h.join()
