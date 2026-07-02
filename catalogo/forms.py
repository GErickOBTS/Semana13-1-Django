"""
FASE 1 & 2: Forms y Validaciones
=================================
¿Qué es un Form en Django?
  - Es una clase Python que representa un formulario HTML.
  - Maneja: renderizado HTML, recepción de datos POST, validación, limpieza.

¿Qué es un ModelForm?
  - Subclase de Form que se conecta a un Model automáticamente.
  - Genera campos a partir del modelo → menos código duplicado.

Flujo interno de is_valid():
  1. full_clean() se ejecuta
  2. _clean_fields()  → cada campo llama field.clean() → luego clean_<campo>()
  3. _clean_form()    → llama clean() para validaciones cross-field
  4. _post_clean()    → valida restricciones del modelo (unique, etc.)
"""

import re
from django import forms
from django.core.exceptions import ValidationError
from .models import Producto


# ─────────────────────────────────────────────
# VALIDADOR PERSONALIZADO (función reutilizable)
# ─────────────────────────────────────────────
def validar_sin_numeros(value):
    """
    Validador personalizado: función que lanza ValidationError si falla.
    ¿Cuándo usar? Cuando la regla es reutilizable en varios campos/modelos.
    """
    if any(char.isdigit() for char in value):
        raise ValidationError(
            "El nombre no puede contener números. Valor recibido: %(value)s",
            code='nombre_con_numeros',
            params={'value': value},
        )


