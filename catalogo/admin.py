"""
FASE 3: Django Admin Completo
==============================
¿Qué es el Django Admin?
  - Es una app completa incluida en Django (django.contrib.admin).
  - Genera automáticamente una interfaz CRUD para tus modelos.
  - Altamente personalizable mediante ModelAdmin.

¿Cómo funciona internamente?
  - Admin descubre modelos registrados con @admin.register o admin.site.register().
  - Genera vistas (list, add, change, delete) automáticamente.
  - Usa el ORM de Django para todas las operaciones.
  - Respeta los permisos del sistema (add_, change_, delete_, view_).
"""

from django.contrib import admin
from django.utils.html import format_html
from django.utils.timezone import localtime
from django.db.models import Avg, Count
from .models import Producto


# ──────────────────────────────────────────────
# ACCIÓN PERSONALIZADA
# ──────────────────────────────────────────────

def marcar_disponible(modeladmin, request, queryset):
    """
    Acción masiva: marca como disponibles los productos seleccionados.
    
    ¿Qué es una action?
      - Función que recibe (modeladmin, request, queryset).
      - Se aplica al queryset de objetos seleccionados en el listado.
      - Se registra en ModelAdmin.actions.
    
    queryset.update() → SQL UPDATE en una sola consulta (eficiente).
    No llama a Model.save() individualmente → más rápido, pero
    no dispara signals ni llama a save() del modelo.
    """
    actualizados = queryset.update(disponible=True)
    modeladmin.message_user(
        request,
        f'✅ {actualizados} producto(s) marcado(s) como disponibles.',
        level='success'
    )


marcar_disponible.short_description = "✅ Marcar como disponibles"


def marcar_no_disponible(modeladmin, request, queryset):
    """Acción masiva: desactivar productos."""
    actualizados = queryset.update(disponible=False)
    modeladmin.message_user(
        request,
        f'⛔ {actualizados} producto(s) marcado(s) como no disponibles.',
        level='warning'
    )


marcar_no_disponible.short_description = "⛔ Marcar como no disponibles"


def resetear_stock(modeladmin, request, queryset):
    """Acción masiva: poner stock en 0."""
    actualizados = queryset.update(stock=0)
    modeladmin.message_user(
        request,
        f'🔄 Stock reseteado a 0 en {actualizados} producto(s).',
        level='warning'
    )


resetear_stock.short_description = "🔄 Resetear stock a cero"


# ──────────────────────────────────────────────
# MODELADMIN
# ──────────────────────────────────────────────

