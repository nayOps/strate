"""
Modèles pour la gestion biométrique
"""
from django.db import models
from apps.core.models import PersonCore


class BiometricData(models.Model):
    """
    Données biométriques d'une personne
    """
    
    # Qualité minimale acceptable
    MIN_QUALITY = 0.7
    
    nin = models.OneToOneField(
        PersonCore,
        on_delete=models.CASCADE,
        related_name='biometric_data',
        primary_key=True,
        help_text="Personne concernée"
    )
    
    # Photo faciale
    photo_uri = models.URLField(
        blank=True,
        null=True,
        help_text="URI de la photo faciale"
    )
    photo_hash = models.CharField(
        max_length=64,
        blank=True,
        null=True,
        help_text="Hash SHA-256 de la photo"
    )
    photo_quality = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        blank=True,
        null=True,
        help_text="Qualité de la photo (0.0 à 1.0)"
    )
    
    # Empreintes digitales
    fingerprints_uri = models.URLField(
        blank=True,
        null=True,
        help_text="URI des empreintes digitales"
    )
    fingerprints_hash = models.CharField(
        max_length=64,
        blank=True,
        null=True,
        help_text="Hash SHA-256 des empreintes"
    )
    fingerprints_quality = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        blank=True,
        null=True,
        help_text="Qualité des empreintes (0.0 à 1.0)"
    )
    
    # Iris (optionnel)
    iris_uri = models.URLField(
        blank=True,
        null=True,
        help_text="URI de l'iris"
    )
    iris_hash = models.CharField(
        max_length=64,
        blank=True,
        null=True,
        help_text="Hash SHA-256 de l'iris"
    )
    iris_quality = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        blank=True,
        null=True,
        help_text="Qualité de l'iris (0.0 à 1.0)"
    )
    
    # Signature
    signature_uri = models.URLField(
        blank=True,
        null=True,
        help_text="URI de la signature"
    )
    signature_hash = models.CharField(
        max_length=64,
        blank=True,
        null=True,
        help_text="Hash SHA-256 de la signature"
    )
    
    # Métadonnées
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.CharField(max_length=100, blank=True, null=True)
    
    class Meta:
        db_table = 'fgp_biometric'
        verbose_name = 'Données biométriques'
        verbose_name_plural = 'Données biométriques'
    
    def __str__(self):
        return f"Biométrie - {self.nin.nin}"
    
    def is_photo_valid(self):
        """Vérifie si la photo est valide"""
        return (
            self.photo_uri and 
            self.photo_hash and 
            self.photo_quality and 
            self.photo_quality >= self.MIN_QUALITY
        )
    
    def is_fingerprints_valid(self):
        """Vérifie si les empreintes sont valides"""
        return (
            self.fingerprints_uri and 
            self.fingerprints_hash and 
            self.fingerprints_quality and 
            self.fingerprints_quality >= self.MIN_QUALITY
        )
    
    def is_iris_valid(self):
        """Vérifie si l'iris est valide"""
        return (
            self.iris_uri and 
            self.iris_hash and 
            self.iris_quality and 
            self.iris_quality >= self.MIN_QUALITY
        )
    
    def get_biometric_score(self):
        """Calcule un score global de qualité biométrique"""
        scores = []
        if self.photo_quality:
            scores.append(float(self.photo_quality))
        if self.fingerprints_quality:
            scores.append(float(self.fingerprints_quality))
        if self.iris_quality:
            scores.append(float(self.iris_quality))
        
        if not scores:
            return 0.0
        
        return sum(scores) / len(scores)


