from django.contrib import admin
from .models import MediaFile, SearchResult


class SearchResultInline(admin.TabularInline):
    model = SearchResult
    extra = 0
    readonly_fields = ('source_name', 'original_url', 'score', 'confidence', 'found_at')


@admin.register(MediaFile)
class MediaFileAdmin(admin.ModelAdmin):
    list_display = ('original_filename', 'user', 'media_type', 'status', 'results_count', 'created_at')
    list_filter = ('media_type', 'status', 'created_at')
    search_fields = ('original_filename', 'source_url', 'user__username')
    readonly_fields = ('id', 'file_hash', 'created_at', 'updated_at')
    inlines = [SearchResultInline]


@admin.register(SearchResult)
class SearchResultAdmin(admin.ModelAdmin):
    list_display = ('source_name', 'title', 'score', 'confidence', 'found_at')
    list_filter = ('confidence', 'source_name')
    search_fields = ('title', 'original_url', 'source_name')