# ─────────────────────────────────────────────
# FORM CLÁSICO (sin modelo)
# ─────────────────────────────────────────────
class ContactoForm(forms.Form):
    """
    Form clásico: NO está atado a ningún modelo.
    Útil para: contacto, búsqueda, filtros, login personalizado.
    
    Después de is_valid(), los datos están en self.cleaned_data (ya saneados).
    NUNCA uses request.POST directamente para guardar → riesgo XSS/inyección.
    """
    nombre = forms.CharField(
        max_length=100,
        label="Tu nombre",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ej: Juan Pérez',
        })
    )
    email = forms.EmailField(
        label="Correo electrónico",
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    mensaje = forms.CharField(
        label="Mensaje",
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        min_length=10,
        max_length=500,
    )

    def clean_nombre(self):
        """
        clean_<campo>(): Validación a nivel de campo individual.
        ¿Cuándo usar? Cuando la regla aplica solo a ESE campo.
        ¿Qué debe retornar? El valor limpio (siempre).
        ¿Cuándo se ejecuta? Después de field.clean() del campo.
        """
        nombre = self.cleaned_data.get('nombre', '')
        nombre = nombre.strip()  # sanitización: elimina espacios

        if len(nombre) < 2:
            raise ValidationError("El nombre debe tener al menos 2 caracteres.")

        # .title() para capitalizar correctamente
        return nombre.title()

    def clean_email(self):
        """
        Limpia el email: lo convierte a minúsculas y verifica dominio bloqueado.
        """
        email = self.cleaned_data.get('email', '').lower().strip()

        dominios_bloqueados = ['tempmail.com', 'mailinator.com', 'guerrillamail.com']
        dominio = email.split('@')[-1] if '@' in email else ''

        if dominio in dominios_bloqueados:
            raise ValidationError(
                f"El dominio '{dominio}' no está permitido. Usa un email real."
            )
        return email

    def clean(self):
        """
        clean(): Validación cross-field (entre múltiples campos).
        ¿Cuándo usar? Cuando la validación depende de 2+ campos juntos.
        ¿Qué debe retornar? El diccionario cleaned_data completo.
        
        IMPORTANTE: Los campos pueden no estar en cleaned_data si fallaron antes.
        Siempre usa .get() en lugar de [] para no lanzar KeyError.
        """
        cleaned_data = super().clean()
        nombre = cleaned_data.get('nombre', '')
        mensaje = cleaned_data.get('mensaje', '')

        # Regla cross-field: el mensaje no puede ser solo el nombre
        if nombre and mensaje and nombre.lower() in mensaje.lower() and len(mensaje) < 20:
            raise ValidationError(
                "El mensaje es muy genérico. Por favor sé más específico.",
                code='mensaje_muy_generico'
            )

        return cleaned_data


# ─────────────────────────────────────────────
# MODELFORM (conectado al modelo Producto)
# ─────────────────────────────────────────────
class ProductoForm(forms.ModelForm):
    """
    ModelForm: genera campos automáticamente desde el modelo.
    
    Ventajas sobre Form clásico:
      - Los campos se generan solos desde el modelo
      - form.save() guarda directamente en la BD
      - Hereda validaciones del modelo (max_length, etc.)
    
    Meta class: le dice al ModelForm qué modelo usar y qué campos incluir.
    """

    class Meta:
        model = Producto
        # Campos a incluir en el formulario (NO pongas 'fecha_creacion' → auto_now_add)
        fields = ['nombre', 'descripcion', 'precio', 'stock', 'disponible']
        labels = {
            'nombre': 'Nombre del producto',
            'descripcion': 'Descripción (opcional)',
            'precio': 'Precio (S/.)',
            'stock': 'Unidades en stock',
            'disponible': '¿Disponible para venta?',
        }
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Laptop HP 15',
                'autofocus': True,
            }),
            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Describe el producto...',
            }),
            'precio': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0.01',
            }),
            'stock': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
            }),
            'disponible': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        help_texts = {
            'precio': 'Ingresa el precio sin símbolo de moneda.',
            'stock': 'Número de unidades disponibles en almacén.',
        }
        error_messages = {
            'nombre': {
                'required': 'El nombre del producto es obligatorio.',
                'max_length': 'El nombre no puede superar los 120 caracteres.',
            },
            'precio': {
                'required': 'El precio es obligatorio.',
                'invalid': 'Ingresa un número válido (ej: 29.99).',
            },
        }

    def clean_nombre(self):
        """
        Validación del campo 'nombre':
        1. Strip de espacios (sanitización)
        2. No puede ser solo espacios
        3. No puede contener caracteres especiales peligrosos (XSS básico)
        4. Longitud mínima
        
        Nota: Django ya aplica max_length del modelo antes de llegar aquí.
        """
        nombre = self.cleaned_data.get('nombre', '').strip()

        if not nombre:
            raise ValidationError("El nombre no puede ser solo espacios en blanco.")

        if len(nombre) < 3:
            raise ValidationError("El nombre debe tener al menos 3 caracteres.")

        # Llamamos al validador personalizado reutilizable
        validar_sin_numeros(nombre)

        # Prevenir scripts XSS básicos (Django ya escapa en templates,
        # pero es buena práctica rechazar en el formulario también)
        patrones_peligrosos = ['<script', 'javascript:', 'onerror=', 'onclick=']
        nombre_lower = nombre.lower()
        for patron in patrones_peligrosos:
            if patron in nombre_lower:
                raise ValidationError(
                    "El nombre contiene caracteres no permitidos.",
                    code='xss_detectado'
                )

        return nombre  # retornar el valor limpio (ya con strip)

    def clean_precio(self):
        """
        Validación del campo 'precio':
        - Debe ser mayor a 0
        - No puede superar un máximo razonable
        - Precisión máxima de 2 decimales
        """
        precio = self.cleaned_data.get('precio')

        if precio is None:
            raise ValidationError("El precio es obligatorio.")

        if precio <= 0:
            raise ValidationError("El precio debe ser mayor a S/. 0.00.")

        if precio > 99999.99:
            raise ValidationError(
                "El precio no puede superar S/. 99,999.99. "
                "Para precios mayores, contacta al administrador."
            )

        # Verificar precisión decimal (max 2 decimales)
        # str() puede dar "29.9999999" por float, por eso usamos Decimal
        precio_str = str(precio)
        if '.' in precio_str:
            decimales = len(precio_str.split('.')[1])
            if decimales > 2:
                raise ValidationError("El precio no puede tener más de 2 decimales.")

        return precio

    def clean_stock(self):
        """
        Validación del campo 'stock':
        - No puede ser negativo (el modelo ya usa PositiveIntegerField,
          pero validamos aquí también para mejor mensaje de error)
        """
        stock = self.cleaned_data.get('stock', 0)

        if stock < 0:
            raise ValidationError("El stock no puede ser negativo.")

        if stock > 10000:
            raise ValidationError(
                "El stock máximo permitido es 10,000 unidades. "
                "Para cantidades mayores, crea múltiples registros."
            )

        return stock

    def clean(self):
        """
        Validación cross-field: reglas que dependen de múltiples campos.
        
        Regla de negocio:
          - Si el producto está 'disponible=True', el stock debe ser > 0.
          - Un producto no puede estar disponible si no tiene stock.
        """
        cleaned_data = super().clean()
        disponible = cleaned_data.get('disponible')
        stock = cleaned_data.get('stock')

        # Solo validamos si ambos campos pasaron su validación individual
        if disponible and stock is not None and stock == 0:
            # add_error() agrega el error a un campo específico sin interrumpir
            # Es mejor que raise ValidationError aquí porque permite
            # mostrar el error junto al campo 'disponible'
            self.add_error(
                'disponible',
                "No puedes marcar el producto como disponible si el stock es 0."
            )
            self.add_error(
                'stock',
                "Agrega al menos 1 unidad si el producto está disponible."
            )

        return cleaned_data
