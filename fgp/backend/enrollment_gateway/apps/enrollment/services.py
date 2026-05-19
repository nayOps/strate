"""
Services pour l'Enrollment Gateway
"""
import requests
import time
from django.conf import settings
from django.core.cache import cache
from .models import EnrollmentSession, EnrollmentEvent, EnrollmentValidation


class EnrollmentOrchestrator:
    """
    Orchestrateur principal pour le processus d'enrôlement
    """
    
    def __init__(self):
        self.fgp_core_url = settings.ENROLLMENT_SETTINGS['FGP_CORE_URL']
        self.extensions_service_url = settings.ENROLLMENT_SETTINGS['EXTENSIONS_SERVICE_URL']
        self.abis_service_url = settings.ENROLLMENT_SETTINGS['ABIS_SERVICE_URL']
    
    def process_enrollment(self, session_id):
        """
        Traite une session d'enrôlement complète
        """
        try:
            session = EnrollmentSession.objects.get(id=session_id)
            
            # Mise à jour du statut
            session.update_progress(10, 'VALIDATING')
            self._create_event(session, 'validation_started', 'Début de la validation')
            
            # Étape 1: Validation des données
            validation_result = self._validate_enrollment_data(session)
            if not validation_result['success']:
                session.mark_failed(f"Échec de validation: {validation_result['errors']}")
                return False
            
            session.update_progress(30, 'ABIS_CHECK')
            self._create_event(session, 'abis_check_started', 'Début de la vérification ABIS')
            
            # Étape 2: Vérification ABIS (déduplication)
            abis_result = self._check_abis_duplicates(session)
            if abis_result['decision'] == 'HIT':
                session.mark_failed("Doublon biométrique détecté")
                session.abis_result = abis_result
                session.save()
                return False
            elif abis_result['decision'] == 'REVIEW':
                session.update_progress(50, 'REVIEW')
                session.abis_result = abis_result
                session.save()
                self._create_event(session, 'abis_review_required', 'Révision manuelle requise')
                return True  # En attente de révision
            
            session.update_progress(60, 'PROCESSING')
            
            # Étape 3: Création dans FGP Core
            fgp_result = self._create_fgp_core(session)
            if not fgp_result['success']:
                session.mark_failed(f"Échec création FGP Core: {fgp_result['error']}")
                return False
            
            session.nin = fgp_result['nin']
            session.fgp_core_status = 'created'
            session.update_progress(70, 'PROCESSING')
            self._create_event(session, 'fgp_core_created', f'NIN généré: {session.nin}')
            
            # Étape 4: Création des extensions
            extensions_result = self._create_extensions(session)
            if not extensions_result['success']:
                session.mark_failed(f"Échec création extensions: {extensions_result['error']}")
                return False
            
            session.extensions_status = extensions_result['status']
            session.update_progress(90, 'PROCESSING')
            self._create_event(session, 'extensions_created', 'Extensions créées avec succès')
            
            # Étape 5: Finalisation
            session.mark_completed(session.nin)
            session.abis_result = abis_result
            processing_time = int((time.time() - session.created_at.timestamp()) * 1000)
            session.processing_time_ms = processing_time
            session.save()
            
            self._create_event(session, 'session_completed', f'Session terminée avec succès - NIN: {session.nin}')
            
            # Générer le récépissé
            self._generate_receipt(session)
            
            return True
            
        except Exception as e:
            session.mark_failed(f"Erreur lors du traitement: {str(e)}")
            self._create_event(session, 'session_failed', f'Erreur: {str(e)}')
            return False
    
    def _validate_enrollment_data(self, session):
        """
        Valide les données d'enrôlement
        """
        try:
            from .validation_service import ValidationService
            validator = ValidationService()
            
            # Validation du schéma
            schema_validation = validator.validate_schema(session.payload)
            if not schema_validation['valid']:
                return {'success': False, 'errors': schema_validation['errors']}
            
            # Validation métier
            business_validation = validator.validate_business_rules(session.payload)
            if not business_validation['valid']:
                return {'success': False, 'errors': business_validation['errors']}
            
            # Validation biométrique
            biometric_validation = validator.validate_biometrics(session.payload.get('biometrics', {}))
            if not biometric_validation['valid']:
                return {'success': False, 'errors': biometric_validation['errors']}
            
            return {'success': True, 'errors': []}
            
        except Exception as e:
            return {'success': False, 'errors': [str(e)]}
    
    def _check_abis_duplicates(self, session):
        """
        Vérifie les doublons biométriques via ABIS
        """
        try:
            from .abis_service import ABISService
            abis_service = ABISService()
            
            # Préparer les données biométriques pour ABIS
            biometric_data = session.payload.get('biometrics', {})
            
            # Recherche 1:N
            search_result = abis_service.search_duplicates(biometric_data)
            
            return search_result
            
        except Exception as e:
            return {
                'decision': 'ERROR',
                'error': str(e),
                'matches': []
            }
    
    def _create_fgp_core(self, session):
        """
        Crée l'enregistrement dans FGP Core
        """
        try:
            core_data = session.payload['core']
            core_data['nin'] = None  # Sera généré par FGP Core
            
            response = requests.post(
                f"{self.fgp_core_url}/api/v1/core/persons/",
                json=core_data,
                timeout=30
            )
            
            if response.status_code == 201:
                data = response.json()
                return {
                    'success': True,
                    'nin': data['nin'],
                    'data': data
                }
            else:
                return {
                    'success': False,
                    'error': f"Erreur FGP Core: {response.status_code} - {response.text}"
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _create_extensions(self, session):
        """
        Crée les extensions par strate
        """
        try:
            strata = session.payload.get('strata', [])
            extensions = session.payload.get('extensions', {})
            nin = session.nin
            
            results = {}
            
            for strate in strata:
                extension_data = extensions.get(strate.lower(), {})
                extension_data['nin'] = nin
                
                response = requests.post(
                    f"{self.extensions_service_url}/api/v1/extensions/{strate.lower()}/",
                    json=extension_data,
                    timeout=30
                )
                
                if response.status_code == 201:
                    results[strate] = 'created'
                else:
                    results[strate] = f"error: {response.status_code}"
            
            return {
                'success': True,
                'status': results
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _generate_receipt(self, session):
        """
        Génère le récépissé d'enrôlement
        """
        try:
            from .receipt_service import ReceiptService
            receipt_service = ReceiptService()
            
            receipt = receipt_service.generate_receipt(session)
            
            self._create_event(
                session,
                'receipt_generated',
                f'Récépissé généré: {receipt.receipt_number}'
            )
            
        except Exception as e:
            self._create_event(
                session,
                'receipt_error',
                f'Erreur génération récépissé: {str(e)}'
            )
    
    def _create_event(self, session, event_type, message, event_data=None):
        """
        Crée un événement d'enrôlement
        """
        EnrollmentEvent.objects.create(
            session=session,
            event_type=event_type,
            event_data=event_data or {},
            message=message
        )


class ValidationService:
    """
    Service de validation des données d'enrôlement
    """
    
    def __init__(self):
        self.required_core_fields = [
            'nom', 'prenom', 'sexe', 'date_naissance', 'lieu_naissance',
            'province_naissance', 'nationalite', 'province_residence'
        ]
        
        self.required_biometric_fields = ['face', 'fingerprints']
    
    def validate_schema(self, payload):
        """
        Valide le schéma JSON du payload
        """
        errors = []
        
        # Vérifier les champs obligatoires du niveau supérieur
        required_fields = ['core', 'biometrics', 'strata']
        for field in required_fields:
            if field not in payload:
                errors.append(f"Champ obligatoire manquant: {field}")
        
        # Vérifier les champs obligatoires du core
        if 'core' in payload:
            core_data = payload['core']
            for field in self.required_core_fields:
                if field not in core_data or not core_data[field]:
                    errors.append(f"Champ core obligatoire manquant: {field}")
        
        # Vérifier les données biométriques
        if 'biometrics' in payload:
            biometric_data = payload['biometrics']
            for field in self.required_biometric_fields:
                if field not in biometric_data or not biometric_data[field]:
                    errors.append(f"Donnée biométrique obligatoire manquante: {field}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
    
    def validate_business_rules(self, payload):
        """
        Valide les règles métier
        """
        errors = []
        
        # Validation de l'âge minimum (18 ans pour électeurs)
        if 'strata' in payload and 'ELECTEUR' in payload['strata']:
            if 'core' in payload:
                from datetime import datetime, date
                try:
                    birth_date = datetime.strptime(payload['core']['date_naissance'], '%Y-%m-%d').date()
                    today = date.today()
                    age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
                    
                    if age < 18:
                        errors.append("Âge insuffisant pour l'enrôlement électoral (minimum 18 ans)")
                except ValueError:
                    errors.append("Format de date de naissance invalide")
        
        # Validation du format de téléphone
        if 'core' in payload and 'telephone' in payload['core']:
            phone = payload['core']['telephone']
            if phone and not phone.startswith('+243'):
                errors.append("Numéro de téléphone doit commencer par +243")
        
        # Validation des strates
        if 'strata' in payload:
            valid_strata = ['ELEVES', 'ETUDIANTS', 'ELECTEURS', 'PNC', 'FARDC', 'PRISON', 'REFUGIE', 'ENFANT', 'FONCTIONNAIRE']
            for strate in payload['strata']:
                if strate not in valid_strata:
                    errors.append(f"Strate invalide: {strate}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
    
    def validate_biometrics(self, biometric_data):
        """
        Valide les données biométriques
        """
        errors = []
        
        # Vérifier la qualité des données biométriques
        quality_threshold = settings.ENROLLMENT_SETTINGS.get('BIOMETRIC_QUALITY_THRESHOLD', 0.7)
        
        for biometric_type, data in biometric_data.items():
            if isinstance(data, dict) and 'quality' in data:
                quality = data['quality']
                if quality < quality_threshold:
                    errors.append(f"Qualité biométrique insuffisante pour {biometric_type}: {quality} < {quality_threshold}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }


class ABISService:
    """
    Service ABIS pour la déduplication biométrique
    """
    
    def __init__(self):
        self.abis_url = settings.ENROLLMENT_SETTINGS['ABIS_SERVICE_URL']
        self.face_threshold = settings.ENROLLMENT_SETTINGS.get('ABIS_FACE_THRESHOLD', 0.8)
        self.fingerprint_threshold = settings.ENROLLMENT_SETTINGS.get('ABIS_FINGERPRINT_THRESHOLD', 0.9)
    
    def search_duplicates(self, biometric_data):
        """
        Recherche des doublons biométriques
        """
        try:
            # Préparer les données pour ABIS
            search_payload = {
                'templates': []
            }
            
            for biometric_type, data in biometric_data.items():
                if isinstance(data, dict) and 'ref' in data:
                    template_data = {
                        'type': biometric_type,
                        'data': data['ref'],
                        'quality': data.get('quality', 1.0)
                    }
                    search_payload['templates'].append(template_data)
            
            # Appel à ABIS
            response = requests.post(
                f"{self.abis_url}/api/v1/abis/search/",
                json=search_payload,
                timeout=60
            )
            
            if response.status_code == 200:
                abis_result = response.json()
                
                # Analyser les résultats
                return self._analyze_abis_result(abis_result)
            else:
                return {
                    'decision': 'ERROR',
                    'error': f"Erreur ABIS: {response.status_code}",
                    'matches': []
                }
                
        except Exception as e:
            return {
                'decision': 'ERROR',
                'error': str(e),
                'matches': []
            }
    
    def _analyze_abis_result(self, abis_result):
        """
        Analyse les résultats ABIS et prend une décision
        """
        matches = abis_result.get('matches', [])
        
        if not matches:
            return {
                'decision': 'NO_HIT',
                'matches': [],
                'max_score': 0.0
            }
        
        # Trouver le meilleur match
        best_match = max(matches, key=lambda x: x.get('similarity_score', 0))
        max_score = best_match.get('similarity_score', 0)
        
        # Déterminer la décision basée sur le seuil
        if max_score >= self.face_threshold:
            decision = 'HIT'
        elif max_score >= 0.7:  # Zone grise
            decision = 'REVIEW'
        else:
            decision = 'NO_HIT'
        
        return {
            'decision': decision,
            'matches': matches,
            'max_score': max_score,
            'best_match': best_match
        }


class ReceiptService:
    """
    Service de génération de récépissés
    """
    
    def generate_receipt(self, session):
        """
        Génère un récépissé d'enrôlement
        """
        from .models import EnrollmentReceipt
        import qrcode
        import io
        import base64
        
        # Générer le numéro de récépissé
        receipt_number = f"REC-{session.nin}-{session.created_at.strftime('%Y%m%d%H%M%S')}"
        
        # Contenu du récépissé
        receipt_content = {
            'receipt_number': receipt_number,
            'nin': session.nin,
            'full_name': self._get_full_name(session.payload['core']),
            'enrollment_date': session.completed_at.isoformat(),
            'channel': session.channel,
            'location': session.location,
            'strata': session.payload.get('strata', []),
            'operator_id': session.operator_id,
            'device_id': session.device_id
        }
        
        # Générer le QR code
        qr_data = {
            'nin': session.nin,
            'receipt_number': receipt_number,
            'verification_url': f"https://fgp.rdc/verify/{receipt_number}"
        }
        
        qr_code = qrcode.QRCode(version=1, box_size=10, border=5)
        qr_code.add_data(json.dumps(qr_data))
        qr_code.make(fit=True)
        
        # Convertir en base64
        img_buffer = io.BytesIO()
        qr_code.make_image().save(img_buffer, format='PNG')
        qr_code_b64 = base64.b64encode(img_buffer.getvalue()).decode()
        
        # Créer le récépissé
        receipt = EnrollmentReceipt.objects.create(
            session=session,
            nin=session.nin,
            receipt_number=receipt_number,
            receipt_content=receipt_content,
            qr_code_data=qr_code_b64,
            expires_at=session.completed_at + timedelta(days=365)  # Valide 1 an
        )
        
        return receipt
    
    def _get_full_name(self, core_data):
        """
        Construit le nom complet
        """
        name_parts = [core_data.get('nom', ''), core_data.get('postnom', ''), core_data.get('prenom', '')]
        return ' '.join(filter(None, name_parts))
