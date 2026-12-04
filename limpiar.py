"""
Limpiador de Android por USB.

Usa ADB (Android Debug Bridge). Requiere:
  - Depuracion USB activada en el telefono.
  - El telefono conectado por cable y la autorizacion aceptada en su pantalla.

No borra fotos, videos, documentos ni contactos. Las apps de terceros que
desactivas se pueden volver a activar (ver mensaje al final de cada accion).
"""

import os
import shutil
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

ADB_FALLBACK = os.path.expandvars(
    r"%LOCALAPPDATA%\Microsoft\WinGet\Packages"
    r"\Google.PlatformTools_Microsoft.Winget.Source_8wekyb3d8bbwe"
    r"\platform-tools\adb.exe"
)
ADB = shutil.which("adb") or ADB_FALLBACK


def adb(*args):
    r = subprocess.run([ADB, *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return (r.stdout + r.stderr).strip()


def shell(cmd):
    return adb("shell", cmd)


def dispositivo_listo():
    lineas = adb("devices").splitlines()
    estados = [l.split()[1] for l in lineas
               if l.strip() and not l.startswith(("*", "List of")) and len(l.split()) >= 2]
    if not estados:
        return False, "No se detecta ningun telefono. Revisa el cable y la depuracion USB."
    if "unauthorized" in estados:
        return False, "Acepta la autorizacion de depuracion USB en la pantalla del telefono."
    if "device" in estados:
        return True, ""
    return False, f"Estado no valido del dispositivo: {estados}"


def espacio_libre_mb():
    """Devuelve el espacio libre de /data en MB, o None si no se pudo leer."""
    salida = shell("df -k /data")
    for linea in salida.splitlines()[1:]:
        partes = linea.split()
        if len(partes) >= 4 and partes[3].isdigit():
            return int(partes[3]) // 1024
    return None


def mostrar_estado():
    fabricante = shell("getprop ro.product.manufacturer")
    modelo = shell("getprop ro.product.model")
    android = shell("getprop ro.build.version.release")
    print(f"\nTelefono: {fabricante} {modelo} (Android {android})")

    mem = shell("cat /proc/meminfo")
    for linea in mem.splitlines():
        if linea.startswith(("MemTotal", "MemAvailable")):
            kb = int(linea.split()[1])
            print(f"  {linea.split(':')[0]}: {kb // 1024} MB")

    libre = espacio_libre_mb()
    if libre is not None:
        print(f"  Espacio libre: {libre} MB")

    for linea in shell("dumpsys battery").splitlines():
        if "level:" in linea or "temperature:" in linea:
            print("  Bateria " + linea.strip())


def informe():
    print("\n=== INFORME ===")
    mostrar_estado()


def limpiar_cache_y_procesos():
    antes = espacio_libre_mb()
    print("\nBorrando cache de las apps (no toca tus archivos personales)...")
    shell("pm trim-caches 1000G")
    print("Cerrando apps que estan en segundo plano...")
    shell("am kill-all")
    despues = espacio_libre_mb()
    if antes is not None and despues is not None:
        print(f"Espacio liberado: {despues - antes} MB  (libre ahora: {despues} MB)")
    else:
        print("Limpieza terminada.")


def ajustar_animaciones():
    print("\nReduciendo animaciones a la mitad (el telefono se siente mas rapido).")
    for ajuste in ("window_animation_scale", "transition_animation_scale",
                   "animator_duration_scale"):
        shell(f"settings put global {ajuste} 0.5")
    print("Listo. Para volver a la normalidad usa la opcion de restaurar animaciones.")


def restaurar_animaciones():
    for ajuste in ("window_animation_scale", "transition_animation_scale",
                   "animator_duration_scale"):
        shell(f"settings put global {ajuste} 1")
    print("Animaciones restauradas.")


def desactivar_apps_de_terceros():
    salida = shell("pm list packages -3")
    paquetes = sorted(l.replace("package:", "").strip()
                      for l in salida.splitlines() if l.startswith("package:"))
    if not paquetes:
        print("No hay apps instaladas por ti.")
        return

    print("\nApps instaladas por ti:")
    for i, p in enumerate(paquetes, 1):
        print(f"  {i:3}. {p}")

    eleccion = input("\nNumeros de las apps a desactivar (ej: 2,5,7), o Enter para cancelar: ").strip()
    if not eleccion:
        return

    for parte in eleccion.split(","):
        parte = parte.strip()
        if not parte.isdigit() or not (1 <= int(parte) <= len(paquetes)):
            print(f"Numero no valido: {parte}")
            continue
        paquete = paquetes[int(parte) - 1]
        resp = input(f"Desactivar '{paquete}'? (s/n): ").strip().lower()
        if resp != "s":
            print("  Omitida.")
            continue
        print("  " + shell(f"pm uninstall --user 0 {paquete}"))

    print("\nSe desactivaron solo para tu usuario. Para volverlas a activar:")
    print("  adb shell cmd package install-existing --user 0 NOMBRE_DEL_PAQUETE")


def reiniciar():
    resp = input("Reiniciar el telefono ahora? (s/n): ").strip().lower()
    if resp == "s":
        adb("reboot")
        print("Reiniciando...")


MENU = """
1. Informe (ver estado del telefono)
2. Limpiar cache y cerrar apps en segundo plano
3. Desactivar apps de terceros que no uses
4. Reducir animaciones (mas rapido visualmente)
5. Restaurar animaciones
6. Reiniciar telefono
0. Salir
"""


def main():
    if not shutil.which("adb") and not os.path.exists(ADB_FALLBACK):
        print("No encuentro ADB. Instalalo con: winget install Google.PlatformTools")
        return

    listo, motivo = dispositivo_listo()
    if not listo:
        print(motivo)
        return

    informe()
    acciones = {
        "1": informe,
        "2": limpiar_cache_y_procesos,
        "3": desactivar_apps_de_terceros,
        "4": ajustar_animaciones,
        "5": restaurar_animaciones,
        "6": reiniciar,
    }
    while True:
        print(MENU)
        op = input("Elige una opcion: ").strip()
        if op == "0":
            break
        accion = acciones.get(op)
        if accion is None:
            print("Opcion no valida.")
            continue
        accion()


if __name__ == "__main__":
    main()