class BiometricTemplate(models.Model):
    """
    Gabarits biométriques pour la déduplication
    """
    
    TEMPLATE_TYPES = [
        ('face', 'Face'),
        ('fingerprint', 'Empreinte digitale'),
        ('iris', 'Iris'),
    ]
    
    nin = models.ForeignKey(
        PersonCore,
        on_delete=models.CASCADE,
        related_name='biometric_templates',
        help_text="Personne concernée"
    )
    template_type = models.CharField(
        max_length=20,
        choices=TEMPLATE_TYPES,
        help_text="Type de gabarit"
    )
    template_data = models.BinaryField(
        help_text="Données du gabarit biométrique"
    )
    template_hash = models.CharField(
        max_length=64,
        help_text="Hash du gabarit"
    )
    quality_score = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        help_text="Score de qualité du gabarit"
    )
    
    # Métadonnées
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.CharField(max_length=100, blank=True, null=True)
    
    class Meta:
        db_table = 'fgp_biometric_templates'
        verbose_name = 'Gabarit biométrique'
        verbose_name_plural = 'Gabarits biométriques'
        unique_together = ['nin', 'template_type']
        indexes = [
            models.Index(fields=['template_type']),
            models.Index(fields=['quality_score']),
        ]
    
    def __str__(self):
        return f"{self.nin.nin} - {self.get_template_type_display()}"


class BiometricMatch(models.Model):
    """
    Résultats de correspondance biométrique
    """
    
    MATCH_TYPES = [
        ('face', 'Face'),
        ('fingerprint', 'Empreinte digitale'),
        ('iris', 'Iris'),
        ('multimodal', 'Multimodal'),
    ]
    
    DECISION_CHOICES = [
        ('HIT', 'Correspondance trouvée'),
        ('NO_HIT', 'Aucune correspondance'),
        ('REVIEW', 'À réviser'),
    ]
    
    REVIEW_DECISION_CHOICES = [
        ('CONFIRMED', 'Confirmé'),
        ('REJECTED', 'Rejeté'),
        ('PENDING', 'En attente'),
    ]
    
    # Personne candidate
    nin_candidate = models.ForeignKey(
        PersonCore,
        on_delete=models.CASCADE,
        related_name='candidate_matches',
        help_text="Personne candidate"
    )
    
    # Personne existante (si correspondance trouvée)
    nin_existing = models.ForeignKey(
        PersonCore,
        on_delete=models.CASCADE,
        related_name='existing_matches',
        blank=True,
        null=True,
        help_text="Personne existante correspondante"
    )
    
    match_type = models.CharField(
        max_length=20,
        choices=MATCH_TYPES,
        help_text="Type de correspondance"
    )
    similarity_score = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        help_text="Score de similarité (0.0000 à 1.0000)"
    )
    threshold = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        help_text="Seuil de décision"
    )
    decision = models.CharField(
        max_length=20,
        choices=DECISION_CHOICES,
        help_text="Décision automatique"
    )
    
    # Révision manuelle
    reviewed_by = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Révisé par"
    )
    reviewed_at = models.DateTimeField(
        blank=True,
        null=True,
        help_text="Date de révision"
    )
    review_decision = models.CharField(
        max_length=20,
        choices=REVIEW_DECISION_CHOICES,
        blank=True,
        null=True,
        help_text="Décision de révision"
    )
    review_notes = models.TextField(
        blank=True,
        null=True,
        help_text="Notes de révision"
    )
    
    # Métadonnées
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'abis_matches'
        verbose_name = 'Correspondance biométrique'
        verbose_name_plural = 'Correspondances biométriques'
        indexes = [
            models.Index(fields=['nin_candidate']),
            models.Index(fields=['nin_existing']),
            models.Index(fields=['decision']),
            models.Index(fields=['similarity_score']),
        ]
    
    def __str__(self):
        return f"Match {self.match_type} - {self.nin_candidate.nin} vs {self.nin_existing.nin if self.nin_existing else 'N/A'}"
    
    def is_above_threshold(self):
        """Vérifie si le score est au-dessus du seuil"""
        return float(self.similarity_score) >= float(self.threshold)
    
    def needs_review(self):
        """Vérifie si une révision manuelle est nécessaire"""
        return self.decision == 'REVIEW' or not self.reviewed_by
    
    def is_confirmed_match(self):
        """Vérifie si la correspondance est confirmée"""
        return (
            self.decision == 'HIT' and 
            self.review_decision == 'CONFIRMED'
        )
