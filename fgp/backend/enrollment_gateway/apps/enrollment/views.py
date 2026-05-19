"""
Vues pour l'application Enrollment
"""
import hashlib
import json
import time
from datetime import datetime, timedelta
from django.shortcuts import get_object_or_404
from django.db.models import Q
from django.conf import settings
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from drf_spectacular.utils import extend_schema, OpenApiParameter
from rest_framework.decorators import api_view, permission_classes

from .models import (
    EnrollmentSession, EnrollmentValidation, EnrollmentEvent, 
    EnrollmentReceipt, EnrollmentStatistics
)
from .serializers import (
    EnrollmentPayloadSerializer, EnrollmentResponseSerializer,
    EnrollmentDetailSerializer, EnrollmentValidationSerializer,
    EnrollmentEventSerializer, EnrollmentReceiptSerializer,
    EnrollmentStatsSerializer, EnrollmentSearchSerializer
)
from .services import EnrollmentOrchestrator, ValidationService, ABISService
from .tasks import process_enrollment_async


class EnrollmentSessionViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour la gestion des sessions d'enrôlement
    """
    queryset = EnrollmentSession.objects.all()
    serializer_class = EnrollmentDetailSerializer
    # Dev-only: ouvrir certains endpoints sans auth pour tests frontend
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'channel', 'operator_id']
    search_fields = ['session_id', 'nin', 'device_id']
    ordering_fields = ['created_at', 'updated_at', 'processing_time_ms']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        if self.action == 'list':
            return EnrollmentResponseSerializer
        return EnrollmentDetailSerializer

    def get_permissions(self):
        # Autoriser sans auth pour création et lecture de statut pendant les tests
        if self.action in ['create', 'get_status', 'search']:
            return [AllowAny()]
        return super().get_permissions()
    
    @extend_schema(
        summary="Créer une nouvelle session d'enrôlement",
        request=EnrollmentPayloadSerializer,
        responses={201: EnrollmentResponseSerializer}
    )
    def create(self, request):
        """
        Créer une nouvelle session d'enrôlement
        """
        start_time = time.time()
        
        # Validation du payload
        payload_serializer = EnrollmentPayloadSerializer(data=request.data)
        if not payload_serializer.is_valid():
            return Response(
                {'error': 'Payload invalide', 'details': payload_serializer.errors},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY
            )
        
        validated_data = payload_serializer.validated_data
        
        try:
            # Créer la session d'enrôlement
            session = EnrollmentSession.objects.create(
                session_id=validated_data['session_id'],
                channel=validated_data['channel'],
                device_id=validated_data['device_id'],
                operator_id=validated_data['operator_id'],
                location=validated_data['location'],
                payload=request.data,
                payload_hash=self._calculate_payload_hash(request.data),
                payload_signature=request.META.get('HTTP_X_PAYLOAD_SIGNATURE', ''),
                status='PENDING'
            )
            
            # Créer l'événement de début
            EnrollmentEvent.objects.create(
                session=session,
                event_type='session_started',
                event_data={'channel': session.channel, 'device_id': session.device_id},
                message=f"Session d'enrôlement démarrée via {session.channel}"
            )
            
            # Traitement asynchrone
            process_enrollment_async.delay(session.id)
            
            # Réponse immédiate
            response_serializer = EnrollmentResponseSerializer(session)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response(
                {'error': 'Erreur lors de la création de la session', 'details': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @extend_schema(
        summary="Obtenir le statut d'une session d'enrôlement",
        parameters=[
            OpenApiParameter(name='session_id', description='ID de la session', required=True, type=str)
        ]
    )
    @action(detail=False, methods=['get'], url_path='status/(?P<session_id>[^/.]+)')
    def get_status(self, request, session_id=None):
        """Obtenir le statut d'une session d'enrôlement"""
        try:
            session = get_object_or_404(EnrollmentSession, session_id=session_id)
            serializer = EnrollmentResponseSerializer(session)
            return Response(serializer.data)
        except EnrollmentSession.DoesNotExist:
            return Response(
                {'error': 'Session non trouvée'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @extend_schema(
        summary="Rechercher des sessions d'enrôlement",
        request=EnrollmentSearchSerializer
    )
    @action(detail=False, methods=['post'])
    def search(self, request):
        """Recherche avancée de sessions d'enrôlement"""
        search_serializer = EnrollmentSearchSerializer(data=request.data)
        if not search_serializer.is_valid():
            return Response(
                {'error': 'Critères de recherche invalides', 'details': search_serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        filters = search_serializer.validated_data
        queryset = self.get_queryset()
        
        # Appliquer les filtres
        if filters.get('session_id'):
            queryset = queryset.filter(session_id__icontains=filters['session_id'])
        
        if filters.get('nin'):
            queryset = queryset.filter(nin__icontains=filters['nin'])
        
        if filters.get('channel'):
            queryset = queryset.filter(channel=filters['channel'])
        
        if filters.get('status'):
            queryset = queryset.filter(status=filters['status'])
        
        if filters.get('operator_id'):
            queryset = queryset.filter(operator_id__icontains=filters['operator_id'])
        
        if filters.get('date_from'):
            queryset = queryset.filter(created_at__date__gte=filters['date_from'])
        
        if filters.get('date_to'):
            queryset = queryset.filter(created_at__date__lte=filters['date_to'])
        
        # Pagination
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = EnrollmentResponseSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = EnrollmentResponseSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @extend_schema(
        summary="Annuler une session d'enrôlement",
        parameters=[
            OpenApiParameter(name='session_id', description='ID de la session', required=True, type=str)
        ]
    )
    @action(detail=False, methods=['post'], url_path='cancel/(?P<session_id>[^/.]+)')
    def cancel_session(self, request, session_id=None):
        """Annuler une session d'enrôlement"""
        try:
            session = get_object_or_404(EnrollmentSession, session_id=session_id)
            
            if session.status in ['COMPLETED', 'FAILED', 'CANCELLED']:
                return Response(
                    {'error': 'La session ne peut pas être annulée dans son état actuel'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            session.status = 'CANCELLED'
            session.save()
            
            # Créer l'événement d'annulation
            EnrollmentEvent.objects.create(
                session=session,
                event_type='session_cancelled',
                event_data={'reason': request.data.get('reason', 'Annulation manuelle')},
                message=f"Session annulée: {request.data.get('reason', 'Annulation manuelle')}",
                created_by=request.user.username if request.user.is_authenticated else 'system'
            )
            
            serializer = EnrollmentResponseSerializer(session)
            return Response(serializer.data)
            
        except EnrollmentSession.DoesNotExist:
            return Response(
                {'error': 'Session non trouvée'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    def _calculate_payload_hash(self, payload):
        """Calcule le hash SHA-256 du payload"""
        payload_str = json.dumps(payload, sort_keys=True, separators=(',', ':'))
        return hashlib.sha256(payload_str.encode('utf-8')).hexdigest()


class EnrollmentValidationViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet pour consulter les validations d'enrôlement
    """
    queryset = EnrollmentValidation.objects.all()
    serializer_class = EnrollmentValidationSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['validation_type', 'status', 'session']
    ordering_fields = ['created_at', 'completed_at']
    ordering = ['-created_at']


class EnrollmentEventViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet pour consulter les événements d'enrôlement
    """
    queryset = EnrollmentEvent.objects.all()
    serializer_class = EnrollmentEventSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['event_type', 'session', 'created_by']
    ordering_fields = ['created_at']
    ordering = ['-created_at']


class EnrollmentReceiptViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet pour consulter les récépissés d'enrôlement
    """
    queryset = EnrollmentReceipt.objects.all()
    serializer_class = EnrollmentReceiptSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['nin', 'session']
    search_fields = ['nin', 'receipt_number']
    ordering_fields = ['created_at']
    ordering = ['-created_at']
    
    @extend_schema(
        summary="Obtenir un récépissé par NIN",
        parameters=[
            OpenApiParameter(name='nin', description='NIN', required=True, type=str)
        ]
    )
    @action(detail=False, methods=['get'], url_path='by-nin/(?P<nin>[^/.]+)')
    def get_by_nin(self, request, nin=None):
        """Obtenir un récépissé par NIN"""
        try:
            receipt = get_object_or_404(EnrollmentReceipt, nin=nin)
            serializer = EnrollmentReceiptSerializer(receipt)
            return Response(serializer.data)
        except EnrollmentReceipt.DoesNotExist:
            return Response(
                {'error': 'Récépissé non trouvé'},
                status=status.HTTP_404_NOT_FOUND
            )


class EnrollmentStatsViewSet(viewsets.ViewSet):
    """
    ViewSet pour les statistiques d'enrôlement
    """
    # Dev-only: ouvrir pour tableau de bord
    permission_classes = [AllowAny]
    
    @extend_schema(
        summary="Obtenir les statistiques d'enrôlement",
        parameters=[
            OpenApiParameter(name='date_from', description='Date de début', required=False, type=str),
            OpenApiParameter(name='date_to', description='Date de fin', required=False, type=str),
            OpenApiParameter(name='channel', description='Canal', required=False, type=str),
        ]
    )
    @action(detail=False, methods=['get'])
    def get_stats(self, request):
        """Obtenir les statistiques d'enrôlement"""
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        channel = request.query_params.get('channel')
        
        # Construire la requête
        queryset = EnrollmentStatistics.objects.all()
        
        if date_from:
            queryset = queryset.filter(date__gte=date_from)
        
        if date_to:
            queryset = queryset.filter(date__lte=date_to)
        
        if channel:
            queryset = queryset.filter(channel=channel)
        
        # Calculer les statistiques
        stats = []
        for stat in queryset:
            success_rate = (stat.completed_sessions / stat.total_sessions * 100) if stat.total_sessions > 0 else 0
            abis_hit_rate = (stat.abis_hits / stat.total_sessions * 100) if stat.total_sessions > 0 else 0
            
            stats.append({
                'date': stat.date,
                'channel': stat.channel,
                'total_sessions': stat.total_sessions,
                'completed_sessions': stat.completed_sessions,
                'failed_sessions': stat.failed_sessions,
                'abis_hits': stat.abis_hits,
                'abis_reviews': stat.abis_reviews,
                'avg_processing_time_ms': stat.avg_processing_time_ms,
                'success_rate': round(success_rate, 2),
                'abis_hit_rate': round(abis_hit_rate, 2)
            })
        
        return Response(stats)


@permission_classes([AllowAny])
def health_check(request):
    """
    Endpoint de vérification de santé du service
    """
    return Response({
        'status': 'healthy',
        'service': 'Enrollment Gateway',
        'version': '1.0.0',
        'timestamp': datetime.now().isoformat()
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def dashboard_stats(request):
    """Statistiques agrégées pour le tableau de bord frontend"""
    try:
        # Totaux basés sur EnrollmentSession
        from .models import EnrollmentSession
        now = datetime.now()
        start_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        start_today = now.replace(hour=0, minute=0, second=0, microsecond=0)

        total_enrolled = EnrollmentSession.objects.filter(status='COMPLETED').count()
        enrollments_today = EnrollmentSession.objects.filter(status='COMPLETED', created_at__gte=start_today).count()
        enrollments_this_month = EnrollmentSession.objects.filter(status='COMPLETED', created_at__gte=start_month).count()

        # Par strate (si la strate est dans payload)
        by_strata = {}
        try:
            from django.db.models import Count
            strata_counts = (
                EnrollmentSession.objects
                .filter(status='COMPLETED')
                .values('payload__strata')
                .annotate(count=Count('id'))
            )
            for row in strata_counts:
                key = ','.join(row.get('payload__strata') or []) if isinstance(row.get('payload__strata'), list) else (row.get('payload__strata') or 'UNKNOWN')
                by_strata[key] = row['count']
        except Exception:
            by_strata = {}

        # Par province (si la localisation est fournie)
        by_province = {}
        try:
            from django.db.models import Count
            province_counts = (
                EnrollmentSession.objects
                .filter(status='COMPLETED')
                .values('location__province')
                .annotate(count=Count('id'))
            )
            for row in province_counts:
                key = row.get('location__province') or 'UNKNOWN'
                by_province[key] = row['count']
        except Exception:
            by_province = {}

        # Qualité des données (proxy via validations succès / total si dispo)
        try:
            total_sessions = EnrollmentSession.objects.count() or 1
            completed = EnrollmentSession.objects.filter(status='COMPLETED').count()
            quality_score = completed / total_sessions
        except Exception:
            quality_score = 0.9

        # Santé système (valeurs placeholder)
        system_health = {
            'status': 'HEALTHY',
            'uptime': 3600 * 24,  # 24h
            'response_time': 120,
        }

        return Response({
            'total_enrolled': total_enrolled,
            'enrollments_today': enrollments_today,
            'enrollments_this_month': enrollments_this_month,
            'by_strata': by_strata,
            'by_province': by_province,
            'quality_score': quality_score,
            'system_health': system_health,
        })
    except Exception as e:
        return Response({'error': str(e)}, status=500)
