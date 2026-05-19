"""
URLs pour l'application Core
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'persons', views.PersonCoreViewSet)
router.register(r'strata', views.StrataMembershipViewSet)
router.register(r'documents', views.DocumentViewSet)

urlpatterns = [
    # API Endpoints
    path('', include(router.urls)),
    
    # Health check
    path('health/', views.health_check, name='health-check'),
    
    # NIN generation
    path('nin/generate/', views.generate_nin, name='generate-nin'),
    
    # Search endpoints
    path('search/', views.search_persons, name='search-persons'),
    path('search/by-nin/<str:nin>/', views.get_person_by_nin, name='get-person-by-nin'),
    path('search/by-phone/<str:phone>/', views.get_person_by_phone, name='get-person-by-phone'),
]
