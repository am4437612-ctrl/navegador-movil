# Marca de YouTube de Navegador Móvil

Recursos de identidad visual del canal **Navegador Móvil** (<https://www.youtube.com/@NavegadorMovil>), ya aplicados en YouTube Studio:

- `youtube-avatar-1024.png` — foto de perfil 1024×1024 (fondo degradado azul-violeta y brújula blanca).
- `youtube-banner-2560x1440.png` — banner de canal 2560×1440; todo el contenido importante queda dentro de la zona segura central de 1546×423 px.
- `youtube-watermark-150.png` — marca de agua de vídeo 150×150 con fondo transparente.
- `descripcion-canal.txt` — texto base de la descripción del canal.

Regenerar con:

```powershell
NavegadorMovil\.venv\Scripts\python.exe Promocion\herramientas\generar_marca.py
```

La descripción completa aplicada en el canal está en `../ficha-youtube.md` y en el perfil público del canal.
