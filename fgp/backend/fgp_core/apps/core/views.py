"""
Vues pour l'application Core
"""
from django.shortcuts import get_object_or_404
from django.db.models import Q
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from drf_spectacular.utils import extend_schema, OpenApiParameter

from .models import PersonCore, StrataMembership, Document
from .serializers import (
    PersonCoreSerializer, 
    PersonCoreDetailSerializer,
    StrataMembershipSerializer,
    DocumentSerializer
)
from .filters import PersonCoreFilter
from .utils import generate_nin_number


class PersonCoreViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour la gestion des personnes FGP
    """
    queryset = PersonCore.objects.all()
    serializer_class = PersonCoreSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = PersonCoreFilter
    search_fields = ['nom', 'prenom', 'postnom', 'nin', 'telephone']
    ordering_fields = ['created_at', 'nom', 'prenom', 'date_naissance']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return PersonCoreDetailSerializer
        return PersonCoreSerializer
    
    @extend_schema(
        summary="Obtenir une personne par NIN",
        parameters=[
            OpenApiParameter(name='nin', description='Numéro d\'Identification Nationale', required=True, type=str)
        ]
    )
    @action(detail=False, methods=['get'], url_path='by-nin/(?P<nin>[^/.]+)')
    def get_by_nin(self, request, nin=None):
        """Obtenir une personne par son NIN"""
        try:
            person = get_object_or_404(PersonCore, nin=nin)
            serializer = PersonCoreDetailSerializer(person)
            return Response(serializer.data)
        except PersonCore.DoesNotExist:
            return Response(
                {'error': 'Personne non trouvée'}, 
                status=status.HTTP_404_NOT_FOUND
            )
    
    @extend_schema(
        summary="Obtenir une personne par téléphone",
        parameters=[
            OpenApiParameter(name='phone', description='Numéro de téléphone', required=True, type=str)
        ]
    )
    @action(detail=False, methods=['get'], url_path='by-phone/(?P<phone>[^/.]+)')
    def get_by_phone(self, request, phone=None):
        """Obtenir une personne par son numéro de téléphone"""
        try:
            person = get_object_or_404(PersonCore, telephone=phone)
            serializer = PersonCoreDetailSerializer(person)
            return Response(serializer.data)
        except PersonCore.DoesNotExist:
            return Response(
                {'error': 'Personne non trouvée'}, 
                status=status.HTTP_404_NOT_FOUND
            )
    
    @extend_schema(
        summary="Rechercher des personnes",
        parameters=[
            OpenApiParameter(name='q', description='Terme de recherche', required=False, type=str),
            OpenApiParameter(name='province', description='Province', required=False, type=str),
            OpenApiParameter(name='sexe', description='Sexe', required=False, type=str),
        ]
    )
    @action(detail=False, methods=['get'])
    def search(self, request):
        """Recherche avancée de personnes"""
        queryset = self.get_queryset()
        
        # Filtres de recherche
        q = request.query_params.get('q', None)
        if q:
            queryset = queryset.filter(
                Q(nom__icontains=q) |
                Q(prenom__icontains=q) |
                Q(postnom__icontains=q) |
                Q(nin__icontains=q) |
                Q(telephone__icontains=q)
            )
        
        province = request.query_params.get('province', None)
        if province:
            queryset = queryset.filter(province_residence__icontains=province)
        
        sexe = request.query_params.get('sexe', None)
        if sexe:
            queryset = queryset.filter(sexe=sexe)
        
        # Pagination
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = PersonCoreSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = PersonCoreSerializer(queryset, many=True)
        return Response(serializer.data)


class StrataMembershipViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour la gestion des appartenances aux strates
    """
    queryset = StrataMembership.objects.all()
    serializer_class = StrataMembershipSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['strate_code', 'status', 'nin']
    ordering_fields = ['created_at', 'valid_from']
    ordering = ['-created_at']
    
    @extend_schema(
        summary="Obtenir les strates d'une personne",
        parameters=[
            OpenApiParameter(name='nin', description='NIN de la personne', required=True, type=str)
        ]
    )
    @action(detail=False, methods=['get'], url_path='by-nin/(?P<nin>[^/.]+)')
    def get_by_nin(self, request, nin=None):
        """Obtenir toutes les strates d'une personne"""
        try:
            memberships = StrataMembership.objects.filter(nin__nin=nin)
            serializer = StrataMembershipSerializer(memberships, many=True)
            return Response(serializer.data)
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )


class DocumentViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour la gestion des documents
    """
    queryset = Document.objects.all()
    serializer_class = DocumentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['document_type', 'is_verified', 'nin']
    ordering_fields = ['created_at']
    ordering = ['-created_at']


def health_check(request):
    """
    Endpoint de vérification de santé du service
    """
    return Response({
        'status': 'healthy',
        'service': 'FGP Core',
        'version': '1.0.0'
    })


def generate_nin(request):
    """
    Générer un nouveau NIN
    """
    try:
        nin = generate_nin_number()
        return Response({
            'nin': nin,
            'status': 'generated'
        })
    except Exception as e:
        return Response(
            {'error': str(e)}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


def search_persons(request):
    """
    Recherche de personnes (endpoint simplifié)
    """
    query = request.GET.get('q', '')
    if not query:
        return Response({'error': 'Paramètre de recherche requis'}, status=400)
    
    persons = PersonCore.objects.filter(
        Q(nom__icontains=query) |
        Q(prenom__icontains=query) |
        Q(nin__icontains=query)
    )[:10]
    
    serializer = PersonCoreSerializer(persons, many=True)
    return Response(serializer.data)


def get_person_by_nin(request, nin):
    """
    Obtenir une personne par NIN (endpoint simplifié)
    """
    try:
        person = get_object_or_404(PersonCore, nin=nin)
        serializer = PersonCoreDetailSerializer(person)
        return Response(serializer.data)
    except PersonCore.DoesNotExist:
        return Response({'error': 'Personne non trouvée'}, status=404)


def get_person_by_phone(request, phone):
    """
    Obtenir une personne par téléphone (endpoint simplifié)
    """
    try:
        person = get_object_or_404(PersonCore, telephone=phone)
        serializer = PersonCoreDetailSerializer(person)
        return Response(serializer.data)
    except PersonCore.DoesNotExist:
        return Response({'error': 'Personne non trouvée'}, status=404)
