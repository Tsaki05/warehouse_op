from rest_framework import status
from rest_framework.test import APITestCase

from .models import Client, Empresa, Individual

API = '/api/clients/clients'


class ClientApiTests(APITestCase):
    def setUp(self):
        empresa = Client.objects.create(nif='B1234567', nom='Engròs SL', correu_electronic='info@engros.cat')
        Empresa.objects.create(client=empresa, adressa='Carrer Major 1', enviament=True)
        persona = Client.objects.create(nif='12345678', nom='Pere', correu_electronic='pere@exemple.cat')
        Individual.objects.create(client=persona, telefon='611111111')

    def test_tipus_empresa(self):
        resposta = self.client.get(f'{API}/B1234567/')
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['tipus'], 'empresa')
        self.assertEqual(resposta.data['empresa']['adressa'], 'Carrer Major 1')
        self.assertIsNone(resposta.data['individual'])

    def test_tipus_individual(self):
        resposta = self.client.get(f'{API}/12345678/')
        self.assertEqual(resposta.data['tipus'], 'individual')
        self.assertEqual(resposta.data['individual']['telefon'], '611111111')

    def test_nif_invalid_retorna_400(self):
        resposta = self.client.post(f'{API}/', {'nif': '123', 'nom': 'X', 'correu_electronic': 'x@x.cat'})
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('nif', resposta.data)
