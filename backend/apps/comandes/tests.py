import datetime
from decimal import Decimal

from rest_framework import status
from rest_framework.test import APITestCase

from apps.clients.models import Client
from apps.inventari.models import Producte

from .models import Comanda, Factura, Paquet

API = '/api/comandes'


class ComandaApiTests(APITestCase):
    def setUp(self):
        self.client_a = Client.objects.create(nif='AAAA0001', nom='Client A', correu_electronic='a@a.cat')
        self.client_b = Client.objects.create(nif='BBBB0002', nom='Client B', correu_electronic='b@b.cat')
        factura = Factura.objects.create(
            id_factura='F0001', client=self.client_a,
            import_total=Decimal('20.00'), data=datetime.date(2026, 1, 15),
        )
        self.facturada = Comanda.objects.create(
            id_comanda='C0001', client=self.client_a, factura=factura,
            metode_pagament=Comanda.MetodePagament.TARGETA,
        )
        self.pendent = Comanda.objects.create(
            id_comanda='C0002', client=self.client_a,
            metode_pagament=Comanda.MetodePagament.EFECTIU,
        )
        Comanda.objects.create(
            id_comanda='C0003', client=self.client_b,
            metode_pagament=Comanda.MetodePagament.TRANSFERENCIA,
        )
        producte = Producte.objects.create(
            id_producte='PROD00000001', codi_proveidor='PROV-1',
            preu=Decimal('10.00'), categoria=Producte.Mida.MITJA,
        )
        Paquet.objects.create(comanda=self.facturada, producte=producte, quantitat=2, preu=Decimal('10.00'))

    def ids(self, resposta):
        return sorted(c['id_comanda'] for c in resposta.data['results'])

    def test_filtrar_per_client(self):
        resposta = self.client.get(f'{API}/comandes/', {'client': 'AAAA0001'})
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(self.ids(resposta), ['C0001', 'C0002'])

    def test_filtrar_comandes_sense_factura(self):
        resposta = self.client.get(f'{API}/comandes/', {'sense_factura': 'true'})
        self.assertEqual(self.ids(resposta), ['C0002', 'C0003'])

    def test_comanda_inclou_paquets(self):
        resposta = self.client.get(f'{API}/comandes/C0001/')
        self.assertEqual(len(resposta.data['paquets']), 1)
        self.assertEqual(resposta.data['paquets'][0]['quantitat'], 2)

    def test_factura_inclou_comandes(self):
        resposta = self.client.get(f'{API}/factures/F0001/')
        self.assertEqual([c['id_comanda'] for c in resposta.data['comandes']], ['C0001'])

    def test_metode_pagament_invalid_retorna_400(self):
        resposta = self.client.post(f'{API}/comandes/', {
            'id_comanda': 'C0009', 'client': 'AAAA0001', 'metode_pagament': 7,
        })
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('metode_pagament', resposta.data)
