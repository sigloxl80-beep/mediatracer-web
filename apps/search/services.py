import hashlib
import requests
import imagehash
import base64
import hmac
import time
import uuid
from PIL import Image
from io import BytesIO
from django.conf import settings


class ImageSearchService:
    """Servicio de búsqueda inversa para imágenes usando Google Vision y TinEye."""

    def get_image_hash(self, image_data: bytes) -> str:
        img = Image.open(BytesIO(image_data))
        return str(imagehash.phash(img))

    def get_md5(self, data: bytes) -> str:
        return hashlib.md5(data).hexdigest()

    def search_google_vision(self, image_data: bytes) -> list:
        """Busca la imagen usando Google Cloud Vision API."""
        results = []
        api_key = settings.GOOGLE_VISION_API_KEY
        if not api_key:
            return results

        encoded = base64.b64encode(image_data).decode('utf-8')
        payload = {
            "requests": [{
                "image": {"content": encoded},
                "features": [
                    {"type": "WEB_DETECTION", "maxResults": 10},
                ]
            }]
        }
        try:
            response = requests.post(
                f"https://vision.googleapis.com/v1/images:annotate?key={api_key}",
                json=payload, timeout=15
            )
            data = response.json()
            web = data.get('responses', [{}])[0].get('webDetection', {})

            for page in web.get('pagesWithMatchingImages', []):
                results.append({
                    'source_name': 'Google Vision',
                    'original_url': page.get('url', ''),
                    'title': page.get('pageTitle', ''),
                    'score': 0.95,
                    'confidence': 'high',
                })

            for entity in web.get('webEntities', []):
                if entity.get('score', 0) > 0.5:
                    results.append({
                        'source_name': 'Google Vision (entidad)',
                        'original_url': entity.get('entityId', ''),
                        'title': entity.get('description', ''),
                        'score': entity.get('score', 0),
                        'confidence': 'high' if entity.get('score', 0) > 0.8 else 'medium',
                    })
        except Exception as e:
            print(f"Error Google Vision: {e}")

        return results

    def search_tineye(self, image_data: bytes) -> list:
        """Busca la imagen usando TinEye API."""
        results = []
        api_key = settings.TINEYE_API_KEY
        if not api_key:
            return results

        try:
            response = requests.post(
                'https://api.tineye.com/rest/search/',
                headers={'Authorization': f'Bearer {api_key}'},
                files={'image': ('image.jpg', image_data, 'image/jpeg')},
                timeout=20
            )
            data = response.json()
            for match in data.get('results', {}).get('matches', []):
                results.append({
                    'source_name': 'TinEye',
                    'original_url': match.get('image_url', ''),
                    'thumbnail_url': match.get('thumbnail_url', ''),
                    'title': match.get('domain', ''),
                    'score': match.get('score', 0.5),
                    'confidence': 'high',
                })
        except Exception as e:
            print(f"Error TinEye: {e}")

        return results

    def search(self, image_data: bytes) -> tuple:
        """Ejecuta todos los servicios de búsqueda de imagen y retorna hash + resultados."""
        file_hash = self.get_image_hash(image_data)
        results = []
        results.extend(self.search_google_vision(image_data))
        results.extend(self.search_tineye(image_data))
        # Deduplicar por URL
        seen = set()
        unique = []
        for r in results:
            if r['original_url'] not in seen and r['original_url']:
                seen.add(r['original_url'])
                unique.append(r)
        return file_hash, unique


