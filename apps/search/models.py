from django.db import models
from django.contrib.auth.models import User
import uuid


class MediaFile(models.Model):
    """Modelo que representa un archivo multimedia subido por el usuario."""

    MEDIA_TYPE_CHOICES = [
        ('image', 'Imagen'),
        ('audio', 'Audio'),
        ('video', 'Video'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pendiente'),
        ('processing', 'Procesando'),
        ('completed', 'Completado'),
        ('error', 'Error'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='media_files')
    file = models.FileField(upload_to='uploads/%Y/%m/%d/', null=True, blank=True)
    source_url = models.URLField(max_length=2000, null=True, blank=True)
    media_type = models.CharField(max_length=10, choices=MEDIA_TYPE_CHOICES)
    original_filename = models.CharField(max_length=255, blank=True)
    file_hash = models.CharField(max_length=128, blank=True, db_index=True)
    file_size = models.PositiveIntegerField(default=0)
    mime_type = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Archivo multimedia'
        verbose_name_plural = 'Archivos multimedia'

    def __str__(self):
        return f"{self.get_media_type_display()} - {self.original_filename or self.source_url or str(self.id)}"

    @property
    def results_count(self):
        return self.results.count()


class SearchResult(models.Model):
    """Modelo que almacena cada resultado de búsqueda encontrado para un archivo."""

    CONFIDENCE_CHOICES = [
        ('high', 'Alta'),
        ('medium', 'Media'),
        ('low', 'Baja'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    media_file = models.ForeignKey(MediaFile, on_delete=models.CASCADE, related_name='results')
    source_name = models.CharField(max_length=200)
    original_url = models.URLField(max_length=2000)
    thumbnail_url = models.URLField(max_length=2000, blank=True)
    title = models.CharField(max_length=500, blank=True)
    description = models.TextField(blank=True)
    score = models.FloatField(default=0.0)
    confidence = models.CharField(max_length=10, choices=CONFIDENCE_CHOICES, default='medium')
    found_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-score']
        verbose_name = 'Resultado de búsqueda'
        verbose_name_plural = 'Resultados de búsqueda'

    def __str__(self):
        return f"{self.source_name}: {self.original_url[:80]}"

    @property
    def score_percent(self):
        return round(self.score * 100, 1)
