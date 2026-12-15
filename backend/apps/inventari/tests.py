from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Lot, Magatzem, Producte, Treballador, Ubicacio

API = '/api/inventari'


def crear_dades_base():
    magatzem = Magatzem.objects.create(codi_magatzem='MAG00001')
    ubicacio = Ubicacio.objects.create(
        magatzem=magatzem, passadis='P01', estant='E01', alcada='A01'
    )
    producte = Producte.objects.create(
        id_producte='PROD00000001',
        codi_proveidor='PROV-1',
        estoc_total=100,
        preu=Decimal('9.99'),
        categoria=Producte.Mida.PETIT,
    )
    superior = Treballador.objects.create(telefon='600000001', nom='Anna', superior=True)
    return magatzem, ubicacio, producte, superior


class MagatzemModelTests(TestCase):
    def test_codi_valid(self):
        magatzem = Magatzem(codi_magatzem='ABCD1234')
        magatzem.full_clean()

    def test_codi_massa_curt_falla_validacio(self):
        with self.assertRaises(ValidationError):
            Magatzem(codi_magatzem='ABC').full_clean()

    def test_constraint_bd_rebutja_codi_invalid(self):
        with self.assertRaises(IntegrityError):
            Magatzem.objects.create(codi_magatzem='CODI-MASSA-LLARG')


class UbicacioModelTests(TestCase):
    def test_ubicacio_duplicada_no_permesa(self):
        magatzem, ubicacio, _, _ = crear_dades_base()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Ubicacio.objects.create(
                magatzem=magatzem, passadis='P01', estant='E01', alcada='A01'
            )

    def test_str(self):
        _, ubicacio, _, _ = crear_dades_base()
        self.assertEqual(str(ubicacio), 'MAG00001 — P01/E01/A01')


class ProducteModelTests(TestCase):
    def test_estoc_negatiu_rebutjat_per_la_bd(self):
        with self.assertRaises(IntegrityError):
            Producte.objects.create(
                id_producte='PROD00000002',
                codi_proveidor='PROV-1',
                estoc_total=-5,
                preu=Decimal('1.00'),
                categoria=Producte.Mida.GRAN,
            )


class InventariApiTests(APITestCase):
    def setUp(self):
        self.magatzem, self.ubicacio, self.producte, self.superior = crear_dades_base()

    def test_llistar_magatzems(self):
        resposta = self.client.get(f'{API}/magatzems/')
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['count'], 1)
        self.assertEqual(resposta.data['results'][0]['codi_magatzem'], 'MAG00001')

    def test_crear_magatzem(self):
        resposta = self.client.post(f'{API}/magatzems/', {'codi_magatzem': 'MAG00002'})
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Magatzem.objects.filter(pk='MAG00002').exists())

    def test_crear_magatzem_amb_codi_invalid_retorna_400(self):
        resposta = self.client.post(f'{API}/magatzems/', {'codi_magatzem': 'X'})
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('codi_magatzem', resposta.data)

    def test_filtrar_ubicacions_per_magatzem(self):
        altre = Magatzem.objects.create(codi_magatzem='MAG00002')
        Ubicacio.objects.create(magatzem=altre, passadis='P02', estant='E02', alcada='A02')

        resposta = self.client.get(f'{API}/ubicacions/', {'magatzem': 'MAG00002'})
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['count'], 1)
        self.assertEqual(resposta.data['results'][0]['magatzem'], 'MAG00002')

    def test_filtrar_productes_per_categoria(self):
        Producte.objects.create(
            id_producte='PROD00000003',
            codi_proveidor='PROV-2',
            preu=Decimal('50.00'),
            categoria=Producte.Mida.GEGANT,
        )
        resposta = self.client.get(f'{API}/productes/', {'categoria': 'gegant'})
        self.assertEqual(resposta.data['count'], 1)
        self.assertEqual(resposta.data['results'][0]['id_producte'], 'PROD00000003')

    def test_treballador_mostra_tipus(self):
        resposta = self.client.get(f'{API}/treballadors/{self.superior.telefon}/')
        self.assertEqual(resposta.data['tipus'], 'Superior')

    def test_crear_lot(self):
        dades = {
            'ubicacio': self.ubicacio.pk,
            'producte': self.producte.pk,
            'superior': self.superior.pk,
            'quantitat': 25,
        }
        resposta = self.client.post(f'{API}/lots/', dades)
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED, resposta.data)
        self.assertEqual(Lot.objects.get().quantitat, 25)

    def test_lot_amb_quantitat_que_conte_un_zero(self):
        dades = {
            'ubicacio': self.ubicacio.pk,
            'producte': self.producte.pk,
            'superior': self.superior.pk,
            'quantitat': 10,
        }
        resposta = self.client.post(f'{API}/lots/', dades)
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED, resposta.data)

    def test_lot_amb_quantitat_zero_retorna_400(self):
        dades = {
            'ubicacio': self.ubicacio.pk,
            'producte': self.producte.pk,
            'superior': self.superior.pk,
            'quantitat': 0,
        }
        resposta = self.client.post(f'{API}/lots/', dades)
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
