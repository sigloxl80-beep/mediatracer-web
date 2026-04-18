from django import forms


class MediaUploadForm(forms.Form):
    file = forms.FileField(
        required=False,
        label='Archivo',
        widget=forms.ClearableFileInput(attrs={'accept': 'image/*,audio/*,video/*'}),
        help_text='Imagen, audio o video (máx. 50 MB)'
    )
    source_url = forms.URLField(
        required=False,
        label='URL del archivo',
        widget=forms.URLInput(attrs={'placeholder': 'https://ejemplo.com/imagen.jpg'}),
        help_text='Pega la URL directa del archivo multimedia'
    )

    def clean(self):
        cleaned = super().clean()
        file = cleaned.get('file')
        url = cleaned.get('source_url')
        if not file and not url:
            raise forms.ValidationError('Debes subir un archivo o pegar una URL.')
        if file and url:
            raise forms.ValidationError('Solo puedes usar una opción: archivo o URL.')
        return cleaned
