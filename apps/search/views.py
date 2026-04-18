import mimetypes
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.conf import settings
from django.core.paginator import Paginator
from .models import MediaFile, SearchResult
from .services import get_search_service
from .forms import MediaUploadForm


# ──────────────────────────────────────────────
# SearchController
# ──────────────────────────────────────────────

@login_required
def search_home(request):
    """Vista principal: formulario de carga."""
    form = MediaUploadForm()
    recent = MediaFile.objects.filter(user=request.user).order_by('-created_at')[:5]
    return render(request, 'search/home.html', {'form': form, 'recent': recent})


@login_required
def search_submit(request):
    """Controlador que recibe el archivo o URL, detecta tipo, ejecuta búsqueda y guarda."""
    if request.method != 'POST':
        return redirect('search:home')

    form = MediaUploadForm(request.POST, request.FILES)
    if not form.is_valid():
        messages.error(request, 'Por favor corrige los errores del formulario.')
        return render(request, 'search/home.html', {'form': form})

    uploaded_file = request.FILES.get('file')
    source_url = form.cleaned_data.get('source_url', '').strip()

    # Determinar tipo de medio
    media_type, mime_type, file_data, filename = _resolve_input(uploaded_file, source_url)

    if not media_type:
        messages.error(request, 'Tipo de archivo no soportado. Acepta imágenes, audio y video.')
        return render(request, 'search/home.html', {'form': form})

    # Crear registro en BD
    media_file = MediaFile(
        user=request.user,
        media_type=media_type,
        mime_type=mime_type,
        original_filename=filename,
        source_url=source_url if source_url else None,
        file_size=len(file_data),
        status='processing',
    )
    if uploaded_file:
        media_file.file = uploaded_file
    media_file.save()

    # Ejecutar búsqueda
    service = get_search_service(media_type)
    try:
        if media_type == 'video' and uploaded_file:
            file_hash, results = service.search(file_data, media_file.file.path)
        else:
            file_hash, results = service.search(file_data)

        media_file.file_hash = file_hash
        media_file.status = 'completed'
        media_file.save()

        # Guardar resultados
        for r in results:
            SearchResult.objects.create(
                media_file=media_file,
                source_name=r.get('source_name', ''),
                original_url=r.get('original_url', ''),
                thumbnail_url=r.get('thumbnail_url', ''),
                title=r.get('title', ''),
                description=r.get('description', ''),
                score=r.get('score', 0.0),
                confidence=r.get('confidence', 'medium'),
            )
    except Exception as e:
        media_file.status = 'error'
        media_file.error_message = str(e)
        media_file.save()
        messages.error(request, f'Error durante la búsqueda: {e}')

    return redirect('search:results', pk=media_file.pk)


def _resolve_input(uploaded_file, source_url):
    """Determina tipo de media, mime, datos y nombre a partir del input del usuario."""
    if uploaded_file:
        mime_type = uploaded_file.content_type or mimetypes.guess_type(uploaded_file.name)[0] or ''
        file_data = uploaded_file.read()
        uploaded_file.seek(0)
        filename = uploaded_file.name
    elif source_url:
        try:
            resp = __import__('requests').get(source_url, timeout=15, stream=True)
            mime_type = resp.headers.get('content-type', '').split(';')[0].strip()
            file_data = resp.content
            filename = source_url.split('/')[-1][:255]
        except Exception:
            return None, None, None, None
    else:
        return None, None, None, None

    if mime_type in settings.ALLOWED_IMAGE_TYPES:
        media_type = 'image'
    elif mime_type in settings.ALLOWED_AUDIO_TYPES:
        media_type = 'audio'
    elif mime_type in settings.ALLOWED_VIDEO_TYPES:
        media_type = 'video'
    else:
        return None, mime_type, file_data, filename

    return media_type, mime_type, file_data, filename


# ──────────────────────────────────────────────
# ResultController
# ──────────────────────────────────────────────

@login_required
def search_results(request, pk):
    """Muestra los resultados de una búsqueda específica."""
    media_file = get_object_or_404(MediaFile, pk=pk, user=request.user)
    results = media_file.results.all().order_by('-score')
    return render(request, 'search/results.html', {
        'media_file': media_file,
        'results': results,
    })


@login_required
def search_status_api(request, pk):
    """API endpoint para consultar estado de una búsqueda (polling)."""
    media_file = get_object_or_404(MediaFile, pk=pk, user=request.user)
    return JsonResponse({
        'status': media_file.status,
        'results_count': media_file.results_count,
    })


# ──────────────────────────────────────────────
# HistoryController
# ──────────────────────────────────────────────

@login_required
def search_history(request):
    """Lista el historial de búsquedas del usuario con paginación."""
    qs = MediaFile.objects.filter(user=request.user).prefetch_related('results')
    media_filter = request.GET.get('type', '')
    if media_filter in ['image', 'audio', 'video']:
        qs = qs.filter(media_type=media_filter)

    paginator = Paginator(qs, 10)
    page = paginator.get_page(request.GET.get('page', 1))

    return render(request, 'search/history.html', {
        'page_obj': page,
        'media_filter': media_filter,
    })


@login_required
def search_delete(request, pk):
    """Elimina una búsqueda del historial."""
    media_file = get_object_or_404(MediaFile, pk=pk, user=request.user)
    if request.method == 'POST':
        media_file.delete()
        messages.success(request, 'Búsqueda eliminada correctamente.')
    return redirect('search:history')
