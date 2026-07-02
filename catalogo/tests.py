from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Producto


class ProductoAPITestCase(APITestCase):
    def setUp(self):
        self.producto = Producto.objects.create(
            nombre='Laptop Pro',
            descripcion='Laptop para desarrolladores',
            precio='1999.99',
            stock=5,
            disponible=True,
        )
        self.list_url = reverse('catalogo:producto-list')
        self.detail_url = reverse('catalogo:producto-detail', args=[self.producto.pk])

    def test_list_productos(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
        self.assertEqual(response.data['results'][0]['nombre'], self.producto.nombre)

    def test_filter_productos_por_disponible(self):
        response = self.client.get(self.list_url, {'disponible': 'true'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)

    def test_search_productos(self):
        response = self.client.get(self.list_url, {'search': 'Laptop'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)

    def test_ordering_productos(self):
        response = self.client.get(self.list_url, {'ordering': 'precio'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['results'][0]['nombre'], self.producto.nombre)

    def test_create_producto_valido(self):
        data = {
            'nombre': 'Monitor 4K',
            'descripcion': 'Monitor de alta resolución',
            'precio': '499.99',
            'stock': 10,
            'disponible': True,
        }
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_schema_endpoint(self):
        schema_url = reverse('catalogo:schema')
        response = self.client.get(schema_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('openapi', response.data)
