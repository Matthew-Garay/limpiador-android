# Limpiador de Android por USB

Herramienta de consola para Windows que conecta el teléfono Android a la PC por cable y:

- Muestra un informe del teléfono (modelo, memoria, espacio libre, batería).
- Borra la caché de las apps y cierra las que están en segundo plano.
- Desactiva apps de terceros que no uses (con confirmación, reversible).
- Reduce o restaura las animaciones.
- Reinicia el teléfono.

No borra fotos, videos, documentos ni contactos.

## Requisitos

- Python 3.
- ADB (Android platform-tools): `winget install Google.PlatformTools`
- En el teléfono: depuración USB activada y autorización aceptada.

## Uso

```
python limpiar.py
```

## Nota

No aumenta el hardware del teléfono. Sirve sobre todo para liberar espacio y quitar procesos innecesarios.