class AudioSearchService:
    """Servicio de búsqueda para audio usando ACRCloud."""

    def get_audio_hash(self, audio_data: bytes) -> str:
        return hashlib.sha256(audio_data[:8192]).hexdigest()

    def search_acrcloud(self, audio_data: bytes) -> list:
        """Identifica el audio usando ACRCloud."""
        results = []
        host = settings.ACRCLOUD_HOST
        access_key = settings.ACRCLOUD_ACCESS_KEY
        secret_key = settings.ACRCLOUD_SECRET_KEY

        if not all([host, access_key, secret_key]):
            return results

        http_method = 'POST'
        http_uri = '/v1/identify'
        data_type = 'audio'
        signature_version = '1'
        timestamp = str(int(time.time()))

        string_to_sign = '\n'.join([http_method, http_uri, access_key, data_type, signature_version, timestamp])
        sign = base64.b64encode(
            hmac.new(secret_key.encode('ascii'), string_to_sign.encode('ascii'), digestmod='SHA1').digest()
        ).decode('ascii')

        try:
            response = requests.post(
                f'https://{host}/v1/identify',
                files={'sample': ('audio.mp3', audio_data, 'audio/mpeg')},
                data={
                    'access_key': access_key,
                    'data_type': data_type,
                    'signature_version': signature_version,
                    'signature': sign,
                    'timestamp': timestamp,
                    'sample_bytes': len(audio_data),
                },
                timeout=20
            )
            data = response.json()
            if data.get('status', {}).get('code') == 0:
                for track in data.get('metadata', {}).get('music', []):
                    title = track.get('title', '')
                    artists = ', '.join(a['name'] for a in track.get('artists', []))
                    label = track.get('label', '')
                    ext_meta = track.get('external_metadata', {})
                    spotify_url = ext_meta.get('spotify', {}).get('track', {}).get('id', '')
                    youtube_url = ext_meta.get('youtube', {}).get('vid', '')

                    results.append({
                        'source_name': 'ACRCloud / Spotify',
                        'original_url': f'https://open.spotify.com/track/{spotify_url}' if spotify_url else '',
                        'title': f'{title} — {artists}',
                        'description': f'Sello: {label}',
                        'score': track.get('score', 0) / 100,
                        'confidence': 'high',
                    })
                    if youtube_url:
                        results.append({
                            'source_name': 'YouTube',
                            'original_url': f'https://www.youtube.com/watch?v={youtube_url}',
                            'title': f'{title} — {artists}',
                            'score': 0.9,
                            'confidence': 'high',
                        })
        except Exception as e:
            print(f"Error ACRCloud: {e}")

        return results

    def search(self, audio_data: bytes) -> tuple:
        file_hash = self.get_audio_hash(audio_data)
        results = self.search_acrcloud(audio_data)
        return file_hash, results


class VideoSearchService:
    """Servicio de búsqueda para video: extrae frame + audio y busca ambos."""

    def get_video_hash(self, video_data: bytes) -> str:
        return hashlib.sha256(video_data[:16384]).hexdigest()

    def extract_first_frame(self, video_path: str) -> bytes:
        """Extrae el primer frame del video como imagen JPEG."""
        try:
            import subprocess
            import tempfile
            import os
            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
                tmp_path = tmp.name
            subprocess.run(
                ['ffmpeg', '-i', video_path, '-vframes', '1', '-q:v', '2', tmp_path, '-y'],
                capture_output=True, timeout=30
            )
            with open(tmp_path, 'rb') as f:
                frame_data = f.read()
            os.unlink(tmp_path)
            return frame_data
        except Exception as e:
            print(f"Error extrayendo frame: {e}")
            return b''

    def search(self, video_data: bytes, video_path: str = '') -> tuple:
        file_hash = self.get_video_hash(video_data)
        results = []

        # Buscar por frame de imagen
        if video_path:
            frame = self.extract_first_frame(video_path)
            if frame:
                img_service = ImageSearchService()
                _, img_results = img_service.search(frame)
                for r in img_results:
                    r['source_name'] += ' (frame de video)'
                results.extend(img_results)

        return file_hash, results


def get_search_service(media_type: str):
    """Factory que retorna el servicio correcto según el tipo de media."""
    services = {
        'image': ImageSearchService(),
        'audio': AudioSearchService(),
        'video': VideoSearchService(),
    }
    return services.get(media_type)
