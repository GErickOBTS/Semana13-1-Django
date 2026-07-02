from django_filters import rest_framework as filters
from rest_framework import filters as drf_filters, permissions, pagination, viewsets

from .models import Producto
from .serializers import ProductoSerializer


class ProductoFilter(filters.FilterSet):
    precio_min = filters.NumberFilter(field_name='precio', lookup_expr='gte')
    precio_max = filters.NumberFilter(field_name='precio', lookup_expr='lte')
    stock_min = filters.NumberFilter(field_name='stock', lookup_expr='gte')
    stock_max = filters.NumberFilter(field_name='stock', lookup_expr='lte')

    class Meta:
        model = Producto
        fields = {
            'disponible': ['exact'],
            'nombre': ['icontains'],
            'descripcion': ['icontains'],
        }


class ProductoViewSet(viewsets.ModelViewSet):
    """API REST para el modelo Producto."""
    queryset = Producto.objects.all().order_by('-fecha_creacion')
    serializer_class = ProductoSerializer
    permission_classes = [permissions.DjangoModelPermissionsOrAnonReadOnly]
    filter_backends = [
        filters.DjangoFilterBackend,
        drf_filters.SearchFilter,
        drf_filters.OrderingFilter,
    ]
    filterset_class = ProductoFilter
    search_fields = ['nombre', 'descripcion']
    ordering_fields = ['precio', 'stock', 'fecha_creacion', 'nombre']
    ordering = ['-fecha_creacion']
    pagination_class = pagination.PageNumberPagination

    def get_queryset(self):
        queryset = super().get_queryset()
        # No hay relaciones para select_related en este modelo,
        # pero mantenemos la estructura clara para optimización futura.
        return queryset
