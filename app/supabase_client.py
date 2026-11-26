"""Acesso ao banco REMOTO (Supabase). O cliente é criado só quando necessário."""
from django.conf import settings

_client = None


def get_supabase():
    global _client
    if _client is None:
        if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
            return None
        from supabase import create_client

        _client = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
    return _client