@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    """
    ModelAdmin: clase que personaliza la interfaz del Admin para el modelo Producto.
    
    Si NO personalizas → admin.site.register(Producto) da interfaz básica.
    Si personalizas con ModelAdmin → control total.
    """

    # ── LIST DISPLAY ──────────────────────────────
    # list_display: columnas que aparecen en el listado.
    # Puede ser: nombre de campo, método del modelo, o método de ModelAdmin.
    list_display = [
        'id',
        'nombre',
        'precio_formateado',     # método personalizado
        'stock',
        'disponible',
        'estado_stock',          # campo calculado con HTML
        'fecha_creacion_local',  # método con formato de fecha
    ]

    # ── LIST FILTER ───────────────────────────────
    # list_filter: filtros en la barra lateral derecha del listado.
    list_filter = [
        'disponible',
        'fecha_creacion',
        # Filtro personalizado (se define abajo)
        'stock',
    ]

    # ── SEARCH FIELDS ─────────────────────────────
    # search_fields: qué campos busca la barra de búsqueda.
    # '^' = empieza con, '=' = exacto, '@' = fulltext, sin prefijo = contiene (LIKE %%)
    search_fields = [
        'nombre',        # LIKE %nombre%
        'descripcion',   # LIKE %desc%
        '=precio',       # precio exacto
    ]

    # ── READONLY FIELDS ───────────────────────────
    # readonly_fields: campos que se muestran pero NO se pueden editar.
    # Útil para: fecha_creacion (auto), campos calculados, campos sensibles.
    # IMPORTANTE: readonly_fields NO se guarda en BD → solo lectura visual.
    readonly_fields = ['fecha_creacion', 'resumen_producto']

    # ── ORDERING ──────────────────────────────────
    ordering = ['-fecha_creacion']

    # ── LIST PER PAGE ─────────────────────────────
    list_per_page = 20

    # ── LIST EDITABLE ─────────────────────────────
    # list_editable: editar directamente desde el listado (sin entrar al detalle).
    # No puede incluir el primer campo de list_display ni campos en list_display_links.
    list_editable = ['disponible', 'stock']

    # ── LIST DISPLAY LINKS ────────────────────────
    # Qué campo lleva al detalle al hacer click. Default: primer campo.
    list_display_links = ['id', 'nombre']

    # ── FIELDSETS ─────────────────────────────────
    # fieldsets: organiza los campos del formulario de detalle en secciones.
    # Formato: (título, {'fields': [...]})
    fieldsets = [
        ('Información Principal', {
            'fields': ['nombre', 'descripcion'],
            'description': 'Datos básicos del producto.',
        }),
        ('Precio y Stock', {
            'fields': ['precio', 'stock', 'disponible'],
            'classes': ['wide'],  # CSS extra
        }),
        ('Metadatos', {
            'fields': ['fecha_creacion', 'resumen_producto'],
            'classes': ['collapse'],  # sección colapsable
            'description': 'Información generada automáticamente.',
        }),
    ]

    # ── ACTIONS ───────────────────────────────────
    # actions: lista de acciones disponibles en el listado.
    # La acción 'delete_selected' viene por defecto.
    actions = [marcar_disponible, marcar_no_disponible, resetear_stock]

    # ── SAVE ON TOP ───────────────────────────────
    save_on_top = True  # botones de guardar también arriba del formulario

    # ── SHOW FULL RESULT COUNT ────────────────────
    show_full_result_count = True

    # ──────────────────────────────────────────────
    # MÉTODOS PERSONALIZADOS para list_display
    # ──────────────────────────────────────────────

    @admin.display(description='Precio', ordering='precio')
    def precio_formateado(self, obj):
        """
        Campo calculado: muestra el precio con formato y color.
        format_html() es SEGURO para HTML → escapa automáticamente.
        NUNCA usar str concatenation o % para HTML → riesgo XSS.
        """
        color = 'green' if obj.precio < 100 else 'orange' if obj.precio < 500 else 'red'
        return format_html(
            '<strong style="color: {};">S/. {}</strong>',
            color,
            obj.precio
        )

    @admin.display(description='Estado Stock', ordering='stock')
    def estado_stock(self, obj):
        """Campo calculado con ícono según nivel de stock."""
        if obj.stock == 0:
            return format_html('<span style="color:red;">⛔ Sin stock</span>')
        elif obj.stock < 5:
            return format_html('<span style="color:orange;">⚠️ Bajo ({})</span>', obj.stock)
        else:
            return format_html('<span style="color:green;">✅ OK ({})</span>', obj.stock)

    @admin.display(description='Creado', ordering='fecha_creacion')
    def fecha_creacion_local(self, obj):
        """Muestra fecha en zona horaria local con formato legible."""
        fecha = localtime(obj.fecha_creacion)
        return fecha.strftime('%d/%m/%Y %H:%M')

    @admin.display(description='Resumen')
    def resumen_producto(self, obj):
        """
        Campo readonly calculado: muestra resumen del producto.
        Solo aparece en el formulario de detalle, NO en list_display.
        Útil para mostrar información derivada o de solo lectura.
        """
        if not obj.pk:
            return "Guarda el producto primero para ver el resumen."

        return format_html(
            '<div style="background:#f5f5f5; padding:10px; border-radius:4px;">'
            '<strong>ID:</strong> {}<br>'
            '<strong>Nombre:</strong> {}<br>'
            '<strong>Precio:</strong> S/. {}<br>'
            '<strong>Stock:</strong> {} unidades<br>'
            '<strong>Estado:</strong> {}'
            '</div>',
            obj.pk,
            obj.nombre,
            obj.precio,
            obj.stock,
            '✅ Disponible' if obj.disponible else '⛔ No disponible'
        )

    # ──────────────────────────────────────────────
    # OVERRIDE DE QUERYSET (optimización)
    # ──────────────────────────────────────────────

    def get_queryset(self, request):
        """
        Optimiza las consultas del listado.
        select_related() → JOIN en una sola consulta para ForeignKey.
        Aquí no hay FK, pero lo incluimos como patrón a recordar.
        """
        qs = super().get_queryset(request)
        # qs = qs.select_related('categoria')  # si hubiera FK
        return qs

    # ──────────────────────────────────────────────
    # PERSONALIZACIÓN DE PERMISOS EN ADMIN
    # ──────────────────────────────────────────────

    def has_delete_permission(self, request, obj=None):
        """
        Solo superusers pueden eliminar productos.
        Los staff normales pueden ver, crear, editar pero NO eliminar.
        """
        return request.user.is_superuser

    # ──────────────────────────────────────────────
    # INFORMACIÓN EXTRA EN LA CABECERA DEL LISTADO
    # ──────────────────────────────────────────────

    def changelist_view(self, request, extra_context=None):
        """
        Añade contexto extra a la vista de listado.
        Útil para mostrar estadísticas en la cabecera.
        """
        extra_context = extra_context or {}
        extra_context['estadisticas'] = {
            'total': Producto.objects.count(),
            'disponibles': Producto.objects.filter(disponible=True).count(),
            'precio_promedio': Producto.objects.aggregate(avg=Avg('precio'))['avg'] or 0,
        }
        return super().changelist_view(request, extra_context=extra_context)


# ──────────────────────────────────────────────
# PERSONALIZACIÓN DEL SITIO ADMIN
# ──────────────────────────────────────────────

admin.site.site_header = "🛒 Catálogo Admin"
admin.site.site_title = "Catálogo de Productos"
admin.site.index_title = "Panel de Administración"
