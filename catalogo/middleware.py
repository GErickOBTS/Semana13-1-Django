"""
FASE 4: Middleware Personalizado
=================================
¿Qué es un Middleware?
  - Es una capa que procesa CADA request y/o response.
  - Se ejecuta ANTES y DESPUÉS de la vista.
  - Vive en el medio (middle) entre el servidor y la vista → "middleware".

Orden de ejecución:
  - MIDDLEWARE lista en settings.py se ejecuta de ARRIBA hacia ABAJO en request.
  - En response, se ejecuta de ABAJO hacia ARRIBA (LIFO: Last In, First Out).
  
  Request:  SecurityMW → SessionMW → CsrfMW → AuditMW → AuthMW → View
  Response: View → AuthMW → AuditMW → CsrfMW → SessionMW → SecurityMW

Estructura de un Middleware moderno (estilo callable):
  __init__(get_response):  se llama UNA SOLA VEZ al arrancar Django.
  __call__(request):       se llama en CADA request.
"""

import logging
import time
from django.utils.deprecation import MiddlewareMixin

# Logger específico para auditoría (configurado en settings.py)
logger = logging.getLogger('catalogo.audit')


class AuditoriaMiddleware:
    """
    Middleware de Auditoría:
    - Loguea cada request: método, path, usuario, IP, tiempo de respuesta.
    - Guarda en sesión la última URL visitada.
    - Añade header de seguridad personalizado.
    
    ¿Por qué loguear aquí y no en la vista?
      Las vistas solo ven su propio contexto. El middleware tiene visibilidad
      de TODOS los requests, incluidos los que fallan antes de llegar a la vista
      (404, 403, errores de CSRF, etc.).
    """

    def __init__(self, get_response):
        """
        __init__ se ejecuta UNA VEZ cuando Django arranca.
        Úsalo para inicialización costosa (conexiones, cargar configs).
        
        get_response: función que llama al siguiente middleware o a la vista.
        Es el corazón del patrón: cada middleware envuelve al siguiente.
        """
        self.get_response = get_response
        logger.info("AuditoriaMiddleware inicializado.")

    def __call__(self, request):
        """
        __call__ se ejecuta en CADA request.
        
        Todo lo que escribas ANTES de get_response(request) → procesa el REQUEST.
        Todo lo que escribas DESPUÉS → procesa el RESPONSE.
        """
        # ── PROCESAMIENTO DEL REQUEST (antes de la vista) ──
        inicio = time.time()

        # Obtener IP real (considera proxies/load balancers)
        ip_cliente = self._obtener_ip(request)

        # Guardar última URL visitada en sesión (útil para redirect-after-login)
        # request.session es un diccionario especial que persiste entre requests
        # NOTA: no modificar session sin request.session.modified = True
        # si solo modificas un objeto mutable dentro de la sesión
        if request.method == 'GET' and not request.path.startswith('/admin'):
            request.session['ultima_url'] = request.path
            # No necesitamos modified=True porque asignamos directo a la clave

        # Añadir info útil al request para usarla en las vistas
        request.ip_cliente = ip_cliente

        # ── LLAMADA AL SIGUIENTE MIDDLEWARE / VISTA ──
        response = self.get_response(request)

        # ── PROCESAMIENTO DEL RESPONSE (después de la vista) ──
        tiempo_ms = (time.time() - inicio) * 1000

        # Obtener usuario para el log
        usuario = 'anónimo'
        if hasattr(request, 'user') and request.user.is_authenticated:
            usuario = request.user.username

        # Log de auditoría con nivel apropiado según status code
        log_msg = (
            f"[{request.method}] {request.path} | "
            f"Status: {response.status_code} | "
            f"Usuario: {usuario} | "
            f"IP: {ip_cliente} | "
            f"Tiempo: {tiempo_ms:.1f}ms"
        )

        if response.status_code >= 500:
            logger.error(log_msg)
        elif response.status_code >= 400:
            logger.warning(log_msg)
        else:
            logger.info(log_msg)

        # Agregar header de seguridad personalizado
        # (en producción usarías SecurityMiddleware para esto)
        response['X-App-Version'] = '1.0.0'
        response['X-Content-Type-Options'] = 'nosniff'

        return response

    def _obtener_ip(self, request):
        """
        Extrae la IP real del cliente.
        
        Seguridad: X-Forwarded-For puede ser falsificado.
        En producción, configura SECURE_PROXY_SSL_HEADER y confía
        solo en los IPs de tus propios proxies.
        """
        x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded:
            # Tomar solo la primera IP (la del cliente real)
            return x_forwarded.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '0.0.0.0')


class SessionInfoMiddleware:
    """
    Middleware de Información de Sesión:
    - Inyecta información de sesión en cada request.
    - Demuestra cómo leer y escribir sesiones en middleware.
    
    Las sesiones en Django:
    - request.session es como un dict que persiste entre requests.
    - Se almacena en BD (por defecto), caché, archivos, o cookies.
    - SESSION_ENGINE en settings.py controla el backend.
    - SESSION_COOKIE_AGE: tiempo de vida en segundos (default: 2 semanas).
    - SESSION_COOKIE_SECURE: True → solo envía cookie por HTTPS.
    - SESSION_COOKIE_HTTPONLY: True → JS no puede leer la cookie (anti-XSS).
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Contar visitas del usuario en esta sesión
        visitas = request.session.get('total_visitas', 0)
        request.session['total_visitas'] = visitas + 1

        # Primera visita: registrar timestamp
        if visitas == 0:
            from django.utils import timezone
            request.session['primera_visita'] = timezone.now().isoformat()

        response = self.get_response(request)
        return response
