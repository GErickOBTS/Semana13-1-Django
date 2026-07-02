"""
FASE 1, 4 & 5: Views completas
================================
Incluye:
  - FBV y CBV existentes (home, ProductoListView)
  - Vista crear_producto con Form + validación
  - Vista editar_producto con ModelForm
  - Vistas login / logout personalizadas
  - Vista protegida con login_required
  - Vista con PermissionRequiredMixin
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib import messages
from django.views.generic import ListView, UpdateView
from django.urls import reverse_lazy

from .models import Producto
from .forms import ProductoForm, ContactoForm


# ──────────────────────────────────────────────
# VISTAS PÚBLICAS
# ──────────────────────────────────────────────

def home(request):
    """
    FBV: vista pública de inicio.
    Muestra estadísticas de sesión (visitas) inyectadas por SessionInfoMiddleware.
    """
    contexto = {
        'titulo': 'Catálogo de Productos',
        'total_productos': Producto.objects.count(),
        'total_visitas': request.session.get('total_visitas', 1),
        'primera_visita': request.session.get('primera_visita', 'esta sesión'),
    }
    return render(request, 'catalogo/home.html', contexto)


class ProductoListView(ListView):
    """CBV: lista de productos disponibles (pública)."""
    model = Producto
    template_name = 'catalogo/catalogo.html'
    context_object_name = 'productos'
    paginate_by = 10  # paginación: 10 por página

    def get_queryset(self):
        return Producto.objects.filter(disponible=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Catálogo de Productos'
        return context


# ──────────────────────────────────────────────
# FORMULARIO DE CONTACTO (Form clásico)
# ──────────────────────────────────────────────

def contacto(request):
    """
    Demuestra el ciclo completo con Form clásico (no ModelForm).
    
    Patrón PRG (Post/Redirect/Get):
      - Siempre hacer redirect después de un POST exitoso.
      - Evita que el usuario reenvíe el formulario con F5.
    """
    if request.method == 'POST':
        # NUNCA: guardar request.POST directamente
        # SIEMPRE: pasar a un Form primero
        form = ContactoForm(request.POST)

        if form.is_valid():
            # cleaned_data contiene los datos ya validados y sanitizados
            nombre = form.cleaned_data['nombre']
            email = form.cleaned_data['email']
            mensaje = form.cleaned_data['mensaje']

            # Aquí enviarías el email, guardarías en BD, etc.
            # Por ahora solo mostramos mensaje de éxito
            messages.success(
                request,
                f"¡Gracias {nombre}! Tu mensaje fue enviado. "
                f"Te responderemos a {email}."
            )
            return redirect('catalogo:home')  # PRG: redirect después de POST
        # Si form no es válido, volvemos a renderizar CON los errores
    else:
        # GET: form vacío
        form = ContactoForm()

    return render(request, 'catalogo/contacto.html', {'form': form, 'titulo': 'Contacto'})


# ──────────────────────────────────────────────
# CREAR PRODUCTO (requiere login + permiso)
# ──────────────────────────────────────────────

@login_required(login_url='/login/')
@permission_required('catalogo.add_producto', raise_exception=True)
def crear_producto(request):
    """
    Vista protegida: requiere:
      1. Estar autenticado (@login_required)
      2. Tener permiso 'catalogo.add_producto' (@permission_required)
    
    @login_required:
      - Redirige a login_url si no está autenticado.
      - Guarda la URL actual en ?next= para volver después del login.
    
    @permission_required:
      - raise_exception=True → lanza 403 en lugar de redirigir al login.
      - Los permisos se crean automáticamente por Django: add_, change_, delete_, view_
    """
    if request.method == 'POST':
        form = ProductoForm(request.POST)

        if form.is_valid():
            # form.save() ejecuta Model.save() → INSERT en BD
            # commit=False → crea objeto en memoria sin guardar (útil para añadir campos extra)
            producto = form.save(commit=False)
            # Aquí podríamos añadir: producto.creado_por = request.user
            producto.save()

            messages.success(
                request,
                f'✅ Producto "{producto.nombre}" creado exitosamente.'
            )
            return redirect('catalogo:producto_list')

        else:
            # Los errores están en form.errors (dict) y form.non_field_errors()
            messages.error(
                request,
                '❌ Corrige los errores del formulario antes de continuar.'
            )
    else:
        form = ProductoForm()

    return render(request, 'catalogo/crear_producto.html', {
        'form': form,
        'titulo': 'Nuevo Producto',
        'accion': 'Crear',
    })


# ──────────────────────────────────────────────
# EDITAR PRODUCTO (CBV con LoginRequiredMixin)
# ──────────────────────────────────────────────

class EditarProductoView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """
    CBV que combina:
      - LoginRequiredMixin: equivalente a @login_required pero para CBV.
      - PermissionRequiredMixin: equivalente a @permission_required para CBV.
      - UpdateView: vista genérica para editar objetos existentes.
    
    LoginRequiredMixin vs @login_required:
      - Mixin → para CBV (se hereda)
      - Decorador → para FBV (se aplica encima de la función)
    
    IMPORTANTE: Mixins de autenticación SIEMPRE deben ir primero en la herencia.
    """
    model = Producto
    form_class = ProductoForm
    template_name = 'catalogo/crear_producto.html'
    success_url = reverse_lazy('catalogo:producto_list')
    login_url = '/login/'
    permission_required = 'catalogo.change_producto'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar Producto'
        context['accion'] = 'Actualizar'
        return context

    def form_valid(self, form):
        messages.success(
            self.request,
            f'✅ Producto "{form.instance.nombre}" actualizado exitosamente.'
        )
        return super().form_valid(form)


# ──────────────────────────────────────────────
# ELIMINAR PRODUCTO (FBV protegida)
# ──────────────────────────────────────────────

@login_required(login_url='/login/')
@permission_required('catalogo.delete_producto', raise_exception=True)
def eliminar_producto(request, pk):
    """
    Eliminación segura:
      - Solo por POST (nunca GET → evita que un link borre datos)
      - Con confirmación en el template
      - CSRF protege el POST
    """
    producto = get_object_or_404(Producto, pk=pk)

    if request.method == 'POST':
        nombre = producto.nombre
        producto.delete()
        messages.success(request, f'🗑️ Producto "{nombre}" eliminado.')
        return redirect('catalogo:producto_list')

    return render(request, 'catalogo/confirmar_eliminar.html', {
        'producto': producto,
        'titulo': f'Eliminar: {producto.nombre}'
    })


# ──────────────────────────────────────────────
# DASHBOARD (solo para staff)
# ──────────────────────────────────────────────

@login_required(login_url='/login/')
def dashboard(request):
    """
    Vista restringida: solo para usuarios autenticados.
    Muestra información de sesión y estadísticas.
    """
    if not request.user.is_staff:
        messages.warning(request, "Acceso denegado: requiere permisos de staff.")
        return redirect('catalogo:home')

    # Estadísticas para el dashboard
    stats = {
        'total': Producto.objects.count(),
        'disponibles': Producto.objects.filter(disponible=True).count(),
        'sin_stock': Producto.objects.filter(stock=0).count(),
        'precio_promedio': Producto.objects.values_list('precio', flat=True),
    }

    contexto = {
        'titulo': 'Dashboard',
        'stats': stats,
        'sesion_visitas': request.session.get('total_visitas', 0),
        'ultima_url': request.session.get('ultima_url', '/'),
        'usuario': request.user,
    }
    return render(request, 'catalogo/dashboard.html', contexto)


# ──────────────────────────────────────────────
# AUTENTICACIÓN: Login / Logout
# ──────────────────────────────────────────────

def login_view(request):
    """
    Vista de login personalizada.
    
    ¿Por qué personalizada y no django.contrib.auth.views.LoginView?
      - Para tener control total del template y comportamiento.
      - Para agregar lógica custom (ej: auditoría, límite de intentos).
    
    authenticate(request, username, password):
      - Verifica credenciales contra la BD (o backend configurado).
      - Retorna User si válido, None si no.
      - NO crea sesión → eso lo hace login().
    
    login(request, user):
      - Crea la sesión del usuario.
      - Rota el ID de sesión (previene Session Fixation Attack).
      - Guarda user_id en request.session.
    
    Seguridad: No revelar si el usuario existe o no.
    → "Credenciales incorrectas" es mejor que "Usuario no encontrado".
    """
    # Si ya está autenticado, redirigir al inicio
    if request.user.is_authenticated:
        return redirect('catalogo:home')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        # Validación básica de presencia
        if not username or not password:
            messages.error(request, 'Por favor completa todos los campos.')
            return render(request, 'catalogo/login.html', {'titulo': 'Iniciar sesión'})

        # authenticate() verifica usuario + contraseña
        user = authenticate(request, username=username, password=password)

        if user is not None:
            if user.is_active:
                # login() crea la sesión y rota el session ID
                login(request, user)
                messages.success(request, f'¡Bienvenido, {user.get_full_name() or user.username}! 👋')

                # Redirigir a 'next' si existe (ej: intentó acceder a URL protegida)
                next_url = request.GET.get('next') or request.POST.get('next', '')

                # Seguridad: validar que 'next' no redirija a dominio externo
                if next_url and next_url.startswith('/') and not next_url.startswith('//'):
                    return redirect(next_url)
                return redirect('catalogo:home')
            else:
                messages.error(request, 'Tu cuenta está desactivada. Contacta al administrador.')
        else:
            # No revelar si el usuario existe o la contraseña es incorrecta
            messages.error(request, 'Credenciales incorrectas. Verifica tu usuario y contraseña.')

    return render(request, 'catalogo/login.html', {'titulo': 'Iniciar sesión'})


def logout_view(request):
    """
    Logout seguro:
      - Solo por POST (evita logout por link/GET → CSRF logout attack).
      - logout() elimina la sesión del servidor y limpia la cookie.
      - Luego redirige al inicio.
    
    logout(request):
      - Llama a request.session.flush() → destruye la sesión en BD.
      - Limpia request.user → se convierte en AnonymousUser.
      - La cookie de sesión en el browser queda inválida.
    """
    if request.method == 'POST':
        username = request.user.username if request.user.is_authenticated else 'anónimo'
        logout(request)
        messages.info(request, f'Sesión de "{username}" cerrada correctamente. ¡Hasta pronto! 👋')
        return redirect('catalogo:home')

    # Si alguien accede por GET, mostrar confirmación
    return render(request, 'catalogo/logout_confirm.html', {'titulo': 'Cerrar sesión'})
