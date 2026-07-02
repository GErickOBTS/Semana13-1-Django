from decimal import Decimal

from rest_framework import serializers

from .models import Producto


def validar_nombre_sin_numeros(value: str) -> None:
    if any(char.isdigit() for char in value):
        raise serializers.ValidationError(
            'El nombre no puede contener números.',
            code='nombre_con_numeros'
        )

    if len(value.strip()) < 3:
        raise serializers.ValidationError(
            'El nombre debe tener al menos 3 caracteres.',
            code='nombre_too_short'
        )

    nombre_lower = value.strip().lower()
    patrones_prohibidos = ['<script', 'javascript:', 'onerror=', 'onclick=']
    if any(patron in nombre_lower for patron in patrones_prohibidos):
        raise serializers.ValidationError(
            'El nombre contiene texto no permitido.',
            code='nombre_inseguro'
        )


class ProductoSerializer(serializers.HyperlinkedModelSerializer):
    url = serializers.HyperlinkedIdentityField(
        view_name='catalogo:producto-detail',
        read_only=True
    )
    estado_stock = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Producto
        fields = [
            'url',
            'id',
            'nombre',
            'descripcion',
            'precio',
            'stock',
            'disponible',
            'estado_stock',
            'fecha_creacion',
        ]
        read_only_fields = ['id', 'fecha_creacion', 'url', 'estado_stock']
        extra_kwargs = {
            'descripcion': {'required': False, 'allow_blank': True},
        }

    def get_estado_stock(self, obj: Producto) -> str:
        if obj.stock == 0:
            return 'Sin stock'
        if obj.stock < 5:
            return 'Bajo'
        return 'Disponible'

    def validate_nombre(self, value: str) -> str:
        validar_nombre_sin_numeros(value)
        return value.strip()

    def validate_precio(self, value: Decimal) -> Decimal:
        if value <= 0:
            raise serializers.ValidationError(
                'El precio debe ser mayor a S/. 0.00.',
                code='precio_invalido'
            )
        if value > Decimal('99999.99'):
            raise serializers.ValidationError(
                'El precio no puede superar S/. 99,999.99.',
                code='precio_demasiado_alto'
            )
        quantized = value.quantize(Decimal('0.01'))
        if quantized != value:
            raise serializers.ValidationError(
                'El precio no puede tener más de 2 decimales.',
                code='precio_decimales'
            )
        return value

    def validate_stock(self, value: int) -> int:
        if value < 0:
            raise serializers.ValidationError(
                'El stock no puede ser negativo.',
                code='stock_negativo'
            )
        return value

    def validate(self, data):
        disponible = data.get('disponible', True)
        stock = data.get('stock')

        if disponible and stock == 0:
            raise serializers.ValidationError(
                'Un producto disponible debe tener stock mayor a 0.',
                code='disponible_sin_stock'
            )

        return data
